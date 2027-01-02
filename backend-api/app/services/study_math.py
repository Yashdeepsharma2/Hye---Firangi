"""Small, bounded decimal study calculations. No eval, code execution or symbolic engine."""
import ast
from dataclasses import dataclass
from decimal import Context, Decimal, DecimalException, Inexact, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext
from fractions import Fraction
import re
from typing import Literal


class MathUnavailable(ValueError):
    """Invalid, unsupported or out-of-range calculation."""


@dataclass(frozen=True)
class StudyResult:
    answer: str
    steps: tuple[str, ...]
    spoken_text: str
    approximate: bool


_NUMBER = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?\Z")
_LIMIT = Decimal("1000000000000")
_CENT = Decimal("0.01")
Language = Literal["en", "hi"]


def _language(language: str) -> None:
    if language not in ("en", "hi"):
        raise MathUnavailable("Unsupported calculation")


def _number(value: str, *, upper: Decimal = _LIMIT) -> Decimal:
    if not isinstance(value, str) or not _NUMBER.fullmatch(value):
        raise MathUnavailable("Unsupported calculation")
    result = Decimal(value)
    if result > upper:
        raise MathUnavailable("Unsupported calculation")
    return result


def _signed_number(value: str) -> Decimal:
    if not isinstance(value, str) or not value:
        raise MathUnavailable("Unsupported calculation")
    negative = value.startswith("-")
    magnitude = value[1:] if value[:1] in ("-", "+") else value
    result = _number(magnitude)
    return -result if negative else result


def _money(value: str) -> Decimal:
    amount = _number(value, upper=Decimal("1000000000"))
    if "." in value and len(value.split(".", 1)[1]) > 2:
        raise MathUnavailable("Unsupported calculation")
    return amount


def _checked(value: Decimal) -> Decimal:
    if not value.is_finite() or abs(value) > _LIMIT:
        raise MathUnavailable("Unsupported calculation")
    return value


def _format(value: Decimal) -> str:
    value = _checked(value)
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _result(answer: str, steps: tuple[str, ...], language: Language, *, approximate: bool = False) -> StudyResult:
    _language(language)
    prefix = ("परिणाम लगभग " if approximate else "परिणाम ") if language == "hi" else (
        "Approximate result " if approximate else "Result ")
    return StudyResult(answer, steps, prefix + answer, approximate)


def _context() -> Context:
    # Do not inherit ambient Decimal flags, precision or rounding from callers.
    return Context(prec=28, rounding=ROUND_HALF_EVEN)


def arithmetic(expression: str, *, language: Language = "en") -> StudyResult:
    _language(language)
    if (not isinstance(expression, str) or len(expression) > 160 or not expression.strip()
            or not re.fullmatch(r"[0-9+\-*/(). \t]+", expression)):
        raise MathUnavailable("Unsupported calculation")
    expression = expression.strip()
    try:
        tree = ast.parse(expression, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 80:
            raise MathUnavailable("Unsupported calculation")
        with localcontext(_context()) as ctx:
            # Keep the explanation bounded independently of the AST size.
            intermediate_steps: list[str] = []
            def visit(node: ast.AST, depth: int = 0) -> Decimal:
                if depth > 20:
                    raise MathUnavailable("Unsupported calculation")
                if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                    return _number(ast.get_source_segment(expression, node) or "")
                if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
                    value = visit(node.operand, depth + 1)
                    return _checked(value if isinstance(node.op, ast.UAdd) else -value)
                if isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
                    left, right = visit(node.left, depth + 1), visit(node.right, depth + 1)
                    if isinstance(node.op, ast.Add):
                        value, operator = left + right, "+"
                    elif isinstance(node.op, ast.Sub):
                        value, operator = left - right, "−"
                    elif isinstance(node.op, ast.Mult):
                        value, operator = left * right, "×"
                    else:
                        value, operator = left / right, "÷"
                    value = _checked(value)
                    if len(intermediate_steps) < 8:
                        label = "चरण" if language == "hi" else "Step"
                        relation = "≈" if ctx.flags[Inexact] else "="
                        intermediate_steps.append(
                            f"{label}: {_format(left)} {operator} {_format(right)} {relation} {_format(value)}")
                    return value
                raise MathUnavailable("Unsupported calculation")
            answer = _format(visit(tree.body))
            approximate = ctx.flags[Inexact]
    except (SyntaxError, DecimalException, RecursionError, ValueError, OverflowError):
        raise MathUnavailable("Unsupported calculation") from None
    symbol = "≈" if approximate else "="
    return _result(answer, (f"{expression} {symbol} {answer}", *intermediate_steps),
                   language, approximate=approximate)


def linear_equation(a: str, b: str, c: str, *, language: Language = "en") -> StudyResult:
    """Solve ax + b = c, including negative coefficients and degenerate cases."""
    _language(language)
    try:
        with localcontext(_context()) as ctx:
            av, bv, cv = _signed_number(a), _signed_number(b), _signed_number(c)
            equation = f"({a})x + ({b}) = ({c})"
            if av == 0:
                if bv == cv:
                    answer = "सभी वास्तविक संख्याएँ" if language == "hi" else "All real numbers"
                else:
                    answer = "कोई हल नहीं" if language == "hi" else "No solution"
                explanation = ("x का गुणांक शून्य है; दोनों स्थिर मानों की तुलना करें।" if language == "hi"
                               else "The coefficient of x is zero; compare the two constants.")
                return _result(answer, (equation, explanation, answer), language)
            difference = _checked(cv - bv)
            answer = _format(_checked(difference / av))
            approximate = ctx.flags[Inexact]
            symbol = "≈" if approximate else "="
            subtract = ("दोनों पक्षों से स्थिर पद घटाएँ।" if language == "hi"
                        else "Subtract the constant term from both sides.")
            divide = ("दोनों पक्षों को x के गुणांक से भाग दें।" if language == "hi"
                      else "Divide both sides by the coefficient of x.")
            return _result(answer, (equation, subtract, f"({a})x = {_format(difference)}", divide,
                                    f"x {symbol} {answer}"), language, approximate=approximate)
    except (DecimalException, ValueError, OverflowError):
        raise MathUnavailable("Unsupported calculation") from None


def percentage(part: str, whole: str, *, language: Language = "en") -> StudyResult:
    _language(language)
    try:
        with localcontext(_context()) as ctx:
            numerator, denominator = _number(part), _number(whole)
            if denominator == 0:
                raise MathUnavailable("Unsupported calculation")
            value = _checked(numerator / denominator * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            answer = _format(value) + "%"
            approximate = ctx.flags[Inexact]
            symbol = "≈" if approximate else "="
            description = ("भाग को कुल से भाग दें, फिर 100 से गुणा करें।" if language == "hi"
                           else "Divide the part by the whole, then multiply by 100.")
            return _result(answer, (f"({part} / {whole}) × 100 {symbol} {answer}", description), language,
                           approximate=approximate)
    except (DecimalException, ValueError, OverflowError):
        raise MathUnavailable("Unsupported calculation") from None


def gst(amount: str, rate_percent: str, *, inclusive: bool, language: Language = "en") -> StudyResult:
    _language(language)
    if type(inclusive) is not bool:
        raise MathUnavailable("Unsupported calculation")
    try:
        with localcontext(_context()) as ctx:
            base = _money(amount)
            rate = _number(rate_percent, upper=Decimal("100")) / 100
            if inclusive:
                total = base
                net = (total / (1 + rate)).quantize(_CENT, rounding=ROUND_HALF_UP)
                tax = total - net
            else:
                net = base
                tax = (net * rate).quantize(_CENT, rounding=ROUND_HALF_UP)
                total = net + tax
            net, tax, total = (v.quantize(_CENT, rounding=ROUND_HALF_UP) for v in (net, tax, total))
            label = "कुल" if language == "hi" else "Total"
            tax_label = "कर" if language == "hi" else "Tax"
            net_label = "मूल राशि" if language == "hi" else "Net amount"
            method = (("दी गई राशि में जीएसटी शामिल है।" if inclusive else "जीएसटी मूल राशि पर जोड़ा गया है।")
                      if language == "hi" else
                      ("The given amount includes GST." if inclusive else "GST is added to the net amount."))
            rounding = ("राशियाँ निकटतम पैसे तक राउंड की गई हैं।" if language == "hi"
                        else "Amounts are rounded to the nearest paise.")
            if language == "hi":
                formula = ("मूल राशि = कुल ÷ (1 + दर ÷ 100); कर = कुल − राउंड की गई मूल राशि।" if inclusive
                           else "कर = मूल राशि × दर ÷ 100; कुल = मूल राशि + राउंड किया गया कर।")
            else:
                formula = ("Net = total ÷ (1 + rate ÷ 100); tax = total − rounded net." if inclusive
                           else "Tax = net × rate ÷ 100; total = net + rounded tax.")
            return _result(format(total, "f"), (f"{net_label}: {net:.2f}", f"{tax_label}: {tax:.2f}",
                                              f"{label}: {total:.2f}", method, rounding, formula),
                           language, approximate=ctx.flags[Inexact])
    except (DecimalException, ValueError, OverflowError):
        raise MathUnavailable("Unsupported calculation") from None


def emi(principal: str, annual_rate_percent: str, months: int, *, language: Language = "en") -> StudyResult:
    _language(language)
    if type(months) is not int or not 1 <= months <= 360:
        raise MathUnavailable("Unsupported calculation")
    try:
        # Inputs and term are bounded. Exact rational arithmetic avoids intermediate
        # Decimal cancellation shifting a half-paise tie to the wrong side.
        amount = _money(principal)
        if amount <= 0:
            raise MathUnavailable("Unsupported calculation")
        yearly = _number(annual_rate_percent, upper=Decimal("100"))
        monthly = Fraction(yearly) / 1200
        if monthly == 0:
            payment = Fraction(amount) / months
        else:
            factor = (1 + monthly) ** months
            payment = Fraction(amount) * monthly * factor / (factor - 1)
        whole_paise, remainder = divmod(payment.numerator * 100, payment.denominator)
        rounded_paise = whole_paise + int(remainder * 2 >= payment.denominator)
        answer = f"{rounded_paise // 100}.{rounded_paise % 100:02d}"
        steps = ((f"मासिक ब्याज दर: {annual_rate_percent}% / 12", f"मासिक भुगतान: {answer}",
                  f"अवधि: {months} महीने", "स्थिर नाममात्र वार्षिक ब्याज दर और समान मासिक भुगतान माने गए हैं; शुल्क शामिल नहीं हैं।") if language == "hi"
                 else (f"Monthly interest rate: {annual_rate_percent}% / 12", f"Monthly payment: {answer}",
                       f"Term: {months} months", "Assumes a fixed nominal annual interest rate, equal monthly payments and no fees."))
        if language == "hi":
            formula = ("ब्याज दर शून्य है: भुगतान = मूलधन ÷ महीनों की संख्या।" if monthly == 0 else
                       "r = वार्षिक ब्याज दर (%) ÷ 1200; n = महीने; भुगतान = मूलधन × r × (1+r)^n ÷ ((1+r)^n − 1)।")
        else:
            formula = ("Zero interest: payment = principal ÷ number of months." if monthly == 0 else
                       "r = annual interest rate (%) ÷ 1200; n = months; payment = principal × r × (1+r)^n ÷ ((1+r)^n − 1).")
        return _result(answer, (*steps, formula), language, approximate=remainder != 0)
    except (DecimalException, ValueError, OverflowError, ZeroDivisionError):
        raise MathUnavailable("Unsupported calculation") from None
