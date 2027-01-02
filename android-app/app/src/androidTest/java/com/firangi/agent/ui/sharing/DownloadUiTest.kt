package com.firangi.agent.ui.sharing

import android.content.Context
import android.content.ContextWrapper
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Column
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import org.junit.After
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Injected enqueue: never downloads a real file or verifies platform/provider behavior. */
@RunWith(AndroidJUnit4::class)
class DownloadUiTest {
    @get:Rule val compose = createComposeRule()
    private val presence = ForegroundPresence.activityResumed
    private val requests = mutableListOf<DownloadSpec>()
    private var accepts = true
    @After fun cleanup() { ForegroundPresence.activityResumed = presence }
    private fun content() {
        compose.setContent {
            Column(Modifier.verticalScroll(rememberScrollState())) {
                DownloadSectionContent { spec -> requests.add(spec); accepts }
            }
        }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }
    private fun fill(link: String = "https://example.com/guide.pdf", name: String = "guide.pdf") {
        compose.onNodeWithText("HTTPS download link").performScrollTo().performTextInput(link)
        compose.onNodeWithText("Download filename").performScrollTo().performTextInput(name)
    }
    @Test fun requiresExplicitConfirmationAndDisplaysBoundRequest() {
        content(); fill()
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.onNodeWithText("Host: example.com").assertExists()
        compose.onNodeWithText("Filename: guide.pdf").assertExists()
        compose.runOnIdle { assertTrue(requests.isEmpty()) }
        compose.onNodeWithText("Cancel").performClick()
        compose.runOnIdle { assertTrue(requests.isEmpty()) }
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.onNodeWithText("Request download").performClick()
        compose.runOnIdle { assertEquals("https://example.com/guide.pdf", requests.single().url) }
        compose.onNodeWithText("Download requested. Check Android Downloads for progress or failure.").performScrollTo().assertExists()
    }
    @Test fun invalidAndStaleRequestsNeverEnqueue() {
        content(); fill("http://example.com/guide.pdf")
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.onNodeWithText("Request download").assertDoesNotExist()
        compose.runOnIdle { assertTrue(requests.isEmpty()) }
        compose.onNodeWithText("Clear download form").performScrollTo().performClick()
        fill()
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.onNodeWithText("Request download").performClick()
        compose.runOnIdle { assertTrue(requests.isEmpty()) }
        compose.onNodeWithText("Download cancelled; review it again.").performScrollTo().assertExists()
    }
    @Test fun unavailableDownloadManagerIsReportedWithoutRetry() {
        content(); fill()
        compose.runOnIdle { accepts = false }
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.onNodeWithText("Request download").performClick()
        compose.onNodeWithText("Download could not be requested. No retry was started.").performScrollTo().assertExists()
        compose.runOnIdle { assertEquals(1, requests.size) }
        val base = ApplicationProvider.getApplicationContext<Context>()
        val missing = object : ContextWrapper(base) {
            override fun getSystemService(name: String): Any? = null
        }
        assertFalse(AndroidDownload.enqueue(missing, DownloadSpec.parse("https://example.com/file", "file.txt")!!))
    }
}
