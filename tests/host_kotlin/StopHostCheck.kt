package com.firangi.agent.core.safety

fun main() {
    val registry = CooperativeStopRegistry()
    val epoch = registry.snapshot()
    var count = 0
    registry.register(epoch) { count++ }
    registry.register(epoch) { throw IllegalStateException("simulated") }
    val removed = checkNotNull(registry.register(epoch) { count += 100 })
    registry.unregister(removed)
    registry.stop()
    check(count == 1)
    check(registry.register(epoch) { count++ } == null)
    check(count == 2)
    val next = registry.snapshot()
    registry.register(next) { count++ }
    registry.stop(); registry.stop()
    check(count == 3)
    val parallel = CooperativeStopRegistry()
    val token = parallel.snapshot()
    val ready = java.util.concurrent.CountDownLatch(8)
    val done = java.util.concurrent.CountDownLatch(1)
    val cancelled = java.util.concurrent.atomic.AtomicInteger()
    val workers = (1..8).map {
        Thread {
            val id = parallel.register(token) { cancelled.incrementAndGet() }
            ready.countDown(); done.await(); id?.let(parallel::unregister)
        }.apply { start() }
    }
    ready.await(); parallel.stop(); check(cancelled.get() == 8); done.countDown(); workers.forEach { it.join() }
    val shortcut = ForegroundVolumeShortcut()
    check(!shortcut.onDown(100, false, 0))
    check(!shortcut.onDown(200, true, 0))
    check(shortcut.onDown(900, true, 0))
    check(!shortcut.onDown(1000, true, 0))
    check(!shortcut.onDown(1701, true, 0))
    check(!shortcut.onDown(1710, true, 1))
    check(!shortcut.onDown(1720, true, 0))
    shortcut.reset()
    check(!shortcut.onDown(1730, true, 0))
    check(!shortcut.onDown(1700, true, 0))
    check(shortcut.onDown(1710, true, 0))
    println("Cooperative stop registry and foreground volume timing passed (no real automation or speech)")
}
