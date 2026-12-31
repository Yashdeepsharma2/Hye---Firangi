package com.firangi.agent.overlay

import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.provider.Settings
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.MainActivity
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Runs only against a disposable emulator, with synthetic permissions and no user data. */
@RunWith(AndroidJUnit4::class)
class OverlayTaskRemovalTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private var configured = false
    private var wasAllowed = false
    private fun mode(value: String) {
        val out = ParcelFileDescriptor.AutoCloseInputStream(
            InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommand(
                "appops set ${context.packageName} SYSTEM_ALERT_WINDOW $value"))
            .bufferedReader().use { it.readText() }
        check(out.isBlank())
    }
    private fun waitFor(message: String, condition: () -> Boolean) {
        val deadline = SystemClock.uptimeMillis() + 15_000
        while (!condition() && SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
        assertTrue(message, condition())
    }
    @Before fun setup() {
        assumeTrue(Build.FINGERPRINT.contains("generic") || Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk"))
        configured = true
        wasAllowed = Settings.canDrawOverlays(context)
        context.stopService(Intent(context, OverlayService::class.java))
        mode("allow")
    }
    @After fun cleanup() {
        if (configured) {
            context.stopService(Intent(context, OverlayService::class.java))
            mode(if (wasAllowed) "allow" else "default")
        }
    }
    @Test fun removingActivityTaskStopsOverlayService() {
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            scenario.onActivity { it.startService(Intent(it, OverlayService::class.java)) }
            waitFor("Overlay must start before task removal") { OverlayStatus.state.value == "Edge preview active (up to 2 minutes)" }
            scenario.onActivity { it.finishAndRemoveTask() }
            waitFor("Overlay should stop after the activity task is removed") { OverlayStatus.state.value == "Stopped" }
        }
    }
}
