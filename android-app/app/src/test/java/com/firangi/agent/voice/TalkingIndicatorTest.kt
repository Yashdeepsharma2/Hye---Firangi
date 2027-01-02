package com.firangi.agent.voice

import org.junit.Assert.assertEquals
import org.junit.Test

/** Process-local signal tests, not a real speech engine or overlay/device test. */
class TalkingIndicatorTest {
    @Test fun overlappingTokensCannotStopEachOther() {
        val a = Any(); val b = Any()
        val seen = mutableListOf<Boolean>()
        val listener: (Boolean) -> Unit = { seen.add(it) }
        TalkingIndicator.subscribe(listener)
        try {
            TalkingIndicator.start(a)
            TalkingIndicator.start(b)
            TalkingIndicator.stop(a)
            TalkingIndicator.stop(a)
            TalkingIndicator.stop(b)
            assertEquals(listOf(false, true, true, true, false), seen)
        } finally {
            TalkingIndicator.stop(a); TalkingIndicator.stop(b); TalkingIndicator.unsubscribe(listener)
        }
    }
}
