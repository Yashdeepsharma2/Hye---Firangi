import com.firangi.agent.ui.profile.ProfilePresentation

fun main() {
    val result = ProfilePresentation.parse("Asha", "example@example.com", "hi-IN")!!
    check(result.name == "Asha" && result.email == "example@example.com" && result.language == "hi-IN")
    check(!result.toString().contains("Asha") && !result.toString().contains("example@example.com"))
    check(ProfilePresentation.parse("", "x@y", "en") == null)
    check(ProfilePresentation.parse("A\nB", "x@y", "en") == null)
    check(ProfilePresentation.parse("A\u0085B", "x@y", "en") == null)
    check(ProfilePresentation.parse("A\u202eB", "x@y", "en") == null)
    check(ProfilePresentation.parse("A\u200fB", "x@y", "en") == null)
    check(ProfilePresentation.parse("नमस्ते 👋", "x@y", "hi") != null)
    check(ProfilePresentation.displayValue("नमस्ते") == "\u2068नमस्ते\u2069")
    check(ProfilePresentation.parse("A".repeat(101), "x@y", "en") == null)
    check(ProfilePresentation.parse("😀".repeat(100), "x@y", "en") != null)
    check(ProfilePresentation.parse("😀".repeat(101), "x@y", "en") == null)
    check(ProfilePresentation.parse("A", "x".repeat(255), "en") == null)
    check(ProfilePresentation.parse("A", "x@y", "en\nprivate") == null)
    check(ProfilePresentation.parse("A", "x@y", null) == null)
    check(ProfilePresentation.parse("\uD800", "x@y", "en") == null)
    check(ProfilePresentation.parse("\uDC00", "x@y", "en") == null)
    check(ProfilePresentation.parse("A", "x\uD800@y", "en") == null)
    check(ProfilePresentation.parse("😀", "x@y", "en") != null)
    check(ProfilePresentation.parse(1, "x@y", "en") == null)
    println("Read-only profile presentation checks passed (no Android UI, network, or real data).")
}
