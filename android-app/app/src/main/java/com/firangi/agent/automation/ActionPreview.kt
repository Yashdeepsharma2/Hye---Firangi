package com.firangi.agent.automation

/** Drafts are untrusted proposals. No type here performs or authorizes any action. */
sealed interface ActionDraft {
    data class Tap(val nodeId: Int) : ActionDraft
    data class Swipe(val startX: Int, val startY: Int, val endX: Int, val endY: Int, val durationMs: Int) : ActionDraft
    data class Scroll(val nodeId: Int, val direction: Direction) : ActionDraft
    data class TypeText(val nodeId: Int, val text: String) : ActionDraft {
        override fun toString(): String = "TypeText(nodeId=$nodeId, text=<redacted>)"
    }
    data object Back : ActionDraft
    data object Home : ActionDraft
}
enum class Direction { UP, DOWN, LEFT, RIGHT }
enum class ActionKind { TAP, SWIPE, SCROLL, TYPE, BACK, HOME }

/** Sanitized preview only; no original text and no ability to execute it. */
data class ActionReview(val kind: ActionKind, val description: String, val settleMs: Int)

object ActionPreview {
    fun review(tree: PreviewTree, draft: ActionDraft, nowMs: Long): ActionReview? {
        if (nowMs < tree.createdAtMs || nowMs - tree.createdAtMs > 5_000L) return null
        return when (draft) {
            is ActionDraft.Tap -> {
                val node = tree.node(draft.nodeId) ?: return null
                if (!node.visible || !node.enabled || !node.clickable || node.sensitive ||
                    node.role == PreviewRole.PASSWORD || node.role == PreviewRole.EDITABLE) return null
                val x = (node.bounds.left + node.bounds.right - 1) / 2
                val y = (node.bounds.top + node.bounds.bottom - 1) / 2
                val hits = tree.nodes().filter { it.visible && it.enabled && it.clickable && it.bounds.contains(x, y) }
                if (hits.size != 1 || hits[0].id != node.id) return null
                ActionReview(ActionKind.TAP, "Tap node ${node.id} (preview only)", 350)
            }
            is ActionDraft.Swipe -> {
                if (listOf(draft.startX, draft.startY, draft.endX, draft.endY).any { it !in 0..9999 } ||
                    draft.durationMs !in 100..2000 || (draft.startX == draft.endX && draft.startY == draft.endY)) return null
                ActionReview(ActionKind.SWIPE, "Swipe (preview only)", 500)
            }
            is ActionDraft.Scroll -> {
                val node = tree.node(draft.nodeId) ?: return null
                if (!node.visible || !node.enabled || !node.scrollable || node.sensitive || node.role == PreviewRole.PASSWORD) return null
                ActionReview(ActionKind.SCROLL, "Scroll ${draft.direction} on node ${node.id} (preview only)", 500)
            }
            is ActionDraft.TypeText -> {
                val node = tree.node(draft.nodeId) ?: return null
                if (!node.visible || !node.enabled || node.sensitive || node.role != PreviewRole.EDITABLE ||
                    draft.text.isEmpty() || draft.text.length > 256 || !safeUnicode(draft.text, allowWhitespace = true)) return null
                ActionReview(ActionKind.TYPE, "Text entry: ${draft.text.length} UTF-16 units (preview only)", 350)
            }
            ActionDraft.Back -> ActionReview(ActionKind.BACK, "Back (preview only)", 400)
            ActionDraft.Home -> ActionReview(ActionKind.HOME, "Home (preview only)", 400)
        }
    }
}

/** Deliberately unavailable: no Android action dispatch, gesture injection or clipboard fallback exists. */
object PreviewExecutor {
    fun execute(review: ActionReview): Boolean = false
}
