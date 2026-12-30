package android.content
open class Context {
    var permission = 0
    open val applicationContext: Context get() = this
    fun checkSelfPermission(permission: String): Int = this.permission
    fun stopService(intent: Intent): Boolean = true
}
class Intent {
    constructor(action: String)
    constructor(context: Context, service: Class<*>)
    fun putExtra(key: String, value: String): Intent = this
    fun putExtra(key: String, value: Boolean): Intent = this
    fun putExtra(key: String, value: Int): Intent = this
}
