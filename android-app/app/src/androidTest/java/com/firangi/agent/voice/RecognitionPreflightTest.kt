package com.firangi.agent.voice

import android.Manifest
import android.content.Context
import android.content.ContextWrapper
import android.content.pm.PackageManager
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Production recognition preflight with denied permission; never starts a provider or mic. */
@RunWith(AndroidJUnit4::class)
class RecognitionPreflightTest {
    @get:Rule val compose = createComposeRule()
    private val previousPresence = ForegroundPresence.activityResumed
    @After fun cleanup() { ForegroundPresence.activityResumed = previousPresence }

    @Test fun realEmulatorMicrophoneDenialFailsBeforeRecognition() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        assertEquals(PackageManager.PERMISSION_DENIED, context.checkSelfPermission(Manifest.permission.RECORD_AUDIO))
        var message = ""
        var text: String? = "synthetic initial value"
        compose.runOnIdle {
            ForegroundPresence.activityResumed = true
            val recognition = OnDeviceSpeechPreview(context) { status, transcript -> message = status; text = transcript }
            recognition.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
            assertTrue(message.contains("microphone permission"))
            assertNull(text)
            recognition.cancel()
        }
    }

    @Test fun deniedMicrophonePermissionFailsBeforeAnyRecognizerStarts() {
        val base = ApplicationProvider.getApplicationContext<Context>()
        val denied = object : ContextWrapper(base) {
            override fun getApplicationContext(): Context = this
            override fun checkSelfPermission(permission: String): Int = PackageManager.PERMISSION_DENIED
        }
        var message = ""
        var transcript: String? = "synthetic initial value"
        compose.runOnIdle {
            ForegroundPresence.activityResumed = true
            val recognition = OnDeviceSpeechPreview(denied) { status, text -> message = status; transcript = text }
            recognition.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
            assertTrue(message.contains("microphone permission"))
            assertNull(transcript)
            recognition.cancel()
        }
    }
}
