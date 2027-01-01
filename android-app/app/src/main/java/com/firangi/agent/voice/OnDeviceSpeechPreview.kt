package com.firangi.agent.voice

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import com.firangi.agent.core.safety.StopRegistry

/** Reject rather than truncate or silently alter text before a user reviews it. */
internal fun safeRecognitionText(raw: String?): String? {
    if (raw == null || raw.length > 300) return null
    var index = 0
    while (index < raw.length) {
        val c = raw[index]
        if (Character.isHighSurrogate(c)) {
            if (index + 1 >= raw.length || !Character.isLowSurrogate(raw[index + 1])) return null
            index += 2
            continue
        }
        if (Character.isLowSurrogate(c) || Character.isISOControl(c) || c == '\u061c' ||
            c == '\u200e' || c == '\u200f' || c in '\u202a'..'\u202e' || c in '\u2066'..'\u2069') return null
        index++
    }
    return raw.trim().takeIf { it.isNotEmpty() }
}

internal interface RecognitionControl {
    fun start(language: SpeechSample, expectedEpoch: Long)
    fun cancel(message: String? = null)
}

/** Explicit activity-only one-shot preview; never invokes commands or a backend itself. Main thread only. */
internal class OnDeviceSpeechPreview(context: Context, private val report: (String, String?) -> Unit) : RecognitionControl {
    private val app = context.applicationContext
    private val handler = Handler(Looper.getMainLooper())
    private var recognizer: SpeechRecognizer? = null
    private var registration: Long? = null
    private var timeout: Runnable? = null
    private var generation = 0L

    override fun start(language: SpeechSample, expectedEpoch: Long) {
        cancel()
        if (Build.VERSION.SDK_INT < 31 || !ForegroundPresence.activityResumed ||
            app.checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            report("Requires a visible app, microphone permission and Android 12 or later.", null); return
        }
        try {
            if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(app)) {
                report("No on-device recognition service is available on this device.", null); return
            }
            val current = ++generation
            val id = StopRegistry.global.register(expectedEpoch) {
                handler.post { if (generation == current) cancel("Recognition stopped.") }
            }
            if (id == null) { report("Recognition stopped.", null); return }
            registration = id
            // The microphone self-test is separate and should not compete for capture.
            app.stopService(Intent(app, MicSelfTestService::class.java))
            if (!ForegroundPresence.activityResumed || StopRegistry.global.snapshot() != expectedEpoch) {
                cancel("Recognition stopped."); return
            }
            val instance = SpeechRecognizer.createOnDeviceSpeechRecognizer(app)
            recognizer = instance
            instance.setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    if (generation == current && StopRegistry.global.snapshot() == expectedEpoch) report("Listening once…", null)
                }
                override fun onBeginningOfSpeech() { }
                override fun onRmsChanged(rmsdB: Float) { }
                override fun onBufferReceived(buffer: ByteArray?) { }
                override fun onEndOfSpeech() { }
                override fun onError(error: Int) { if (generation == current) cancel("Recognition unavailable or interrupted.") }
                override fun onResults(results: Bundle?) {
                    if (generation != current) return
                    if (StopRegistry.global.snapshot() != expectedEpoch || !ForegroundPresence.activityResumed) {
                        cancel("Recognition stopped."); return
                    }
                    val raw = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                    val text = safeRecognitionText(raw)
                    cancel()
                    report(if (text == null) "Recognition result unavailable or unsupported." else "Result (review before using):", text)
                }
                override fun onPartialResults(partialResults: Bundle?) { }
                override fun onEvent(eventType: Int, params: Bundle?) { }
            })
            timeout = Runnable { if (generation == current) cancel("Recognition timed out.") }.also { handler.postDelayed(it, 20_000) }
            report("Starting on-device recognition…", null)
            instance.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE, language.locale.toLanguageTag())
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
                .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false)
                .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1))
        } catch (_: Exception) { cancel("Recognition unavailable or interrupted.") }
    }
    override fun cancel(message: String?) {
        generation++
        timeout?.let { handler.removeCallbacks(it) }; timeout = null
        registration?.let { StopRegistry.global.unregister(it) }; registration = null
        try { recognizer?.cancel() } catch (_: Exception) { }
        try { recognizer?.destroy() } catch (_: Exception) { }
        recognizer = null
        if (message != null) report(message, null)
    }
}
