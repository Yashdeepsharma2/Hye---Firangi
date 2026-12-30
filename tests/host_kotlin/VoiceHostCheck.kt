import com.firangi.agent.voice.*

fun main() {
    val ring = PcmRingBuffer(3)
    ring.write(shortArrayOf(1, 2), 2)
    check(ring.snapshot().contentEquals(shortArrayOf(1, 2)))
    ring.write(shortArrayOf(3, 4, 5, 6), 4)
    check(ring.snapshot().contentEquals(shortArrayOf(4, 5, 6)))
    ring.clear(); check(ring.snapshot().isEmpty())
    try { PcmRingBuffer(16_001); error("unbounded ring") } catch (_: IllegalArgumentException) { }
    for (variant in listOf("hey", "hye", "hi", "hai", "aye")) {
        val config = WakeConfig(variant = variant, debounceMs = 200, cooldownMs = 1000)
        check(config.valid())
        val variantGate = WakeDebouncer(config)
        check(!variantGate.observe(0.9f, 0))
        check(!variantGate.observe(0.9f, 199))
        check(variantGate.observe(0.9f, 200))
        check(!variantGate.observe(0.9f, 2_000))
    }
    for (invalid in listOf(WakeConfig(variant = "Hey"), WakeConfig(variant = "unknown"),
        WakeConfig(sensitivity = Float.NaN), WakeConfig(sensitivity = 1.01f),
        WakeConfig(debounceMs = 199), WakeConfig(cooldownMs = 30_001))) {
        check(!invalid.valid())
        try { WakeDebouncer(invalid); error("invalid wake config") } catch (_: IllegalArgumentException) { }
    }
    val gate = WakeDebouncer(WakeConfig())
    check(!gate.observe(0.9f, 0))
    check(!gate.observe(0.9f, 399))
    check(gate.observe(0.9f, 400))
    check(!gate.observe(0.9f, 5_000)) // no repeated trigger until a low score
    check(!gate.observe(0f, 5_001))
    check(!gate.observe(0.9f, 5_002))
    check(gate.observe(0.9f, 5_402))
    check(!gate.observe(Float.NaN, 5_403))
    check(!gate.observe(0.9f, 5_900))
    check(!gate.observe(0f, 6_000))
    check(!gate.observe(0.9f, 6_001))
    check(!gate.observe(0.9f, 6_401)) // cooldown
    check(gate.observe(0.9f, 9_402))
    check(!gate.observe(0f, 1)) // backwards clock latches closed
    check(!gate.observe(0.9f, 20_000)); check(!gate.observe(0.9f, 21_000))
    val quiet = ShortArray(320)
    val loud = ShortArray(320) { 4_000 }
    val endpoint = EnergyEndpoint(0)
    check(endpoint.accept(loud, 320, 10) == EnergyEvent.WAITING)
    check(endpoint.accept(loud, 320, 130) == EnergyEvent.SOUND)
    check(endpoint.accept(quiet, 320, 150) == EnergyEvent.SOUND)
    check(endpoint.accept(quiet, 320, 1049) == EnergyEvent.SOUND)
    check(endpoint.accept(quiet, 320, 1050) == EnergyEvent.END)
    check(endpoint.accept(loud, 320, 1200) == EnergyEvent.END)
    check(EnergyEndpoint(0).accept(quiet, 320, 4000) == EnergyEvent.TIMEOUT)
    val max = EnergyEndpoint(0)
    max.accept(loud, 320, 0); max.accept(loud, 320, 120)
    check(max.accept(loud, 320, 6120) == EnergyEvent.MAX_DURATION)
    println("Voice host checks passed (synthetic input only).")
}
