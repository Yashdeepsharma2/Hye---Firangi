package com.firangi.agent.core.safety

/** Process-local, cooperative cancellation hooks for future work; not a guarantee that remote actions stop. */
class CooperativeStopRegistry {
    private var epoch = 0L
    private var nextId = 0L
    private val callbacks = mutableMapOf<Long, () -> Unit>()
    @Synchronized fun snapshot(): Long = epoch

    /** Register before starting work; a stop since the snapshot immediately rejects/cancels it. */
    fun register(expectedEpoch: Long, cancel: () -> Unit): Long? {
        val id = synchronized(this) {
            if (expectedEpoch != epoch || epoch == Long.MAX_VALUE || nextId == Long.MAX_VALUE) null else {
                (++nextId).also { callbacks[it] = cancel }
            }
        }
        if (id == null) try { cancel() } catch (_: Exception) { }
        return id
    }
    @Synchronized fun unregister(id: Long) { callbacks.remove(id) }
    fun stop() {
        val work = synchronized(this) {
            if (epoch < Long.MAX_VALUE) epoch++
            callbacks.values.toList().also { callbacks.clear() }
        }
        work.forEach { try { it() } catch (_: Exception) { } }
    }
}
object StopRegistry { val global = CooperativeStopRegistry() }
