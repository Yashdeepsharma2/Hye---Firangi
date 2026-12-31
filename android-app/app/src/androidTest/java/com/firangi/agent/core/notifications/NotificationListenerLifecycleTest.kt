package com.firangi.agent.core.notifications

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Exercises the installed service with synthetic, same-app notifications on a disposable emulator. */
@RunWith(AndroidJUnit4::class)
class NotificationListenerLifecycleTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val manager = context.getSystemService(NotificationManager::class.java)
    private val component = ComponentName(context, OtpNotificationListener::class.java).flattenToString()
    private val channel = "test_listener_lifecycle"
    private val notificationId = 90421
    private var wasEnabled = false
    private var hadNotificationPermission = false
    private var configured = false

    private fun shell(command: String): String = ParcelFileDescriptor.AutoCloseInputStream(
        InstrumentationRegistry.getInstrumentation().uiAutomation.executeShellCommand(command)
    ).bufferedReader().use { it.readText().trim() }

    private fun eventually(message: String, condition: () -> Boolean) {
        val until = SystemClock.uptimeMillis() + 15_000
        while (!condition() && SystemClock.uptimeMillis() < until) SystemClock.sleep(50)
        assertTrue(message, condition())
    }

    @Before fun setup() {
        assumeTrue(Build.VERSION.SDK_INT >= 33 && (Build.FINGERPRINT.contains("generic") ||
            Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk")))
        wasEnabled = manager.isNotificationListenerAccessGranted(ComponentName(context, OtpNotificationListener::class.java))
        hadNotificationPermission = context.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        configured = true
        if (!hadNotificationPermission) shell("pm grant ${context.packageName} android.permission.POST_NOTIFICATIONS")
        manager.createNotificationChannel(NotificationChannel(channel, "Synthetic listener test", NotificationManager.IMPORTANCE_LOW))
    }

    @After fun cleanup() {
        if (!configured) return
        OtpWindow.cancel()
        manager.cancel(notificationId)
        manager.deleteNotificationChannel(channel)
        if (wasEnabled) shell("cmd notification allow_listener $component")
        else shell("cmd notification disallow_listener $component")
        // Do not revoke a runtime permission inside instrumentation: Android may kill
        // this process. The CI emulator and its app installation are disposable.
    }

    @Test fun grantReceivesSyntheticNotificationAndRevocationCancelsTask() {
        shell("cmd notification allow_listener $component")
        eventually("Listener should connect") { OtpListenerStatus.connected }
        OtpWindow.begin(context.packageName)
        val notification = Notification.Builder(context, channel).setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("Synthetic message").setContentText("OTP 123456").build()
        manager.notify(notificationId, notification)
        eventually("Selected package notification should be observed") { OtpWindow.state.value is OtpState.Found }
        assertEquals("123456", (OtpWindow.state.value as OtpState.Found).code)
        OtpWindow.begin(context.packageName)
        shell("cmd notification disallow_listener $component")
        eventually("Listener should disconnect and cancel the active task") {
            !OtpListenerStatus.connected && OtpWindow.state.value === OtpState.Idle
        }
        shell("cmd notification allow_listener $component")
        eventually("Listener should reconnect after regrant") { OtpListenerStatus.connected }
        OtpWindow.begin(context.packageName)
        manager.notify(notificationId, Notification.Builder(context, channel)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("Second synthetic message").setContentText("OTP 654321").build())
        eventually("Reconnected listener should receive a new task") { OtpWindow.state.value is OtpState.Found }
        assertEquals("654321", (OtpWindow.state.value as OtpState.Found).code)
    }
}
