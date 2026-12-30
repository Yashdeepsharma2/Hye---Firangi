import android.graphics.Bitmap
import com.firangi.agent.core.image.*

fun main() {
    val source = Bitmap(1000, 600)
    val result = BitmapPreparer.prepare(source, Crop(0, 0, 1000, 600), ImagePreset.SMALL)
    check(result!!.contentEquals(byteArrayOf(1, 2, 3)))
    check(Bitmap.qualities == listOf(85, 70))
    check(!source.isRecycled && Bitmap.created.all { it.isRecycled })
    result.fill(0)
    Bitmap.created.clear(); Bitmap.qualities.clear(); Bitmap.alwaysTooLarge = true
    check(BitmapPreparer.prepare(source, Crop(1, 1, 900, 500), ImagePreset.SMALL) == null)
    check(Bitmap.qualities == listOf(85, 70, 55, 40))
    check(!source.isRecycled && Bitmap.created.all { it.isRecycled })
    Bitmap.created.clear(); Bitmap.alwaysTooLarge = false; Bitmap.failCompress = true
    check(BitmapPreparer.prepare(source, Crop(0, 0, 1000, 600), ImagePreset.SMALL) == null)
    check(!source.isRecycled && Bitmap.created.all { it.isRecycled })
    Bitmap.created.clear(); Bitmap.failCompress = false; Bitmap.failCrop = true
    check(BitmapPreparer.prepare(source, Crop(1, 1, 900, 500), ImagePreset.SMALL) == null)
    check(Bitmap.created.isEmpty() && !source.isRecycled)
    Bitmap.failCrop = false; Bitmap.failScale = true
    check(BitmapPreparer.prepare(source, Crop(1, 1, 900, 500), ImagePreset.SMALL) == null)
    check(Bitmap.created.isNotEmpty() && Bitmap.created.all { it.isRecycled } && !source.isRecycled)
    Bitmap.created.clear(); Bitmap.qualities.clear(); Bitmap.failScale = false; Bitmap.returnFalse = true
    check(BitmapPreparer.prepare(source, Crop(1, 1, 900, 500), ImagePreset.SMALL) == null)
    check(Bitmap.qualities == listOf(85, 70, 55, 40) && Bitmap.created.all { it.isRecycled } && !source.isRecycled)
    Bitmap.returnFalse = false
    source.recycle()
    check(BitmapPreparer.prepare(source, Crop(0, 0, 1000, 600), ImagePreset.SMALL) == null)
    println("Bitmap preparation control-flow host fakes passed (no Android bitmap/JPEG codec).")
}
