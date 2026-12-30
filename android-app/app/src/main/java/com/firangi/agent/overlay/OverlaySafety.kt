package com.firangi.agent.overlay

import android.content.Context
import android.content.Intent
import android.os.Looper
import android.view.Choreographer
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeout
import kotlin.coroutines.resume

/** Main-process coordination only. Callers must fail closed if removal/timing cannot be verified. */
object OverlaySafety {
    private val gate = OverlaySafetyGate()
    private val attached = MutableStateFlow(false)
    private fun mainThread() = check(Looper.myLooper() == Looper.getMainLooper())

    fun attach(): Boolean {
        mainThread()
        if (!gate.mayShow() || attached.value) return false
        attached.value = true
        return true
    }
    fun detachAfterVerifiedRemoval() { mainThread(); attached.value = false }
    fun mayShow(): Boolean = gate.mayShow()

    fun blockAndHide(context: Context): Long {
        mainThread()
        val token = gate.acquire()
        try { context.stopService(Intent(context, OverlayService::class.java)) }
        catch (failure: Exception) { gate.release(token); throw failure }
        return token
    }
    fun release(token: Long) { mainThread(); gate.release(token) }
    suspend fun awaitHidden() {
        mainThread()
        withTimeout(2_500) {
            attached.first { !it }
            // Removal is not a platform guarantee that a frame has been presented; this is a conservative barrier.
            repeat(2) { awaitFrame() }
        }
    }
    private suspend fun awaitFrame() = suspendCancellableCoroutine<Unit> { continuation ->
        val choreographer = Choreographer.getInstance()
        val callback = Choreographer.FrameCallback { if (continuation.isActive) continuation.resume(Unit) }
        continuation.invokeOnCancellation { choreographer.removeFrameCallback(callback) }
        choreographer.postFrameCallback(callback)
    }

    /** Future screenshot/action callers must use this around the entire operation and handle failure. */
    suspend fun <T> withOverlayHidden(context: Context, action: suspend () -> T): T = withContext(Dispatchers.Main.immediate) {
        val token = blockAndHide(context)
        try { awaitHidden(); action() } finally { release(token) }
    }
}
