package com.firangi.agent.ui.security

import android.content.Context
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.unit.Density
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.LockoutScreen
import com.firangi.agent.R
import com.firangi.agent.core.security.BlockReason
import com.firangi.agent.core.security.LocalVerdict
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Compose semantics at enlarged font size, not a TalkBack or human accessibility review. */
@RunWith(AndroidJUnit4::class)
class LockoutAccessibilityTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()

    @Test fun missingLinkStillOffersScrollableAccessibleExitAtLargeFont() {
        var exits = 0; var downloads = 0
        compose.setContent {
            val original = LocalDensity.current
            CompositionLocalProvider(LocalDensity provides Density(original.density, 2f)) {
                LockoutScreen(LocalVerdict.Blocked(BlockReason.UNAVAILABLE, null), onExit = { exits++ },
                    onDownload = { downloads++ })
            }
        }
        compose.onNodeWithText(context.getString(R.string.integrity_blocked_title))
            .assert(SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
        compose.onNodeWithText(context.getString(R.string.integrity_download_unavailable)).performScrollTo().assertIsDisplayed()
        compose.onNodeWithText(context.getString(R.string.integrity_download)).assertDoesNotExist()
        compose.onNodeWithText(context.getString(R.string.integrity_exit)).performScrollTo().assertIsDisplayed()
            .assertHasClickAction().performClick()
        assertEquals(1, exits); assertEquals(0, downloads)
    }

    @Test fun configuredLinkAndExitExposeSeparateActions() {
        var target = ""; var exits = 0
        val url = "https://github.com/example/project/releases/download/v1/app.apk"
        compose.setContent {
            LockoutScreen(LocalVerdict.Blocked(BlockReason.SERVER, url), onExit = { exits++ }, onDownload = { target = it })
        }
        compose.onNodeWithText(context.getString(R.string.integrity_reason_server)).assertIsDisplayed()
        compose.onNodeWithText(context.getString(R.string.integrity_download)).performScrollTo().assertHasClickAction().performClick()
        assertEquals(url, target); assertEquals(0, exits)
        compose.onNodeWithText(context.getString(R.string.integrity_exit)).performScrollTo().assertHasClickAction().performClick()
        assertEquals(1, exits)
    }
}
