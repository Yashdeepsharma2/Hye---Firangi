package com.firangi.agent.ui.math

import android.content.Context
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Tests production preflight guards only; never starts a real engine. */
@RunWith(AndroidJUnit4::class)
class MathSpeechPreflightTest {
    @get:Rule val compose = createComposeRule()
    private val priorPresence = ForegroundPresence.activityResumed
    @After fun cleanup() { ForegroundPresence.activityResumed = priorPresence }

    @Test fun invalidBackgroundAndStaleStopNeverStartSpeech() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        var status: MathSpeechStatus? = null
        compose.runOnIdle {
            val speech = MathSpeech(context) { status = it }
            ForegroundPresence.activityResumed = true
            speech.play("sensitive arbitrary text", false, "en", StopRegistry.global.snapshot())
            assertEquals(MathSpeechStatus.UNAVAILABLE, status)
            ForegroundPresence.activityResumed = false
            speech.play("4", false, "en", StopRegistry.global.snapshot())
            assertEquals(MathSpeechStatus.UNAVAILABLE, status)
            ForegroundPresence.activityResumed = true
            val stale = StopRegistry.global.snapshot()
            StopRegistry.global.stop()
            speech.play("4", false, "en", stale)
            assertEquals(MathSpeechStatus.STOPPED, status)
            speech.stop()
        }
    }
}
