package com.firangi.agent.ui.format

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.util.Locale

class IndianNumberFormatTest {
    @Test fun groupingCoversBoundariesAndSignedLongWithoutOverflow() {
        val cases = mapOf(0L to "0", 1L to "1", 999L to "999", 1_000L to "1,000", 9_999L to "9,999",
            10_000L to "10,000", 99_999L to "99,999", 100_000L to "1,00,000",
            1_000_000L to "10,00,000", 10_000_000L to "1,00,00,000", 1_000_000_000L to "1,00,00,00,000",
            -100_000L to "-1,00,000", Long.MAX_VALUE to "92,23,37,20,36,85,47,75,807",
            Long.MIN_VALUE to "-92,23,37,20,36,85,47,75,808")
        cases.forEach { (input, expected) -> assertEquals(expected, IndianNumberFormat.integer(input)) }
    }

    @Test fun rupeesAreWholeNonnegativeAndDoNotDependOnDeviceLocale() {
        val previous = Locale.getDefault()
        try {
            for (locale in listOf(Locale.US, Locale.FRANCE, Locale.forLanguageTag("hi-IN"))) {
                Locale.setDefault(locale)
                assertEquals("₹0", IndianNumberFormat.rupees(0))
                assertEquals("₹12,34,56,789", IndianNumberFormat.rupees(123_456_789))
            }
        } finally { Locale.setDefault(previous) }
        assertThrows(IllegalArgumentException::class.java) { IndianNumberFormat.rupees(-1) }
    }
}
