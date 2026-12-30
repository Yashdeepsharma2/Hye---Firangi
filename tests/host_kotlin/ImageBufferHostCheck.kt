import com.firangi.agent.core.image.CappedSink
import java.io.IOException
fun main() {
    val sink = CappedSink(4)
    sink.write(byteArrayOf(1, 2, 3), 0, 3)
    sink.write(4)
    check(sink.copy().contentEquals(byteArrayOf(1, 2, 3, 4)))
    try { sink.write(5); error("Unbounded sink") } catch (_: IOException) { }
    check(sink.size == 4)
    sink.clear(); check(sink.copy().isEmpty())
    try { sink.write(byteArrayOf(1), -1, 1); error("Bad offset accepted") } catch (_: IndexOutOfBoundsException) { }
    try { CappedSink(512 * 1024 + 1); error("Unbounded allocation") } catch (_: IllegalArgumentException) { }
    println("Fixed-size output buffer host checks passed (no Android Bitmap).")
}
