package com.firangi.agent.core.safety

import android.content.Context
import android.view.KeyEvent
import androidx.lifecycle.Lifecycle
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.MainActivity
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.atomic.AtomicInteger

/** Synthetic events directly delivered to our foreground activity; not global key testing. */
@RunWith(AndroidJUnit4::class)
class ForegroundShortcutTest {
    @Test fun optInTwoPressShortcutRequestsCooperativeStopAndPauseResetsGesture() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val preferences = context.getSharedPreferences(EmergencyStop.FILE, Context.MODE_PRIVATE)
        val original = preferences.getBoolean(EmergencyStop.VOLUME_ENABLED, false)
        val cancelled = AtomicInteger()
        val registration = StopRegistry.global.register(StopRegistry.global.snapshot()) { cancelled.incrementAndGet() }
        check(registration != null)
        fun press(activity: MainActivity) {
            activity.dispatchKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, KeyEvent.KEYCODE_VOLUME_DOWN))
            activity.dispatchKeyEvent(KeyEvent(KeyEvent.ACTION_UP, KeyEvent.KEYCODE_VOLUME_DOWN))
        }
        try {
            preferences.edit().putBoolean(EmergencyStop.VOLUME_ENABLED, false).commit()
            ActivityScenario.launch(MainActivity::class.java).use { scenario ->
                scenario.onActivity { press(it); press(it) }
                assertEquals(0, cancelled.get())
                preferences.edit().putBoolean(EmergencyStop.VOLUME_ENABLED, true).commit()
                scenario.onActivity { press(it) }
                scenario.moveToState(Lifecycle.State.CREATED)
                scenario.moveToState(Lifecycle.State.RESUMED)
                scenario.onActivity { press(it) }
                assertEquals(0, cancelled.get())
                scenario.onActivity { press(it) }
                assertEquals(1, cancelled.get())
            }
        } finally {
            StopRegistry.global.unregister(registration)
            preferences.edit().putBoolean(EmergencyStop.VOLUME_ENABLED, original).commit()
        }
    }
}
