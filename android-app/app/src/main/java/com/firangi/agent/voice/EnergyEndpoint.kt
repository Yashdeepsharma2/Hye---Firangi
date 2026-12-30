package com.firangi.agent.voice

import kotlin.math.sqrt

/** Experimental energy endpointing, not a trained speech detector; ambient noise can trigger it. */
enum class EnergyEvent { WAITING, SOUND, END, TIMEOUT, MAX_DURATION }
class EnergyEndpoint(private val startMs: Long, private val threshold: Double = 0.025,
                     private val attackMs: Long = 120, private val silenceMs: Long = 900,
                     private val waitMs: Long = 4_000, private val maxSoundMs: Long = 6_000) {
    init { require(startMs >= 0 && threshold.isFinite() && threshold > 0 && threshold <= 1 && attackMs > 0 && silenceMs > 0 && waitMs > 0 && maxSoundMs > 0) }
    private var candidate: Long? = null
    private var soundStart: Long? = null
    private var silenceStart: Long? = null
    private var lastTime = startMs
    private var terminal: EnergyEvent? = null
    fun accept(samples: ShortArray, count: Int, nowMs: Long): EnergyEvent {
        require(count in 1..samples.size && nowMs >= lastTime)
        terminal?.let { return it }
        lastTime = nowMs
        var sum = 0.0
        for (i in 0 until count) { val value = samples[i].toDouble() / 32768.0; sum += value * value }
        val loud = sqrt(sum / count) >= threshold
        val begun = soundStart
        if (begun == null) {
            if (nowMs - startMs >= waitMs) return EnergyEvent.TIMEOUT.also { terminal = it }
            if (!loud) candidate = null else {
                val since = candidate ?: nowMs.also { candidate = it }
                if (nowMs - since >= attackMs) { soundStart = nowMs; return EnergyEvent.SOUND }
            }
            return EnergyEvent.WAITING
        }
        if (nowMs - begun >= maxSoundMs) return EnergyEvent.MAX_DURATION.also { terminal = it }
        if (loud) silenceStart = null else {
            val since = silenceStart ?: nowMs.also { silenceStart = it }
            if (nowMs - since >= silenceMs) return EnergyEvent.END.also { terminal = it }
        }
        return EnergyEvent.SOUND
    }
}
