package com.firangi.agent.voice

import android.content.ComponentName
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Fake service launch and cancelled recognition; never opens a microphone. */
@RunWith(AndroidJUnit4::class)
class MicrophoneConsentUiTest {
    @get:Rule val compose = createComposeRule()
    private val base = ApplicationProvider.getApplicationContext<Context>()
    private val name = "mic_consent_" + UUID.randomUUID()
    private val previousPresence = ForegroundPresence.activityResumed
    @After fun cleanup() {
        ForegroundPresence.activityResumed = previousPresence
        base.deleteSharedPreferences(name)
    }

    @Test fun selfTestNeedsPermissionsAndSeparateConfirmation() {
        val calls = mutableListOf<Intent>()
        val mic = mutableStateOf(false)
        val notifications = mutableStateOf(false)
        compose.setContent {
            val activity = LocalContext.current
            val fake = remember(activity) {
                object : ContextWrapper(activity) {
                    override fun startForegroundService(service: Intent): ComponentName? {
                        calls.add(service)
                        return service.component
                    }
                }
            }
            val store = remember { SecureStore(base, name) }
            CompositionLocalProvider(LocalContext provides fake) {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    WakeSettingsSection(store, mic.value, notifications.value)
                }
            }
        }
        compose.onNodeWithText("Start 10-second local mic test").assertIsNotEnabled()
        compose.runOnIdle { mic.value = true; notifications.value = true; ForegroundPresence.activityResumed = true }
        compose.onNodeWithText("Start 10-second local mic test").performScrollTo().performClick()
        compose.onNodeWithText("Firangi will access the microphone", substring = true).assertExists()
        compose.onNodeWithText("Cancel").performClick()
        assertTrue(calls.isEmpty())
        compose.runOnIdle { ForegroundPresence.activityResumed = false }
        compose.onNodeWithText("Start 10-second local mic test").performScrollTo().performClick()
        compose.onNodeWithText("Start test").performClick()
        compose.onNodeWithText("Test needs a visible app and granted permissions.").assertExists()
        assertTrue(calls.isEmpty())
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
        compose.onNodeWithText("Start 10-second local mic test").performScrollTo().performClick()
        compose.onNodeWithText("Start test").performClick()
        compose.runOnIdle {
            assertEquals(1, calls.size)
            assertEquals(MicSelfTestService.ACTION_START, calls.single().action)
            assertEquals(MicSelfTestService::class.java.name, calls.single().component?.className)
            assertTrue(calls.single().getLongExtra(MicSelfTestService.EXTRA_STOP_EPOCH, -1L) >= 0L)
        }
    }

    @Test fun recognitionPreviewRequiresSeparateConsentAndCanBeCancelled() {
        compose.setContent { VoiceToolsScreen(onBack = {}) }
        compose.onNodeWithText("Start one-shot recognition").performScrollTo().performClick()
        compose.onNodeWithText("Start recognition?").assertExists()
        compose.onNodeWithText("The selected system on-device recognition service", substring = true).assertExists()
        compose.onNodeWithText("Cancel").performClick()
        compose.onNodeWithText("Recognition: Not listening").assertExists()
    }
}
