package kotlinx.coroutines.flow
interface StateFlow<T> { val value: T }
// Simulate StateFlow's equality-based conflation; not a full coroutine implementation.
class MutableStateFlow<T>(initial: T) : StateFlow<T> {
    private var current = initial
    override var value: T
        get() = current
        set(next) { if (current != next) current = next }
}
fun <T> MutableStateFlow<T>.asStateFlow(): StateFlow<T> = this
