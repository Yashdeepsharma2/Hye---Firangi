package com.firangi.agent.overlay

import android.animation.ValueAnimator
import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.Shader
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.view.animation.LinearInterpolator
import kotlin.math.max

/** Four thin, non-touchable windows avoid covering the whole display. Platform touch policy still applies. */
class GlowBorder(private val context: Context, private val windows: WindowManager) {
    private val views = mutableListOf<GlowView>()
    private var animator: ValueAnimator? = null
    private var current = AvatarState.SLEEPING
    private var width = 0
    private var height = 0
    private var thickness = (3 * context.resources.displayMetrics.density).toInt().coerceAtLeast(1)

    fun show(state: AvatarState, screenWidth: Int, screenHeight: Int) {
        if (state == AvatarState.SLEEPING) { close(); return }
        val newThickness = (3 * context.resources.displayMetrics.density).toInt().coerceAtLeast(1)
        if (views.isEmpty() || width != screenWidth || height != screenHeight || thickness != newThickness) {
            if (!close()) return
            thickness = newThickness
            if (screenWidth <= thickness * 2 || screenHeight <= thickness * 2) return
            width = screenWidth; height = screenHeight
            try {
                add(0, 0, width, thickness)
                add(0, height - thickness, width, thickness)
                add(0, thickness, thickness, height - thickness * 2)
                add(width - thickness, thickness, thickness, height - thickness * 2)
            } catch (_: Exception) { close(); return }
            animator = ValueAnimator.ofFloat(0f, 1f).apply {
                duration = 1800L; repeatCount = ValueAnimator.INFINITE; interpolator = LinearInterpolator()
                addUpdateListener { anim ->
                    val phase = anim.animatedValue as Float
                    views.forEach { it.phase = phase; it.invalidate() }
                }
                start()
            }
        }
        current = state
        views.forEach { it.color = colorFor(current); it.invalidate() }
    }
    private fun add(x: Int, y: Int, w: Int, h: Int) {
        val view = GlowView(context)
        val params = WindowManager.LayoutParams(w, h, WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL, PixelFormat.TRANSLUCENT).apply {
            gravity = Gravity.TOP or Gravity.LEFT
            this.x = x; this.y = y
            alpha = 0.3f
        }
        windows.addView(view, params)
        views.add(view)
    }
    /** False means a window may still be attached; callers must not claim capture is safe. */
    fun close(): Boolean {
        animator?.cancel(); animator = null
        val remaining = views.filter { view ->
            try {
                windows.removeViewImmediate(view)
                view.isAttachedToWindow || view.parent != null
            } catch (_: Exception) { true }
        }
        views.clear(); views.addAll(remaining)
        current = AvatarState.SLEEPING; width = 0; height = 0
        return views.isEmpty()
    }
    private fun colorFor(state: AvatarState): Int = when (state) {
        AvatarState.SLEEPING -> Color.TRANSPARENT
        AvatarState.LISTENING -> Color.rgb(76, 221, 255)
        AvatarState.THINKING -> Color.rgb(163, 120, 255)
        AvatarState.WORKING -> Color.rgb(74, 168, 255)
        AvatarState.WAITING_OTP, AvatarState.CONFIRM -> Color.rgb(255, 198, 68)
        AvatarState.DONE -> Color.rgb(68, 231, 158)
        AvatarState.ERROR -> Color.rgb(255, 102, 110)
    }
    private class GlowView(context: Context) : View(context) {
        val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        var phase = 0f
        var color = Color.CYAN
        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            val longSide = max(width, height).toFloat().coerceAtLeast(1f)
            val start = (phase * 2f - 1f) * longSide
            val vertical = height > width
            val transparent = color and 0x00ffffff
            paint.shader = if (vertical)
                LinearGradient(0f, start, 0f, start + longSide, intArrayOf(transparent, color, transparent), null, Shader.TileMode.CLAMP)
            else LinearGradient(start, 0f, start + longSide, 0f, intArrayOf(transparent, color, transparent), null, Shader.TileMode.CLAMP)
            canvas.drawRect(0f, 0f, width.toFloat(), height.toFloat(), paint)
        }
    }
}
