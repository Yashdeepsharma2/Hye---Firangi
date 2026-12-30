package com.firangi.agent.core.safety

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
}
