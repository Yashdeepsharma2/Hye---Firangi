package com.firangi.agent.ui.permissions

import android.content.Context
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import org.junit.After
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

/** UI disclosure presence and cancellation, not a legal or accessibility review. */
@RunWith(AndroidJUnit4::class)
class PermissionDisclosureTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val fileName = "disclosure_test_" + UUID.randomUUID()
    @After fun cleanup() { context.deleteSharedPreferences(fileName) }

    @Test fun explanationsAreShownAndCanBeCancelledBeforeSystemSettings() {
        compose.setContent { PermissionDashboard(SecureStore(context, fileName), onBack = {}) }
        compose.onNodeWithText("Package match sender ya login request ko verify nahi karta.", substring = true)
            .performScrollTo().assertExists()
        val cases = listOf(
            "mic_setup" to "Microphone optional hai. Aap mana kar sakte hain; explicit confirmation se 10-second mic test ya alag system recognition preview shuru ho sakta hai.",
            "notifications_setup" to "Updates aur visible screen-session controls ke liye notifications chahiye. Aap mana kar sakte hain.",
            "overlay_setup" to "Overlay future floating controls ko doosri apps ke upar dikhane dega. Settings mein khud allow ya deny karein.",
            "accessibility_setup" to "Android accessibility access bahut sensitive hai. Filhaal service kuch read ya automate nahi karti. Sirf aap Settings se enable kar sakte hain.",
            "listener_setup" to "Notification access se system app ko private messages aur OTPs tak pahunch de sakta hai. Firangi sirf explicit one-time task mein chune package ki nayi notification padhta hai; koi upload ya history nahi. Kabhi bhi Settings se revoke karein.",
            "projection_setup" to "Screen content sensitive ho sakta hai. Android se har baar consent maanga jayega. Is experimental session mein koi frame read, save ya send nahi hota; notification se pause/stop karein.",
            "battery_setup" to "Battery optimization settings optional hain; badalne se battery zyada kharch ho sakti hai. Koi exemption automatic nahi di jayegi."
        )
        for ((tag, text) in cases) {
            compose.onNodeWithTag(tag).performScrollTo().performClick()
            compose.onNodeWithText("Pehle samjhein").assertExists()
            compose.onNodeWithText(text).assertExists()
            compose.onNodeWithText("Not now").performClick()
            compose.onNodeWithText("Pehle samjhein").assertDoesNotExist()
        }
    }
}
