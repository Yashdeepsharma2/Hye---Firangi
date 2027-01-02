package com.firangi.agent.overlay

import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.provider.Settings
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** App-ops changes are restricted to disposable CI emulators, never a real device. */
@RunWith(AndroidJUnit4::class)
class OverlayPermissionTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val automation = InstrumentationRegistry.getInstrumentation().uiAutomation
    private var wasAllowed = false

    private fun shell(command: String): String =
        ParcelFileDescriptor.AutoCloseInputStream(automation.executeShellCommand(command))
            .bufferedReader().use { it.readText() }

    private fun mode(mode: String) {
        val result = shell("appops set ${context.packageName} SYSTEM_ALERT_WINDOW $mode")
        check(result.isBlank()) { "Unable to configure disposable emulator app-op" }
    }

    private fun waitUntil(condition: () -> Boolean) {
        val deadline = SystemClock.uptimeMillis() + 10_000
        while (!condition() && SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
        assertTrue("Timed out waiting for overlay state", condition())
    }

    @Before fun setup() {
        assumeTrue("Disposable emulator only", Build.FINGERPRINT.contains("generic") ||
            Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk"))
        wasAllowed = Settings.canDrawOverlays(context)
        context.stopService(Intent(context, OverlayService::class.java))
        waitUntil { OverlayStatus.state.value != "Floating avatar preview active (up to 2 minutes)" }
    }

    @After fun cleanup() {
        if (!(Build.FINGERPRINT.contains("generic") || Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk"))) return
        context.stopService(Intent(context, OverlayService::class.java))
        mode(if (wasAllowed) "allow" else "default")
    }

    @Test fun allowedPermissionStartsAndExplicitStopRemovesPreview() {
        mode("allow")
        assertTrue(Settings.canDrawOverlays(context))
        context.startService(Intent(context, OverlayService::class.java))
        waitUntil { OverlayStatus.state.value == "Floating avatar preview active (up to 2 minutes)" }
        context.stopService(Intent(context, OverlayService::class.java))
        waitUntil { OverlayStatus.state.value == "Stopped" }
    }

    @Test fun deniedPermissionDoesNotStartPreview() {
        mode("ignore")
        assertFalse(Settings.canDrawOverlays(context))
        context.startService(Intent(context, OverlayService::class.java))
        waitUntil { OverlayStatus.state.value == "Overlay permission unavailable" }
    }

    @Test fun revocationStopsAnAlreadyRunningPreview() {
        mode("allow")
        assertTrue(Settings.canDrawOverlays(context))
        context.startService(Intent(context, OverlayService::class.java))
        waitUntil { OverlayStatus.state.value == "Floating avatar preview active (up to 2 minutes)" }
        mode("ignore")
        assertFalse(Settings.canDrawOverlays(context))
        waitUntil { OverlayStatus.state.value == "Overlay permission unavailable" }
    }
    @Test(timeout = 155_000L) fun activePreviewStopsAfterItsTwoMinuteTimeout() {
        mode("allow")
        assertTrue(Settings.canDrawOverlays(context))
        context.startService(Intent(context, OverlayService::class.java))
        waitUntil { OverlayStatus.state.value == "Floating avatar preview active (up to 2 minutes)" }
        val started = SystemClock.uptimeMillis()
        val deadline = started + 140_000L
        while (OverlayStatus.state.value == "Floating avatar preview active (up to 2 minutes)" &&
            SystemClock.uptimeMillis() < deadline) SystemClock.sleep(200)
        val elapsed = SystemClock.uptimeMillis() - started
        assertTrue("Preview stopped before the timeout", elapsed >= 115_000L)
        assertTrue("Preview did not stop after its timeout", OverlayStatus.state.value == "Stopped")
    }
}
