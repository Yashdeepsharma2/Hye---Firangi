package com.firangi.agent.ui.sharing

import android.content.Context
import android.content.ContextWrapper
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Column
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import org.junit.After
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.util.Collections
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicReference

/** Injected controller; no real download or OS behavior is exercised here. */
@RunWith(AndroidJUnit4::class)
class DownloadUiTest {
    @get:Rule val compose = createComposeRule()
    private val presence = ForegroundPresence.activityResumed
    private val requests = Collections.synchronizedList(mutableListOf<DownloadSpec>())
    private val removals = Collections.synchronizedList(mutableListOf<Long>())
    private val accepts = AtomicBoolean(true)
    private val removeSucceeds = AtomicBoolean(true)
    private val downloadStatus = AtomicReference<DownloadState?>(DownloadState.RUNNING)
    @After fun cleanup() { ForegroundPresence.activityResumed = presence }
    private class ManualLifecycleOwner : LifecycleOwner {
        val registry = LifecycleRegistry(this)
        override val lifecycle: Lifecycle get() = registry
    }
    private fun content(owner: LifecycleOwner? = null) {
        compose.setContent {
            val current = LocalLifecycleOwner.current
            CompositionLocalProvider(LocalLifecycleOwner provides (owner ?: current)) {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    DownloadSectionContent(
                        enqueue = { spec -> requests.add(spec); if (accepts.get()) 73L else null },
                        getStatus = { id -> if (id == 73L) downloadStatus.get() else null },
                        remove = { id -> removals.add(id); removeSucceeds.get() },
                    )
                }
            }
        }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }
    private fun fill(link: String = "https://example.com/guide.pdf", name: String = "guide.pdf") {
        compose.onNodeWithText("HTTPS download link").performScrollTo().performTextInput(link)
        compose.onNodeWithText("Download filename").performScrollTo().performTextInput(name)
    }
    private fun waitForText(text: String) {
        compose.waitUntil(5_000) { compose.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty() }
    }
    private fun start() {
        fill()
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.onNodeWithText("Request download").performClick()
        compose.waitUntil(5_000) { requests.size == 1 }
        waitForText("Check latest download")
        compose.onNodeWithText("Check latest download").performScrollTo().assertExists()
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
        compose.waitUntil(5_000) { requests.size == 1 }
        compose.runOnIdle { assertEquals("https://example.com/guide.pdf", requests.single().url) }
        waitForText("Download requested. Check Android Downloads for progress or failure.")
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
    @Test fun unavailableDownloadManagerIsUncertainAndNeverRetried() {
        content(); fill(); accepts.set(false)
        compose.onNodeWithText("Review download").performScrollTo().performClick()
        compose.onNodeWithText("Request download").performClick()
        compose.waitUntil(5_000) { requests.size == 1 }
        waitForText("Request not confirmed. Check Android Downloads before trying again.")
        compose.onNodeWithText("Request not confirmed. Check Android Downloads before trying again.").performScrollTo().assertExists()
        val base = ApplicationProvider.getApplicationContext<Context>()
        val missing = object : ContextWrapper(base) {
            override fun getSystemService(name: String): Any? = null
        }
        assertNull(AndroidDownload.enqueue(missing, DownloadSpec.parse("https://example.com/file", "file.txt")!!))
        assertNull(AndroidDownloadControls.status(missing, 73))
        assertFalse(AndroidDownloadControls.remove(missing, 73))
    }
    @Test fun statusAndRemovalRequireASeparateConfirmation() {
        content(); start()
        compose.onNodeWithText("Check latest download").performScrollTo().performClick()
        waitForText("Android reports this download is running.")
        compose.onNodeWithText("Android reports this download is running.").performScrollTo().assertExists()
        compose.onNodeWithText("Remove latest download").performScrollTo().performClick()
        compose.onNodeWithText("Keep download").performClick()
        compose.runOnIdle { assertTrue(removals.isEmpty()) }
        compose.onNodeWithText("Remove latest download").performScrollTo().performClick()
        compose.onNodeWithText("Remove download and file").performClick()
        compose.waitUntil(5_000) { removals.size == 1 }
        waitForText("Android reports the download was removed.")
        compose.onNodeWithText("Android reports the download was removed.").performScrollTo().assertExists()
        compose.runOnIdle { assertEquals(listOf(73L), removals.toList()) }
        compose.onNodeWithText("Remove latest download").assertDoesNotExist()
    }
    @Test fun emergencyStopRejectsStaleRemoval() {
        content(); start()
        compose.onNodeWithText("Remove latest download").performScrollTo().performClick()
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.onNodeWithText("Remove download and file").performClick()
        compose.onNodeWithText("Removal cancelled; review it again.").performScrollTo().assertExists()
        compose.runOnIdle { assertTrue(removals.isEmpty()) }
    }
    @Test fun pauseClearsLocalControlWithoutRemovingSystemDownload() {
        val owner = ManualLifecycleOwner()
        compose.runOnIdle { owner.registry.currentState = Lifecycle.State.RESUMED }
        content(owner); start()
        compose.runOnIdle { owner.registry.currentState = Lifecycle.State.STARTED }
        compose.onNodeWithText("Remove latest download").assertDoesNotExist()
        compose.runOnIdle { assertTrue(removals.isEmpty()) }
    }
    @Test fun forgettingControlDoesNotRemoveSystemDownload() {
        content(); start()
        compose.onNodeWithText("Forget download control").performScrollTo().performClick()
        compose.onNodeWithText("Control cleared. The download may continue in Android Downloads.").performScrollTo().assertExists()
        compose.onNodeWithText("Remove latest download").assertDoesNotExist()
        compose.runOnIdle { assertTrue(removals.isEmpty()) }
    }
    @Test fun uncertainRemovalIsNotAutomaticallyRepeated() {
        content(); start(); removeSucceeds.set(false)
        compose.onNodeWithText("Remove latest download").performScrollTo().performClick()
        compose.onNodeWithText("Remove download and file").performClick()
        compose.waitUntil(5_000) { removals.size == 1 }
        waitForText("Removal not confirmed. Check Android Downloads before trying again.")
        compose.onNodeWithText("Removal not confirmed. Check Android Downloads before trying again.").performScrollTo().assertExists()
        compose.onNodeWithText("Remove latest download").assertDoesNotExist()
        compose.runOnIdle { assertEquals(1, removals.size) }
    }
}
