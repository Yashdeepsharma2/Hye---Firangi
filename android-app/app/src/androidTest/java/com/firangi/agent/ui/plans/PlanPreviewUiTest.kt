package com.firangi.agent.ui.plans

import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic plan screen only; no catalog, checkout, entitlement or payment. */
@RunWith(AndroidJUnit4::class)
class PlanPreviewUiTest {
    @get:Rule val compose = createComposeRule()

    @Test fun disclosuresRemainVisibleAfterLanguageChange() {
        compose.setContent { MaterialTheme { PlanPreviewScreen(onBack = {}) } }
        compose.onNodeWithTag("catalog_load").assertDoesNotExist() // Signed-out/example-only view.
        compose.onNodeWithText("Planning preview only — not for sale.", substring = true).assertExists()
        compose.onNodeWithText("Do not send payment or enter an activation code.", substring = true).assertExists()
        compose.onNodeWithText("Language: English (change)").performClick()
        compose.onNodeWithText("केवल योजना का उदाहरण — बिक्री के लिए नहीं।", substring = true).assertExists()
        compose.onNodeWithText("भुगतान न भेजें या सक्रियण कोड न डालें।", substring = true).performScrollTo().assertExists()
        assertTrue(compose.onAllNodes(SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
            .fetchSemanticsNodes().isNotEmpty())
    }
}
