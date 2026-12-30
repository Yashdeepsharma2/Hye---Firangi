package com.firangi.agent.automation

/** Manual human-verification handoff only. No challenge content, OCR, network, fill or submit. */
enum class ChallengeState { IDLE, WAITING_FOR_USER, REOBSERVE, STOPPED }
class ManualChallengeGate {
    private var state = ChallengeState.IDLE
    private var startMs = -1L
    private var lastMs = -1L

    @Synchronized fun begin(nowMs: Long): ChallengeState {
        if (state != ChallengeState.IDLE || nowMs < 0) { state = ChallengeState.STOPPED; return state }
        startMs = nowMs; lastMs = nowMs; state = ChallengeState.WAITING_FOR_USER
        return state
    }
    @Synchronized fun userReportedComplete(nowMs: Long): ChallengeState {
        if (state != ChallengeState.WAITING_FOR_USER || !validTime(nowMs)) { state = ChallengeState.STOPPED; return state }
        // A user report is not proof of verification. The caller must freshly re-observe.
        state = ChallengeState.REOBSERVE
        return state
    }
    @Synchronized fun current(nowMs: Long): ChallengeState {
        if ((state == ChallengeState.WAITING_FOR_USER || state == ChallengeState.REOBSERVE) && !validTime(nowMs)) state = ChallengeState.STOPPED
        return state
    }
    @Synchronized fun stop(): ChallengeState { state = ChallengeState.STOPPED; return state }
    private fun validTime(nowMs: Long): Boolean {
        if (nowMs < lastMs || nowMs - startMs >= 120_000L) return false
        lastMs = nowMs
        return true
    }
}
