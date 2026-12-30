import com.firangi.agent.core.image.*
fun main() {
    val full = Crop(0, 0, 1920, 1080)
    check(ImageGeometry.plan(1920, 1080, full, ImagePreset.SMALL) == ImagePlan(full, 640, 360, 128 * 1024))
    val area = Crop(100, 200, 300, 300)
    check(ImageGeometry.plan(500, 500, area, ImagePreset.LARGE) == ImagePlan(area, 200, 100, 512 * 1024))
    check(ImageGeometry.plan(8192, 8192, Crop(0, 0, 1, 1), ImagePreset.SMALL) == null)
    check(ImageGeometry.plan(10, 10, Crop(-1, 0, 10, 10), ImagePreset.SMALL) == null)
    check(ImageGeometry.plan(10, 10, Crop(0, 0, 11, 10), ImagePreset.SMALL) == null)
    check(ImageGeometry.plan(10, 10, Crop(1, 1, 1, 2), ImagePreset.SMALL) == null)
    val long = ImageGeometry.plan(8192, 1, Crop(0, 0, 8192, 1), ImagePreset.BALANCED)!!
    check(long.width == 960 && long.height == 1)
    println("Image crop/resize geometry checks passed (no Bitmap or Android runtime).")
}
