package com.firangi.agent.overlay

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Semantics assertions on a visual demo; no TalkBack or real assistant state. */
@RunWith(AndroidJUnit4::class)
class AvatarPreviewAccessibilityTest {
    @get:Rule val compose = createComposeRule()
    @Test fun previewStatusIsPoliteAndLanguageChangesKeepPreviewLabels() {
        compose.setContent {
            var language by remember { mutableStateOf(PreviewLanguage.ENGLISH) }
            MaterialTheme {
                AvatarPreview(AvatarState.SLEEPING, language, onLanguage = { language = language.next() },
                    onNext = {}, onSleep = {}, onDismiss = {}, onOpenApp = {}, onStop = {})
            }
        }
        compose.onNodeWithTag("preview_status_pill").assert(
            SemanticsMatcher.expectValue(SemanticsProperties.LiveRegion, LiveRegionMode.Polite))
        compose.onNodeWithText("Preview: idle").assertExists()
        compose.onNodeWithText("Language: English").performScrollTo().performClick()
        compose.onNodeWithText("पूर्वावलोकन: निष्क्रिय").assertExists()
        compose.onNodeWithText("Language: हिंदी").performScrollTo().performClick()
        compose.onNodeWithText("Preview: aaram mode").assertExists()
    }
}
