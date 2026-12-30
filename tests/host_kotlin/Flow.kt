package kotlinx.coroutines.flow
interface StateFlow<T> { val value: T }
class MutableStateFlow<T>(override var value: T) : StateFlow<T>
fun <T> MutableStateFlow<T>.asStateFlow(): StateFlow<T> = this
