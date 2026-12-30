package com.firangi.agent.core.safety

/** Foreground key-event helper; caller must not consume volume events. */
class ForegroundVolumeShortcut {
    private var lastDown = -1L
    fun reset() { lastDown = -1L }
    fun onDown(elapsedMs: Long, enabled: Boolean, repeatCount: Int): Boolean {
        if (!enabled || repeatCount != 0 || elapsedMs < 0) { reset(); return false }
        val prior = lastDown
        if (prior >= 0 && elapsedMs >= prior && elapsedMs - prior <= 700L) { reset(); return true }
        lastDown = elapsedMs
        return false
    }
}
