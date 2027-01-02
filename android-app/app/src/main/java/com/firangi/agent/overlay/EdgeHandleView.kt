package com.firangi.agent.overlay

import android.content.Context
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.os.Handler
import android.os.Looper
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.accessibility.AccessibilityNodeInfo
import com.firangi.agent.R
import kotlin.math.abs

/** Draggable visual preview. Animation reflects only Firangi's own reported TTS playback. */
class EdgeHandleView(context: Context, private val onMove: (Int, Int) -> Unit,
                     private val onRelease: () -> Unit, private val onWake: () -> Unit,
                     private val onSwitchEdge: () -> Unit, private val onNudge: (Int) -> Unit) : View(context) {
    var side = EdgeSide.LEFT
    var windowX = 0
    var windowY = 0
    private val handler = Handler(Looper.getMainLooper())
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val mouthOpen = BitmapFactory.decodeResource(resources, R.drawable.firangi_genie_open)
    private val mouthClosed = BitmapFactory.decodeResource(resources, R.drawable.firangi_genie_closed)
    private var talking = false
    private var showOpen = false
    private val frame = object : Runnable {
        override fun run() {
            if (!talking || !isAttachedToWindow) return
            showOpen = !showOpen
            invalidate()
            handler.postDelayed(this, 220L)
        }
    }
    private var downRawX = 0f
    private var downRawY = 0f
    private var initialX = 0
    private var initialY = 0
    private var dragging = false
    private var cancelled = false
    private var slop = ViewConfiguration.get(context).scaledTouchSlop
    private var density = resources.displayMetrics.density

    init {
        contentDescription = "Firangi preview handle. Tap to open preview, drag to move; accessibility actions move it."
        minimumWidth = kotlin.math.ceil(48f * density).toInt()
        minimumHeight = kotlin.math.ceil(48f * density).toInt()
        isClickable = true
        isFocusable = true
        importantForAccessibility = IMPORTANT_FOR_ACCESSIBILITY_YES
    }
    fun refreshDisplayMetrics() {
        density = resources.displayMetrics.density
        minimumWidth = kotlin.math.ceil(48f * density).toInt()
        minimumHeight = kotlin.math.ceil(48f * density).toInt()
        slop = ViewConfiguration.get(context).scaledTouchSlop
        invalidate()
    }
    // Kept as a no-op for callers; the avatar does not tuck or dim after idle.
    fun restartIdle() { }
    fun setTalking(value: Boolean) {
        handler.removeCallbacks(frame)
        talking = value
        contentDescription = if (value) "Firangi preview handle, speech playing. Tap to open preview, drag to move; accessibility actions move it."
            else "Firangi preview handle. Tap to open preview, drag to move; accessibility actions move it."
        showOpen = false
        invalidate()
        if (value && isAttachedToWindow) handler.post(frame)
    }
    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val bitmap = if (talking && showOpen) mouthOpen else mouthClosed
        if (bitmap != null) {
            val size = minOf(width, height).toFloat()
            val left = (width - size) / 2f
            val top = (height - size) / 2f
            canvas.drawBitmap(bitmap, null, RectF(left, top, left + size, top + size), paint)
        }
    }
    override fun onTouchEvent(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                downRawX = event.rawX; downRawY = event.rawY
                initialX = windowX; initialY = windowY
                dragging = false; cancelled = false
                return true
            }
            MotionEvent.ACTION_POINTER_DOWN -> { cancelled = true; onRelease(); return true }
            MotionEvent.ACTION_MOVE -> {
                if (cancelled) return true
                val dx = event.rawX - downRawX; val dy = event.rawY - downRawY
                if (abs(dx) > slop || abs(dy) > slop) dragging = true
                if (dragging) onMove(initialX + dx.toInt(), initialY + dy.toInt())
                return true
            }
            MotionEvent.ACTION_UP -> {
                if (!cancelled) { if (dragging) onRelease() else performClick() }
                return true
            }
            MotionEvent.ACTION_CANCEL -> { onRelease(); return true }
        }
        return true
    }
    override fun performClick(): Boolean { super.performClick(); onWake(); return true }
    override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo) {
        super.onInitializeAccessibilityNodeInfo(info)
        info.isLongClickable = true
        info.isScrollable = true
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_LONG_CLICK, "Move to opposite edge"))
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD, "Move up"))
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD, "Move down"))
    }
    override fun performAccessibilityAction(action: Int, arguments: android.os.Bundle?): Boolean = when (action) {
        AccessibilityNodeInfo.ACTION_LONG_CLICK -> { onSwitchEdge(); true }
        AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD -> { onNudge(-1); true }
        AccessibilityNodeInfo.ACTION_SCROLL_FORWARD -> { onNudge(1); true }
        else -> super.performAccessibilityAction(action, arguments)
    }
    override fun onAttachedToWindow() {
        super.onAttachedToWindow()
        if (talking) { handler.removeCallbacks(frame); handler.post(frame) }
    }
    override fun onDetachedFromWindow() {
        handler.removeCallbacks(frame); talking = false; showOpen = false
        super.onDetachedFromWindow()
    }
}
