package com.firangi.agent.overlay

/** Visual preview states only; none starts audio, automation or network requests. */
enum class AvatarState(val label: String) {
    SLEEPING("Sleeping"), LISTENING("Listening"), THINKING("Thinking"), WORKING("Working"),
    WAITING_OTP("Waiting for OTP"), CONFIRM("Confirmation"), DONE("Done"), ERROR("Error");

    fun nextPreview(): AvatarState = entries[(ordinal + 1) % entries.size]
}

enum class EdgeSide { LEFT, RIGHT }

/** Integer-pixel placement within a usable display rectangle; no Android dependencies. */
object EdgeGeometry {
    fun x(side: EdgeSide, screenWidth: Int, targetWidth: Int): Int =
        if (side == EdgeSide.LEFT) 0 else (screenWidth - targetWidth).coerceAtLeast(0)

    fun nearestSide(x: Int, screenWidth: Int, targetWidth: Int): EdgeSide =
        if (x.toLong() + targetWidth.toLong() / 2 <= screenWidth.toLong() / 2) EdgeSide.LEFT else EdgeSide.RIGHT

    fun xFraction(x: Int, screenWidth: Int, targetWidth: Int): Float {
        val max = (screenWidth - targetWidth).coerceAtLeast(0)
        return if (max == 0) 0.5f else x.coerceIn(0, max).toFloat() / max
    }
    fun fromXFraction(fraction: Float, screenWidth: Int, targetWidth: Int): Int {
        val max = (screenWidth - targetWidth).coerceAtLeast(0)
        val value = if (fraction.isFinite()) fraction.coerceIn(0f, 1f) else 0.5f
        return (max * value).toInt()
    }

    fun yBounds(screenHeight: Int, targetHeight: Int, margin: Int): IntRange {
        val maximum = (screenHeight - targetHeight).coerceAtLeast(0)
        val top = margin.coerceAtLeast(0).coerceAtMost(maximum)
        val bottom = (maximum - margin.coerceAtLeast(0)).coerceAtLeast(top)
        return top..bottom
    }
    fun clampY(y: Int, screenHeight: Int, targetHeight: Int, margin: Int): Int =
        y.coerceIn(yBounds(screenHeight, targetHeight, margin))

    fun fromFraction(value: Float, screenHeight: Int, targetHeight: Int, margin: Int): Int {
        val range = yBounds(screenHeight, targetHeight, margin)
        val fraction = if (value.isFinite()) value.coerceIn(0f, 1f) else 0.5f
        return range.first + ((range.last - range.first) * fraction).toInt()
    }
    fun fraction(y: Int, screenHeight: Int, targetHeight: Int, margin: Int): Float {
        val range = yBounds(screenHeight, targetHeight, margin)
        if (range.first == range.last) return 0.5f
        return (y.coerceIn(range) - range.first).toFloat() / (range.last - range.first)
    }
}
