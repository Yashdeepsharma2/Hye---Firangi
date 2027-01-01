package com.firangi.agent.overlay

import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.os.Handler
import android.os.Looper
import android.view.MotionEvent
import android.view.View
import android.view.ViewConfiguration
import android.view.accessibility.AccessibilityNodeInfo
import kotlin.math.abs

/** 48dp-wide touch window with a slim visual pill; movement is controlled by the service. */
class EdgeHandleView(context: Context, private val onMove: (Int, Int) -> Unit,
                     private val onRelease: () -> Unit, private val onWake: () -> Unit,
                     private val onSwitchEdge: () -> Unit, private val onNudge: (Int) -> Unit) : View(context) {
    var side = EdgeSide.LEFT
        set(value) { field = value; invalidate() }
    var windowX = 0
    var windowY = 0
    private val handler = Handler(Looper.getMainLooper())
    private val tuck = Runnable { animateTuck(true) }
    private var tuckAmount = 0f
    private var animator: ValueAnimator? = null
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    private var downRawX = 0f
    private var downRawY = 0f
    private var initialX = 0
    private var initialY = 0
    private var dragging = false
    private var cancelled = false
    private var slop = ViewConfiguration.get(context).scaledTouchSlop
    private var density = resources.displayMetrics.density

    init {
        contentDescription = "Firangi preview handle. Tap for manual wake preview, drag to move; accessibility actions move it."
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
    fun restartIdle() { handler.removeCallbacks(tuck); animateTuck(false); handler.postDelayed(tuck, 5_000L) }
    private fun animateTuck(idle: Boolean) {
        animator?.cancel()
        animator = ValueAnimator.ofFloat(tuckAmount, if (idle) 1f else 0f).apply {
            duration = 350
            addUpdateListener { tuckAmount = it.animatedValue as Float; invalidate() }
            start()
        }
    }
    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val visualWidth = 10f * density
        val tuckedVisible = 4f * density
        val shift = (visualWidth - tuckedVisible) * tuckAmount
        val left = if (side == EdgeSide.LEFT) -shift else width - visualWidth + shift
        val top = (height - 56f * density).coerceAtLeast(0f) / 2f
        val bottom = height - top
        paint.color = Color.rgb(98, 213, 255)
        paint.alpha = (230 - 125 * tuckAmount).toInt().coerceIn(0, 255)
        canvas.drawRoundRect(RectF(left, top, left + visualWidth, bottom), visualWidth / 2, visualWidth / 2, paint)
    }
    override fun onTouchEvent(event: MotionEvent): Boolean {
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                restartIdle(); handler.removeCallbacks(tuck)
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
                restartIdle(); return true
            }
            MotionEvent.ACTION_CANCEL -> { onRelease(); restartIdle(); return true }
        }
        return true
    }
    override fun performClick(): Boolean { super.performClick(); restartIdle(); onWake(); return true }
    override fun onInitializeAccessibilityNodeInfo(info: AccessibilityNodeInfo) {
        super.onInitializeAccessibilityNodeInfo(info)
        info.isLongClickable = true
        info.isScrollable = true
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_LONG_CLICK, "Move to opposite edge"))
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD, "Move up"))
        info.addAction(AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD, "Move down"))
    }
    override fun performAccessibilityAction(action: Int, arguments: android.os.Bundle?): Boolean = when (action) {
        AccessibilityNodeInfo.ACTION_LONG_CLICK -> { onSwitchEdge(); restartIdle(); true }
        AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD -> { onNudge(-1); restartIdle(); true }
        AccessibilityNodeInfo.ACTION_SCROLL_FORWARD -> { onNudge(1); restartIdle(); true }
        else -> super.performAccessibilityAction(action, arguments)
    }
    override fun onDetachedFromWindow() {
        handler.removeCallbacks(tuck); animator?.cancel(); animator = null
        super.onDetachedFromWindow()
    }
}
