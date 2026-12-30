package com.firangi.agent.core.security

import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class NativeGuardTest {
    @Test fun nativeLibraryExposesOnlyPublicConfiguration() {
        val configuration = checkNotNull(NativeGuard.configuration())
        assertEquals(1, configuration.version)
        assertEquals("firangi-native-v1", configuration.publicLabel)
        val signals = checkNotNull(NativeGuard.inspect("a".repeat(64), "b".repeat(64)))
        assertTrue(signals.signerMismatch)
    }
}
