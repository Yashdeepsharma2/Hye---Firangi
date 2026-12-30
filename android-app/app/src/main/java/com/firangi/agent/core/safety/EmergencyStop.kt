package com.firangi.agent.core.safety

import android.content.Context
import android.content.Intent
import com.firangi.agent.core.capture.ProjectionService
import com.firangi.agent.core.notifications.OtpWindow
import com.firangi.agent.overlay.OverlayService
import com.firangi.agent.voice.MicSelfTestService

/** Stops only existing local components; future voice/automation must explicitly integrate cancellation. */
object EmergencyStop {
    const val FILE = "safety_preferences"
    const val VOLUME_ENABLED = "foreground_volume_shortcut"
    fun trigger(context: Context) {
        try { StopRegistry.global.stop() } finally {
            try { OtpWindow.cancel() } finally {
                try { context.stopService(Intent(context, MicSelfTestService::class.java)) } catch (_: RuntimeException) { }
                try { context.stopService(Intent(context, ProjectionService::class.java)) } catch (_: RuntimeException) { }
                try { context.stopService(Intent(context, OverlayService::class.java)) } catch (_: RuntimeException) { }
            }
        }
    }
}
