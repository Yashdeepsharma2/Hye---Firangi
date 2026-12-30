package com.firangi.agent.ui.math

/** A bounded display value, not proof of calculation accuracy or server trust. */
class MathResultDetails(val answer: String, val steps: List<String>, val approximate: Boolean) {
    override fun toString(): String = "MathResultDetails(<redacted>)"
}

object MathResultPresentation {
    // Reject malformed UTF-16, control and bidi override text; allow valid supplementary characters.
    private fun safeText(value: String, limit: Int, allowTab: Boolean = false): Boolean {
        if (value.isBlank() || value.codePointCount(0, value.length) > limit) return false
        var index = 0
        while (index < value.length) {
            val char = value[index]
            if ((char.code < 32 && !(allowTab && char == '\t')) || char.code in 127..159 ||
                char == '\u061c' || char == '\u200e' || char == '\u200f' ||
                char in '\u202a'..'\u202e' || char in '\u2066'..'\u2069') return false
            if (Character.isHighSurrogate(char)) {
                if (index + 1 >= value.length || !Character.isLowSurrogate(value[index + 1])) return false
                index += 2
            } else {
                if (Character.isLowSurrogate(char)) return false
                index++
            }
        }
        return true
    }

    fun parse(answer: Any?, steps: List<*>?, approximate: Any?): MathResultDetails? {
        if (answer !is String || !safeText(answer, 200) || approximate !is Boolean ||
            steps == null || steps.size !in 1..10) return null
        val accepted = ArrayList<String>(steps.size)
        for (step in steps) {
            if (step !is String || !safeText(step, 512, allowTab = true)) return null
            accepted.add(step.replace('\t', ' '))
        }
        return MathResultDetails(answer, accepted.toList(), approximate)
    }
}
