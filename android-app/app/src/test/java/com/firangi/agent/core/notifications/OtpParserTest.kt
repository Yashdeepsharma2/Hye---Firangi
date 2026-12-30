package com.firangi.agent.core.notifications

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class OtpParserTest {
    @Test fun requiresKeywordAndExactlyOneCandidate() {
        assertEquals("123456", findOtp("Your verification code is 123456."))
        assertEquals("9876", findOtp("OTP: 9876"))
        assertNull(findOtp("Transaction 123456 completed"))
        assertNull(findOtp("OTP 123456, reference 987654"))
        assertNull(findOtp("Your OTP is 123456789"))
        assertNull(findOtp("Your OTP is 12"))
    }
}
