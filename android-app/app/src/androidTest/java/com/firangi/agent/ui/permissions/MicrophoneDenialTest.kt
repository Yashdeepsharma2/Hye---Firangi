package com.firangi.agent.ui.permissions

import android.Manifest
import android.accessibilityservice.AccessibilityServiceInfo
import android.app.Activity
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.view.accessibility.AccessibilityNodeInfo
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Real system permission dialogs on a disposable emulator; no microphone is opened. */
@RunWith(AndroidJUnit4::class)
class MicrophoneDenialTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val fileName = "permission_denial_" + UUID.randomUUID()
    private var activity: Activity? = null

    private fun emulator(): Boolean = Build.FINGERPRINT.contains("generic") ||
        Build.FINGERPRINT.contains("emulator") || Build.PRODUCT.contains("sdk")

    private fun clearFlags() {
        val output = ParcelFileDescriptor.AutoCloseInputStream(instrumentation.uiAutomation.executeShellCommand(
            "pm clear-permission-flags ${context.packageName} android.permission.RECORD_AUDIO user-set user-fixed"
        )).bufferedReader().use { it.readText() }
        check(output.isBlank()) { "Could not reset synthetic permission flags" }
    }

    @Before fun setup() {
        assumeTrue("Only disposable emulators", emulator())
        assertEquals("Mic must be denied before this test", PackageManager.PERMISSION_DENIED,
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO))
        clearFlags()
        val automation = instrumentation.uiAutomation
        val info = automation.serviceInfo
        info.flags = info.flags or AccessibilityServiceInfo.FLAG_REPORT_VIEW_IDS or AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS
        automation.serviceInfo = info
    }

    @After fun cleanup() {
        if (emulator()) {
            clearFlags()
            context.deleteSharedPreferences(fileName)
        }
    }

    private fun requestMic() {
        compose.onNodeWithTag("mic_setup").performScrollTo().performClick()
        compose.onNodeWithText("Open / continue").performClick()
    }

    private fun denySystemDialog() {
        val deadline = SystemClock.uptimeMillis() + 10_000
        var clicked = false
        while (!clicked && SystemClock.uptimeMillis() < deadline) {
            val automation = instrumentation.uiAutomation
            val roots = listOfNotNull(automation.rootInActiveWindow) + automation.windows.mapNotNull { it.root }
            for (root in roots) {
                if (root.packageName?.toString() !in setOf("com.google.android.permissioncontroller", "com.android.permissioncontroller")) continue
                val candidates = mutableListOf<AccessibilityNodeInfo>()
                for (prefix in listOf("com.google.android.permissioncontroller", "com.android.permissioncontroller")) {
                    for (id in listOf("permission_deny_button", "permission_deny_and_dont_ask_again_button")) {
                        candidates.addAll(root.findAccessibilityNodeInfosByViewId("$prefix:id/$id"))
                    }
                }
                for (label in listOf("Don't allow", "Don’t allow", "Deny")) {
                    candidates.addAll(root.findAccessibilityNodeInfosByText(label).filter { it.text?.toString() == label })
                }
                if (candidates.any { it.performAction(AccessibilityNodeInfo.ACTION_CLICK) }) {
                    clicked = true
                    break
                }
            }
            if (!clicked) SystemClock.sleep(100)
        }
        assertTrue("System permission deny button not found", clicked)
        awaitDashboardFocus()
    }

    private fun awaitDashboardFocus() {
        val deadline = SystemClock.uptimeMillis() + 10_000
        var focused = false
        while (!focused && SystemClock.uptimeMillis() < deadline) {
            instrumentation.runOnMainSync { focused = activity?.hasWindowFocus() == true }
            if (!focused) SystemClock.sleep(50)
        }
        assertTrue("Dashboard did not regain focus", focused)
    }

    @Test fun repeatedDenialsRemainBlockedAndOfferSettingsGuidance() {
        compose.setContent {
            activity = LocalContext.current as Activity
            PermissionDashboard(SecureStore(context, fileName), onBack = {})
        }
        compose.onNodeWithTag("mic_permission_status").assertTextEquals("Not allowed")
        requestMic()
        denySystemDialog()
        compose.onNodeWithText("Permission allow nahi hui.", substring = true).assertExists()
        compose.onNodeWithTag("mic_permission_status").assertTextEquals("Not allowed")
        compose.runOnIdle { assertTrue(ActivityCompat.shouldShowRequestPermissionRationale(requireNotNull(activity), Manifest.permission.RECORD_AUDIO)) }
        compose.onNodeWithText("Dismiss").performScrollTo().performClick()
        requestMic()
        denySystemDialog()
        compose.onNodeWithText("App settings se permission badlein.", substring = true).assertExists()
        compose.runOnIdle { assertFalse(ActivityCompat.shouldShowRequestPermissionRationale(requireNotNull(activity), Manifest.permission.RECORD_AUDIO)) }
        compose.onNodeWithText("Dismiss").performScrollTo().performClick()
        requestMic() // Android should return a denial without prompting after repeated denial.
        awaitDashboardFocus()
        compose.onNodeWithText("App settings se permission badlein.", substring = true).assertExists()
        assertEquals(PackageManager.PERMISSION_DENIED, ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO))
    }
}
