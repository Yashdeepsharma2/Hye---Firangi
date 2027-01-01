package com.firangi.agent.overlay

import org.junit.Assert.assertEquals
import org.junit.Test

/** Verifies app decisions, not real ringer, DND, speakers, or vibration. */
class FeedbackPolicyTest {
    @Test fun optInsRingerAndZeroVolumeAreIndependent() {
        for (sound in listOf(false, true)) for (haptic in listOf(false, true)) {
            for (normal in listOf(false, true)) for (volume in listOf(-1, 0, 1, 10)) {
                assertEquals(FeedbackDecision(sound && normal && volume > 0, haptic && normal),
                    FeedbackPolicy.decide(sound, haptic, normal, volume))
            }
        }
    }
}
