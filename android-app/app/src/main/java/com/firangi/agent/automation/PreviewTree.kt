package com.firangi.agent.automation

/** Synthetic preview data only. This package does not read Android accessibility nodes. */
data class PreviewRect(val left: Int, val top: Int, val right: Int, val bottom: Int) {
    fun contains(x: Int, y: Int): Boolean = x >= left && x < right && y >= top && y < bottom
}
enum class PreviewRole { BUTTON, TEXT, IMAGE, EDITABLE, PASSWORD, OTHER }
data class PreviewNode(
    val id: Int, val parentId: Int?, val bounds: PreviewRect, val role: PreviewRole,
    val enabled: Boolean, val visible: Boolean, val clickable: Boolean, val sensitive: Boolean,
    val label: String? = null, val scrollable: Boolean = false,
) {
    override fun toString(): String = "PreviewNode(id=$id, label=<redacted>)"
}

/** A validated, bounded synthetic snapshot. It is neither an accessibility permission nor a safety verdict. */
class PreviewTree private constructor(
    val width: Int, val height: Int, val createdAtMs: Long, private val entries: List<PreviewNode>,
) {
    fun nodes(): List<PreviewNode> = entries.toList()
    fun node(id: Int): PreviewNode? = entries.firstOrNull { it.id == id }

    /** Omits labels for editable, password and explicitly sensitive nodes, regardless of supplied label. */
    fun compactJson(): String {
        val out = StringBuilder("{\"width\":$width,\"height\":$height,\"nodes\":[")
        entries.forEachIndexed { index, node ->
            if (index > 0) out.append(',')
            val rect = node.bounds
            out.append("{\"id\":${node.id},\"parent\":${node.parentId ?: "null"},\"role\":\"${node.role.name}\",")
            out.append("\"bounds\":[${rect.left},${rect.top},${rect.right},${rect.bottom}],")
            out.append("\"enabled\":${node.enabled},\"visible\":${node.visible},\"clickable\":${node.clickable},\"scrollable\":${node.scrollable},\"sensitive\":${node.sensitive}")
            if (!node.sensitive && node.role != PreviewRole.EDITABLE && node.role != PreviewRole.PASSWORD && node.label != null) {
                out.append(",\"label\":\"").append(escapeJson(node.label)).append('"')
            }
            out.append('}')
        }
        out.append("]}")
        return out.toString()
    }

    companion object {
        /** Strict caps and parent-before-child ordering. Null indicates invalid input. */
        fun create(width: Int, height: Int, createdAtMs: Long, input: List<PreviewNode>): PreviewTree? {
            if (width !in 1..16384 || height !in 1..16384 || createdAtMs < 0 || input.isEmpty() || input.size > 128) return null
            val nodes = try { input.toList() } catch (_: RuntimeException) { return null }
            if (nodes.isEmpty() || nodes.size > 128) return null
            val depths = mutableMapOf<Int, Int>()
            val children = mutableMapOf<Int, Int>()
            val inheritedRedaction = mutableMapOf<Int, Boolean>()
            val copy = ArrayList<PreviewNode>(nodes.size)
            for ((index, node) in nodes.withIndex()) {
                val bounds = node.bounds
                if (node.id !in 0..1_000_000 || node.id in depths || bounds.left < 0 || bounds.top < 0 ||
                    bounds.right > width || bounds.bottom > height || bounds.right <= bounds.left || bounds.bottom <= bounds.top ||
                    (node.label != null && (node.label.length > 120 || !safeUnicode(node.label, allowWhitespace = true)))) return null
                val depth = if (node.parentId == null) {
                    if (index != 0) return null
                    0
                } else {
                    val parentDepth = depths[node.parentId] ?: return null
                    val count = (children[node.parentId] ?: 0) + 1
                    if (count > 16) return null
                    children[node.parentId] = count
                    parentDepth + 1
                }
                if (depth > 12) return null
                depths[node.id] = depth
                // Inherit a parent's privacy marker; editable/password subtrees must never retain labels.
                val inherited = node.parentId?.let { inheritedRedaction[it] } ?: false
                val blocked = inherited || node.sensitive || node.role == PreviewRole.PASSWORD
                inheritedRedaction[node.id] = blocked || node.role == PreviewRole.EDITABLE
                copy.add(node.copy(sensitive = blocked, label = if (blocked || node.role == PreviewRole.EDITABLE) null else node.label))
            }
            val tree = PreviewTree(width, height, createdAtMs, copy.toList())
            return if (tree.compactJson().toByteArray(Charsets.UTF_8).size <= 16_000) tree else null
        }
    }
}

/** Reject malformed UTF-16, C0/C1 controls and bidi overrides/isolation controls; ZWJ and Unicode scripts remain usable. */
internal fun safeUnicode(value: String, allowWhitespace: Boolean): Boolean {
    var i = 0
    while (i < value.length) {
        val c = value[i]
        if (Character.isHighSurrogate(c)) {
            if (i + 1 >= value.length || !Character.isLowSurrogate(value[i + 1])) return false
            i += 2; continue
        }
        if (Character.isLowSurrogate(c) || c == '\u061c' || c == '\u200e' || c == '\u200f' ||
            c in '\u202a'..'\u202e' || c in '\u2066'..'\u2069' ||
            (Character.isISOControl(c) && !(allowWhitespace && (c == '\n' || c == '\t')))) return false
        i++
    }
    return true
}

private fun escapeJson(value: String): String = buildString {
    value.forEach { ch ->
        when (ch) {
            '"' -> append("\\\"")
            '\\' -> append("\\\\")
            '\n' -> append("\\n")
            '\t' -> append("\\t")
            else -> append(ch)
        }
    }
}
