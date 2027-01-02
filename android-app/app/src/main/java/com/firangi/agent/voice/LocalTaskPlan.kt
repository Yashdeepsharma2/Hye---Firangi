package com.firangi.agent.voice

/** A bounded in-memory sequence of existing, explicitly reviewed local commands.
 * It is not an agent, scheduler, authorization for other apps, or proof of success. */
internal class LocalTaskPlan {
    private val steps = mutableListOf<LocalProposal>()
    private var next = 0
    private var locked = false
    private var stopped = false
    private var pending: Review? = null
    private var awaiting: Review? = null

    class Review internal constructor(internal val proposal: LocalProposal, val number: Int, val total: Int) {
        val label: String get() = proposal.label
        override fun toString(): String = "LocalTaskReview(step=$number, total=$total)"
    }

    @Synchronized fun add(proposal: LocalProposal): Boolean {
        if (stopped || locked || steps.size >= 5) return false
        steps.add(proposal)
        return true
    }
    data class Summary(val label: String, val requested: Boolean)
    @Synchronized fun summaries(): List<Summary> = steps.mapIndexed { index, step -> Summary(step.label, index < next) }
    @Synchronized fun remaining(): Int = (steps.size - next).coerceAtLeast(0)
    @Synchronized fun canAdd(): Boolean = !stopped && !locked && steps.size < 5
    @Synchronized fun review(): Review? {
        if (stopped || next >= steps.size || pending != null || awaiting != null) return null
        locked = true
        return Review(steps[next], next + 1, steps.size).also { pending = it }
    }
    @Synchronized fun dismiss(review: Review) {
        if (pending === review) pending = null
    }
    /** Single-use: consume before dispatch. Dispatch may still fail or have an uncertain outcome. */
    @Synchronized fun consume(review: Review): LocalProposal? {
        if (stopped || pending !== review || next >= steps.size || steps[next] !== review.proposal) return null
        pending = null
        awaiting = review
        next++
        return review.proposal
    }
    /** A user report is not independent proof the action happened or had the intended effect. */
    @Synchronized fun needsAcknowledgement(): Boolean = !stopped && awaiting != null
    @Synchronized fun acknowledge(review: Review): Boolean {
        if (stopped || awaiting !== review) return false
        awaiting = null
        return true
    }
    @Synchronized fun stop() { stopped = true; pending = null; awaiting = null; steps.clear(); next = 0 }
}
