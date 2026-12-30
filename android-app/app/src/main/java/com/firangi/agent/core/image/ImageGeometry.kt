package com.firangi.agent.core.image

/** Local output presets only. These do not authorize a subscription or enforce server quotas. */
enum class ImagePreset(val maxEdge: Int, val maxBytes: Int) {
    SMALL(640, 128 * 1024), BALANCED(960, 256 * 1024), LARGE(1280, 512 * 1024)
}
data class Crop(val left: Int, val top: Int, val right: Int, val bottom: Int)
data class ImagePlan(val crop: Crop, val width: Int, val height: Int, val maxBytes: Int)

object ImageGeometry {
    /** Null means invalid or over budget. Rectangles are half-open. Never upscales. */
    fun plan(sourceWidth: Int, sourceHeight: Int, crop: Crop, preset: ImagePreset): ImagePlan? {
        if (sourceWidth !in 1..8192 || sourceHeight !in 1..8192 ||
            sourceWidth.toLong() * sourceHeight > 12_000_000L || crop.left < 0 || crop.top < 0 ||
            crop.right > sourceWidth || crop.bottom > sourceHeight || crop.right <= crop.left || crop.bottom <= crop.top) return null
        val width = crop.right - crop.left
        val height = crop.bottom - crop.top
        val largest = maxOf(width, height)
        val outputWidth = if (largest <= preset.maxEdge) width else (width.toLong() * preset.maxEdge / largest).toInt().coerceAtLeast(1)
        val outputHeight = if (largest <= preset.maxEdge) height else (height.toLong() * preset.maxEdge / largest).toInt().coerceAtLeast(1)
        return ImagePlan(crop, outputWidth, outputHeight, preset.maxBytes)
    }
}
