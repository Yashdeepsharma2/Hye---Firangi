package com.firangi.agent.ui.sharing

import android.content.Intent
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import org.junit.After
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Injected chooser only; real target, delivery and IME privacy are unverified. */
@RunWith(AndroidJUnit4::class)
class TextShareUiTest {
    @get:Rule val compose = createComposeRule()
    private val previousPresence = ForegroundPresence.activityResumed
    private val shared = mutableListOf<String>()
    private var failOpen = false
    @After fun cleanup() { ForegroundPresence.activityResumed = previousPresence }
    private fun content() {
        compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) {
            TextShareSectionContent { if (failOpen) throw IllegalStateException() else shared.add(it.text) }
        } }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }
    private fun enterAndReview() {
        compose.onNodeWithText("Text to share").performScrollTo().performTextInput("नमस्ते friend")
        compose.onNodeWithText("Review text share").performScrollTo().performClick()
    }
    @Test fun requiresSeparateConfirmationAndSharesExactTextOnce() {
        content(); enterAndReview()
        compose.runOnIdle { assertTrue(shared.isEmpty()) }
        compose.onNodeWithText("Cancel").performClick()
        compose.runOnIdle { assertTrue(shared.isEmpty()) }
        compose.onNodeWithText("Review text share").performScrollTo().performClick()
        compose.onNodeWithText("Open text share sheet").performClick()
        compose.runOnIdle { assertEquals(listOf("नमस्ते friend"), shared) }
        compose.onNodeWithText("Open text share sheet").assertDoesNotExist()
    }
    @Test fun staleStopPreventsSharing() {
        content(); enterAndReview()
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.onNodeWithText("Open text share sheet").performClick()
        compose.runOnIdle { assertTrue(shared.isEmpty()) }
        compose.onNodeWithText("Text share cancelled; review it again.").performScrollTo().assertExists()
    }
    @Test fun failureDoesNotRetryAutomatically() {
        content(); enterAndReview(); compose.runOnIdle { failOpen = true }
        compose.onNodeWithText("Open text share sheet").performClick()
        compose.onNodeWithText("Share sheet unavailable. No automatic retry was made.").performScrollTo().assertExists()
        compose.onNodeWithText("Open text share sheet").assertDoesNotExist()
        compose.runOnIdle { assertTrue(shared.isEmpty()) }
    }
    @Test fun intentIsPlainTextWithoutUriGrants() {
        val spec = requireNotNull(TextShareSpec.parse("sample"))
        val chooser = TextShare.chooser(spec)
        @Suppress("DEPRECATION")
        val target = chooser.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)!!
        assertEquals(Intent.ACTION_CHOOSER, chooser.action)
        assertEquals(Intent.ACTION_SEND, target.action)
        assertEquals("text/plain", target.type)
        assertEquals("sample", target.getStringExtra(Intent.EXTRA_TEXT))
        assertNull(target.data); assertNull(target.clipData); assertNull(target.component); assertNull(target.`package`)
        assertEquals(0, target.flags and (Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
            Intent.FLAG_GRANT_PREFIX_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION))
    }
}
