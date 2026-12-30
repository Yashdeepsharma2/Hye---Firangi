package com.firangi.agent.core.image

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

/** Instrumentation source only; must run on Android before making runtime claims. */
@RunWith(AndroidJUnit4::class)
class BitmapPreparerTest {
    @Test fun syntheticImageIsBoundedAndSourceIsNotRecycled() {
        val source = Bitmap.createBitmap(800, 400, Bitmap.Config.ARGB_8888)
        source.eraseColor(0xff345678.toInt())
        val bytes = BitmapPreparer.prepare(source, Crop(0, 0, 800, 400), ImagePreset.SMALL)
        assertNotNull(bytes)
        assertTrue(bytes!!.size <= ImagePreset.SMALL.maxBytes)
        val decoded = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
        assertEquals(640, decoded.width)
        assertEquals(320, decoded.height)
        assertFalse(source.isRecycled)
        bytes.fill(0); decoded.recycle(); source.recycle()
    }
}
