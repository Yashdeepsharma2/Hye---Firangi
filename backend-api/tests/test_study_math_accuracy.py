"""Independent rational-reference tests; not financial, tax or localization approval."""
from decimal import Inexact, ROUND_DOWN, getcontext, localcontext
from fractions import Fraction
import random

import pytest

from app.services.study_math import MathUnavailable, arithmetic, emi, gst, linear_equation, percentage


def paise(value: Fraction) -> int:
    """Positive rational rounded to paise, half up, without Decimal or floats."""
    scaled = value * 100
    whole, remainder = divmod(scaled.numerator, scaled.denominator)
    return whole + (2 * remainder >= scaled.denominator)


def money(p: int) -> str:
    return f"{p // 100}.{p % 100:02d}"


def reference_emi(principal: str, annual_percent: str, months: int) -> str:
    p, r = Fraction(principal), Fraction(annual_percent) / 1200
    if r == 0:
        amount = p / months
    else:
        factor = (1 + r) ** months
        amount = p * r * factor / (factor - 1)
    return money(paise(amount))


def test_emi_against_exact_rational_reference_including_boundaries():
    cases = [("1200", "0", 12), ("100000", "12", 12), ("0.01", "0", 360),
             ("999999999.99", "0.000001", 360), ("1000000000", "100", 360),
             ("1", "100", 1), ("12345.67", "7.5", 240), ("99999999.99", "0.000001", 1),
             ("0.75", "8", 1), ("3.00", "2", 1), ("6.00", "11", 1)]
    rng = random.Random(174)
    for _ in range(35):
        cases.append((money(rng.randint(1, 10000000000)),
                      str(rng.choice([0, 1, 5, 7, 10, 12, 18, 50, 100])), rng.randint(1, 360)))
    for principal, rate, months in cases:
        assert emi(principal, rate, months).answer == reference_emi(principal, rate, months)


def test_emi_half_paise_ties_and_values_around_them_round_half_up():
    # Old Decimal cancellation rounded some exact ties down (e.g. 3.005 -> 3.00).
    for principal in ("0.74", "0.75", "0.76", "2.99", "3.00", "3.01", "5.99", "6.00", "6.01"):
        for rate in ("2", "8", "11", "17", "23"):
            assert emi(principal, rate, 1).answer == reference_emi(principal, rate, 1)
    assert emi("3.00", "2", 1).answer == "3.01"
    assert emi("0.75", "8", 1).answer == "0.76"


def test_gst_against_exact_rational_paise_reference():
    for amount in ("0", "0.01", "0.05", "1", "100", "118", "1234.56", "999999999.99", "1000000000"):
        for rate in ("0", "0.000001", "5", "12.5", "18", "28", "100"):
            original, r = Fraction(amount), Fraction(rate) / 100
            exclusive = gst(amount, rate, inclusive=False)
            assert exclusive.answer == money(paise(original) + paise(original * r))
            inclusive = gst(amount, rate, inclusive=True)
            net = paise(original / (1 + r))
            tax = paise(original) - net
            assert inclusive.answer == money(paise(original))
            assert inclusive.steps[0].endswith(money(net)) and inclusive.steps[1].endswith(money(tax))


def test_gst_inclusive_exact_half_paise_boundaries():
    tested = 0
    for cents in range(1, 1000):
        for rate in range(1, 101):
            net = Fraction(cents * 100, 100 + rate)
            if net.denominator != 2:
                continue
            expected = net.numerator // 2 + 1
            amount = money(cents)
            result = gst(amount, str(rate), inclusive=True)
            assert result.steps[0].endswith(money(expected))
            tested += 1
    assert tested > 500


@pytest.mark.parametrize("function,args,expected", [
    (arithmetic, ("1/2",), False), (arithmetic, ("1/3",), True),
    (arithmetic, ("(1/3)*3",), True), (linear_equation, ("2", "0", "1"), False),
    (linear_equation, ("3", "0", "1"), True), (percentage, ("1", "4"), False),
    (percentage, ("1", "3"), True), (gst, ("100", "18"), False),
    (gst, ("0.01", "18"), True), (emi, ("1200", "0", 12), False),
    (emi, ("1", "0", 3), True),
])
def test_inexact_results_are_labelled(function, args, expected):
    kwargs = {"inclusive": False} if function is gst else {}
    result = function(*args, **kwargs)
    assert result.approximate is expected
    if expected:
        assert result.spoken_text.startswith("Approximate result")


def test_decimal_context_does_not_depend_on_external_rounding_or_flags():
    original_precision = getcontext().prec
    with localcontext() as ctx:
        ctx.prec = 4
        ctx.rounding = ROUND_DOWN
        ctx.flags[Inexact] = True
        assert arithmetic("1/2").answer == "0.5" and not arithmetic("1/2").approximate
        assert linear_equation("-2", "-4", "10").answer == "-7"
        assert percentage("1", "4").answer == "25%"
        assert gst("100", "18", inclusive=False).answer == "118.00"
        assert emi("100000", "12", 12).answer == "8884.88"
    assert getcontext().prec == original_precision


@pytest.mark.parametrize("args,answer", [
    (("-2", "-4", "10"), "-7"), (("+2", "-4", "10"), "7"),
    (("-2", "4", "10"), "-3"), (("-0", "-2", "-2"), "All real numbers"),
    (("+0", "-2", "2"), "No solution"), (("1", "0", "0"), "0"),
])
def test_signed_and_degenerate_linear_equations(args, answer):
    result = linear_equation(*args)
    assert result.answer == answer and not result.approximate


@pytest.mark.parametrize("bad", ["-", "+", "--2", "+-1", "-01", "-.5", "1e3", "-1000000000000", "1\n"])
def test_linear_rejects_invalid_or_oversized_signed_values(bad):
    with pytest.raises(MathUnavailable):
        linear_equation(bad, "0", "1")


def test_zero_coefficient_answers_and_approximation_are_localized_in_hindi():
    assert linear_equation("0", "2", "2", language="hi").answer == "सभी वास्तविक संख्याएँ"
    assert linear_equation("0", "2", "3", language="hi").answer == "कोई हल नहीं"
    assert "लगभग" in arithmetic("1/3", language="hi").spoken_text
