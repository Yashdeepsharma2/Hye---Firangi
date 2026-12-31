"""Independent Fraction oracles for bounded study arithmetic, not financial advice.

GST and EMI rational cross-checks are in test_study_math_accuracy.py. These
checks exercise the remaining supported operation families against independently
constructed rational expressions; they don't verify spoken pronunciation or UI.
"""
from decimal import Decimal
from fractions import Fraction
import random

import pytest

from app.services.study_math import MathUnavailable, arithmetic, linear_equation, percentage


def near_rational(text: str, expected: Fraction) -> bool:
    actual = Fraction(Decimal(text))
    # Decimal service uses 28 significant digits. Allow accumulated rounding in
    # nested expressions; this is not an assertion of exactness for repeats.
    return abs(actual - expected) <= max(abs(expected), Fraction(1)) / 10**24


def half_up_nonnegative(value: Fraction, digits: int) -> Fraction:
    scaled = value * 10**digits
    whole, remainder = divmod(scaled.numerator, scaled.denominator)
    return Fraction(whole + int(2 * remainder >= scaled.denominator), 10**digits)


def test_arithmetic_operator_precedence_parentheses_and_unary_against_fraction():
    rng = random.Random(1972)
    for _ in range(500):
        a, b, c, d = (rng.randint(1, 1000) for _ in range(4))
        cases = [
            (f"{a}+{b}*{c}-{d}", Fraction(a) + b*c - d),
            (f"({a}+{b})*({c}-{d})", Fraction(a+b)*(c-d)),
            (f"-({a}/{b})+{c}/{d}", -Fraction(a,b)+Fraction(c,d)),
            (f"+({a}-{b})/({c}+{d})", Fraction(a-b,c+d)),
        ]
        for expression, expected in cases:
            assert near_rational(arithmetic(expression).answer, expected), expression


def test_linear_solutions_satisfy_original_equation_with_rational_reference():
    rng = random.Random(1489)
    for _ in range(1000):
        a = rng.choice([n for n in range(-60, 61) if n])
        b, c = rng.randint(-5000, 5000), rng.randint(-5000, 5000)
        answer = linear_equation(str(a), str(b), str(c)).answer
        assert near_rational(answer, Fraction(c-b, a)), (a, b, c)
    assert linear_equation("0", "3", "3").answer == "All real numbers"
    assert linear_equation("0", "3", "4").answer == "No solution"


def test_percentages_match_exact_rational_round_half_up_to_four_places():
    rng = random.Random(1814)
    cases = [(1, 3), (1, 16), (1, 2000000), (3, 2000000), (0, 1), (999999, 7)]
    cases += [(rng.randint(0, 999999), rng.randint(1, 999999)) for _ in range(1000)]
    for part, whole in cases:
        result = percentage(str(part), str(whole))
        assert Fraction(Decimal(result.answer.removesuffix("%"))) == half_up_nonnegative(Fraction(part * 100, whole), 4)


@pytest.mark.parametrize("expression", ["1/0", "(2+3", "2**3", "2//3", "1e2", "1%2", "__import__('os')", "[1]", "1\n+2"])
def test_unsupported_arithmetic_never_produces_an_answer(expression):
    with pytest.raises(MathUnavailable):
        arithmetic(expression)
