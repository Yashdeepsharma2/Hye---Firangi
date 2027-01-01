package com.firangi.agent.ui.permissions

import android.content.Context
import android.content.ContextWrapper
import android.content.SharedPreferences
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.test.assertIsOff
import androidx.compose.ui.test.assertIsOn
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import org.junit.After
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

/** Tests local controls, not system DND, audio output, or haptic hardware. */
@RunWith(AndroidJUnit4::class)
class FeedbackControlsTest {
    @get:Rule val compose = createComposeRule()
    private val base = ApplicationProvider.getApplicationContext<Context>()
    private val name = "feedback_ui_" + UUID.randomUUID()
    @After fun cleanup() {
        base.deleteSharedPreferences(name)
        base.deleteSharedPreferences(name + "_secure")
    }

    @Test fun switchesCanBeEnabledAndDisabledIndependently() {
        compose.setContent {
            val activity = LocalContext.current
            val context = remember(activity) {
                object : ContextWrapper(activity) {
                    override fun getSharedPreferences(name: String, mode: Int): SharedPreferences =
                        if (name == "feedback_preferences") super.getSharedPreferences(this@FeedbackControlsTest.name, mode)
                        else super.getSharedPreferences(name, mode)
                }
            }
            CompositionLocalProvider(LocalContext provides context) {
                PermissionDashboard(SecureStore(base, name + "_secure"), onBack = {})
            }
        }
        compose.onNodeWithTag("preview_sound").performScrollTo().assertIsOff().performClick().assertIsOn()
        compose.onNodeWithTag("preview_haptic").performScrollTo().assertIsOff().performClick().assertIsOn()
        compose.onNodeWithTag("preview_sound").performScrollTo().performClick().assertIsOff()
        compose.onNodeWithTag("preview_haptic").assertIsOn().performClick().assertIsOff()
    }
}
