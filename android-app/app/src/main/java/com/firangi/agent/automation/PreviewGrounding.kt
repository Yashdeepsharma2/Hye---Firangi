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
        return findPixel(tree, x, y)
    }

    /** Conservative synthetic overlap rule; actual z-order and window occlusion are unknown. */
    internal fun findPixel(tree: PreviewTree, x: Int, y: Int): Grounding {
        if (x !in 0 until tree.width || y !in 0 until tree.height) return Grounding.NoMatch
        val nodes = tree.nodes()
        val candidates = nodes.filter { it.visible && it.enabled && it.clickable && it.bounds.contains(x, y) }
        if (candidates.isEmpty()) return Grounding.NoMatch
        if (candidates.size != 1) return Grounding.Ambiguous
        val candidate = candidates.single()
        if (candidate.sensitive || candidate.role == PreviewRole.PASSWORD || candidate.role == PreviewRole.EDITABLE)
            return Grounding.Ambiguous

        val byId = nodes.associateBy { it.id }
        fun isAncestor(parentId: Int, childId: Int): Boolean {
            var current = byId[childId]?.parentId
            while (current != null) {
                if (current == parentId) return true
                current = byId[current]?.parentId
            }
            return false
        }
        val possibleObstruction = nodes.any { other ->
            other.id != candidate.id && other.visible && other.bounds.contains(x, y) &&
                !isAncestor(other.id, candidate.id) &&
                (!isAncestor(candidate.id, other.id) || other.sensitive ||
                    other.role == PreviewRole.PASSWORD || other.role == PreviewRole.EDITABLE)
        }
        return if (possibleObstruction) Grounding.Ambiguous else Grounding.Unique(candidate.id)
    }
}
