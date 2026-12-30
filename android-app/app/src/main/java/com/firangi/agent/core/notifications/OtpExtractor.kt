package com.firangi.agent.core.notifications

/** Heuristic only; does not establish the sender or the meaning of a code. */
internal fun findOtp(value: String): String? {
    val text = value.take(2048)
    if (!Regex("(?i)\\b(otp|verification code|one[ -]time (?:password|code)|security code)\\b").containsMatchIn(text)) return null
    val codes = Regex("(?<![0-9])[0-9]{4,8}(?![0-9])").findAll(text).map { it.value }.take(2).toList()
    return codes.singleOrNull()
}
