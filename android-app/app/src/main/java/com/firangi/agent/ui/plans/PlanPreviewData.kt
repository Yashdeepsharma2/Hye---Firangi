package com.firangi.agent.ui.plans

/** Static planning examples, not an offer, entitlement, server catalog or quota. */
data class PlanExample(val name: String, val priceRupees: Int, val tasks: Int, val steps: Int)

object PlanPreviewData {
    val examples: List<PlanExample> get() = listOf(
        PlanExample("Starter", 20, 50, 8),
        PlanExample("Pro", 40, 100, 12),
        PlanExample("Ultra", 60, 150, 16),
    )
}
