package com.firangi.agent.core.notifications

import android.os.SystemClock
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** A user-opened, in-memory, one-result task. No history, storage or network transport. */
object OtpWindow {
    private val mutable = MutableStateFlow<OtpState>(OtpState.Idle)
    val state: StateFlow<OtpState> = mutable.asStateFlow()
    private var expectedPackage: String? = null
    private var expiresAt = 0L

    @Synchronized fun begin(packageName: String) {
        require(packageName.matches(Regex("[a-zA-Z][a-zA-Z0-9_]*(?:\\.[a-zA-Z][a-zA-Z0-9_]*)+")) && packageName.length <= 200)
        expectedPackage = packageName
        expiresAt = SystemClock.elapsedRealtime() + 60_000L
        mutable.value = OtpState.Waiting(packageName)
    }
    @Synchronized fun cancel() {
        expectedPackage = null; expiresAt = 0L; mutable.value = OtpState.Idle
    }
    /** Ignore stale UI timers: a newer task/result must not be cleared by an older one. */
    @Synchronized fun cancelIfCurrent(observed: OtpState) {
        if (mutable.value === observed && observed !is OtpState.Idle) cancel()
    }
    @Synchronized fun accept(packageName: String, text: () -> String?) {
        val expected = expectedPackage ?: return
        if (SystemClock.elapsedRealtime() >= expiresAt) { cancel(); return }
        if (packageName != expected) return
        // Only now read content. One matching notification/code ends the active task.
        val code = try { text()?.let(::findOtp) } catch (_: Exception) { null } ?: return
        expectedPackage = null; expiresAt = 0L; mutable.value = OtpState.Found(code)
    }
}

sealed interface OtpState {
    data object Idle : OtpState
    // Identity equality ensures StateFlow emits even when a new task uses the same package/code.
    class Waiting(val packageName: String) : OtpState
    class Found(val code: String) : OtpState {
        override fun toString(): String = "Found(code=<redacted>)"
    }
}
