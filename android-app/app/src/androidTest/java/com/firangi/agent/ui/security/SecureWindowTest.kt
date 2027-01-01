package com.firangi.agent.ui.security

import android.graphics.Color
import android.os.SystemClock
import android.view.WindowManager
import android.widget.TextView
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.MainActivity
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic color only; tests this emulator's screenshot path, not every capture system. */
@RunWith(AndroidJUnit4::class)
class SecureWindowTest {
    @Test fun activityFlagBlocksSyntheticColorInScreenshotAndSurvivesRecreation() {
        val probe = Color.rgb(19, 225, 73)
        val automation = InstrumentationRegistry.getInstrumentation().uiAutomation
        fun isProbe(color: Int) = Color.red(color) < 50 && Color.green(color) > 180 && Color.blue(color) in 45..100
        fun centerIsProbe(): Boolean {
            automation.waitForIdle(1000, 10000)
            val bitmap = requireNotNull(automation.takeScreenshot())
            return try { isProbe(bitmap.getPixel(bitmap.width / 2, bitmap.height / 2)) }
            finally { bitmap.recycle() }
        }
        // Window flag updates and SurfaceFlinger screenshots are asynchronous.
        // Bound the wait and require a visible positive control; never turn a
        // timeout into a passing capture-protection assertion.
        fun awaitProbe(expected: Boolean): Boolean {
            val deadline = SystemClock.uptimeMillis() + 5000
            do {
                if (centerIsProbe() == expected) return true
                SystemClock.sleep(100)
            } while (SystemClock.uptimeMillis() < deadline)
            return false
        }
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            try {
                scenario.onActivity { activity ->
                    assertTrue(activity.window.attributes.flags and WindowManager.LayoutParams.FLAG_SECURE != 0)
                    activity.setContentView(TextView(activity).apply { setBackgroundColor(probe) })
                }
                assertFalse("Secure activity leaked synthetic probe into emulator screenshot", centerIsProbe())
                // Test-only negative control establishes the synthetic probe was
                // rendered and that this screenshot path can actually see it.
                scenario.onActivity { it.window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE) }
                assertTrue("Unprotected test control was not visible in screenshot", awaitProbe(true))
                scenario.onActivity { it.window.addFlags(WindowManager.LayoutParams.FLAG_SECURE) }
                assertTrue("Restored secure flag did not block probe", awaitProbe(false))
                scenario.recreate()
                scenario.onActivity { activity ->
                    assertTrue(activity.window.attributes.flags and WindowManager.LayoutParams.FLAG_SECURE != 0)
                }
            } finally {
                scenario.onActivity { it.window.addFlags(WindowManager.LayoutParams.FLAG_SECURE) }
            }
        }
    }
}
