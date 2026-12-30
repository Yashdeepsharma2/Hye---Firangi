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
    data class Waiting(val packageName: String) : OtpState
    data class Found(val code: String) : OtpState
}

internal fun findOtp(value: String): String? {
    val text = value.take(2048)
    if (!Regex("(?i)\\b(otp|verification code|one[ -]time (?:password|code)|security code)\\b").containsMatchIn(text)) return null
    val codes = Regex("(?<![0-9])[0-9]{4,8}(?![0-9])").findAll(text).map { it.value }.take(2).toList()
    return codes.singleOrNull()
}
