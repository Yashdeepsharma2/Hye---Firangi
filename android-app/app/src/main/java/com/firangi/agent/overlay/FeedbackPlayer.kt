package com.firangi.agent.overlay

import android.content.Context
import android.content.SharedPreferences
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Handler
import android.os.Looper
import android.view.HapticFeedbackConstants
import android.view.View

/** Preview-only short tones. Mute defaults on; no audio focus or silent-mode bypass. */
class FeedbackPlayer(private val context: Context) {
    private val prefs = context.getSharedPreferences(FILE, Context.MODE_PRIVATE)
    private val handler = Handler(Looper.getMainLooper())
    private var tone: ToneGenerator? = null
    private val release = Runnable { stop() }
    private val listener = SharedPreferences.OnSharedPreferenceChangeListener { _, key -> if (key == MUTED && muted(context)) stop() }
    init { prefs.registerOnSharedPreferenceChangeListener(listener) }

    fun play(event: FeedbackEvent, view: View?) {
        if (muted(context)) return
        try {
            val audio = context.getSystemService(AudioManager::class.java)
            if (audio.ringerMode != AudioManager.RINGER_MODE_NORMAL) return
            view?.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
            stop()
            val player = ToneGenerator(AudioManager.STREAM_NOTIFICATION, 35)
            tone = player
            player.startTone(when (event) {
                FeedbackEvent.WAKE -> ToneGenerator.TONE_PROP_ACK
                FeedbackEvent.DONE -> ToneGenerator.TONE_PROP_BEEP2
                FeedbackEvent.CONFIRM -> ToneGenerator.TONE_PROP_BEEP
                FeedbackEvent.ERROR -> ToneGenerator.TONE_PROP_NACK
            }, 120)
            handler.postDelayed(release, 180)
        } catch (_: RuntimeException) { stop() }
    }
    fun stop() { handler.removeCallbacks(release); try { tone?.release() } catch (_: RuntimeException) { }; tone = null }
    fun close() { prefs.unregisterOnSharedPreferenceChangeListener(listener); stop() }

    companion object {
        const val FILE = "feedback_preferences"
        const val MUTED = "muted"
        fun muted(context: Context): Boolean = context.getSharedPreferences(FILE, Context.MODE_PRIVATE).getBoolean(MUTED, true)
        fun setMuted(context: Context, value: Boolean) = context.getSharedPreferences(FILE, Context.MODE_PRIVATE).edit().putBoolean(MUTED, value).apply()
    }
}
enum class FeedbackEvent { WAKE, DONE, CONFIRM, ERROR }
