package com.firangi.agent.voice

import org.junit.Assert.*
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.atomic.AtomicInteger

class LocalTaskPlanTest {
    private fun proposal(text: String) = requireNotNull(LocalCommands.parse(text))

    @Test fun stepsAreBoundedReviewedAndSingleUse() {
        val plan = LocalTaskPlan()
        repeat(5) { assertTrue(plan.add(proposal("battery"))) }
        assertFalse(plan.add(proposal("battery")))
        val first = requireNotNull(plan.review())
        assertEquals(1, first.number); assertEquals(5, first.total)
        assertNull(plan.review())
        assertFalse(plan.add(proposal("battery")))
        assertEquals(LocalCommand.BATTERY, plan.consume(first)?.command)
        assertNull(plan.consume(first))
        assertEquals(4, plan.remaining())
        assertTrue(plan.needsAcknowledgement()); assertNull(plan.review())
        assertTrue(plan.acknowledge(first)); assertFalse(plan.acknowledge(first))
        val second = requireNotNull(plan.review())
        assertEquals(2, second.number)
        plan.dismiss(second)
        assertNull(plan.consume(second))
        assertNotSame(second, plan.review())
    }
    @Test fun stopInvalidatesOutstandingReviewAndFutureWork() {
        val plan = LocalTaskPlan()
        assertTrue(plan.add(proposal("timer 2 minutes")))
        val review = requireNotNull(plan.review())
        plan.stop()
        assertNull(plan.consume(review)); assertNull(plan.review())
        assertFalse(plan.add(proposal("battery"))); assertEquals(0, plan.remaining())
    }
    @Test fun onlyOneConcurrentConsumerCanTakeAReview() {
        val plan = LocalTaskPlan()
        assertTrue(plan.add(proposal("battery")))
        val ticket = requireNotNull(plan.review())
        val start = CountDownLatch(1)
        val accepted = AtomicInteger()
        val workers = List(16) { Thread {
            start.await()
            if (plan.consume(ticket) != null) accepted.incrementAndGet()
        }.apply { this.start() } }
        start.countDown(); workers.forEach { it.join() }
        assertEquals(1, accepted.get())
        assertTrue(plan.needsAcknowledgement())
        plan.stop()
        assertFalse(plan.acknowledge(ticket))
    }
    @Test fun reviewedTimerKeepsExactDuration() {
        val plan = LocalTaskPlan()
        assertTrue(plan.add(proposal("timer 2 minutes")))
        val ticket = requireNotNull(plan.review())
        assertEquals(2, plan.consume(ticket)?.minutes)
        assertTrue(plan.needsAcknowledgement()); assertTrue(plan.acknowledge(ticket))
        assertNull(plan.review())
    }
}
