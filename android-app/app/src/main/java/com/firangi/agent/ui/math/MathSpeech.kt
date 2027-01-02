package com.firangi.agent.ui.math

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import com.firangi.agent.voice.TalkingIndicator

enum class MathSpeechStatus { UNAVAILABLE, STOPPED, STARTING, ENGINE_UNAVAILABLE, NO_VOICE, FINISHED, FAILED, READING, TIMED_OUT }

/** Injectable interface for the screen; the production implementation still enforces stop/foreground checks. */
interface MathSpeechControl {
    fun play(answer: String, approximate: Boolean, language: String, expectedEpoch: Long)
    fun stop(message: MathSpeechStatus? = null)
}

/** Explicitly confirmed, bounded calculator answer only. Call on the main thread. */
class MathSpeech(context: Context, private val report: (MathSpeechStatus) -> Unit) : MathSpeechControl {
    private val app = context.applicationContext
    private val handler = Handler(Looper.getMainLooper())
    private var generation = 0L
    private var engine: TextToSpeech? = null
    private var registration: Long? = null
    private var timeout: Runnable? = null
    private var talkingToken: Any? = null

    override fun play(answer: String, approximate: Boolean, language: String, expectedEpoch: Long) {
        stop()
        val text = MathSpeechText.build(answer, approximate, language)
        if (text == null || !ForegroundPresence.activityResumed) {
            report(MathSpeechStatus.UNAVAILABLE)
            return
        }
        val current = ++generation
        val token = Any()
        talkingToken = token
        val id = StopRegistry.global.register(expectedEpoch) {
            handler.post { if (generation == current) stop(MathSpeechStatus.STOPPED) }
        }
        if (id == null) { talkingToken = null; report(MathSpeechStatus.STOPPED); return }
        registration = id
        timeout = Runnable { if (generation == current) stop(MathSpeechStatus.TIMED_OUT) }
            .also { handler.postDelayed(it, 20_000) }
        report(MathSpeechStatus.STARTING)
        try {
            engine = TextToSpeech(app) { status -> handler.post {
                if (generation != current) return@post
                if (StopRegistry.global.snapshot() != expectedEpoch || !ForegroundPresence.activityResumed) {
                    stop(MathSpeechStatus.STOPPED); return@post
                }
                val tts = engine ?: return@post
                if (status != TextToSpeech.SUCCESS) { stop(MathSpeechStatus.ENGINE_UNAVAILABLE); return@post }
                try {
                    // Provider metadata is not proof of offline operation or privacy.
                    val voice = tts.voices.orEmpty().filter {
                        !it.isNetworkConnectionRequired && it.locale.language == language
                    }.sortedWith(compareBy({ it.locale.country != "IN" }, { it.name })).firstOrNull()
                    if (voice == null || tts.setVoice(voice) != TextToSpeech.SUCCESS) {
                        stop(MathSpeechStatus.NO_VOICE); return@post
                    }
                    tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) {
                            if (utteranceId == "firangi-math-answer") handler.post {
                                if (generation == current && talkingToken === token) TalkingIndicator.start(token)
                            }
                        }
                        override fun onDone(utteranceId: String?) {
                            handler.post { if (generation == current) stop(MathSpeechStatus.FINISHED) }
                        }
                        override fun onStop(utteranceId: String?, interrupted: Boolean) {
                            if (utteranceId == "firangi-math-answer") handler.post { if (generation == current) stop(MathSpeechStatus.STOPPED) }
                        }
                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) {
                            handler.post { if (generation == current) stop(MathSpeechStatus.FAILED) }
                        }
                        override fun onError(utteranceId: String?, errorCode: Int) { onError(utteranceId) }
                    })
                    if (tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "firangi-math-answer") != TextToSpeech.SUCCESS)
                        stop(MathSpeechStatus.FAILED)
                    else report(MathSpeechStatus.READING)
                } catch (_: Exception) { stop(MathSpeechStatus.ENGINE_UNAVAILABLE) }
            } }
        } catch (_: Exception) { stop(MathSpeechStatus.ENGINE_UNAVAILABLE) }
    }

    override fun stop(message: MathSpeechStatus?) {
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
