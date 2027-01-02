package com.firangi.agent.ui.sharing

import org.junit.Assert.*
import org.junit.Test

class TextShareSpecTest {
    @Test fun acceptsExactUnicodeWithoutDisclosureInToString() {
        for (input in listOf("नमस्ते दुनिया", "Hello 🌏\nHello again", "emoji 👩‍💻")) {
            val spec = requireNotNull(TextShareSpec.parse(input))
            assertEquals(input, spec.text)
            assertFalse(spec.toString().contains(input))
        }
        assertNotNull(TextShareSpec.parse("x".repeat(2000)))
    }
    @Test fun rejectsInvalidBoundsControlsAndMalformedUnicode() {
        for (input in listOf("", "  ", "x".repeat(2001), "hidden\u202Etext", "bad\u0000text", "bad\uD800"))
            assertNull(TextShareSpec.parse(input))
    }
}
