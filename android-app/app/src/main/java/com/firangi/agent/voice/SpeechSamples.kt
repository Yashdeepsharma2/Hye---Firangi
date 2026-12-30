package com.firangi.agent.voice

import java.util.Locale

/** Only fixed non-sensitive demonstration text is sent to the selected speech engine. */
enum class SpeechSample(val locale: Locale, val words: String) {
    ENGLISH(Locale.forLanguageTag("en-IN"), "Hello. One hundred twenty three rupees. Two plus two equals four."),
    HINDI(Locale.forLanguageTag("hi-IN"), "नमस्ते। एक सौ तेईस रुपये। दो जमा दो बराबर चार।")
}
data class SpeechOptions(val sample: SpeechSample, val speed: Float = 1f, val pitch: Float = 1f) {
    fun valid() = speed.isFinite() && speed in 0.5f..1.5f && pitch.isFinite() && pitch in 0.5f..1.5f
}
