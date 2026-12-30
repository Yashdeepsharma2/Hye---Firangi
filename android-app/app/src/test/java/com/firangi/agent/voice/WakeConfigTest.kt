package com.firangi.agent.voice

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Config/score-gate tests only; no wake model, speech or Android microphone. */
class WakeConfigTest {
    @Test fun variantsAreConfigurationValuesNotRecognition() {
        for (variant in listOf("hey", "hye", "hi", "hai", "aye")) {
            val config = WakeConfig(variant = variant, debounceMs = 200, cooldownMs = 1000)
            assertTrue(config.valid())
            val gate = WakeDebouncer(config)
            assertFalse(gate.observe(0.9f, 0))
            assertFalse(gate.observe(0.9f, 199))
            assertTrue(gate.observe(0.9f, 200))
            assertFalse(gate.observe(0.9f, 2000))
        }
        assertFalse(WakeConfig(variant = "unknown").valid())
        assertFalse(WakeConfig(sensitivity = Float.NaN).valid())
    }
}
