package com.firangi.agent.voice

import android.Manifest
import com.firangi.agent.ui.permissions.FeatureChannels
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import com.firangi.agent.MainActivity
import com.firangi.agent.core.safety.StopRegistry
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

object MicTestStatus {
    internal val mutable = MutableStateFlow("Not running")
    val state = mutable.asStateFlow()
}

/** User-initiated, at-most-10-second microphone self-test; not a wake listener. */
class MicSelfTestService : Service() {
    private val lock = Any()
    private val handler = Handler(Looper.getMainLooper())
    @Volatile private var running = false
    private var started = false // Never restart work in this service instance after stop.
    private var recorder: AudioRecord? = null
    private var registration: Long? = null
    private val expiry = Runnable { finish("Test complete. Microphone stopping.") }
    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) { finish("Test stopped."); stopSelf(); return START_NOT_STICKY }
        if (intent?.action != ACTION_START) { stopSelf(); return START_NOT_STICKY }
        if (started) return START_NOT_STICKY
        started = true
        val epoch = intent.getLongExtra(EXTRA_STOP_EPOCH, -1)
        if (epoch < 0 || Build.VERSION.SDK_INT < 29 || !ForegroundPresence.activityResumed ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED ||
            !NotificationManagerCompat.from(this).areNotificationsEnabled() ||
            (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)) {
            MicTestStatus.mutable.value = "Unavailable: app must be visible with microphone and notifications allowed (Android 10+)."
            stopSelf(); return START_NOT_STICKY
        }
        synchronized(lock) { running = true }
        val id = StopRegistry.global.register(epoch) { finish("Test stopped.") }
        if (id == null) { finish("Test stopped."); return START_NOT_STICKY }
        registration = id
        if (!running) { StopRegistry.global.unregister(id); registration = null; stopSelf(); return START_NOT_STICKY }
        try {
            val manager = getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(NotificationChannel(CHANNEL, "Microphone self-test", NotificationManager.IMPORTANCE_LOW))
            check(manager.getNotificationChannel(CHANNEL).importance != NotificationManager.IMPORTANCE_NONE)
            val pendingStop = PendingIntent.getService(this, 1, Intent(this, MicSelfTestService::class.java).setAction(ACTION_STOP),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            val pendingApp = PendingIntent.getActivity(this, 2, Intent(this, MainActivity::class.java),
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
            val notification = NotificationCompat.Builder(this, CHANNEL).setSmallIcon(android.R.drawable.ic_btn_speak_now)
                .setContentTitle("Microphone self-test")
                .setContentText("Up to 10 seconds. Local test only; tap Stop anytime.")
                .setContentIntent(pendingApp).setOngoing(true).setOnlyAlertOnce(true).addAction(0, "Stop", pendingStop).build()
            ServiceCompat.startForeground(this, NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            if (!running || !ForegroundPresence.activityResumed) { finish("Test stopped before microphone start."); return START_NOT_STICKY }
            synchronized(lock) {
                if (!running) return START_NOT_STICKY
                MicTestStatus.mutable.value = "Starting local microphone test…"
            }
            val started = SystemClock.elapsedRealtime()
            handler.postDelayed(expiry, 10_000L)
            Thread({ runTest(started) }, "firangi-mic-test").start()
        } catch (_: Exception) { finish("Microphone test unavailable.") }
        return START_NOT_STICKY
    }

    @Suppress("DEPRECATION")
    private fun runTest(started: Long) {
        val frame = ShortArray(320) // 20 ms at 16 kHz
        val ring = PcmRingBuffer(4_000) // at most 250 ms of local PCM
        var local: AudioRecord? = null
        try {
            val audio = getSystemService(AudioManager::class.java)
            if (audio.mode == AudioManager.MODE_IN_CALL || audio.mode == AudioManager.MODE_IN_COMMUNICATION || audio.isMicrophoneMute)
                error("Microphone unavailable")
            val min = AudioRecord.getMinBufferSize(16_000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
            check(min in 1..1_048_576)
            local = AudioRecord(MediaRecorder.AudioSource.MIC, 16_000, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT, maxOf(min, 1280))
            check(local.state == AudioRecord.STATE_INITIALIZED)
            synchronized(lock) {
                if (!running || !ForegroundPresence.activityResumed) {
                    finish("Test stopped before microphone start.")
                    return
                }
                recorder = local
                local.startRecording()
                check(local.recordingState == AudioRecord.RECORDSTATE_RECORDING)
            }
            val endpoint = EnergyEndpoint(started)
            var nextPermissionCheck = started
            while (running) {
                val now = SystemClock.elapsedRealtime()
                if (now - started >= 10_000L) { finish("Test complete. Microphone stopping."); break }
                if (now >= nextPermissionCheck) {
                    nextPermissionCheck = now + 200L
                    val channel = getSystemService(NotificationManager::class.java).getNotificationChannel(CHANNEL)
                    if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED ||
                        !NotificationManagerCompat.from(this).areNotificationsEnabled() || channel == null || channel.importance == NotificationManager.IMPORTANCE_NONE ||
                        (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)) {
                        finish("Test stopped: microphone or notification access unavailable."); break
                    }
                }
                if (audio.mode == AudioManager.MODE_IN_CALL || audio.mode == AudioManager.MODE_IN_COMMUNICATION || audio.isMicrophoneMute) {
                    finish("Test stopped: audio interruption or microphone muted. Restart manually."); break
                }
                val configs = audio.activeRecordingConfigurations
                val own = configs.firstOrNull { it.clientAudioSessionId == local.audioSessionId }
                if (own?.isClientSilenced == true || configs.any { it.clientAudioSessionId != local.audioSessionId && !it.isClientSilenced } ||
                    (own == null && now - started > 1_500L)) {
                    finish("Test stopped: microphone unavailable or another recording detected. Restart manually."); break
                }
                val count = local.read(frame, 0, frame.size, AudioRecord.READ_NON_BLOCKING)
                if (!running) break
                if (count < 0) { finish("Microphone test unavailable."); break }
                if (count == 0) { Thread.sleep(10); continue }
                ring.write(frame, count)
                val event = endpoint.accept(frame, count, SystemClock.elapsedRealtime())
                val message = when (event) {
                    EnergyEvent.WAITING -> "Local test: waiting for sound."
                    EnergyEvent.SOUND -> "Local test: sound energy detected (not speech recognition)."
                    EnergyEvent.END -> "Local test: sound followed by silence."
                    EnergyEvent.TIMEOUT -> "Local test: no sustained sound detected."
                    EnergyEvent.MAX_DURATION -> "Local test: sustained sound limit reached."
                }
                synchronized(lock) { if (running) MicTestStatus.mutable.value = message }
            }
        } catch (_: Exception) { if (running) finish("Microphone test unavailable or interrupted.") }
        finally {
            frame.fill(0); ring.clear()
            synchronized(lock) {
                if (recorder === local) recorder = null
                try { local?.stop() } catch (_: Exception) { }
                try { local?.release() } catch (_: Exception) { }
            }
            if (running) finish("Test ended.")
        }
    }
    private fun finish(message: String) {
        synchronized(lock) {
            if (!running) return
            running = false
            MicTestStatus.mutable.value = message
            // Nonblocking reads allow the worker to stop and release the recorder in its finally block.
        }
        handler.removeCallbacks(expiry)
        stopSelf()
    }
    override fun onDestroy() {
        finish("Test stopped.")
        registration?.let { StopRegistry.global.unregister(it) }; registration = null
        handler.removeCallbacks(expiry)
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }
    companion object {
        const val ACTION_START = "com.firangi.agent.mic.TEST_START"
        private const val ACTION_STOP = "com.firangi.agent.mic.TEST_STOP"
        const val EXTRA_STOP_EPOCH = "stop_epoch"
        private const val CHANNEL = FeatureChannels.MICROPHONE
        private const val NOTIFICATION_ID = 152
    }
}
