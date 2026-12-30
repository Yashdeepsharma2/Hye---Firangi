package android.content

open class Context {
    open fun registerReceiver(receiver: Any?, filter: IntentFilter): Intent? = null
    open fun startActivity(intent: Intent) {}
}
class ActivityNotFoundException : RuntimeException()
class IntentFilter(val action: String)
class Intent(val action: String) {
    val extras = mutableMapOf<String, Any>()
    fun putExtra(name: String, value: Int): Intent = apply { extras[name] = value }
    fun putExtra(name: String, value: Boolean): Intent = apply { extras[name] = value }
    fun getIntExtra(name: String, defaultValue: Int): Int = extras[name] as? Int ?: defaultValue
    companion object { const val ACTION_BATTERY_CHANGED = "battery" }
}
