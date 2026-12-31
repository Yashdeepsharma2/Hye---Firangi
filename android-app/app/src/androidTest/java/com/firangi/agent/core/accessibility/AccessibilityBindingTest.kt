package com.firangi.agent.core.accessibility

import android.accessibilityservice.AccessibilityServiceInfo
import android.app.UiAutomation
import android.content.ComponentName
import android.content.Context
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.view.accessibility.AccessibilityManager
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

/** Changes secure settings only on the disposable emulator; no content access or actions. */
@RunWith(AndroidJUnit4::class)
class AccessibilityBindingTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val component = ComponentName(context, FirangiAccessibilityService::class.java).flattenToString()
    private var oldServices = "null"
    private var oldEnabled = "null"
    private var configured = false

    private fun shell(command: String) = ParcelFileDescriptor.AutoCloseInputStream(
        InstrumentationRegistry.getInstrumentation()
            .getUiAutomation(UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES).executeShellCommand(command))
        .bufferedReader().use { it.readText().trim() }

    private fun write(name: String, value: String) {
        if (value == "null" || value.isEmpty()) shell("settings delete secure $name")
        else shell("settings put secure $name $value")
        val expected = if (value.isEmpty()) "null" else value
        check(shell("settings get secure $name") == expected)
    }

    private fun waitUntil(message: String, condition: () -> Boolean) {
        val deadline = SystemClock.uptimeMillis() + 12_000
        while (!condition() && SystemClock.uptimeMillis() < deadline) SystemClock.sleep(50)
        assertTrue("Timed out waiting for accessibility $message", condition())
    }

    @Before fun setup() {
        assumeTrue(Build.FINGERPRINT.contains("generic") || Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk"))
        oldServices = shell("settings get secure enabled_accessibility_services")
        oldEnabled = shell("settings get secure accessibility_enabled")
        check(oldServices == "null" || oldServices.matches(Regex("[A-Za-z0-9_.$/:,-]*")))
        check(oldEnabled in setOf("null", "0", "1"))
        configured = true
    }

    @After fun cleanup() {
        if (configured) {
            write("enabled_accessibility_services", oldServices)
            write("accessibility_enabled", oldEnabled)
        }
    }

    @Test fun setupOnlyServiceBindsAndUnbindsWithoutWindowOrGestureCapabilities() {
        val before = if (oldServices == "null" || oldServices.isEmpty()) emptyList() else oldServices.split(":")
        write("enabled_accessibility_services", (before + component).distinct().joinToString(":"))
        write("accessibility_enabled", "1")
        waitUntil("connection") { AccessibilitySetupStatus.connected }
        val manager = context.getSystemService(AccessibilityManager::class.java)
        val service = manager.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
            .single { ComponentName(it.resolveInfo.serviceInfo.packageName, it.resolveInfo.serviceInfo.name).flattenToString() == component }
        assertEquals(0, service.capabilities and AccessibilityServiceInfo.CAPABILITY_CAN_RETRIEVE_WINDOW_CONTENT)
        assertEquals(0, service.capabilities and AccessibilityServiceInfo.CAPABILITY_CAN_PERFORM_GESTURES)
        write("enabled_accessibility_services", before.filterNot { it == component }.joinToString(":"))
        waitUntil("disconnection") { !AccessibilitySetupStatus.connected }
    }
}
