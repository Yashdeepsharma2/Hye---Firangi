import com.firangi.agent.ui.plans.PlanPreviewData

fun main() {
    val plans = PlanPreviewData.examples
    check(plans.map { it.priceRupees } == listOf(20, 40, 60))
    check(plans.map { it.tasks } == listOf(50, 100, 150))
    check(plans.map { it.steps } == listOf(8, 12, 16))
    check(plans.map { it.name }.toSet().size == 3)
    println("Static plan examples passed (no catalog, account, purchases or Android UI).")
}
