package com.firangi.agent.automation

sealed interface Grounding {
    data class Unique(val nodeId: Int) : Grounding
    data object Ambiguous : Grounding
    data object NoMatch : Grounding
}

/** Coordinate-to-synthetic-node lookup only. A match does not authorize a gesture. */
object PreviewGrounding {
    fun find(tree: PreviewTree, xNormalized: Int, yNormalized: Int): Grounding {
        if (xNormalized !in 0..9999 || yNormalized !in 0..9999) return Grounding.NoMatch
        val x = (xNormalized.toLong() * tree.width / 10_000).toInt()
        val y = (yNormalized.toLong() * tree.height / 10_000).toInt()
        val candidates = tree.nodes().filter {
            it.visible && it.enabled && it.clickable && it.bounds.contains(x, y)
        }
        if (candidates.any { it.sensitive || it.role == PreviewRole.PASSWORD || it.role == PreviewRole.EDITABLE })
            return Grounding.Ambiguous
        return when (candidates.size) {
            0 -> Grounding.NoMatch
            1 -> Grounding.Unique(candidates[0].id)
            else -> Grounding.Ambiguous
        }
    }
}
