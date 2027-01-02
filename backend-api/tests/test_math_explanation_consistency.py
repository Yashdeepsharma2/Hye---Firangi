"""Cross-check displayed steps with independent Fraction arithmetic.

This checks mathematical consistency and fixed bilingual messages, not human
translation review, financial/tax advice, speech pronunciation or UI/device UX.
"""
from fractions import Fraction
import random
import re

import pytest

from app.services.study_math import arithmetic, emi, gst, linear_equation, percentage


NUMBER = r"-?(?:\d+)(?:\.\d+)?"


def nearest_paise(value: Fraction) -> int:
    n, r = divmod(value.numerator * 100, value.denominator)
    return n + (2 * r >= value.denominator)


def cents(text: str) -> int:
    value = Fraction(text)
    assert value >= 0 and (value * 100).denominator == 1
    return int(value * 100)


def close_to(actual: Fraction, expected: Fraction) -> bool:
    return abs(actual - expected) <= max(abs(expected), 1) / 10**24


@pytest.mark.parametrize("language", ["en", "hi"])
def test_each_displayed_arithmetic_step_matches_its_operands(language):
    rng = random.Random(1757)
    for _ in range(300):
        a, b, c, d = (rng.randint(1, 90) for _ in range(4))
        expression = f"({a}/{b}+{c})*{d}"
        result = arithmetic(expression, language=language)
        assert close_to(Fraction(result.answer), (Fraction(a, b) + c) * d)
        for step in result.steps[1:]:
            # Operands and results are fixed-point decimals, never exponent form.
            match = re.fullmatch(rf"(?:Step|चरण): ({NUMBER}) ([+−×÷]) ({NUMBER}) ([=≈]) ({NUMBER})", step)
            assert match, step
            left, symbol, right, relation, shown = match.groups()
            left, right, shown = Fraction(left), Fraction(right), Fraction(shown)
            actual = {"+": lambda: left + right, "−": lambda: left - right,
                      "×": lambda: left * right, "÷": lambda: left / right}[symbol]()
            assert close_to(shown, actual), step
            if relation == "=":
                assert shown == actual, step
        assert result.steps[0].endswith(result.answer)


@pytest.mark.parametrize("language", ["en", "hi"])
def test_linear_intermediate_difference_and_solution_match_original_equation(language):
    rng = random.Random(701)
    for _ in range(500):
        a = rng.choice([i for i in range(-50, 51) if i])
        b, c = rng.randint(-1000, 1000), rng.randint(-1000, 1000)
        result = linear_equation(str(a), str(b), str(c), language=language)
        assert result.steps[0] == f"({a})x + ({b}) = ({c})"
        assert result.steps[2] == f"({a})x = {c-b}"
        assert close_to(Fraction(result.answer), Fraction(c-b, a))
        assert result.steps[-1].endswith(result.answer)
        assert ("≈" in result.steps[-1]) == result.approximate
    assert len(linear_equation("0", "5", "5", language=language).steps) == 3
    assert len(linear_equation("0", "5", "6", language=language).steps) == 3


@pytest.mark.parametrize("language", ["en", "hi"])
def test_percentage_display_and_rounding_explanation_match_fraction(language):
    rng = random.Random(702)
    for _ in range(500):
        part, whole = rng.randint(0, 100000), rng.randint(1, 100000)
        result = percentage(str(part), str(whole), language=language)
        expected = Fraction(100 * part, whole) * 10000
        quotient, rem = divmod(expected.numerator, expected.denominator)
        rounded = Fraction(quotient + (2 * rem >= expected.denominator), 10000)
        assert Fraction(result.answer.removesuffix("%")) == rounded
        assert result.steps[0] == f"({part} / {whole}) × 100 {'≈' if result.approximate else '='} {result.answer}"


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("inclusive", [False, True])
def test_gst_explained_amounts_reconcile_independently(language, inclusive):
    rng = random.Random(703)
    for _ in range(400):
        original_cents = rng.randint(0, 10_000_000)
        amount = f"{original_cents // 100}.{original_cents % 100:02d}"
        rate = rng.randint(0, 100)
        result = gst(amount, str(rate), inclusive=inclusive, language=language)
        labels = ("Net amount", "Tax", "Total") if language == "en" else ("मूल राशि", "कर", "कुल")
        values = []
        for label, step in zip(labels, result.steps):
            assert step.startswith(label + ": ")
            values.append(cents(step[len(label) + 2:]))
        net, tax, total = values
        assert net + tax == total == cents(result.answer)
        if inclusive:
            assert total == original_cents
            assert net == nearest_paise(Fraction(original_cents, 100) / (1 + Fraction(rate, 100)))
        else:
            assert net == original_cents
            assert tax == nearest_paise(Fraction(original_cents, 100) * Fraction(rate, 100))


@pytest.mark.parametrize("language", ["en", "hi"])
def test_emi_explanation_agrees_with_exact_rational_payment_and_term(language):
    rng = random.Random(704)
    for _ in range(100):
        principal = rng.randint(1, 100000)
        rate, months = rng.randint(0, 50), rng.randint(1, 60)
        result = emi(str(principal), str(rate), months, language=language)
        monthly = Fraction(rate, 1200)
        if monthly:
            factor = (1 + monthly) ** months
            payment = principal * monthly * factor / (factor - 1)
        else:
            payment = Fraction(principal, months)
        assert cents(result.answer) == nearest_paise(payment)
        assert result.steps[0].endswith(f"{rate}% / 12")
        assert result.steps[1].endswith(result.answer)
        assert str(months) in result.steps[2]
        assert result.approximate == ((payment * 100).denominator != 1)

@pytest.mark.parametrize("language", ["en", "hi"])
def test_each_operation_has_bounded_localized_explanations_and_flags(language):
    operations = [arithmetic("(2+3)*4", language=language),
                  linear_equation("-2", "4", "10", language=language),
                  linear_equation("0", "1", "1", language=language),
                  linear_equation("0", "1", "2", language=language),
                  percentage("1", "3", language=language),
                  gst("118", "18", inclusive=True, language=language),
                  gst("100", "18", inclusive=False, language=language),
                  emi("1200", "0", 12, language=language),
                  emi("100000", "12", 12, language=language)]
    for result in operations:
        assert 1 <= len(result.steps) <= 10
        assert all(isinstance(step, str) and 0 < len(step) <= 512 for step in result.steps)
        approximate_prefix = "परिणाम लगभग " if language == "hi" else "Approximate result "
        exact_prefix = "परिणाम " if language == "hi" else "Result "
        assert result.spoken_text == (approximate_prefix if result.approximate else exact_prefix) + result.answer
