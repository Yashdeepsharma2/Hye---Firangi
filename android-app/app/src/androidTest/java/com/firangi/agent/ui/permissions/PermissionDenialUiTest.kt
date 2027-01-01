package com.firangi.agent.ui.permissions

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.core.content.ContextCompat
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Injected denial callbacks; not an OS dialog or permanent-denial test. */
@RunWith(AndroidJUnit4::class)
class PermissionDenialUiTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val fileName = "permission_denial_" + UUID.randomUUID()
    @After fun cleanup() { context.deleteSharedPreferences(fileName) }

    @Test fun deniedPermissionShowsSettingsGuidanceWithoutStartingMic() {
        assertEquals(PackageManager.PERMISSION_DENIED,
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO))
        val requested = mutableListOf<String>()
        compose.setContent {
            PermissionDashboardContent(SecureStore(context, fileName), onBack = {}, permissionRequestOverride = { permission, reply ->
                requested.add(permission)
                reply(false)
            })
        }
        repeat(2) {
            compose.onNodeWithTag("mic_setup").performScrollTo().performClick()
            compose.onNodeWithText("Open / continue").performClick()
            compose.onNodeWithText("Permission allow nahi hui.", substring = true).assertExists()
            compose.onNodeWithText("App settings se permission badlein.", substring = true).assertExists()
            compose.onNodeWithTag("mic_permission_status").assertTextEquals("Not allowed")
            compose.onNodeWithText("Dismiss").performScrollTo().performClick()
        }
        assertEquals(listOf(Manifest.permission.RECORD_AUDIO, Manifest.permission.RECORD_AUDIO), requested)
        assertEquals(PackageManager.PERMISSION_DENIED,
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO))
    }
}
