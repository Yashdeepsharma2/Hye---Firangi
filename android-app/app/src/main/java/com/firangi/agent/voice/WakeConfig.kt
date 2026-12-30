package com.firangi.agent.voice

/** Preferences for a future keyword model; variant/debounce/cooldown do not activate detection. */
data class WakeConfig(val sensitivity: Float = 0.5f, val variant: String = "hey",
                      val debounceMs: Int = 400, val cooldownMs: Int = 4_000) {
    fun valid(): Boolean = sensitivity.isFinite() && sensitivity in 0f..1f && variant in setOf("hey", "hye", "hi", "hai", "aye") &&
        debounceMs in 200..1500 && cooldownMs in 1_000..30_000
}

/** Pure score gate for a future model. No model is currently connected. Single-threaded. */
class WakeDebouncer(private val config: WakeConfig) {
    init { require(config.valid()) }
    private var aboveSince: Long? = null
    private var lastFire: Long? = null
    private var lastTime: Long? = null
    private var armed = true
    private var clockFailed = false
    fun observe(score: Float, nowMs: Long): Boolean {
        if (clockFailed) return false
        if (nowMs < 0 || (lastTime != null && nowMs < lastTime!!)) {
            aboveSince = null; armed = false; clockFailed = true; return false
        }
        lastTime = nowMs
        if (!score.isFinite() || score !in 0f..1f) { aboveSince = null; armed = false; return false }
        val threshold = 0.9f - 0.7f * config.sensitivity
        if (score < threshold) { aboveSince = null; armed = true; return false }
        if (!armed) return false
        if (aboveSince == null) { aboveSince = nowMs; return false }
        if (nowMs - aboveSince!! < config.debounceMs || (lastFire != null && nowMs - lastFire!! < config.cooldownMs)) return false
        lastFire = nowMs; aboveSince = null; armed = false
        return true
    }
}
