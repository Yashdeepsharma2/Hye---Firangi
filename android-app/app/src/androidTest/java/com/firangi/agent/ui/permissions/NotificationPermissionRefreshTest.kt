package com.firangi.agent.ui.permissions

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import org.junit.After
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Actual emulator app-op and simulated resume; no real provider or OEM settings. */
@RunWith(AndroidJUnit4::class)
class NotificationPermissionRefreshTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val fileName = "notification_refresh_" + UUID.randomUUID()
    private var initiallyEnabled = false
    private var configured = false
    private class Owner : LifecycleOwner {
        val registry = LifecycleRegistry(this)
        override val lifecycle: Lifecycle get() = registry
    }
    private val owner = Owner()

    private fun emulator() = Build.FINGERPRINT.contains("generic") ||
        Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk")

    private fun shell(command: String) = ParcelFileDescriptor.AutoCloseInputStream(
        InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommand(command)
    ).bufferedReader().use { it.readText() }

    private fun setMode(mode: String) {
        check(shell("appops set --uid ${context.packageName} POST_NOTIFICATION $mode").isBlank())
    }

    private fun assertNotifications(expected: Boolean, label: String) {
        val deadline = SystemClock.uptimeMillis() + 5_000
        while (NotificationManagerCompat.from(context).areNotificationsEnabled() != expected &&
            SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
        val actual = NotificationManagerCompat.from(context).areNotificationsEnabled()
        if (expected) assertTrue(label, actual) else assertFalse(label, actual)
    }

    @Before fun setup() {
        assumeTrue("Only disposable emulators", emulator())
        initiallyEnabled = NotificationManagerCompat.from(context).areNotificationsEnabled()
        configured = true
        // On Android 13+, grant before toggling the separate app-op. We intentionally
        // do not revoke a runtime permission inside the test process; Android may kill it.
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            check(shell("pm grant ${context.packageName} android.permission.POST_NOTIFICATIONS").isBlank())
        }
        setMode("allow")
        assertNotifications(true, "Notification app-op should be enabled after initial grant")
        compose.runOnIdle {
            owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_CREATE)
            owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_START)
            owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME)
        }
    }

    @After fun cleanup() {
        if (configured) {
            setMode(if (initiallyEnabled) "allow" else "ignore")
            context.deleteSharedPreferences(fileName)
        }
    }

    private fun pause() = compose.runOnIdle {
        owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_PAUSE)
        owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_STOP)
    }
    private fun resume() = compose.runOnIdle {
        owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_START)
        owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME)
    }

    @Test fun appNotificationBlockAndUnblockRefreshAfterResume() {
        compose.setContent {
            CompositionLocalProvider(LocalLifecycleOwner provides owner) {
                PermissionDashboard(SecureStore(context, fileName), onBack = {})
            }
        }
        compose.onNodeWithTag("notification_permission_status").assertTextEquals("Allowed")
        pause()
        setMode("ignore")
        assertNotifications(false, "Notification app-op should be disabled after ignore")
        resume()
        compose.onNodeWithTag("notification_permission_status").assertTextEquals("Not allowed")
        pause()
        setMode("allow")
        assertNotifications(true, "Notification app-op should be enabled after re-allow")
        resume()
        compose.onNodeWithTag("notification_permission_status").assertTextEquals("Allowed")
    }
}
