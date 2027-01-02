"""Explanation contracts; not independent financial or localization approval."""
import pytest

from app.services.study_math import arithmetic, emi, gst, linear_equation, percentage


@pytest.mark.parametrize("language,label", [("en", "Step:"), ("hi", "चरण:")])
def test_arithmetic_explains_nested_operations_in_order(language, label):
    result = arithmetic("(2+3)*4", language=language)
    assert result.answer == "20"
    assert result.steps[0] == "(2+3)*4 = 20"
    assert result.steps[1] == f"{label} 2 + 3 = 5"
    assert result.steps[2] == f"{label} 5 × 4 = 20"
    assert result.approximate is False


def test_arithmetic_explanation_marks_inexact_intermediates():
    result = arithmetic("(1/3)*3")
    assert result.approximate is True
    assert "≈" in result.steps[0]
    assert all("≈" in step for step in result.steps[1:])


def test_arithmetic_explanation_is_bounded():
    result = arithmetic("+".join(["1"] * 14))
    assert result.answer == "14"
    assert len(result.steps) <= 9


@pytest.mark.parametrize("language,marker", [("en", "Subtract"), ("hi", "घटाएँ")])
def test_linear_equation_explains_isolation(language, marker):
    result = linear_equation("2", "4", "10", language=language)
    assert result.answer == "3"
    assert any(marker in step for step in result.steps)
    assert result.steps[-1] == "x = 3"


def test_degenerate_equation_explains_zero_coefficient():
    assert any("coefficient of x is zero" in step for step in linear_equation("0", "1", "2").steps)
    assert any("गुणांक शून्य" in step for step in linear_equation("0", "1", "1", language="hi").steps)


@pytest.mark.parametrize("language,marker", [("en", "multiply by 100"), ("hi", "100 से गुणा")])
def test_percentage_explains_formula(language, marker):
    result = percentage("1", "4", language=language)
    assert result.answer == "25%" and marker in result.steps[1]


@pytest.mark.parametrize("inclusive,marker", [(True, "includes GST"), (False, "added to the net")])
def test_gst_explains_method_without_changing_amount_order(inclusive, marker):
    result = gst("118", "18", inclusive=inclusive)
    assert result.steps[0].startswith("Net amount:")
    assert result.steps[1].startswith("Tax:")
    assert result.steps[2].startswith("Total:")
    assert marker in result.steps[3]
    assert "nearest paise" in result.steps[4]


@pytest.mark.parametrize("language,marker", [("en", "no fees"), ("hi", "शुल्क शामिल नहीं")])
def test_emi_explains_assumptions(language, marker):
    result = emi("1200", "0", 12, language=language)
    assert result.answer == "100.00"
    assert any(marker in step for step in result.steps)


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("inclusive", [False, True])
def test_gst_explanation_describes_how_rounded_components_reconcile(language, inclusive):
    result = gst("118", "18", inclusive=inclusive, language=language)
    assert len(result.steps) == 6
    formula = result.steps[-1]
    assert "÷ 100" in formula
    assert ("rounded" if language == "en" else "राउंड") in formula
    assert ("−" if inclusive else "+") in formula


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize("rate", ["0", "12"])
def test_emi_explanation_distinguishes_zero_interest_from_monthly_rate_formula(language, rate):
    result = emi("1200", rate, 12, language=language)
    assert len(result.steps) == 5
    formula = result.steps[-1]
    if rate == "0":
        assert "÷" in formula and "1200" not in formula
        assert ("Zero interest" if language == "en" else "ब्याज दर शून्य") in formula
    else:
        assert "1200" in formula and "(1+r)^n" in formula
        assert ("annual interest rate" if language == "en" else "वार्षिक ब्याज दर") in formula
