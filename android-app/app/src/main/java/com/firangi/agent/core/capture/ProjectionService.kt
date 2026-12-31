package com.firangi.agent.core.capture

import android.app.Activity
import com.firangi.agent.ui.permissions.FeatureChannels
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.content.pm.PackageManager
import android.Manifest
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.util.DisplayMetrics
import android.view.WindowManager
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.core.app.ServiceCompat
import com.firangi.agent.MainActivity
import com.firangi.agent.overlay.OverlaySafety
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

object ProjectionStatus {
    internal val mutable = MutableStateFlow("Stopped")
    val state = mutable.asStateFlow()
}

/** Consent-bound session. The virtual display has no output surface: no frames are read or stored. */
class ProjectionService : Service() {
    private var projection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var callback: MediaProjection.Callback? = null
    private var failed = false
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private var startJob: Job? = null
    private var safetyToken: Long? = null
    private var teardownUncertain = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val command = intent ?: run { stopSelf(); return START_NOT_STICKY }
        when (command.action) {
            ACTION_STOP -> stopSelf()
            ACTION_PAUSE -> {
                if (projection == null) stopSelf() else {
                    closeProjection()
                    if (teardownUncertain) {
                        failed = true; ProjectionStatus.mutable.value = "Stop unconfirmed — restart app before retrying"; stopSelf()
                    } else {
                        ProjectionStatus.mutable.value = "Paused — new consent required to resume"
                        notifyStatus(paused = true)
                    }
                }
            }
            ACTION_START -> {
                @Suppress("DEPRECATION")
                val data = if (Build.VERSION.SDK_INT >= 33) command.getParcelableExtra(EXTRA_RESULT, Intent::class.java)
                           else command.getParcelableExtra<Intent>(EXTRA_RESULT)
                if (command.getIntExtra(EXTRA_CODE, Activity.RESULT_CANCELED) != Activity.RESULT_OK || data == null) {
                    stopSelf(); return START_NOT_STICKY
                }
                try {
                    failed = false
                    closeProjection()
                    check(safetyToken == null) { "Prior projection could not be closed" }
                    channel()
                    check(NotificationManagerCompat.from(this).areNotificationsEnabled() &&
                        (Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) &&
                        getSystemService(NotificationManager::class.java).getNotificationChannel(CHANNEL).importance != NotificationManager.IMPORTANCE_NONE)
                    val type = if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION else 0
                    ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(paused = false, starting = true), type)
                    safetyToken = OverlaySafety.blockAndHide(this)
                    ProjectionStatus.mutable.value = "Waiting for overlay removal"
                    startJob = scope.launch {
                        try {
                            OverlaySafety.awaitHidden()
                            val manager = getSystemService(MediaProjectionManager::class.java)
                            val session = manager.getMediaProjection(Activity.RESULT_OK, data) ?: error("Projection unavailable")
                            projection = session
                            val callback = object : MediaProjection.Callback() {
                                override fun onStop() {
                                    if (projection === session) { closeProjection(alreadyStopped = true); stopSelf() }
                                }
                                override fun onCapturedContentResize(width: Int, height: Int) {
                                    if (projection === session && width > 0 && height > 0) {
                                        try { virtualDisplay?.resize(width, height, resources.displayMetrics.densityDpi) }
                                        catch (_: Exception) { closeProjection(); stopSelf() }
                                    }
                                }
                            }
                            this@ProjectionService.callback = callback
                            session.registerCallback(callback, Handler(Looper.getMainLooper()))
                            @Suppress("DEPRECATION")
                            val metrics = DisplayMetrics().also { (getSystemService(WINDOW_SERVICE) as WindowManager).defaultDisplay.getRealMetrics(it) }
                            // A null surface intentionally produces no readable frame data.
                            virtualDisplay = session.createVirtualDisplay("Firangi consent session", metrics.widthPixels.coerceAtLeast(1),
                                metrics.heightPixels.coerceAtLeast(1), metrics.densityDpi.coerceAtLeast(1),
                                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, null, null, Handler(Looper.getMainLooper()))
                            check(virtualDisplay != null)
                            ProjectionStatus.mutable.value = "Active — no frames are collected"
                            notifyStatus(paused = false)
                        } catch (cancelled: CancellationException) { throw cancelled }
                        catch (_: Exception) {
                            failed = true; closeProjection()
                            ProjectionStatus.mutable.value = "Unavailable — overlay removal or projection failed"
                            stopSelf()
                        }
                    }
                } catch (_: Exception) {
                    failed = true; closeProjection(); ProjectionStatus.mutable.value = "Unavailable — check notifications and request consent again"; stopSelf()
                }
            }
            else -> stopSelf()
        }
        return START_NOT_STICKY
    }

    private fun channel() {
        getSystemService(NotificationManager::class.java).createNotificationChannel(
            NotificationChannel(CHANNEL, "Screen consent session", NotificationManager.IMPORTANCE_LOW))
    }
    private fun action(action: String, id: Int): PendingIntent = PendingIntent.getService(
        this, id, Intent(this, ProjectionService::class.java).setAction(action),
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
    private fun notification(paused: Boolean, starting: Boolean = false) = NotificationCompat.Builder(this, CHANNEL)
        .setSmallIcon(android.R.drawable.ic_menu_camera)
        .setContentTitle(if (paused) "Screen session paused" else if (starting) "Screen session starting" else "Screen session active")
        .setContentText(if (paused) "Open Firangi to request consent again." else if (starting) "Waiting for overlay removal. Stop anytime." else "No frames are collected. Pause or stop anytime.")
        .setOngoing(true).setOnlyAlertOnce(true)
        .setContentIntent(PendingIntent.getActivity(this, 3, Intent(this, MainActivity::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE))
        .apply { if (!paused) addAction(0, "Pause", action(ACTION_PAUSE, 1)) }
        .addAction(0, "Stop", action(ACTION_STOP, 2)).build()
    private fun notifyStatus(paused: Boolean) {
        getSystemService(NotificationManager::class.java).notify(NOTIFICATION_ID, notification(paused))
    }
    private fun closeProjection(alreadyStopped: Boolean = false) {
        startJob?.cancel(); startJob = null
        val old = projection
        projection = null
        var closed = true
        try { virtualDisplay?.release() } catch (_: Exception) { closed = false }
        virtualDisplay = null
        callback?.let { cb -> try { old?.unregisterCallback(cb) } catch (_: Exception) { } }
        callback = null
        if (!alreadyStopped) try { old?.stop() } catch (_: Exception) { closed = false }
        // If teardown cannot be verified, keep the blocker rather than expose an overlay.
        if (!closed) teardownUncertain = true
        if (!teardownUncertain) { safetyToken?.let { OverlaySafety.release(it) }; safetyToken = null }
    }
    override fun onDestroy() {
        closeProjection()
        scope.cancel()
        if (teardownUncertain) { failed = true; ProjectionStatus.mutable.value = "Stop unconfirmed — restart app before retrying" }
        else if (!failed) ProjectionStatus.mutable.value = "Stopped"
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        super.onDestroy()
    }

    companion object {
        const val ACTION_START = "com.firangi.agent.projection.START"
        private const val ACTION_PAUSE = "com.firangi.agent.projection.PAUSE"
        private const val ACTION_STOP = "com.firangi.agent.projection.STOP"
        const val EXTRA_RESULT = "projection_result"
        const val EXTRA_CODE = "projection_code"
        private const val CHANNEL = FeatureChannels.PROJECTION
        private const val NOTIFICATION_ID = 151
    }
}
