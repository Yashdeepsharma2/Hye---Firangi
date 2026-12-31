package com.firangi.agent.overlay

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Verifies eight fixed demo labels only; not linguistic certification or live state. */
class PreviewStatusTranslationsTest {
    private fun verify(language: PreviewLanguage, prefix: String, expected: Map<AvatarState, String>) {
        assertEquals(AvatarState.entries.toSet(), expected.keys)
        assertEquals(expected.size, expected.values.toSet().size)
        expected.forEach { (state, label) ->
            val actual = previewStatus(state, language)
            assertEquals("$prefix$label", actual)
            assertTrue(actual.startsWith(prefix))
        }
    }
    @Test fun englishPreviewStatesHaveExpectedLabels() = verify(PreviewLanguage.ENGLISH, "Preview: ", mapOf(
        AvatarState.SLEEPING to "idle", AvatarState.LISTENING to "listening", AvatarState.THINKING to "thinking",
        AvatarState.WORKING to "working", AvatarState.WAITING_OTP to "waiting for OTP",
        AvatarState.CONFIRM to "confirmation needed", AvatarState.DONE to "done", AvatarState.ERROR to "error"))

    @Test fun hindiPreviewStatesHaveExpectedLabels() = verify(PreviewLanguage.HINDI, "पूर्वावलोकन: ", mapOf(
        AvatarState.SLEEPING to "निष्क्रिय", AvatarState.LISTENING to "सुन रहा है", AvatarState.THINKING to "सोच रहा है",
        AvatarState.WORKING to "काम कर रहा है", AvatarState.WAITING_OTP to "ओटीपी की प्रतीक्षा",
        AvatarState.CONFIRM to "पुष्टि चाहिए", AvatarState.DONE to "पूरा हुआ", AvatarState.ERROR to "त्रुटि"))

    @Test fun hinglishPreviewStatesHaveExpectedLabels() = verify(PreviewLanguage.HINGLISH, "Preview: ", mapOf(
        AvatarState.SLEEPING to "aaram mode", AvatarState.LISTENING to "sun raha hai", AvatarState.THINKING to "soch raha hai",
        AvatarState.WORKING to "kaam chal raha hai", AvatarState.WAITING_OTP to "OTP ka intezaar",
        AvatarState.CONFIRM to "confirmation chahiye", AvatarState.DONE to "ho gaya", AvatarState.ERROR to "kuch galat hua"))
}
