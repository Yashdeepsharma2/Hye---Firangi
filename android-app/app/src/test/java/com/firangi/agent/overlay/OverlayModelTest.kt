package com.firangi.agent.overlay

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class OverlayModelTest {
    @Test fun handlesSnapAndClampAcrossScreens() {
        assertEquals(0, EdgeGeometry.x(EdgeSide.LEFT, 1080, 48))
        assertEquals(1032, EdgeGeometry.x(EdgeSide.RIGHT, 1080, 48))
        assertEquals(0, EdgeGeometry.x(EdgeSide.RIGHT, 10, 48))
        assertEquals(EdgeSide.LEFT, EdgeGeometry.nearestSide(0, 1080, 48))
        assertEquals(EdgeSide.RIGHT, EdgeGeometry.nearestSide(1032, 1080, 48))
        assertEquals(32, EdgeGeometry.clampY(-1, 1920, 80, 32))
        assertEquals(1808, EdgeGeometry.clampY(2000, 1920, 80, 32))
        assertEquals(0, EdgeGeometry.clampY(500, 20, 80, 32))
        val y = EdgeGeometry.fromFraction(0.75f, 1920, 80, 32)
        assertTrue(kotlin.math.abs(EdgeGeometry.fraction(y, 1920, 80, 32) - 0.75f) < 0.001f)
        assertEquals(EdgeGeometry.fromFraction(0.5f, 1920, 80, 32), EdgeGeometry.fromFraction(Float.NaN, 1920, 80, 32))
    }
    @Test fun allPreviewStatesCycleBackToSleep() {
        assertEquals(8, AvatarState.entries.size)
        var state = AvatarState.SLEEPING
        repeat(8) { state = state.nextPreview() }
        assertEquals(AvatarState.SLEEPING, state)
    }
}
