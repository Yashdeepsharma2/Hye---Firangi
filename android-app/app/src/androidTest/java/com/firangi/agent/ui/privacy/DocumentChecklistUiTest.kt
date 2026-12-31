package com.firangi.agent.ui.privacy

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.Modifier
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** UI/lifecycle instrumentation source. It never opens or processes a real document. */
@RunWith(AndroidJUnit4::class)
class DocumentChecklistUiTest {
    @get:Rule val compose = createComposeRule()

    private class TestOwner : LifecycleOwner {
        val registry = LifecycleRegistry(this)
        override val lifecycle: Lifecycle get() = registry
    }

    @Test fun choicesClearOnPauseAndKindSwitch() {
        val owner = TestOwner()
        compose.runOnUiThread { owner.registry.currentState = Lifecycle.State.RESUMED }
        compose.setContent {
            CompositionLocalProvider(LocalLifecycleOwner provides owner) {
                MaterialTheme { Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) { DocumentChecklistSection() } }
            }
        }
        compose.onNodeWithText("Document type: not selected (tap to change)").performClick()
        compose.onNodeWithText("Intended ID version: not selected (tap to change)").performScrollTo().performClick()
        compose.onNodeWithText("Intended ID version: masked (tap to change)").assertExists().performScrollTo().performClick()
        compose.onNodeWithText("Intended ID version: full (tap to change)").assertExists()
        compose.onNodeWithText("I have not marked the recipient reviewed (tap to change)").performScrollTo().performClick()
        compose.onNodeWithText("I marked the recipient reviewed (tap to undo)").assertExists()
        compose.onNodeWithText("Document type: identity document (tap to change)").performClick()
        compose.onNodeWithText("PDF password status: not selected (tap to change)").assertExists()
        compose.onNodeWithText("I have not marked the recipient reviewed (tap to change)").assertExists()
        compose.onNodeWithText("PDF password status: not selected (tap to change)").performScrollTo().performClick()
        compose.onNodeWithText("Share the password separately through a trusted channel; do not enter it here.").assertExists()
        compose.runOnUiThread { owner.registry.currentState = Lifecycle.State.STARTED }
        compose.runOnUiThread { owner.registry.currentState = Lifecycle.State.RESUMED }
        compose.onNodeWithText("Document type: not selected (tap to change)").assertExists()
        compose.onNodeWithText("I have not marked the recipient reviewed (tap to change)").assertExists()
    }

    @Test fun hindiOptionAndExplicitClearRetainLocalOnlyDisclosure() {
        compose.setContent { MaterialTheme { Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) { DocumentChecklistSection() } } }
        compose.onNodeWithText("Language: English (change)").performClick()
        compose.onNodeWithText("भाषा: हिंदी (बदलें)").assertExists()
        compose.onNodeWithText("दस्तावेज़ का प्रकार: नहीं चुना (बदलने के लिए दबाएँ)").performClick()
        compose.onNodeWithText("पहचान पत्र का इच्छित रूप: नहीं चुना (बदलने के लिए दबाएँ)").performScrollTo().performClick()
        compose.onNodeWithText("चुने गए विकल्प साफ़ करें").performScrollTo().performClick()
        compose.onNodeWithText("दस्तावेज़ का प्रकार: नहीं चुना (बदलने के लिए दबाएँ)").assertExists()
        compose.onNodeWithText("यह केवल याद दिलाने के लिए है। Firangi यहाँ दस्तावेज़ की जाँच, गोपन, एन्क्रिप्शन या साझाकरण नहीं करता।").assertExists()
    }
}
