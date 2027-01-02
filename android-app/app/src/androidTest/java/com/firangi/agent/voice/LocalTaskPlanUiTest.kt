package com.firangi.agent.voice

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Fake flashlight only; does not demonstrate physical torch or cross-app task execution. */
@RunWith(AndroidJUnit4::class)
class LocalTaskPlanUiTest {
    @get:Rule val compose = createComposeRule()
    private val previousPresence = ForegroundPresence.activityResumed
    private var on = 0
    private var off = 0
    private val flashlight = object : FlashlightControl {
        override fun turnOn(expectedEpoch: Long): String { on++; return "Fake on requested" }
        override fun turnOff(): String { off++; return "Fake off requested" }
        override fun stop() { }
    }
    @After fun cleanup() { ForegroundPresence.activityResumed = previousPresence }
    private fun content() {
        compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) { LocalTaskPlanSection(LocalContext.current, flashlight) } }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }
    private fun add(text: String) {
        compose.onNodeWithText("Exact local task step").performScrollTo().performTextInput(text)
        compose.onNodeWithText("Add task step").performScrollTo().performClick()
    }
    @Test fun eachStepNeedsItsOwnConfirmationAndDoesNotAutomaticallyAdvance() {
        content(); add("torch on"); add("torch off")
        compose.runOnIdle { assertEquals(0, on); assertEquals(0, off) }
        compose.onNodeWithText("Review next task step").performScrollTo().performClick()
        compose.onNodeWithText("Cancel").performClick()
        compose.runOnIdle { assertEquals(0, on) }
        compose.onNodeWithText("Review next task step").performScrollTo().performClick()
        compose.onNodeWithText("Request this step").performClick()
        compose.runOnIdle { assertEquals(1, on); assertEquals(0, off) }
        compose.onNodeWithText("Review next task step").assertDoesNotExist()
        compose.onNodeWithText("I checked; continue").performScrollTo().performClick()
        compose.onNodeWithText("Review next task step").performScrollTo().performClick()
        compose.onNodeWithText("Request this step").performClick()
        compose.runOnIdle { assertEquals(1, on); assertEquals(1, off) }
        compose.onNodeWithText("Review next task step").assertDoesNotExist()
    }
    @Test fun emergencyStopWhileWaitingForManualCheckClearsNextStep() {
        content(); add("torch on"); add("torch off")
        compose.onNodeWithText("Review next task step").performScrollTo().performClick()
        compose.onNodeWithText("Request this step").performClick()
        compose.runOnIdle { assertEquals(1, on); StopRegistry.global.stop() }
        compose.waitUntil(5_000) { compose.onAllNodesWithText("I checked; continue").fetchSemanticsNodes().isEmpty() }
        compose.onNodeWithText("Review next task step").assertDoesNotExist()
        compose.runOnIdle { assertEquals(0, off) }
    }
    @Test fun emergencyStopInvalidatesPendingReview() {
        content(); add("torch on")
        compose.onNodeWithText("Review next task step").performScrollTo().performClick()
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.waitUntil(5_000) { compose.onAllNodesWithText("Request this step").fetchSemanticsNodes().isEmpty() }
        compose.runOnIdle { assertEquals(0, on) }
    }
}
