package com.firangi.agent.overlay

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OverlaySafetyGateTest {
    @Test fun nestedBlockersAndRepeatedReleaseRemainSafe() {
        val gate = OverlaySafetyGate()
        assertTrue(gate.mayShow())
        val first = gate.acquire(); val second = gate.acquire()
        assertFalse(gate.mayShow())
        gate.release(first); gate.release(first)
        assertFalse(gate.mayShow())
        gate.release(second)
        assertTrue(gate.mayShow())
    }
    @Test fun everyPreviewStateHasThreeNonEmptyLabels() {
        for (state in AvatarState.entries) for (language in PreviewLanguage.entries)
            assertTrue(previewStatus(state, language).isNotBlank())
    }
}
