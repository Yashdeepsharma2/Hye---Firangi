package com.firangi.agent.overlay

import android.content.Context
import android.content.SharedPreferences
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Handler
import android.os.Looper
import android.view.HapticFeedbackConstants
import android.view.View

/** Preview-only feedback. Both controls default off; no audio focus or silent-mode bypass. */
class FeedbackPlayer(private val context: Context) {
    private val prefs = preferences(context)
    private val handler = Handler(Looper.getMainLooper())
    private var tone: ToneGenerator? = null
    private val release = Runnable { stop() }
    private val listener = SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
        if (key == SOUND && !soundEnabled(context)) stop()
    }
    init { prefs.registerOnSharedPreferenceChangeListener(listener) }

    fun play(event: FeedbackEvent, view: View?) {
        val sound = soundEnabled(context)
        val haptic = hapticEnabled(context)
        if (!sound && !haptic) return
        try {
            val audio = context.getSystemService(AudioManager::class.java)
            // Conservative preview policy: suppress both in silent/vibrate mode.
            // OS DND, notification stream volume and haptic settings still apply.
            val allowed = FeedbackPolicy.decide(sound, haptic,
                audio.ringerMode == AudioManager.RINGER_MODE_NORMAL,
                if (sound) audio.getStreamVolume(AudioManager.STREAM_NOTIFICATION) else 0)
            if (allowed.haptic) view?.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
            if (!allowed.sound) return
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
        const val SOUND = "preview_sound_opt_in"
        const val HAPTIC = "preview_haptic_opt_in"
        private fun preferences(context: Context) = context.getSharedPreferences(FILE, Context.MODE_PRIVATE)
        // The old combined "muted" key is intentionally not migrated: upgrading
        // never turns on either independently controlled feature without consent.
        fun soundEnabled(context: Context): Boolean = preferences(context).getBoolean(SOUND, false)
        fun hapticEnabled(context: Context): Boolean = preferences(context).getBoolean(HAPTIC, false)
        fun setSoundEnabled(context: Context, enabled: Boolean) = preferences(context).edit().putBoolean(SOUND, enabled).apply()
        fun setHapticEnabled(context: Context, enabled: Boolean) = preferences(context).edit().putBoolean(HAPTIC, enabled).apply()
    }
}
enum class FeedbackEvent { WAKE, DONE, CONFIRM, ERROR }
