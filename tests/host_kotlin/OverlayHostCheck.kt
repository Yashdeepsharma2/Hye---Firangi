package com.firangi.agent.overlay

fun main() {
    check(AvatarState.entries.size == 8)
    check(AvatarState.entries.map { it.label }.distinct().size == 8)
    var state = AvatarState.SLEEPING
    repeat(8) { state = state.nextPreview() }
    check(state == AvatarState.SLEEPING)
    check(EdgeGeometry.x(EdgeSide.LEFT, 1080, 48) == 0)
    check(EdgeGeometry.x(EdgeSide.RIGHT, 1080, 48) == 1032)
    check(EdgeGeometry.x(EdgeSide.RIGHT, 10, 48) == 0)
    check(EdgeGeometry.fromXFraction(0.5f, 1080, 80) == 500)
    check(EdgeGeometry.xFraction(500, 1080, 80) == 0.5f)
    check(EdgeGeometry.fromXFraction(Float.NaN, 1080, 80) == 500)
    check(EdgeGeometry.fromXFraction(4f, 1080, 80) == 1000)
    check(EdgeGeometry.fromXFraction(0.5f, 10, 80) == 0)
    check(EdgeGeometry.nearestSide(0, 1080, 48) == EdgeSide.LEFT)
    check(EdgeGeometry.nearestSide(1032, 1080, 48) == EdgeSide.RIGHT)
    check(EdgeGeometry.clampY(-1, 1920, 80, 32) == 32)
    check(EdgeGeometry.clampY(2000, 1920, 80, 32) == 1808)
    check(EdgeGeometry.clampY(2000, 20, 80, 32) == 0)
    check(EdgeGeometry.fromFraction(Float.NaN, 1920, 80, 32) == EdgeGeometry.fromFraction(0.5f, 1920, 80, 32))
    for (height in listOf(400, 800, 1920)) for (fraction in listOf(0f, 0.25f, 0.5f, 0.75f, 1f)) {
        val y = EdgeGeometry.fromFraction(fraction, height, 80, 32)
        check(kotlin.math.abs(EdgeGeometry.fraction(y, height, 80, 32) - fraction) < 0.005f)
    }
    for (avatar in AvatarState.entries) for (language in PreviewLanguage.entries)
        check(previewStatus(avatar, language).isNotBlank())
    check(previewStatus(AvatarState.DONE, PreviewLanguage.HINDI).startsWith("पूर्वावलोकन:"))
    val gate = OverlaySafetyGate()
    check(gate.mayShow())
    val first = gate.acquire(); val second = gate.acquire()
    check(!gate.mayShow())
    gate.release(first); gate.release(first)
    check(!gate.mayShow())
    gate.release(second)
    check(gate.mayShow())
    val ready = java.util.concurrent.CountDownLatch(8)
    val release = java.util.concurrent.CountDownLatch(1)
    val threads = (1..8).map {
        Thread { val token = gate.acquire(); ready.countDown(); release.await(); gate.release(token) }.apply { start() }
    }
    ready.await(); check(!gate.mayShow()); release.countDown(); threads.forEach { it.join() }; check(gate.mayShow())
    println("Overlay placement, preview texts, state cycle and concurrent safety gate passed (pure Kotlin host checks)")
}
