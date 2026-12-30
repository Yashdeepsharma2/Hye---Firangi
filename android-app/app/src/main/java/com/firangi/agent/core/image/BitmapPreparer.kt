package com.firangi.agent.core.image

import android.graphics.Bitmap
import java.io.IOException
import java.io.OutputStream

/** Does not capture, persist or send anything. Caller must obtain consent and provide a safe bitmap. */
object BitmapPreparer {
    /** JPEG bytes are sensitive. Caller owns and must clear them; null means no usable output. */
    fun prepare(source: Bitmap, crop: Crop, preset: ImagePreset): ByteArray? {
        var cropped: Bitmap? = null
        var scaled: Bitmap? = null
        try {
            if (source.isRecycled) return null
            val plan = ImageGeometry.plan(source.width, source.height, crop, preset) ?: return null
            cropped = Bitmap.createBitmap(source, crop.left, crop.top, crop.right - crop.left, crop.bottom - crop.top)
            scaled = Bitmap.createScaledBitmap(cropped, plan.width, plan.height, true)
            for (quality in listOf(85, 70, 55, 40)) {
                val sink = CappedSink(plan.maxBytes)
                try {
                    if (scaled.compress(Bitmap.CompressFormat.JPEG, quality, sink) && sink.size > 0) return sink.copy()
                } catch (_: IOException) {
                    // A lower quality may fit; no bytes are returned from a truncated JPEG.
                } finally { sink.clear() }
            }
        } catch (_: RuntimeException) {
            return null
        } finally {
            // Android may return the input bitmap when no crop or scaling is needed.
            if (scaled != null && scaled !== source && scaled !== cropped && !scaled.isRecycled) scaled.recycle()
            if (cropped != null && cropped !== source && !cropped.isRecycled) cropped.recycle()
        }
        return null
    }
}

/** Fixed backing array: the encoded output cannot grow beyond the preset cap. */
internal class CappedSink(limit: Int) : OutputStream() {
    init { require(limit in 1..512 * 1024) }
    private val buffer = ByteArray(limit)
    var size: Int = 0
        private set
    override fun write(value: Int) {
        if (size >= buffer.size) throw IOException("Image exceeds limit")
        buffer[size++] = value.toByte()
    }
    override fun write(bytes: ByteArray, offset: Int, count: Int) {
        if (offset < 0 || count < 0 || offset > bytes.size || count > bytes.size - offset) throw IndexOutOfBoundsException()
        if (count > buffer.size - size) throw IOException("Image exceeds limit")
        System.arraycopy(bytes, offset, buffer, size, count)
        size += count
    }
    fun copy(): ByteArray = buffer.copyOf(size)
    fun clear() { buffer.fill(0); size = 0 }
}
