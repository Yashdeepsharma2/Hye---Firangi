package com.firangi.agent.overlay

import android.content.Context
import android.content.ContextWrapper
import android.content.SharedPreferences
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.After
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

/** Synthetic preferences; this does not establish audible or physical haptic output. */
@RunWith(AndroidJUnit4::class)
class FeedbackPreferencesTest {
    private val base = ApplicationProvider.getApplicationContext<Context>()
    private val name = "feedback_test_" + UUID.randomUUID()
    private val context = object : ContextWrapper(base) {
        override fun getSharedPreferences(name: String, mode: Int): SharedPreferences =
            super.getSharedPreferences(this@FeedbackPreferencesTest.name, mode)
    }
    @After fun cleanup() { base.deleteSharedPreferences(name) }

    @Test fun soundAndHapticsAreIndependentAndOptInEvenForLegacyPreference() {
        val prefs = context.getSharedPreferences(FeedbackPlayer.FILE, Context.MODE_PRIVATE)
        prefs.edit().putBoolean("muted", false).commit()
        assertFalse(FeedbackPlayer.soundEnabled(context))
        assertFalse(FeedbackPlayer.hapticEnabled(context))
        FeedbackPlayer.setSoundEnabled(context, true)
        assertTrue(FeedbackPlayer.soundEnabled(context))
        assertFalse(FeedbackPlayer.hapticEnabled(context))
        FeedbackPlayer.setHapticEnabled(context, true)
        assertTrue(FeedbackPlayer.soundEnabled(context))
        assertTrue(FeedbackPlayer.hapticEnabled(context))
        FeedbackPlayer.setSoundEnabled(context, false)
        assertFalse(FeedbackPlayer.soundEnabled(context))
        assertTrue(FeedbackPlayer.hapticEnabled(context))
        FeedbackPlayer.setHapticEnabled(context, false)
        assertFalse(FeedbackPlayer.soundEnabled(context))
        assertFalse(FeedbackPlayer.hapticEnabled(context))
    }
}
