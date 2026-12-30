package android.graphics

import java.io.OutputStream

/** Host fake: not Android graphics, no actual JPEG codec. */
class Bitmap(val width: Int, val height: Int) {
    var isRecycled = false
    enum class CompressFormat { JPEG }
    fun recycle() { isRecycled = true }
    fun compress(format: CompressFormat, quality: Int, stream: OutputStream): Boolean {
        qualities.add(quality)
        if (failCompress) throw IllegalStateException("fake failure")
        if (returnFalse) return false
        if (alwaysTooLarge || quality > 70) stream.write(ByteArray(128 * 1024 + 1))
        else stream.write(byteArrayOf(1, 2, 3))
        return true
    }
    companion object {
        val created = mutableListOf<Bitmap>()
        val qualities = mutableListOf<Int>()
        var alwaysTooLarge = false
        var failCompress = false
        var failCrop = false
        var failScale = false
        var returnFalse = false
        fun createBitmap(source: Bitmap, x: Int, y: Int, width: Int, height: Int): Bitmap {
            if (failCrop) throw IllegalStateException("fake crop failure")
            if (x == 0 && y == 0 && width == source.width && height == source.height) return source
            return Bitmap(width, height).also { created.add(it) }
        }
        fun createScaledBitmap(source: Bitmap, width: Int, height: Int, filter: Boolean): Bitmap {
            if (failScale) throw IllegalStateException("fake scale failure")
            if (source.width == width && source.height == height) return source
            return Bitmap(width, height).also { created.add(it) }
        }
    }
}
