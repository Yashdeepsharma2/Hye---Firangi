package com.firangi.agent.ui.targets

import android.content.Context
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** PackageManager own-app snapshot and injected UI fixtures; not third-party identity or trust verification. */
@RunWith(AndroidJUnit4::class)
class AppIdentityUiTest {
    @get:Rule val compose = createComposeRule()
    private val name = "com.example.target"
    private fun waitFor(text: String) {
        compose.waitUntil(5_000) { compose.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty() }
    }
    @Test fun compareMatchesAndInvalidatesChangedIdentity() {
        val current = AtomicReference(AppIdentity(name, 12345, "a".repeat(64)))
        compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) { AppIdentitySectionContent { current.get() } } }
        compose.onNodeWithText("App package name").performScrollTo().performTextInput(name)
        compose.onNodeWithText("Capture app identity").performScrollTo().performClick()
        waitFor("Snapshot captured locally. It is not proof the app is trustworthy.")
        compose.onNodeWithText("Compare app identity").performScrollTo().performClick()
        waitFor("Package, UID and current signer match this session's snapshot. This does not verify the screen, recipient or safety.")
        current.set(AppIdentity(name, 12345, "b".repeat(64)))
        compose.onNodeWithText("Compare app identity").performScrollTo().performClick()
        waitFor("Identity changed or could not be confirmed. Capture a new snapshot and independently verify the app.")
        compose.onNodeWithText("Current signer SHA-256: ${"a".repeat(64)}").assertDoesNotExist()
    }
    @Test fun stoppedInFlightSnapshotNeverAppears() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        try {
            compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) {
                AppIdentitySectionContent { entered.countDown(); release.await(3, TimeUnit.SECONDS); AppIdentity(name, 12345, "c".repeat(64)) }
            } }
            compose.onNodeWithText("App package name").performScrollTo().performTextInput(name)
            compose.onNodeWithText("Capture app identity").performScrollTo().performClick()
            compose.waitUntil(5_000) { entered.count == 0L }
            compose.runOnIdle { StopRegistry.global.stop() }
            // Cancellation must clear immediately even while PackageManager work is blocked.
            waitFor("Check cancelled. Capture a new snapshot.")
            release.countDown()
            compose.onNodeWithText("Current signer SHA-256: ${"c".repeat(64)}").assertDoesNotExist()
        } finally { release.countDown() }
    }
    @Test fun clearCancelsInFlightCheckAndDiscardsLateResult() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        val finished = CountDownLatch(1)
        val newerName = "com.example.newtarget"
        try {
            compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) {
                AppIdentitySectionContent { requested ->
                    if (requested == name) {
                        entered.countDown(); release.await(3, TimeUnit.SECONDS); finished.countDown()
                        AppIdentity(name, 12345, "f".repeat(64))
                    } else AppIdentity(newerName, 12346, "e".repeat(64))
                }
            } }
            compose.onNodeWithText("App package name").performScrollTo().performTextInput(name)
            compose.onNodeWithText("Capture app identity").performScrollTo().performClick()
            compose.waitUntil(5_000) { entered.count == 0L }
            compose.onNodeWithText("Clear app identity").performScrollTo().performClick()
            compose.onNodeWithText("App package name").performScrollTo().performTextInput(newerName)
            compose.onNodeWithText("Capture app identity").performScrollTo().performClick()
            waitFor("Current signer SHA-256: ${"e".repeat(64)}")
            release.countDown()
            compose.waitUntil(5_000) { finished.count == 0L }
            compose.waitForIdle()
            compose.onNodeWithText("Current signer SHA-256: ${"e".repeat(64)}").assertExists()
            compose.onNodeWithText("Current signer SHA-256: ${"f".repeat(64)}").assertDoesNotExist()
        } finally { release.countDown() }
    }
    @Test fun stopClearsAnAlreadyCapturedSnapshot() {
        compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) {
            AppIdentitySectionContent { AppIdentity(name, 12345, "d".repeat(64)) }
        } }
        compose.onNodeWithText("App package name").performScrollTo().performTextInput(name)
        compose.onNodeWithText("Capture app identity").performScrollTo().performClick()
        waitFor("Snapshot captured locally. It is not proof the app is trustworthy.")
        compose.runOnIdle { StopRegistry.global.stop() }
        waitFor("Check cancelled. Capture a new snapshot.")
        compose.onNodeWithText("Current signer SHA-256: ${"d".repeat(64)}").assertDoesNotExist()
    }
    @Test fun editingPackageInvalidatesCapturedSnapshot() {
        compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) {
            AppIdentitySectionContent { AppIdentity(name, 12345, "e".repeat(64)) }
        } }
        compose.onNodeWithText("App package name").performScrollTo().performTextInput(name)
        compose.onNodeWithText("Capture app identity").performScrollTo().performClick()
        waitFor("Snapshot captured locally. It is not proof the app is trustworthy.")
        compose.onNodeWithText("App package name").performScrollTo().performTextInput("x")
        compose.onNodeWithText("Current signer SHA-256: ${"e".repeat(64)}").assertDoesNotExist()
    }
    @Test fun realPackageManagerReadsOnlyOwnVisibleAppInThisFixture() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val identity = requireNotNull(AppIdentityVerifier.snapshot(context, context.packageName))
        assertEquals(context.packageName, identity.packageName)
        assertTrue(identity.uid > 0)
        assertTrue(identity.signerDigest.matches(Regex("[0-9a-f]{64}")))
        assertTrue(identity.sameAs(requireNotNull(AppIdentityVerifier.snapshot(context, context.packageName))))
        assertFalse(identity.toString().contains(identity.packageName))
        for (bad in listOf("", "no dot", "x".repeat(201), "com.example..x", "com.example\n")) {
            assertNull(AppIdentityVerifier.snapshot(context, bad))
        }
    }
}
