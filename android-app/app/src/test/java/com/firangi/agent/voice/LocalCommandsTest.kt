package com.firangi.agent.voice

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class LocalCommandsTest {
    @Test fun timerGrammarAcceptsOnlyBoundedExactDurations() {
        for (minute in 1..60) {
            val unit = if (minute == 1) "minute" else "minutes"
            for (phrase in listOf("timer $minute $unit", "$minute $unit timer", "टाइमर $minute मिनट", "$minute मिनट टाइमर")) {
                val proposal = LocalCommands.parse(phrase)
                assertEquals(phrase, LocalCommand.TIMER, proposal?.command)
                assertEquals(phrase, minute, proposal?.minutes)
            }
        }
        assertEquals(2, LocalCommands.parse("टाइमर २ मिनट")?.minutes)
        assertEquals(1, LocalCommands.parse("एक मिनट टाइमर")?.minutes)
        for (phrase in listOf("timer 0 minutes", "timer 61 minutes", "timer 01 minute", "timer 1 minutes",
                "timer 2 minute", "timer -1 minute", "टाइमर २0 मिनट", "timer 1 minute now", "x".repeat(81))) {
            assertNull(phrase, LocalCommands.parse(phrase))
        }
    }

    @Test fun appCommandsAreExactAndSettingsNeverChangeASettingDirectly() {
        for ((phrase, expected) in mapOf("open calculator" to LocalCommand.OPEN_CALCULATOR,
                "कैलकुलेटर खोलो" to LocalCommand.OPEN_CALCULATOR,
                "open calendar" to LocalCommand.OPEN_CALENDAR, "कैलेंडर खोलो" to LocalCommand.OPEN_CALENDAR,
                "device settings" to LocalCommand.DEVICE_SETTINGS, "wifi settings" to LocalCommand.WIFI_SETTINGS)) {
            assertEquals(phrase, expected, LocalCommands.parse(phrase)?.command)
        }
        for (phrase in listOf("open calculator now", "open com.example.app", "set wifi on", "open calendar\n", "open calendar\u202e")) {
            assertNull(phrase, LocalCommands.parse(phrase))
        }
    }
}
