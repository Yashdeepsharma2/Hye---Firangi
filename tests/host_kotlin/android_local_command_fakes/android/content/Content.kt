package android.content

open class Context {
    open val packageName: String = "com.example.app"
    open fun registerReceiver(receiver: Any?, filter: IntentFilter): Intent? = null
    open fun startActivity(intent: Intent) {}
}
class ActivityNotFoundException : RuntimeException()
class IntentFilter(val action: String)
class Intent(val action: String) {
    val extras = mutableMapOf<String, Any>()
    val categories = mutableSetOf<String>()
    fun addCategory(name: String): Intent = apply { categories.add(name) }
    fun putExtra(name: String, value: String): Intent = apply { extras[name] = value }
    fun putExtra(name: String, value: Int): Intent = apply { extras[name] = value }
    fun putExtra(name: String, value: Boolean): Intent = apply { extras[name] = value }
    fun getIntExtra(name: String, defaultValue: Int): Int = extras[name] as? Int ?: defaultValue
    companion object {
        const val ACTION_BATTERY_CHANGED = "battery"
        const val ACTION_MAIN = "main"
        const val CATEGORY_APP_CALCULATOR = "calculator"
        const val CATEGORY_APP_CALENDAR = "calendar"
    }
}
