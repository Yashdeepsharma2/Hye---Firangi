package com.firangi.agent.automation

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Synthetic snapshots only; these tests do not validate real Android accessibility or actions. */
class PreviewSafetyTest {
    private val root = PreviewNode(1, null, PreviewRect(0, 0, 100, 100), PreviewRole.OTHER, true, true, false, false)
    private val button = PreviewNode(2, 1, PreviewRect(10, 10, 30, 30), PreviewRole.BUTTON, true, true, true, false, "Open")

    @Test fun duplicateNodesAndOutOfBoundsAreRejected() {
        assertNull(PreviewTree.create(100, 100, 0, listOf(root, button, button)))
        assertNull(PreviewTree.create(100, 100, 0, listOf(root, button.copy(bounds = PreviewRect(-1, 0, 20, 20)))))
    }

    @Test fun overlappingActionsAreAmbiguousAndCannotBeDispatched() {
        val tree = PreviewTree.create(100, 100, 0, listOf(root, button, button.copy(id = 3)))!!
        assertEquals(Grounding.Ambiguous, PreviewGrounding.find(tree, 2000, 2000))
        assertNull(ActionPreview.review(tree, ActionDraft.Tap(2), 0))
        assertFalse(PreviewExecutor.execute(ActionReview(ActionKind.TAP, "synthetic", 0)))
    }

    @Test fun previewExecutorDeniesEveryActionKindRegardlessOfCallerSuppliedReview() {
        for (kind in ActionKind.entries) {
            for (description in listOf("", "synthetic", "untrusted".repeat(512))) {
                for (delay in listOf(Int.MIN_VALUE, 0, 1, Int.MAX_VALUE)) {
                    assertFalse(PreviewExecutor.execute(ActionReview(kind, description, delay)))
                }
            }
        }
    }

    @Test fun sensitiveLabelsAreSuppressedButNotAGeneralPrivacyGuarantee() {
        val sensitive = button.copy(role = PreviewRole.EDITABLE, label = "fixture secret")
        val child = PreviewNode(3, 2, PreviewRect(10, 10, 20, 20), PreviewRole.TEXT, true, true, false, false, "child secret")
        val tree = PreviewTree.create(100, 100, 0, listOf(root, sensitive, child))!!
        assertTrue(tree.node(3)!!.sensitive)
        assertFalse(tree.compactJson().contains("secret"))
    }
}
