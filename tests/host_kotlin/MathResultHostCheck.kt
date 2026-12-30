import com.firangi.agent.ui.math.MathResultPresentation

fun main() {
    val result = MathResultPresentation.parse("0.3333", listOf("1 / 3 ≈ 0.3333"), true)!!
    check(result.answer == "0.3333" && result.approximate && result.steps.size == 1)
    check(!result.toString().contains("0.3333"))
    check(MathResultPresentation.parse("सभी वास्तविक संख्याएँ", listOf("(0)x + (2) = (2)", "सभी वास्तविक संख्याएँ"), false) != null)
    check(MathResultPresentation.parse("😀", listOf("a\t+ b"), false)!!.steps == listOf("a + b"))
    check(MathResultPresentation.parse(null, listOf("step"), false) == null)
    check(MathResultPresentation.parse(1, listOf("step"), false) == null)
    check(MathResultPresentation.parse(" ", listOf("step"), false) == null)
    check(MathResultPresentation.parse("a".repeat(201), listOf("step"), false) == null)
    check(MathResultPresentation.parse("\uD800", listOf("step"), false) == null)
    check(MathResultPresentation.parse("ok", null, false) == null)
    check(MathResultPresentation.parse("ok", emptyList<Any>(), false) == null)
    check(MathResultPresentation.parse("ok", List(11) { "step" }, false) == null)
    check(MathResultPresentation.parse("ok", listOf(123), false) == null)
    check(MathResultPresentation.parse("ok", listOf("x".repeat(513)), false) == null)
    check(MathResultPresentation.parse("ok", listOf("step\nother"), false) == null)
    check(MathResultPresentation.parse("ok", listOf("\uDC00"), false) == null)
    check(MathResultPresentation.parse("ok", listOf("step"), null) == null)
    check(MathResultPresentation.parse("ok", listOf("step"), "false") == null)
    check(MathResultPresentation.parse("x".repeat(200), List(10) { "s".repeat(512) }, false) != null)
    println("Calculator result presentation checks passed (no Android UI, HTTP or financial validation).")
}
