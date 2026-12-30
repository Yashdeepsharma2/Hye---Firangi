package android.os
object Build { object VERSION { var SDK_INT = 35 } }
class Looper { companion object { fun getMainLooper() = Looper() } }
class Handler(looper: Looper) {
    companion object {
        val immediate = mutableListOf<Runnable>()
        val delayed = mutableListOf<Runnable>()
        fun drain() { while (immediate.isNotEmpty()) immediate.removeAt(0).run() }
        fun fireTimeouts() { val tasks = delayed.toList(); delayed.clear(); tasks.forEach { it.run() }; drain() }
    }
    fun post(task: Runnable): Boolean { immediate.add(task); return true }
    fun postDelayed(task: Runnable, time: Long): Boolean { delayed.add(task); return true }
    fun removeCallbacks(task: Runnable) { delayed.remove(task); immediate.remove(task) }
}
class Bundle(private val data: ArrayList<String>? = null) {
    fun getStringArrayList(key: String): ArrayList<String>? = data
}
