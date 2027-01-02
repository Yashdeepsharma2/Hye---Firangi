package com.firangi.agent.ui.math

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic result only. Not proof of durable or cross-process deletion. */
@RunWith(AndroidJUnit4::class)
class MathAnswerHistoryTest {
    @get:Rule val compose = createComposeRule()
    private class ManualLifecycleOwner : LifecycleOwner {
        val registry = LifecycleRegistry(this)
        override val lifecycle: Lifecycle get() = registry
    }
    @Test fun explicitSaveLimitAndRemoval() {
        val result = mutableStateOf<MathResultDetails?>(null)
        compose.setContent { Column(Modifier.verticalScroll(rememberScrollState())) { MathAnswerHistory(result.value, "en") } }
        compose.onNodeWithText("Save current answer temporarily").assertIsNotEnabled()
        compose.runOnIdle { result.value = MathResultDetails("42", listOf("private steps"), true) }
        compose.onNodeWithText("Saved answer 1: ≈ 42").assertDoesNotExist()
        repeat(5) { compose.onNodeWithText("Save current answer temporarily").performScrollTo().performClick() }
        compose.onNodeWithText("Save current answer temporarily").performScrollTo().assertIsNotEnabled()
        compose.onNodeWithText("private steps").assertDoesNotExist()
        compose.onNodeWithText("Remove answer 3").performScrollTo().performClick()
        compose.onNodeWithText("Saved answer 5: ≈ 42").assertDoesNotExist()
        compose.onNodeWithText("Clear saved answers").performScrollTo().performClick()
        compose.onNodeWithText("Saved answer 1: ≈ 42").assertDoesNotExist()
    }
    @Test fun pauseDropsAllSavedAnswers() {
        val owner = ManualLifecycleOwner()
        compose.runOnIdle { owner.registry.currentState = Lifecycle.State.RESUMED }
        compose.setContent {
            CompositionLocalProvider(LocalLifecycleOwner provides owner) {
                MathAnswerHistory(MathResultDetails("17", listOf("synthetic"), false), "en")
            }
        }
        compose.onNodeWithText("Save current answer temporarily").performClick()
        compose.onNodeWithText("Saved answer 1: 17").assertExists()
        compose.runOnIdle { owner.registry.currentState = Lifecycle.State.STARTED }
        compose.onNodeWithText("Saved answer 1: 17").assertDoesNotExist()
    }
}
