package com.firangi.agent.ui.supabase

import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.BuildConfig
import com.firangi.agent.MainActivity
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** No live authentication: mode launch restores only empty local preferences on a disposable emulator. */
@RunWith(AndroidJUnit4::class)
class SupabaseModeLaunchTest {
    @get:Rule val compose = createEmptyComposeRule()
    @Test fun optedInDebugBuildShowsSupabaseSignIn() {
        assertTrue(BuildConfig.DEBUG)
        if (!BuildConfig.SUPABASE_AUTH_EXPERIMENT) return
        ActivityScenario.launch(MainActivity::class.java).use {
            compose.waitUntil(15_000) {
                compose.onAllNodesWithText("Development build: Supabase user login only. Owner access and server features are not connected.")
                    .fetchSemanticsNodes().isNotEmpty()
            }
            compose.waitUntil(15_000) {
                compose.onAllNodesWithText("Create account").fetchSemanticsNodes().isNotEmpty()
            }
        }
    }
}
