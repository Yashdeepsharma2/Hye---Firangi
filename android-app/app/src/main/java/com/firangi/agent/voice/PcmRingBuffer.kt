package com.firangi.agent.voice

/** Bounded PCM buffer, confined to one worker. Never persists/transmits audio. */
class PcmRingBuffer(capacity: Int) {
    init { require(capacity in 1..16_000) }
    private val data = ShortArray(capacity)
    private var writeIndex = 0
    private var size = 0
    fun write(samples: ShortArray, count: Int) {
        require(count in 0..samples.size)
        for (index in 0 until count) {
            data[writeIndex] = samples[index]
            writeIndex = (writeIndex + 1) % data.size
            size = (size + 1).coerceAtMost(data.size)
        }
    }
    /** Test/future use only; a caller must wipe any returned copy. Not used by the self-test. */
    internal fun snapshot(): ShortArray = ShortArray(size) { data[(writeIndex - size + it + data.size) % data.size] }
    fun clear() { data.fill(0); writeIndex = 0; size = 0 }
}
