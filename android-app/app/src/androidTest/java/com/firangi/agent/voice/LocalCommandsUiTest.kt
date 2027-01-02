package com.firangi.agent.voice

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.provider.AlarmClock
import android.provider.Settings
import android.view.accessibility.AccessibilityEvent
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextClearance
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.core.safety.StopRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic recognition/intent tests plus one real emulator Settings launch; no physical device. */
@RunWith(AndroidJUnit4::class)
class LocalCommandsUiTest {
    @get:Rule val compose = createComposeRule()
    private val previousPresence = ForegroundPresence.activityResumed
    private val started = mutableListOf<Intent>()
    private var failure: RuntimeException? = null
    @After fun cleanup() { ForegroundPresence.activityResumed = previousPresence }

    private class FakeRecognition : RecognitionControl {
        var report: ((String, String?) -> Unit)? = null
        var starts = 0
        var startFailure: String? = null
        override fun start(language: SpeechSample, expectedEpoch: Long) {
            starts++
            startFailure?.let { report?.invoke(it, null) }
        }
        override fun cancel(message: String?) { if (message != null) report?.invoke(message, null) }
        fun result(text: String) { report?.invoke("Result (review before using):", text) }
    }

    private class FakeFlashlight : FlashlightControl {
        var onCalls = 0
        var offCalls = 0
        override fun turnOn(expectedEpoch: Long): String { onCalls++; return "Fake on requested" }
        override fun turnOff(): String { offCalls++; return "Fake off requested" }
        override fun stop() { }
    }

    private fun content(recognition: FakeRecognition? = null, flashlight: FakeFlashlight? = null) {
        compose.setContent {
            val activity = LocalContext.current
            val fake = remember(activity) {
                object : ContextWrapper(activity) {
                    override fun startActivity(intent: Intent) {
                        failure?.let { throw it }
                        started.add(Intent(intent))
                    }
                }
            }
            CompositionLocalProvider(LocalContext provides fake) {
                if (recognition == null && flashlight == null) VoiceToolsScreen(onBack = {})
                else {
                    val factory: (Context, (String, String?) -> Unit) -> RecognitionControl = remember {
                        { ctx, report -> recognition?.apply { this.report = report } ?: OnDeviceSpeechPreview(ctx, report) }
                    }
                    VoiceToolsScreenContent(onBack = {}, flashlightFactory = { ctx -> flashlight ?: AndroidFlashlight.create(ctx) }, recognitionFactory = factory)
                }
            }
        }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }

    private fun review(phrase: String) {
        compose.onNodeWithText("Type a supported phrase").performScrollTo().performTextClearance()
        compose.onNodeWithText("Type a supported phrase").performTextInput(phrase)
        compose.onNodeWithText("Review command").performScrollTo().performClick()
    }

    @Test fun flashlightRequiresExactReviewAndSeparateConfirmation() {
        val flashlight = FakeFlashlight()
        content(flashlight = flashlight)
        review("torch on")
        compose.onNodeWithText("Confirm: Request flashlight on.", substring = true).assertExists()
        compose.runOnIdle { assertEquals(0, flashlight.onCalls) }
        compose.onNodeWithText("Cancel").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(0, flashlight.onCalls) }
        review("टॉर्च चालू")
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(1, flashlight.onCalls) }
        review("torch off")
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(1, flashlight.offCalls) }
        review("torch on")
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(1, flashlight.onCalls) }
    }

    @Test fun timerNeedsSpecificConfirmationAndBindsReviewedDuration() {
        content()
        review("टाइमर २ मिनट")
        compose.onNodeWithText("Confirm: Request a 2-minute timer", substring = true).assertExists()
        compose.runOnIdle { assertTrue(started.isEmpty()) }
        compose.onNodeWithText("Cancel").performScrollTo().performClick()
        compose.runOnIdle { assertTrue(started.isEmpty()) }
        review("timer 60 minutes")
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle {
            assertEquals(1, started.size)
            assertEquals(AlarmClock.ACTION_SET_TIMER, started[0].action)
            assertEquals(3600, started[0].getIntExtra(AlarmClock.EXTRA_LENGTH, -1))
            assertFalse(started[0].getBooleanExtra(AlarmClock.EXTRA_SKIP_UI, true))
        }
        review("timer 61 minutes")
        compose.onNodeWithText("Phrase not supported. No action was performed.").performScrollTo().assertExists()
        compose.runOnIdle { assertEquals(1, started.size) }
    }

    @Test fun settingsConfirmationCannotRunAfterEditStopOrBackground() {
        content()
        review("wifi settings")
        compose.onNodeWithText("Confirm: Open Wi-Fi settings.", substring = true).assertExists()
        compose.onNodeWithText("Type a supported phrase").performScrollTo().performTextInput("x")
        compose.onNodeWithText("Confirm action").assertDoesNotExist()
        review("wifi settings")
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.onNodeWithText("Action cancelled; review it again.").performScrollTo().assertExists()
        review("device settings")
        compose.runOnIdle { ForegroundPresence.activityResumed = false }
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle { assertTrue(started.isEmpty()); ForegroundPresence.activityResumed = true }
        review("device settings")
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(Settings.ACTION_SETTINGS, started.single().action) }
    }

    @Test fun recognizedTextNeedsConsentReviewAndSeparateConfirmation() {
        val recognition = FakeRecognition()
        content(recognition)
        compose.onNodeWithText("Start one-shot recognition").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(0, recognition.starts) }
        compose.onNodeWithText("Start").performClick()
        compose.runOnIdle { assertEquals(1, recognition.starts); recognition.result("wifi settings") }
        compose.runOnIdle { assertTrue(started.isEmpty()) }
        compose.onNodeWithText("Review transcript as a command").performScrollTo().performClick()
        compose.onNodeWithText("Confirm: Open Wi-Fi settings.", substring = true).assertExists()
        compose.runOnIdle { assertTrue(started.isEmpty()) }
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle { assertEquals(Settings.ACTION_WIFI_SETTINGS, started.single().action) }
        compose.onNodeWithText("Start one-shot recognition").performScrollTo().performClick()
        compose.onNodeWithText("Start").performClick()
        compose.runOnIdle { StopRegistry.global.stop(); recognition.result("device settings") }
        compose.onNodeWithText("Review transcript as a command").performScrollTo().performClick()
        compose.onNodeWithText("Recognition is no longer current. Start again.").performScrollTo().assertExists()
        compose.runOnIdle { assertEquals(1, started.size) }
    }

    @Test fun unavailableRecognitionOffersNoBackendFallbackOrAutomaticCommand() {
        val recognition = FakeRecognition().apply { startFailure = "No on-device recognition service is available on this device." }
        content(recognition)
        compose.onNodeWithText("Start one-shot recognition").performScrollTo().performClick()
        compose.onNodeWithText("Start").performClick()
        compose.onNodeWithText("Recognition: No on-device recognition service is available on this device.").performScrollTo().assertExists()
        compose.onNodeWithText("Review transcript as a command").assertDoesNotExist()
        compose.onNodeWithText("Manual tools only. No wake listener, backend audio fallback, or automatic voice action is connected.").performScrollTo().assertExists()
        compose.runOnIdle { assertEquals(1, recognition.starts); assertTrue(started.isEmpty()) }
    }

    @Test fun applicationRequestUsesNarrowCategoryOnlyAfterConfirmation() {
        content()
        review("open calculator")
        compose.onNodeWithText("Confirm: Open a calculator app.", substring = true).assertExists()
        compose.runOnIdle { assertTrue(started.isEmpty()) }
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.runOnIdle {
            val intent = started.single()
            assertEquals(Intent.ACTION_MAIN, intent.action)
            assertEquals(setOf(Intent.CATEGORY_APP_CALCULATOR), intent.categories)
            assertTrue(intent.extras == null || intent.extras!!.isEmpty)
            assertEquals(null, intent.data)
            assertEquals(null, intent.component)
            assertEquals(null, intent.`package`)
        }
        review("open calculator now")
        compose.onNodeWithText("Phrase not supported. No action was performed.").performScrollTo().assertExists()
        compose.runOnIdle { assertEquals(1, started.size) }
    }

    @Test fun allSettingsRequestsContainOnlyTheirExpectedAction() {
        val base = ApplicationProvider.getApplicationContext<Context>()
        val fake = object : ContextWrapper(base) {
            override fun startActivity(intent: Intent) { started.add(Intent(intent)) }
        }
        val actions = listOf(
            "wifi settings" to Settings.ACTION_WIFI_SETTINGS,
            "bluetooth settings" to Settings.ACTION_BLUETOOTH_SETTINGS,
            "sound settings" to Settings.ACTION_SOUND_SETTINGS,
            "display settings" to Settings.ACTION_DISPLAY_SETTINGS,
            "accessibility settings" to Settings.ACTION_ACCESSIBILITY_SETTINGS,
            "notification settings" to Settings.ACTION_APP_NOTIFICATION_SETTINGS,
            "location settings" to Settings.ACTION_LOCATION_SOURCE_SETTINGS,
            "airplane mode settings" to Settings.ACTION_AIRPLANE_MODE_SETTINGS,
            "device settings" to Settings.ACTION_SETTINGS,
        )
        for ((phrase, action) in actions) {
            val proposal = requireNotNull(LocalCommands.parse(phrase))
            val status = LocalCommandExecutor.execute(fake, proposal)
            val intent = started.last()
            assertTrue(status.contains("system app controls"))
            assertEquals(action, intent.action)
            assertEquals(null, intent.data)
            assertEquals(null, intent.component)
            assertEquals(null, intent.`package`)
            if (action == Settings.ACTION_APP_NOTIFICATION_SETTINGS) {
                assertEquals(base.packageName, intent.getStringExtra(Settings.EXTRA_APP_PACKAGE))
                assertEquals(1, intent.extras?.size())
            } else assertTrue(intent.extras == null || intent.extras!!.isEmpty)
        }
        assertEquals(actions.size, started.size)
    }

    @Test fun supportedSettingsOpenRealAndroidSettingsOnThisEmulator() {
        var activityContext: Context? = null
        compose.setContent {
            val current = LocalContext.current
            SideEffect { activityContext = current }
        }
        compose.waitForIdle()
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val ui = instrumentation.uiAutomation
        fun restoreTestActivity() {
            // Some Settings screens add intermediate activities. Restore the
            // test app before opening the next one or ending this test.
            val appPackages = setOf(instrumentation.targetContext.packageName, instrumentation.context.packageName)
            repeat(6) {
                ui.waitForIdle(250, 5_000)
                val root = ui.rootInActiveWindow
                val foreground = root?.packageName?.toString()
                root?.recycle()
                if (foreground in appPackages) return
                check(ui.performGlobalAction(android.accessibilityservice.AccessibilityService.GLOBAL_ACTION_BACK))
            }
            ui.waitForIdle(250, 5_000)
            val root = ui.rootInActiveWindow
            val foreground = root?.packageName?.toString()
            root?.recycle()
            check(foreground in appPackages) { "Could not return to test activity after Settings" }
        }
        val phrases = listOf("wifi settings", "bluetooth settings", "sound settings", "display settings",
            "accessibility settings", "notification settings", "location settings", "airplane mode settings", "device settings")
        for (phrase in phrases) {
            var outcome = ""
            try {
                val event = ui.executeAndWaitForEvent({
                    instrumentation.runOnMainSync {
                        outcome = LocalCommandExecutor.execute(requireNotNull(activityContext),
                            requireNotNull(LocalCommands.parse(phrase)))
                    }
                }, { candidate ->
                    candidate.eventType == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED &&
                        candidate.packageName?.toString() == "com.android.settings"
                }, 15_000)
                event.recycle()
                assertTrue("Settings did not accept $phrase", outcome.contains("system app controls"))
            } finally {
                restoreTestActivity()
            }
        }
    }

    @Test fun generalSettingsOpensRealAndroidSettingsOnThisEmulator() {
        var activityContext: Context? = null
        compose.setContent {
            val current = LocalContext.current
            SideEffect { activityContext = current }
        }
        compose.waitForIdle()
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val ui = instrumentation.uiAutomation
        var outcome = ""
        try {
            val event = ui.executeAndWaitForEvent({
                instrumentation.runOnMainSync {
                    outcome = LocalCommandExecutor.execute(requireNotNull(activityContext),
                        requireNotNull(LocalCommands.parse("device settings")))
                }
            }, { candidate ->
                candidate.eventType == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED &&
                    candidate.packageName?.toString() == "com.android.settings"
            }, 15_000)
            event.recycle()
            assertTrue(outcome.contains("system app controls"))
        } finally {
            ui.performGlobalAction(android.accessibilityservice.AccessibilityService.GLOBAL_ACTION_BACK)
        }
    }

    @Test fun permissionAndUnavailableFailuresGiveNoFalseSuccess() {
        content()
        compose.runOnIdle { failure = SecurityException("synthetic") }
        review("location settings")
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.onNodeWithText("The system did not allow this action.").performScrollTo().assertExists()
        compose.runOnIdle { failure = ActivityNotFoundException("synthetic") }
        review("timer 1 minute")
        compose.onNodeWithText("Confirm action").performScrollTo().performClick()
        compose.onNodeWithText("No compatible system app is available.").performScrollTo().assertExists()
        compose.runOnIdle { assertTrue(started.isEmpty()) }
    }
}
