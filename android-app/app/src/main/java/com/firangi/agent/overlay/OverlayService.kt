package com.firangi.agent.overlay

import android.app.Service
import android.content.Intent
import android.content.res.Configuration
import android.graphics.Color
import android.widget.TextView
import com.firangi.agent.MainActivity
import com.firangi.agent.voice.TalkingIndicator
import com.firangi.agent.core.safety.EmergencyStop
import android.graphics.PixelFormat
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.util.DisplayMetrics
import android.view.Gravity
import android.view.WindowManager
import androidx.compose.runtime.getValue
import androidx.compose.runtime.collectAsState
import androidx.compose.ui.platform.ComposeView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.ViewModelStore
import androidx.lifecycle.ViewModelStoreOwner
import androidx.lifecycle.setViewTreeLifecycleOwner
import androidx.lifecycle.setViewTreeViewModelStoreOwner
import androidx.savedstate.SavedStateRegistry
import androidx.savedstate.SavedStateRegistryController
import androidx.savedstate.SavedStateRegistryOwner
import androidx.savedstate.setViewTreeSavedStateRegistryOwner
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

object OverlayStatus {
    internal val mutable = MutableStateFlow("Stopped")
    val state = mutable.asStateFlow()
}

/** Explicit, short-lived visual preview. It does not start microphone, voice or automation. */
class OverlayService : Service(), LifecycleOwner, SavedStateRegistryOwner, ViewModelStoreOwner {
    private val registry = LifecycleRegistry(this)
    private val savedState = SavedStateRegistryController.create(this)
    override val lifecycle: Lifecycle get() = registry
    override val savedStateRegistry: SavedStateRegistry get() = savedState.savedStateRegistry
    override val viewModelStore = ViewModelStore()
    private val handler = Handler(Looper.getMainLooper())
    private val timeout = Runnable { stopSelf() }
    // A user may revoke the overlay permission while the dashboard is not
    // visible. Stop rather than waiting for a drag, resume, or the timeout.
    private val permissionWatch = object : Runnable {
        override fun run() {
            if (!Settings.canDrawOverlays(this@OverlayService)) {
                fail("Overlay permission unavailable")
            } else {
                handler.postDelayed(this, 1_000L)
            }
        }
    }
    private var talkingListener: ((Boolean) -> Unit)? = null
    private var overlay: EdgeHandleView? = null
    private var params: WindowManager.LayoutParams? = null
    private var panel: ComposeView? = null
    private var panelParams: WindowManager.LayoutParams? = null
    private var emergency: TextView? = null
    private var emergencyParams: WindowManager.LayoutParams? = null
    private var registered = false
    private val language = MutableStateFlow(PreviewLanguage.ENGLISH)
    private val feedback by lazy { FeedbackPlayer(this) }
    private var failure: String? = null
    private val avatar = MutableStateFlow(AvatarState.SLEEPING)
    private val windows by lazy { getSystemService(WINDOW_SERVICE) as WindowManager }
    private val glow by lazy { GlowBorder(this, windows) }
    private val preferences by lazy { getSharedPreferences("edge_preview", MODE_PRIVATE) }
    private fun dp(value: Int) = kotlin.math.ceil(value * resources.displayMetrics.density.toDouble()).toInt().coerceAtLeast(1)
    private fun orientationKey() = if (resources.configuration.orientation == Configuration.ORIENTATION_LANDSCAPE) "landscape" else "portrait"

    override fun onCreate() {
        super.onCreate()
        savedState.performAttach()
        savedState.performRestore(null)
        registry.handleLifecycleEvent(Lifecycle.Event.ON_CREATE)
        registered = OverlaySafety.attach()
        if (!registered) stopSelf()
    }
    override fun onBind(intent: Intent?): IBinder? = null
    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (!registered || !OverlaySafety.mayShow()) { stopSelf(); return START_NOT_STICKY }
        if (!Settings.canDrawOverlays(this)) { fail("Overlay permission unavailable"); return START_NOT_STICKY }
        if (overlay != null) return START_NOT_STICKY
        try {
            val view = EdgeHandleView(this, onMove = ::move, onRelease = ::savePosition,
                onWake = ::manualWakePreview, onSwitchEdge = ::switchEdge, onNudge = ::nudge)
            val layout = WindowManager.LayoutParams(dp(84), dp(84), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
                PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP or Gravity.LEFT }
            registry.handleLifecycleEvent(Lifecycle.Event.ON_START)
            registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME)
            windows.addView(view, layout)
            overlay = view; params = layout
            val listener: (Boolean) -> Unit = { talking ->
                handler.post { if (overlay === view && talkingListener != null) view.setTalking(talking) }
            }
            talkingListener = listener
            TalkingIndicator.subscribe(listener)
            addEmergencyStop()
            restorePosition()
            view.restartIdle()
            OverlayStatus.mutable.value = "Floating avatar preview active (up to 2 minutes)"
            handler.postDelayed(timeout, 120_000L)
            handler.postDelayed(permissionWatch, 1_000L)
        } catch (_: Exception) { fail("Overlay unavailable") }
        return START_NOT_STICKY
    }

    @Suppress("DEPRECATION")
    private fun dimensions(): Pair<Int, Int> {
        val metrics = DisplayMetrics()
        windows.defaultDisplay.getMetrics(metrics)
        return metrics.widthPixels.coerceAtLeast(1) to metrics.heightPixels.coerceAtLeast(1)
    }
    private fun restorePosition() {
        val layout = params ?: return
        val (width, height) = dimensions()
        val key = orientationKey()
        val side = try { EdgeSide.valueOf(preferences.getString("${key}_side", "RIGHT") ?: "RIGHT") }
                   catch (_: Exception) { EdgeSide.RIGHT }
        val fraction = try { preferences.getFloat("${key}_y", 0.5f) } catch (_: Exception) { 0.5f }
        // Older edge-only installations retain their chosen side until first free drag.
        val defaultX = if (side == EdgeSide.LEFT) 0f else 1f
        val xFraction = try { preferences.getFloat("${key}_x", defaultX) } catch (_: Exception) { defaultX }
        move(EdgeGeometry.fromXFraction(xFraction, width, layout.width), EdgeGeometry.fromFraction(fraction, height, layout.height, dp(32)))
    }
    private fun move(x: Int, y: Int) {
        if (!OverlaySafety.mayShow()) { stopSelf(); return }
        val view = overlay ?: return
        val layout = params ?: return
        if (!Settings.canDrawOverlays(this)) { fail("Overlay permission unavailable"); return }
        val (width, height) = dimensions()
        layout.x = x.coerceIn(0, (width - layout.width).coerceAtLeast(0))
        layout.y = EdgeGeometry.clampY(y, height, layout.height, dp(32))
        view.windowX = layout.x; view.windowY = layout.y
        view.side = EdgeGeometry.nearestSide(layout.x, width, layout.width)
        try { windows.updateViewLayout(view, layout); positionEmergency(); positionPanel() }
        catch (_: Exception) { fail("Overlay unavailable") }
    }
    private fun savePosition() {
        val layout = params ?: return
        val (width, height) = dimensions()
        val key = orientationKey()
        val side = EdgeGeometry.nearestSide(layout.x, width, layout.width)
        try {
            preferences.edit().putString("${key}_side", side.name)
                .putFloat("${key}_x", EdgeGeometry.xFraction(layout.x, width, layout.width))
                .putFloat("${key}_y", EdgeGeometry.fraction(layout.y, height, layout.height, dp(32))).apply()
        } catch (_: Exception) { OverlayStatus.mutable.value = "Avatar preview active; position was not saved" }
    }
    private fun switchEdge() {
        val layout = params ?: return
        val (width, _) = dimensions()
        val side = EdgeGeometry.nearestSide(layout.x, width, layout.width)
        move(EdgeGeometry.x(if (side == EdgeSide.LEFT) EdgeSide.RIGHT else EdgeSide.LEFT, width, layout.width), layout.y)
        savePosition()
    }
    private fun nudge(direction: Int) { val layout = params ?: return; move(layout.x, layout.y + direction * dp(48)); savePosition() }

    private fun manualWakePreview() {
        if (!OverlaySafety.mayShow()) { stopSelf(); return }
        // Visual event only: no listening, permissions, assistant or backend calls are started.
        setAvatar(AvatarState.LISTENING)
        feedback.play(FeedbackEvent.WAKE, overlay)
        if (panel != null) return
        try {
            val view = ComposeView(this).apply {
                setViewTreeLifecycleOwner(this@OverlayService)
                setViewTreeSavedStateRegistryOwner(this@OverlayService)
                setViewTreeViewModelStoreOwner(this@OverlayService)
                setContent {
                    val state by avatar.collectAsState()
                    val previewLanguage by language.collectAsState()
                    AvatarPreview(state, previewLanguage, onLanguage = { language.value = language.value.next() },
                        onNext = { advancePreview() }, onSleep = { setAvatar(AvatarState.SLEEPING) },
                        onDismiss = { closePanel() }, onOpenApp = ::openApp,
                        onStop = { EmergencyStop.trigger(this@OverlayService) })
                }
            }
            val layout = WindowManager.LayoutParams(dp(256), WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
                PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP or Gravity.LEFT }
            windows.addView(view, layout)
            panel = view; panelParams = layout
            positionPanel()
            view.post { if (panel === view) positionPanel() }
        } catch (_: Exception) { closePanel() }
    }
    private fun positionPanel() {
        val view = panel ?: return
        val layout = panelParams ?: return
        val handle = params ?: return
        val (width, height) = dimensions()
        val reserved = maxOf(handle.width, dp(64))
        layout.width = dp(256).coerceAtMost((width - reserved).coerceAtLeast(1))
        layout.height = dp(260).coerceAtMost((height - dp(32)).coerceAtLeast(1))
        val right = handle.x + handle.width
        layout.x = (if (right + layout.width <= width) right else handle.x - layout.width)
            .coerceIn(0, (width - layout.width).coerceAtLeast(0))
        layout.y = handle.y.coerceIn(0, (height - layout.height).coerceAtLeast(0))
        try { windows.updateViewLayout(view, layout) } catch (_: Exception) { closePanel() }
    }
    private fun setAvatar(state: AvatarState) {
        if (state != AvatarState.SLEEPING && !OverlaySafety.mayShow()) { stopSelf(); return }
        avatar.value = state
        val (width, height) = dimensions()
        glow.show(state, width, height)
    }
    private fun advancePreview() {
        val next = avatar.value.nextPreview()
        setAvatar(next)
        when (next) {
            AvatarState.DONE -> feedback.play(FeedbackEvent.DONE, overlay)
            AvatarState.CONFIRM -> feedback.play(FeedbackEvent.CONFIRM, overlay)
            AvatarState.ERROR -> feedback.play(FeedbackEvent.ERROR, overlay)
            else -> Unit
        }
    }
    private fun openApp() {
        try {
            startActivity(Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP))
            stopSelf()
        } catch (_: RuntimeException) { OverlayStatus.mutable.value = "Open Firangi from the launcher" }
    }
    private fun addEmergencyStop() {
        val button = TextView(this).apply {
            text = "STOP"; textSize = 14f; gravity = Gravity.CENTER
            setTextColor(Color.WHITE); setBackgroundColor(Color.rgb(166, 30, 45))
            contentDescription = "Emergency stop preview, projection and OTP task"
            setOnClickListener { EmergencyStop.trigger(this@OverlayService) }
        }
        val layout = WindowManager.LayoutParams(dp(64), dp(48), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP or Gravity.LEFT }
        windows.addView(button, layout)
        emergency = button; emergencyParams = layout
    }
    private fun positionEmergency() {
        val button = emergency ?: return
        val stop = emergencyParams ?: return
        val handle = params ?: return
        val (width, height) = dimensions()
        stop.width = dp(64).coerceAtMost(width); stop.height = dp(48).coerceAtMost(height)
        stop.x = handle.x.coerceIn(0, (width - stop.width).coerceAtLeast(0))
        val below = handle.y + handle.height
        stop.y = if (below + stop.height <= height) below else (handle.y - stop.height).coerceAtLeast(0)
        windows.updateViewLayout(button, stop)
    }
    private fun removeWindow(view: android.view.View?): Boolean {
        if (view == null) return true
        return try {
            windows.removeViewImmediate(view)
            !view.isAttachedToWindow && view.parent == null
        } catch (_: Exception) { false }
    }
    private fun closePanel(): Boolean {
        val view = panel
        val removed = removeWindow(view)
        if (removed) {
            panel = null; panelParams = null
            view?.disposeComposition()
        }
        setAvatar(AvatarState.SLEEPING)
        return removed
    }
    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        val layout = params ?: return
        if (!OverlaySafety.mayShow()) { stopSelf(); return }
        if (!Settings.canDrawOverlays(this)) { fail("Overlay permission unavailable"); return }
        layout.width = dp(84); layout.height = dp(84)
        overlay?.refreshDisplayMetrics()
        try {
            restorePosition()
            val (width, height) = dimensions()
            glow.show(avatar.value, width, height)
            positionEmergency()
            positionPanel()
        } catch (_: Exception) { fail("Overlay unavailable") }
    }
    private fun fail(message: String) { failure = message; OverlayStatus.mutable.value = message; stopSelf() }
    override fun onTaskRemoved(rootIntent: Intent?) { stopSelf(); super.onTaskRemoved(rootIntent) }
    override fun onDestroy() {
        handler.removeCallbacks(timeout)
        handler.removeCallbacks(permissionWatch)
        talkingListener?.let { TalkingIndicator.unsubscribe(it) }; talkingListener = null
        val panelRemoved = try { closePanel() } catch (_: Exception) { false }
        val glowRemoved = try { glow.close() } catch (_: Exception) { false }
        val stopRemoved = removeWindow(emergency)
        val handleRemoved = removeWindow(overlay)
        if (stopRemoved) { emergency = null; emergencyParams = null }
        if (handleRemoved) { overlay = null; params = null }
        feedback.close()
        // A failed removal is deliberately never acknowledged as safe for capture/action.
        if (registered && panelRemoved && glowRemoved && stopRemoved && handleRemoved) OverlaySafety.detachAfterVerifiedRemoval()
        if (registry.currentState.isAtLeast(Lifecycle.State.RESUMED)) registry.handleLifecycleEvent(Lifecycle.Event.ON_PAUSE)
        if (registry.currentState.isAtLeast(Lifecycle.State.STARTED)) registry.handleLifecycleEvent(Lifecycle.Event.ON_STOP)
        registry.handleLifecycleEvent(Lifecycle.Event.ON_DESTROY)
        viewModelStore.clear()
        OverlayStatus.mutable.value = failure ?: "Stopped"
        super.onDestroy()
    }
}
