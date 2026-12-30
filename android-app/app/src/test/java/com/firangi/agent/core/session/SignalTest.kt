package com.firangi.agent.core.session

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SignalTest {
    @Test fun onlyExactStatusAndCodeAreActions() {
        assertEquals(Signal.REVOKED, classifySignal(401, "SESSION_REVOKED"))
        assertEquals(Signal.REVOKED, classifySignal(401, "INVALID_ACCESS_TOKEN"))
        assertEquals(Signal.INVALID_APP, classifySignal(403, "INVALID_APP_INTEGRITY"))
        for ((status, code) in listOf(401 to "INVALID_CREDENTIALS", 403 to "FORBIDDEN", 503 to "SESSION_REVOKED", 200 to "INVALID_APP_INTEGRITY", 401 to null))
            assertNull(classifySignal(status, code))
    }
}
