package com.firangi.agent.overlay

/** Local request gate, not a guarantee of DND, audio, haptic or hardware behavior. */
internal data class FeedbackDecision(val sound: Boolean, val haptic: Boolean)

internal object FeedbackPolicy {
    fun decide(soundOptIn: Boolean, hapticOptIn: Boolean, normalRinger: Boolean, notificationVolume: Int): FeedbackDecision =
        FeedbackDecision(sound = soundOptIn && normalRinger && notificationVolume > 0,
                         haptic = hapticOptIn && normalRinger)
}
