package com.firangi.agent.overlay

/** Process-local reference-counted blockers. Tokens are one-shot and must be released in finally. */
class OverlaySafetyGate {
    private var next = 0L
    private val blockers = mutableSetOf<Long>()
    @Synchronized fun acquire(): Long {
        check(next < Long.MAX_VALUE)
        val token = ++next
        blockers.add(token)
        return token
    }
    @Synchronized fun release(token: Long) { blockers.remove(token) }
    @Synchronized fun mayShow(): Boolean = blockers.isEmpty()
}
