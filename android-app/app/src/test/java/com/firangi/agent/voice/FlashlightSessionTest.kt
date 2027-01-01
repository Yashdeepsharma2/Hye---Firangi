package com.firangi.agent.voice

import com.firangi.agent.core.safety.CooperativeStopRegistry
import org.junit.Assert.*
import org.junit.Test

class FlashlightSessionTest {
    private class Backend : FlashlightBackend {
        var id: String? = "rear"
        var failOn = false
        var failOff = false
        val calls = mutableListOf<Pair<String, Boolean>>()
        override fun rearFlashId() = id
        override fun setTorch(id: String, enabled: Boolean) {
            calls += id to enabled
            if (if (enabled) failOn else failOff) throw SecurityException()
        }
    }
    private class Scheduler : FlashlightScheduler {
        var task: Runnable? = null
        var accepts = true
        override fun postDelayed(action: Runnable, delayMillis: Long): Boolean {
            assertEquals(60_000L, delayMillis)
            if (accepts) task = action
            return accepts
        }
        override fun remove(action: Runnable) { if (task === action) task = null }
    }
    private val registry = CooperativeStopRegistry()
    private val backend = Backend()
    private val scheduler = Scheduler()
    private val session = FlashlightSession(backend, scheduler, registry)

    @Test fun onOffAndTimeoutAreBounded() {
        assertTrue(session.turnOn(registry.snapshot()).contains("on requested"))
        val first = scheduler.task!!
        assertTrue(session.turnOff().contains("off requested"))
        assertTrue(session.turnOn(registry.snapshot()).contains("on requested"))
        first.run() // stale timer must not turn off the new request
        assertEquals(listOf(true, false, true), backend.calls.map { it.second })
        scheduler.task!!.run()
        assertEquals(listOf(true, false, true, false), backend.calls.map { it.second })
        assertNull(scheduler.task)
    }

    @Test fun staleAndEmergencyStopCancel() {
        val stale = registry.snapshot()
        registry.stop()
        assertTrue(session.turnOn(stale).contains("cancelled"))
        assertTrue(backend.calls.isEmpty())
        session.turnOn(registry.snapshot())
        registry.stop()
        assertEquals(listOf(true, false), backend.calls.map { it.second })
        assertNull(scheduler.task)
        session.stop() // lifecycle and disposal cleanup are idempotent
        assertEquals(2, backend.calls.size)
    }

    @Test fun unavailableAndFailuresDoNotClaimSuccessAndCanRetryOff() {
        backend.id = null
        assertTrue(session.turnOn(registry.snapshot()).contains("unavailable"))
        assertTrue(backend.calls.isEmpty())
        backend.id = "rear"
        backend.failOn = true
        backend.failOff = true
        assertTrue(session.turnOn(registry.snapshot()).contains("uncertain"))
        assertTrue(session.turnOn(registry.snapshot()).contains("already active"))
        assertTrue(session.turnOff().contains("Could not"))
        backend.failOff = false
        assertTrue(session.turnOff().contains("off requested"))
        assertEquals(listOf(true, false, false, false), backend.calls.map { it.second })
    }

    @Test fun unavailableTimerRollsBackAndDuplicateOnDoesNotExtendIt() {
        scheduler.accepts = false
        assertTrue(session.turnOn(registry.snapshot()).contains("unavailable"))
        assertEquals(listOf(true, false), backend.calls.map { it.second })
        scheduler.accepts = true
        session.turnOn(registry.snapshot())
        val original = scheduler.task
        assertTrue(session.turnOn(registry.snapshot()).contains("already active"))
        assertSame(original, scheduler.task)
        session.stop()
        assertNull(scheduler.task)
    }
}
