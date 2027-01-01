package com.firangi.agent.core.safety

import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class StopLogicTest {
    @Test fun stopRejectsStaleRegistrationsAndRunsEachCurrentCallbackOnce() {
        val registry = CooperativeStopRegistry()
        val epoch = registry.snapshot()
        var cancelled = 0
        registry.register(epoch) { cancelled++ }
        registry.register(epoch) { throw IllegalStateException() }
        registry.stop(); registry.stop()
        assertEquals(1, cancelled)
        assertNull(registry.register(epoch) { cancelled++ })
        assertEquals(2, cancelled)
    }
    @Test fun volumeShortcutIsOptInResetsAndIgnoresRepeat() {
        val shortcut = ForegroundVolumeShortcut()
        assertFalse(shortcut.onDown(10, false, 0))
        assertFalse(shortcut.onDown(100, true, 0))
        assertTrue(shortcut.onDown(800, true, 0))
        assertFalse(shortcut.onDown(900, true, 0))
        assertFalse(shortcut.onDown(1000, true, 1))
        assertFalse(shortcut.onDown(1010, true, 0))
        shortcut.reset()
        assertFalse(shortcut.onDown(1020, true, 0))
    }
    @Test fun concurrentStopAndRegistrationCancelEachAttemptExactlyOnce() {
        val executor = Executors.newFixedThreadPool(10)
        try {
            repeat(100) {
                val registry = CooperativeStopRegistry()
                val epoch = registry.snapshot()
                val start = CountDownLatch(1)
                val completed = CountDownLatch(10)
                val cancelled = AtomicInteger()
                repeat(8) {
                    executor.execute {
                        try {
                            start.await()
                            registry.register(epoch) { cancelled.incrementAndGet() }
                        } finally { completed.countDown() }
                    }
                }
                repeat(2) {
                    executor.execute {
                        try { start.await(); registry.stop() } finally { completed.countDown() }
                    }
                }
                start.countDown()
                assertTrue(completed.await(5, TimeUnit.SECONDS))
                assertEquals(8, cancelled.get())
                registry.stop()
                assertEquals(8, cancelled.get())
                assertNull(registry.register(epoch) { cancelled.incrementAndGet() })
                assertEquals(9, cancelled.get())
            }
        } finally {
            executor.shutdownNow()
            assertTrue(executor.awaitTermination(5, TimeUnit.SECONDS))
        }
    }
}
