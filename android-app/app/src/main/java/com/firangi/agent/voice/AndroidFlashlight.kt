package com.firangi.agent.voice

import android.content.Context
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.os.Handler
import android.os.Looper
import com.firangi.agent.core.safety.StopRegistry

/** Uses only Android torch mode; it never opens a camera or reads image frames. */
internal object AndroidFlashlight {
    fun create(context: Context): FlashlightControl {
        val app = context.applicationContext
        val handler = Handler(Looper.getMainLooper())
        val backend = object : FlashlightBackend {
            private fun manager(): CameraManager =
                app.getSystemService(Context.CAMERA_SERVICE) as? CameraManager
                    ?: throw IllegalStateException("Camera service unavailable")
            override fun rearFlashId(): String? {
                val service = manager()
                return service.cameraIdList.firstOrNull { id ->
                    val info = service.getCameraCharacteristics(id)
                    info.get(CameraCharacteristics.LENS_FACING) == CameraCharacteristics.LENS_FACING_BACK &&
                        info.get(CameraCharacteristics.FLASH_INFO_AVAILABLE) == true
                }
            }
            override fun setTorch(id: String, enabled: Boolean) = manager().setTorchMode(id, enabled)
        }
        val scheduler = object : FlashlightScheduler {
            override fun postDelayed(action: Runnable, delayMillis: Long) = handler.postDelayed(action, delayMillis)
            override fun remove(action: Runnable) { handler.removeCallbacks(action) }
        }
        return FlashlightSession(backend, scheduler, StopRegistry.global)
    }
}
