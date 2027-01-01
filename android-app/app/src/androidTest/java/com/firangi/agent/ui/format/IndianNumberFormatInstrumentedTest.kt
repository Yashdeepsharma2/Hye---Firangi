package com.firangi.agent.ui.format

import android.icu.text.NumberFormat
import android.icu.util.ULocale
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import java.util.Random

/** Compare rendering to Android ICU, not a speech-engine or financial verification. */
@RunWith(AndroidJUnit4::class)
class IndianNumberFormatInstrumentedTest {
    @Test fun matchesAndroidIcuIndianGroupingOnBoundariesAndRandomIntegers() {
        val reference = NumberFormat.getIntegerInstance(ULocale("en_IN"))
        reference.isGroupingUsed = true
        val random = Random(243784L)
        val values = listOf(Long.MIN_VALUE, Long.MAX_VALUE, -100_000L, -1L, 0L, 999L,
            1_000L, 99_999L, 100_000L, 1_000_000_000L) + List(1000) { random.nextLong() }
        values.forEach { assertEquals(reference.format(it), IndianNumberFormat.integer(it)) }
    }
}
