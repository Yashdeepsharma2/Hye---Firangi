package com.firangi.agent.ui.permissions

import android.content.Context
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.provider.Settings
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.core.storage.SecureStore
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID
import java.util.concurrent.atomic.AtomicBoolean

/** Real Settings activity transition on a disposable emulator; app-op is changed by shell. */
@RunWith(AndroidJUnit4::class)
class RealSettingsReturnTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val fileName = "actual_settings_" + UUID.randomUUID()
    private var configured = false
    private var originallyAllowed = false
    private val paused = AtomicBoolean()
    private val resumedAfterPause = AtomicBoolean()

    private fun shell(command: String): String = ParcelFileDescriptor.AutoCloseInputStream(
        InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommand(command)
    ).bufferedReader().use { it.readText().trim() }
    private fun mode(value: String) { check(shell("appops set ${context.packageName} SYSTEM_ALERT_WINDOW $value").isBlank()) }
    private fun waitFor(message: String, condition: () -> Boolean) {
        val deadline = SystemClock.uptimeMillis() + 15_000
        while (!condition() && SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
        assertTrue(message, condition())
    }
    @Before fun setup() {
        assumeTrue(Build.FINGERPRINT.contains("generic") || Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk"))
        originallyAllowed = Settings.canDrawOverlays(context)
        configured = true
        mode("allow")
    }
    @After fun cleanup() {
        if (!configured) return
        if (paused.get() && !resumedAfterPause.get()) shell("input keyevent KEYCODE_BACK")
        mode(if (originallyAllowed) "allow" else "default")
        context.deleteSharedPreferences(fileName)
    }
    @Test fun returningFromSystemOverlaySettingsRefreshesChangedGrant() {
        compose.setContent {
            val lifecycle = LocalLifecycleOwner.current.lifecycle
            DisposableEffect(lifecycle) {
                val observer = LifecycleEventObserver { _, event ->
                    if (event == Lifecycle.Event.ON_PAUSE) paused.set(true)
                    if (event == Lifecycle.Event.ON_RESUME && paused.get()) resumedAfterPause.set(true)
                }
                lifecycle.addObserver(observer)
                onDispose { lifecycle.removeObserver(observer) }
            }
            PermissionDashboard(SecureStore(context, fileName), onBack = {})
        }
        compose.onNodeWithTag("overlay_permission_status").assertTextEquals("Allowed")
        compose.onNodeWithTag("overlay_setup").performScrollTo().performClick()
        compose.onNodeWithText("Open / continue").performClick()
        waitFor("System settings should pause the activity") { paused.get() }
        mode("ignore")
        shell("input keyevent KEYCODE_BACK")
        waitFor("Activity should resume after returning") { resumedAfterPause.get() }
        compose.waitUntil(10_000) {
            compose.onNodeWithTag("overlay_permission_status").fetchSemanticsNode().config.toString().contains("Not allowed")
        }
        compose.onNodeWithTag("overlay_permission_status").assertTextEquals("Not allowed")
    }
}
