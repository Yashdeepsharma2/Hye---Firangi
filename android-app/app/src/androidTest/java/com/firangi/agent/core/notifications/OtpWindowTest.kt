package com.firangi.agent.core.notifications

import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class OtpWindowTest {
    @After fun cleanup() = OtpWindow.cancel()

    @Test fun inactiveAndWrongPackagesNeverReadContentAndTaskIsOneShot() {
        var read = false
        OtpWindow.cancel()
        OtpWindow.accept("com.example.trusted") { read = true; "OTP 123456" }
        assertFalse(read)
        OtpWindow.begin("com.example.trusted")
        OtpWindow.accept("com.example.other") { read = true; "OTP 123456" }
        assertFalse(read)
        OtpWindow.accept("com.example.trusted") { read = true; "OTP 123456" }
        assertTrue(read)
        assertEquals("123456", (OtpWindow.state.value as OtpState.Found).code)
        read = false
        OtpWindow.accept("com.example.trusted") { read = true; "OTP 999999" }
        assertFalse(read)
    }

    @Test fun staleTimersDoNotCancelRepeatedSamePackage() {
        OtpWindow.begin("com.example.trusted")
        val previous = OtpWindow.state.value
        OtpWindow.begin("com.example.trusted")
        val current = OtpWindow.state.value
        assertTrue(previous !== current)
        OtpWindow.cancelIfCurrent(previous)
        assertTrue(OtpWindow.state.value === current)
    }

    @Test fun invalidPackageAndCancelledTasksFailClosed() {
        assertTrue(runCatching { OtpWindow.begin("bad package") }.isFailure)
        OtpWindow.begin("com.example.trusted")
        OtpWindow.cancel()
        var read = false
        OtpWindow.accept("com.example.trusted") { read = true; "OTP 123456" }
        assertFalse(read)
    }
}
