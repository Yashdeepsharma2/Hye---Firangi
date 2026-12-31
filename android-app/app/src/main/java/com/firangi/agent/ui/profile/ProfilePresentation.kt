package com.firangi.agent.ui.profile

/** Display-only data; never log the object or treat it as authorization. */
class ProfileDetails(val name: String, val email: String, val language: String) {
    override fun toString(): String = "ProfileDetails(<redacted>)"
}

object ProfilePresentation {
    private val languageTag = Regex("[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*")
    private fun safeText(value: String, limit: Int): Boolean {
        if (value.isBlank() || value.codePointCount(0, value.length) > limit) return false
        var index = 0
        while (index < value.length) {
            val char = value[index]
            if (Character.isISOControl(char) || char == '\u061c' || char == '\u200e' || char == '\u200f' ||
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

    /** Isolate an already-validated value from the surrounding label's direction. */
    internal fun displayValue(value: String): String = "\u2068$value\u2069"

    fun parse(name: Any?, email: Any?, language: Any?): ProfileDetails? {
        if (name !is String || email !is String || language !is String) return null
        if (!safeText(name, 100) || !safeText(email, 254) || email.length < 3 ||
            !safeText(language, 20) || !languageTag.matches(language)) return null
        return ProfileDetails(name, email, language)
    }
}
