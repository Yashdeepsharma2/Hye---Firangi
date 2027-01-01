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
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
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
    @Test fun repeatedConcurrentStopsCancelHooksOnceAndAttemptEveryServiceEvenOnFailure() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val mic = AtomicInteger(); val projection = AtomicInteger(); val overlay = AtomicInteger()
        val cancelled = AtomicInteger()
        val wrapper = object : ContextWrapper(context) {
            override fun stopService(intent: Intent): Boolean {
                when (intent.component?.className) {
                    MicSelfTestService::class.java.name -> { mic.incrementAndGet(); throw IllegalStateException("synthetic") }
                    ProjectionService::class.java.name -> projection.incrementAndGet()
                    OverlayService::class.java.name -> overlay.incrementAndGet()
                }
                return true
            }
        }
        val epoch = StopRegistry.global.snapshot()
        val id = StopRegistry.global.register(epoch) { cancelled.incrementAndGet() }
        assertTrue(id != null)
        OtpWindow.begin("com.example.trusted")
        val executor = Executors.newFixedThreadPool(8)
        val start = CountDownLatch(1)
        try {
            val tasks = (1..8).map {
                executor.submit { start.await(); EmergencyStop.trigger(wrapper) }
            }
            start.countDown()
            tasks.forEach { it.get(10, TimeUnit.SECONDS) }
            assertEquals(1, cancelled.get())
            assertEquals(8, mic.get())
            assertEquals(8, projection.get())
            assertEquals(8, overlay.get())
            assertEquals(OtpState.Idle, OtpWindow.state.value)
        } finally {
            start.countDown()
            executor.shutdownNow()
            assertTrue(executor.awaitTermination(5, TimeUnit.SECONDS))
            id?.let(StopRegistry.global::unregister)
            OtpWindow.cancel()
        }
    }
}
