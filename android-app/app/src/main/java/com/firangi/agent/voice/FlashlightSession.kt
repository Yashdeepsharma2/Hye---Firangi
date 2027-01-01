package com.firangi.agent.voice

import com.firangi.agent.core.safety.CooperativeStopRegistry

/** A local flashlight request, not camera capture or proof of physical light output. */
interface FlashlightControl {
    fun turnOn(expectedEpoch: Long): String
    fun turnOff(): String
    fun stop()
}

internal interface FlashlightBackend {
    /** Select a rear-facing flash only; null when the device has none. */
    fun rearFlashId(): String?
    fun setTorch(id: String, enabled: Boolean)
}

internal interface FlashlightScheduler {
    fun postDelayed(action: Runnable, delayMillis: Long): Boolean
    fun remove(action: Runnable)
}

/**
 * One in-process request at a time. This is best-effort: the OS or another app
 * controls the hardware and a failed off call is not a confirmation of safety.
 */
internal class FlashlightSession(
    private val backend: FlashlightBackend,
    private val scheduler: FlashlightScheduler,
    private val registry: CooperativeStopRegistry,
) : FlashlightControl {
    private var cameraId: String? = null
    private var registration: Long? = null
    private var timeout: Runnable? = null

    @Synchronized override fun turnOn(expectedEpoch: Long): String {
        if (cameraId != null) return "A Firangi flashlight request is already active."
        val id = try { backend.rearFlashId() } catch (_: Exception) { null }
            ?: return "Flashlight unavailable on this device."
        val hook = registry.register(expectedEpoch) { stop() }
            ?: return "Action cancelled; review it again."
        registration = hook
        cameraId = id // Set before the OS call: even an uncertain failure gets an off attempt.
        try {
            backend.setTorch(id, true)
            lateinit var deadline: Runnable
            deadline = Runnable { synchronized(this) { if (timeout === deadline) stop() } }
            timeout = deadline
            if (!scheduler.postDelayed(deadline, 60_000)) throw IllegalStateException("Timer unavailable")
        } catch (_: Exception) {
            return if (stopLocked()) "Flashlight unavailable on this device."
                   else "Flashlight state is uncertain. Turn it off in device controls."
        }
        return "Flashlight on requested. Firangi requests off when you leave this screen or after one minute."
    }

    @Synchronized override fun turnOff(): String {
        if (cameraId == null) return "No Firangi flashlight request is active. Use device controls if needed."
        return if (stopLocked()) "Flashlight off requested."
               else "Could not turn the flashlight off. Use device controls."
    }

    @Synchronized override fun stop() { stopLocked() }

    /** Retain the ID on off failure so a subsequent stop can try again. */
    private fun stopLocked(): Boolean {
        timeout?.let { scheduler.remove(it) }
        timeout = null
        val id = cameraId
        if (id == null) {
            registration?.let { registry.unregister(it) }
            registration = null
            return true
        }
        return try {
            backend.setTorch(id, false)
            cameraId = null
            registration?.let { registry.unregister(it) }
            registration = null
            true
        } catch (_: Exception) {
            false
        }
    }
}
