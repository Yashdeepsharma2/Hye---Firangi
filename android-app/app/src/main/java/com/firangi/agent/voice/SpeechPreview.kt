package com.firangi.agent.voice

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import com.firangi.agent.core.safety.StopRegistry

/** Canned, opt-in TTS preview only. All public methods are called on the main thread. */
class SpeechPreview(context: Context, private val report: (String) -> Unit) {
    private val app = context.applicationContext
    private val handler = Handler(Looper.getMainLooper())
    private var generation = 0L
    private var engine: TextToSpeech? = null
    private var registration: Long? = null
    private var timeout: Runnable? = null
    private var talkingToken: Any? = null

    fun play(options: SpeechOptions, expectedEpoch: Long) {
        stop()
        if (!options.valid()) { report("Invalid voice options."); return }
        val current = ++generation
        val token = Any()
        talkingToken = token
        val id = StopRegistry.global.register(expectedEpoch) {
            handler.post { if (generation == current) stop("Speech preview stopped.") }
        }
        if (id == null) { talkingToken = null; report("Speech preview stopped."); return }
        registration = id
        timeout = Runnable { if (generation == current) stop("Speech preview timed out.") }.also { handler.postDelayed(it, 15_000) }
        report("Starting the selected system speech engine…")
        try {
            engine = TextToSpeech(app) { status -> handler.post {
                if (generation != current) return@post
                if (StopRegistry.global.snapshot() != expectedEpoch) { stop("Speech preview stopped."); return@post }
                val tts = engine ?: return@post
                if (status != TextToSpeech.SUCCESS) { stop("Speech engine unavailable."); return@post }
                try {
                    // Provider-declared property only; this cannot enforce the engine's privacy behavior.
                    val candidates = tts.voices.orEmpty().filter {
                        !it.isNetworkConnectionRequired && it.locale.language == options.sample.locale.language
                    }
                    val voice = candidates.sortedWith(compareBy({ it.locale.country != "IN" }, { it.name })).firstOrNull()
                    if (voice == null || tts.setVoice(voice) != TextToSpeech.SUCCESS ||
                        tts.setSpeechRate(options.speed) != TextToSpeech.SUCCESS || tts.setPitch(options.pitch) != TextToSpeech.SUCCESS) {
                        stop("No suitable locally marked voice available; download or choose one in system settings."); return@post
                    }
                    tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) {
                            if (utteranceId == "firangi-preview") handler.post {
                                if (generation == current && talkingToken === token) TalkingIndicator.start(token)
                            }
                        }
                        override fun onDone(utteranceId: String?) { handler.post { if (generation == current) stop("Speech preview finished.") } }
                        override fun onStop(utteranceId: String?, interrupted: Boolean) {
                            if (utteranceId == "firangi-preview") handler.post { if (generation == current) stop("Speech preview stopped.") }
                        }
                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) { handler.post { if (generation == current) stop("Speech preview failed.") } }
                        override fun onError(utteranceId: String?, errorCode: Int) { onError(utteranceId) }
                    })
                    if (tts.speak(options.sample.words, TextToSpeech.QUEUE_FLUSH, null, "firangi-preview") != TextToSpeech.SUCCESS)
                        stop("Speech preview failed.")
                    else report("Playing a fixed sample using the system speech engine.")
                } catch (_: Exception) { stop("Speech engine unavailable.") }
            } }
        } catch (_: Exception) { stop("Speech engine unavailable.") }
    }
    fun stop(message: String? = null) {
        generation++
        talkingToken?.let { TalkingIndicator.stop(it) }; talkingToken = null
        timeout?.let { handler.removeCallbacks(it) }; timeout = null
        registration?.let { StopRegistry.global.unregister(it) }; registration = null
        try { engine?.stop() } catch (_: Exception) { }
        try { engine?.shutdown() } catch (_: Exception) { }
        engine = null
        if (message != null) report(message)
    }
}
