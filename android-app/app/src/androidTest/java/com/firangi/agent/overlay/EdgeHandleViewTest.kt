package com.firangi.agent.overlay

import android.content.Context
import android.graphics.BitmapFactory
import com.firangi.agent.R
import android.os.SystemClock
import android.view.MotionEvent
import android.view.View
import android.view.accessibility.AccessibilityNodeInfo
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class EdgeHandleViewTest {
    @Test fun transparentFramesExistAndDifferAtTheMouth() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val open = requireNotNull(BitmapFactory.decodeResource(context.resources, R.drawable.firangi_genie_open))
        val closed = requireNotNull(BitmapFactory.decodeResource(context.resources, R.drawable.firangi_genie_closed))
        assertEquals(open.width, closed.width)
        assertEquals(open.height, closed.height)
        assertTrue(open.hasAlpha() && closed.hasAlpha())
        assertTrue(!open.sameAs(closed))
    }
    @Test fun accessibilityActionsAreForwarded() {
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val context = ApplicationProvider.getApplicationContext<Context>()
            var switches = 0; var direction = 0
            val view = EdgeHandleView(context, onMove = { _, _ -> }, onRelease = {}, onWake = {},
                onSwitchEdge = { switches++ }, onNudge = { direction = it })
            assertTrue(view.performAccessibilityAction(AccessibilityNodeInfo.ACTION_LONG_CLICK, null))
            assertEquals(1, switches)
            assertTrue(view.performAccessibilityAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD, null))
            assertEquals(1, direction)
            assertTrue(view.performAccessibilityAction(AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD, null))
            assertEquals(-1, direction)
        }
    }

    @Test fun tapWakesPreviewAndDragOnlyMoves() {
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val context = ApplicationProvider.getApplicationContext<Context>()
            var wakes = 0; var moves = 0; var releases = 0
            val view = EdgeHandleView(context, onMove = { _, _ -> moves++ }, onRelease = { releases++ },
                onWake = { wakes++ }, onSwitchEdge = {}, onNudge = {})
            val time = SystemClock.uptimeMillis()
            fun event(action: Int, x: Float, y: Float) {
                val e = MotionEvent.obtain(time, time + 10, action, x, y, 0)
                try { view.onTouchEvent(e) } finally { e.recycle() }
            }
            event(MotionEvent.ACTION_DOWN, 10f, 10f); event(MotionEvent.ACTION_UP, 10f, 10f)
            assertEquals(1, wakes)
            event(MotionEvent.ACTION_DOWN, 10f, 10f); event(MotionEvent.ACTION_MOVE, 210f, 210f)
            event(MotionEvent.ACTION_UP, 210f, 210f)
            assertEquals(1, wakes); assertTrue(moves > 0); assertEquals(1, releases)
        }
    }
    @Test fun minimumTargetIsAtLeast48DpAndHasAccessibleActions() {
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val context = ApplicationProvider.getApplicationContext<Context>()
            val view = EdgeHandleView(context, onMove = { _, _ -> }, onRelease = {}, onWake = {},
                onSwitchEdge = {}, onNudge = {})
            val minimum = kotlin.math.ceil(48 * context.resources.displayMetrics.density.toDouble()).toInt()
            assertTrue(view.minimumWidth >= minimum && view.minimumHeight >= minimum)
            view.measure(View.MeasureSpec.makeMeasureSpec(minimum * 2, View.MeasureSpec.AT_MOST),
                View.MeasureSpec.makeMeasureSpec(minimum * 2, View.MeasureSpec.AT_MOST))
            assertTrue(view.measuredWidth >= minimum && view.measuredHeight >= minimum)
            assertTrue(view.isClickable && view.isFocusable)
            assertTrue(view.contentDescription.toString().contains("preview handle"))
            val info = AccessibilityNodeInfo.obtain()
            try {
                view.onInitializeAccessibilityNodeInfo(info)
                val actions = info.actionList.map { it.id }.toSet()
                assertTrue(actions.contains(AccessibilityNodeInfo.ACTION_LONG_CLICK))
                assertTrue(actions.contains(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD))
                assertTrue(actions.contains(AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD))
            } finally { info.recycle() }
        }
    }
    @Test fun syntheticDragKeepsReleasedPosition() {
        InstrumentationRegistry.getInstrumentation().runOnMainSync {
            val context = ApplicationProvider.getApplicationContext<Context>()
            val screenWidth = 1080; val targetWidth = 100
            var x = 0; var y = 500; var releases = 0
            lateinit var view: EdgeHandleView
            view = EdgeHandleView(context, onMove = { nextX, nextY ->
                x = nextX.coerceIn(0, screenWidth - targetWidth)
                y = EdgeGeometry.clampY(nextY, 1920, 160, 40)
                view.windowX = x; view.windowY = y
            }, onRelease = {
                view.windowX = x; releases++
            }, onWake = { throw AssertionError("Drag must not wake preview") }, onSwitchEdge = {}, onNudge = {})
            view.windowX = x; view.windowY = y
            val time = SystemClock.uptimeMillis()
            fun event(action: Int, x: Float, y: Float) {
                val e = MotionEvent.obtain(time, time + 10, action, x, y, 0)
                try { view.onTouchEvent(e) } finally { e.recycle() }
            }
            event(MotionEvent.ACTION_DOWN, 10f, 10f)
            event(MotionEvent.ACTION_MOVE, 810f, 110f)
            event(MotionEvent.ACTION_UP, 810f, 110f)
            assertEquals(800, x); assertEquals(600, y); assertEquals(1, releases)
            event(MotionEvent.ACTION_DOWN, 810f, 110f)
            event(MotionEvent.ACTION_MOVE, 10f, 10f)
            event(MotionEvent.ACTION_UP, 10f, 10f)
            assertEquals(0, x); assertEquals(500, y); assertEquals(2, releases)
        }
    }
}
