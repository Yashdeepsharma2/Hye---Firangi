package com.firangi.agent.core.safety

import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.capture.ProjectionService
import com.firangi.agent.core.notifications.OtpState
import com.firangi.agent.core.notifications.OtpWindow
import com.firangi.agent.overlay.OverlayService
import com.firangi.agent.voice.MicSelfTestService
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class EmergencyStopTest {
    @Test fun clearsOtpAndRequestsBothServiceStops() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val stopped = mutableSetOf<String>()
        val wrapper = object : ContextWrapper(context) {
            override fun stopService(intent: Intent): Boolean {
                intent.component?.className?.let { stopped.add(it) }
                return true
            }
        }
        OtpWindow.begin("com.example.trusted")
        EmergencyStop.trigger(wrapper)
        assertEquals(OtpState.Idle, OtpWindow.state.value)
        assertTrue(stopped.contains(MicSelfTestService::class.java.name))
        assertTrue(stopped.contains(ProjectionService::class.java.name))
        assertTrue(stopped.contains(OverlayService::class.java.name))
    }
}
