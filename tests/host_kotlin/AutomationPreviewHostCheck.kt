import com.firangi.agent.automation.*

private fun root() = PreviewNode(1, null, PreviewRect(0, 0, 1000, 1000), PreviewRole.OTHER, true, true, false, false)
private fun button(id: Int, box: PreviewRect, label: String? = null) =
    PreviewNode(id, 1, box, PreviewRole.BUTTON, true, true, true, false, label)

fun main() {
    val nodes = listOf(root(), button(2, PreviewRect(100, 100, 300, 300), "Say \"hi\"\nनमस्ते \uD83D\uDE00"),
        PreviewNode(3, 1, PreviewRect(400, 400, 600, 500), PreviewRole.EDITABLE, true, true, true, false, "private"),
        PreviewNode(4, 3, PreviewRect(400, 400, 500, 500), PreviewRole.TEXT, true, true, false, false, "child secret"),
        PreviewNode(5, 1, PreviewRect(700, 700, 900, 900), PreviewRole.PASSWORD, true, true, true, false, "password"))
    val tree = PreviewTree.create(1000, 1000, 10, nodes)!!
    val json = tree.compactJson()
    check("private" !in json && "child secret" !in json && "password" !in json)
    check("private" !in tree.node(3).toString() && tree.node(4)!!.sensitive)
    check(PreviewGrounding.find(tree, 2000, 2000) == Grounding.Unique(2))
    check(PreviewGrounding.find(tree, 4000, 4000) == Grounding.Ambiguous)
    check(PreviewGrounding.find(tree, 9999, 9999) == Grounding.NoMatch)
    check(PreviewGrounding.find(tree, 10_000, 0) == Grounding.NoMatch)
    val overlap = PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 500, 500)),
        button(3, PreviewRect(0, 0, 500, 500))))!!
    check(PreviewGrounding.find(overlap, 1000, 1000) == Grounding.Ambiguous)
    check(ActionPreview.review(overlap, ActionDraft.Tap(2), 1) == null)
    // A visible unrelated non-clickable or disabled node may obstruct the target;
    // synthetic input has no trusted z-order, so even a potential overlap fails closed.
    val covered = PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 500, 500)),
        PreviewNode(3, 1, PreviewRect(0, 0, 500, 500), PreviewRole.OTHER, false, true, false, false)))!!
    check(PreviewGrounding.find(covered, 1000, 1000) == Grounding.Ambiguous)
    check(ActionPreview.review(covered, ActionDraft.Tap(2), 1) == null)
    val childLabel = PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 500, 500)),
        PreviewNode(3, 2, PreviewRect(0, 0, 500, 500), PreviewRole.TEXT, true, true, false, false, "label")))!!
    check(PreviewGrounding.find(childLabel, 1000, 1000) == Grounding.Unique(2))
    val childSecret = PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 500, 500)),
        PreviewNode(3, 2, PreviewRect(0, 0, 500, 500), PreviewRole.PASSWORD, true, true, false, true)))!!
    check(PreviewGrounding.find(childSecret, 1000, 1000) == Grounding.Ambiguous)
    val sensitiveOverlap = PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 500, 500)),
        PreviewNode(3, 1, PreviewRect(0, 0, 500, 500), PreviewRole.PASSWORD, true, true, true, true, "secret")))!!
    check(PreviewGrounding.find(sensitiveOverlap, 1000, 1000) == Grounding.Ambiguous)
    check(ActionPreview.review(tree, ActionDraft.Tap(2), 5009)?.kind == ActionKind.TAP)
    check(ActionPreview.review(tree, ActionDraft.Tap(2), 5011) == null)
    check(ActionPreview.review(tree, ActionDraft.Tap(2), 9) == null)
    check(ActionPreview.review(tree, ActionDraft.Tap(5), 10) == null)
    check(ActionPreview.review(tree, ActionDraft.Swipe(0, 0, 9999, 9999, 500), 10)?.kind == ActionKind.SWIPE)
    check(ActionPreview.review(tree, ActionDraft.Swipe(0, 0, 0, 0, 500), 10) == null)
    check(ActionPreview.review(tree, ActionDraft.Scroll(5, Direction.DOWN), 10) == null)
    check(ActionPreview.review(tree, ActionDraft.Scroll(2, Direction.DOWN), 10) == null)
    val scrolling = PreviewTree.create(1000, 1000, 10, listOf(root().copy(scrollable = true)))!!
    check(ActionPreview.review(scrolling, ActionDraft.Scroll(1, Direction.DOWN), 10)?.kind == ActionKind.SCROLL)
    val draft = ActionDraft.TypeText(3, "नमस्ते 👋")
    val review = ActionPreview.review(tree, draft, 10)!!
    check(review.kind == ActionKind.TYPE && "नमस्ते" !in review.toString() && "नमस्ते" !in draft.toString())
    check(ActionPreview.review(tree, ActionDraft.TypeText(3, "bad\u202e"), 10) == null)
    check(ActionPreview.review(tree, ActionDraft.TypeText(3, "bad\u200e"), 10) == null)
    check(ActionPreview.review(tree, ActionDraft.TypeText(3, "bad\u061c"), 10) == null)
    check(ActionPreview.review(tree, ActionDraft.TypeText(3, "\uD800"), 10) == null)
    check(!PreviewExecutor.execute(review))
    check(PreviewTree.create(1000, 1000, 0, listOf(root(), button(1, PreviewRect(0, 0, 10, 10)))) == null)
    check(PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(-1, 0, 10, 10)))) == null)
    check(PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 10, 10), "bad\u202e"))) == null)
    check(PreviewTree.create(1000, 1000, 0, listOf(root()) + (2..18).map { button(it, PreviewRect(0, 0, 10, 10)) }) == null)
    val tooDeep = mutableListOf(root())
    for (i in 2..15) tooDeep.add(PreviewNode(i, i - 1, PreviewRect(0, 0, 10, 10), PreviewRole.OTHER, true, true, false, false))
    check(PreviewTree.create(1000, 1000, 0, tooDeep) == null)
    check(PreviewTree.create(1000, 1000, 0, listOf(root()) + (2..129).map { button(it, PreviewRect(0, 0, 10, 10)) }) == null)
    val oversized = mutableListOf(root())
    var nextId = 18
    for (parentId in 2..17) {
        oversized.add(button(parentId, PreviewRect(0, 0, 10, 10), "😀".repeat(60)))
        repeat(3) { oversized.add(PreviewNode(nextId++, parentId, PreviewRect(0, 0, 10, 10), PreviewRole.TEXT,
            true, true, false, false, "😀".repeat(60))) }
    }
    check(PreviewTree.create(1000, 1000, 0, oversized) == null)
    val inherited = PreviewTree.create(1000, 1000, 0, listOf(root(), button(2, PreviewRect(0, 0, 10, 10)).copy(sensitive = true),
        PreviewNode(3, 2, PreviewRect(0, 0, 10, 10), PreviewRole.TEXT, true, true, false, false, "secret")))!!
    check(inherited.node(3)!!.sensitive && "secret" !in inherited.compactJson())
    val apps = listOf(AppCandidate("com.example.cafe", "Ｃａｆｅ"), AppCandidate("com.example.cafe2", "Cafe"),
        AppCandidate("com.example.india", "नमस्ते"), AppCandidate("com.example.maps", "Mapping"))
    val matches = AppSuggestions.suggest("Cafe", apps)
    check(matches.size == 2 && matches.all { it.distance == 0 })
    check(AppSuggestions.suggest("नमस्ते", apps).single().packageName == "com.example.india")
    check(AppSuggestions.suggest("Mappinh", apps).single().distance == 1)
    val defaultLocale = java.util.Locale.getDefault()
    try {
        java.util.Locale.setDefault(java.util.Locale.forLanguageTag("tr-TR"))
        check(AppSuggestions.suggest("MAPPING", apps).single().packageName == "com.example.maps")
    } finally { java.util.Locale.setDefault(defaultLocale) }
    check(AppSuggestions.suggest("ab", listOf(AppCandidate("com.example.zz", "xy"))).isEmpty())
    check(AppSuggestions.suggest("bad\u202e", apps).isEmpty())
    check(AppSuggestions.suggest("Cafe", listOf(apps[0], apps[0])).isEmpty())
    check("Ｃａｆｅ" !in apps[0].toString())
    val gate = ManualChallengeGate()
    check(gate.begin(10) == ChallengeState.WAITING_FOR_USER)
    check(gate.userReportedComplete(20) == ChallengeState.REOBSERVE)
    check(gate.current(120_010) == ChallengeState.STOPPED)
    check(gate.begin(120_011) == ChallengeState.STOPPED)
    val backwards = ManualChallengeGate()
    check(backwards.begin(100) == ChallengeState.WAITING_FOR_USER)
    check(backwards.current(99) == ChallengeState.STOPPED)
    println(json)
    println("Synthetic tree, grounding, action previews, suggestions and manual handoff passed (no live accessibility or CAPTCHA processing).")
}
