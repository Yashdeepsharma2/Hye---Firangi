package com.firangi.agent.ui.math

/** Restrict spoken content to calculator-shaped answers; not a correctness check. */
object MathSpeechText {
    private val number = Regex("-?(?:0|[1-9][0-9]{0,12})(?:\\.[0-9]{1,28})?%?")

    fun build(answer: String, approximate: Boolean, language: String): String? {
        if (answer.length > 80) return null
        val allowedWords = when (language) {
            "en" -> setOf("All real numbers", "No solution")
            "hi" -> setOf("सभी वास्तविक संख्याएँ", "कोई हल नहीं")
            else -> return null
        }
        if (!number.matches(answer) && answer !in allowedWords) return null
        val prefix = when {
            language == "hi" && approximate -> "परिणाम लगभग "
            language == "hi" -> "परिणाम "
            approximate -> "Approximate result "
            else -> "Result "
        }
        return prefix + answer
    }
}
