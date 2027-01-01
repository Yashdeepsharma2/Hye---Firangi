package com.firangi.agent.ui.permissions

import android.content.Context
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.unit.Density
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import org.junit.After
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Semantics checks only; not an independent TalkBack or localization review. */
@RunWith(AndroidJUnit4::class)
class PermissionAccessibilityTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val name = "permission_accessibility_" + UUID.randomUUID()
    @After fun cleanup() { context.deleteSharedPreferences(name) }

    @Test fun controlsHaveDistinctAccessibleNamesAndHeading() {
        compose.setContent {
            val density = LocalDensity.current
            CompositionLocalProvider(LocalDensity provides Density(density.density, 2f)) {
                PermissionDashboard(SecureStore(context, name), onBack = {})
            }
        }
        compose.onNodeWithText("Permission dashboard").assert(SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
        for (name in listOf("Microphone permission:", "Notifications permission:", "Display over other apps permission:",
                            "Accessibility setup permission:", "Notification access permission:")) {
            compose.onNodeWithContentDescription(name, substring = true).performScrollTo().assertIsDisplayed().assertHasClickAction()
        }
        for (name in listOf("Preview sounds", "Preview haptics", "Foreground volume-down stop shortcut")) {
            compose.onNodeWithContentDescription(name).performScrollTo().assertIsDisplayed().assertHasClickAction()
        }
    }
}
