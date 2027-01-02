package com.firangi.agent.ui.sharing

import android.app.Activity
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.net.Uri
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.compose.runtime.CompositionLocalProvider
import androidx.core.content.ContextCompat
import androidx.test.core.app.ApplicationProvider
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import org.junit.After
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.atomic.AtomicReference

/** Injected picker and viewer only; never sends a real document to another app. */
@RunWith(AndroidJUnit4::class)
class PdfViewUiTest {
    @get:Rule val compose = createComposeRule()
    private val priorPresence = ForegroundPresence.activityResumed
    private val selected = Uri.parse("content://com.example.synthetic.document/document/123")
    private var reply: ((Uri?) -> Unit)? = null
    private val opened = mutableListOf<Uri>()
    private var readable = true
    private var throwOnOpen = false
    private class ManualLifecycleOwner : LifecycleOwner {
        val registry = LifecycleRegistry(this)
        override val lifecycle: Lifecycle get() = registry
    }
    @After fun restore() { ForegroundPresence.activityResumed = priorPresence }
    private fun content(owner: LifecycleOwner? = null) {
        compose.setContent {
            val current = LocalLifecycleOwner.current
            CompositionLocalProvider(LocalLifecycleOwner provides (owner ?: current)) {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    PdfViewSectionContent(
                        pick = { reply = it },
                        canRead = { readable && it == selected },
                        openChooser = { if (throwOnOpen) throw IllegalStateException() else opened.add(it) },
                    )
                }
            }
        }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }
    private fun select() {
        compose.onNodeWithText("Choose PDF").performScrollTo().performClick()
        compose.runOnIdle { requireNotNull(reply)(selected) }
        compose.onNodeWithText("Review PDF viewer").performScrollTo().assertExists()
    }
    @Test fun handoffRequiresSeparateConfirmationAndIsSingleUse() {
        content(); select()
        compose.onNodeWithText("Review PDF viewer").performScrollTo().performClick()
        compose.runOnIdle { assertTrue(opened.isEmpty()) }
        compose.onNodeWithText("Cancel").performClick()
        compose.runOnIdle { assertTrue(opened.isEmpty()) }
        compose.onNodeWithText("Review PDF viewer").performScrollTo().performClick()
        compose.onNodeWithText("Open viewer chooser").performClick()
        compose.runOnIdle { assertEquals(listOf(selected), opened) }
        compose.onNodeWithText("Review PDF viewer").assertDoesNotExist()
    }
    @Test fun stopAndRevokedReadDenyHandoff() {
        content(); select()
        compose.onNodeWithText("Review PDF viewer").performScrollTo().performClick()
        compose.runOnIdle { StopRegistry.global.stop() }
        compose.onNodeWithText("Open viewer chooser").performClick()
        compose.runOnIdle { assertTrue(opened.isEmpty()) }
        select()
        compose.onNodeWithText("Review PDF viewer").performScrollTo().performClick()
        compose.runOnIdle { readable = false }
        compose.onNodeWithText("Open viewer chooser").performClick()
        compose.runOnIdle { assertTrue(opened.isEmpty()) }
    }
    @Test fun pickerPauseIsAllowedButLaterPauseClearsSelection() {
        val owner = ManualLifecycleOwner()
        compose.runOnIdle { owner.registry.currentState = Lifecycle.State.RESUMED }
        content(owner)
        compose.onNodeWithText("Choose PDF").performScrollTo().performClick()
        compose.runOnIdle {
            owner.registry.currentState = Lifecycle.State.STARTED
            requireNotNull(reply)(selected)
            owner.registry.currentState = Lifecycle.State.RESUMED
        }
        compose.onNodeWithText("Review PDF viewer").performScrollTo().assertExists()
        compose.runOnIdle { owner.registry.currentState = Lifecycle.State.STARTED }
        compose.onNodeWithText("Review PDF viewer").assertDoesNotExist()
        compose.runOnIdle { assertTrue(opened.isEmpty()) }
    }
    @Test fun cancelledPickerAndFailedChooserDoNotReplay() {
        content()
        compose.onNodeWithText("Choose PDF").performScrollTo().performClick()
        compose.runOnIdle { requireNotNull(reply)(null) }
        compose.onNodeWithText("Review PDF viewer").assertDoesNotExist()
        select(); compose.runOnIdle { throwOnOpen = true }
        compose.onNodeWithText("Review PDF viewer").performScrollTo().performClick()
        compose.onNodeWithText("Open viewer chooser").performClick()
        compose.onNodeWithText("Viewer chooser unavailable. No automatic retry was made.").performScrollTo().assertExists()
        compose.onNodeWithText("Review PDF viewer").assertDoesNotExist()
        compose.runOnIdle { assertTrue(opened.isEmpty()) }
    }
    @Test fun explicitSyntheticViewerGetsOnlySelectedReadGrant() {
        val target = ApplicationProvider.getApplicationContext<Context>()
        val testPackage = InstrumentationRegistry.getInstrumentation().context.packageName
        val uri = Uri.parse("content://${target.packageName}.sharefixture/selected")
        val received = AtomicReference<Intent?>(null)
        val action = "${target.packageName}.PDF_FIXTURE_RESULT"
        val receiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context, intent: Intent) { received.set(intent) }
        }
        ContextCompat.registerReceiver(target, receiver, IntentFilter(action), ContextCompat.RECEIVER_NOT_EXPORTED)
        val reply = PendingIntent.getBroadcast(target, 1, Intent(action).setPackage(target.packageName),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)
        try {
            @Suppress("DEPRECATION")
            val view = PdfView.chooser(uri).getParcelableExtra<Intent>(Intent.EXTRA_INTENT)!!
            view.component = ComponentName(testPackage, ShareProbeActivity::class.java.name)
            view.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            view.putExtra("fixture_result", reply)
            target.startActivity(view)
            compose.waitUntil(15_000) { received.get() != null }
            val data = received.get()!!
            assertTrue(data.getBooleanExtra("contents_ok", false))
            assertTrue(data.getBooleanExtra("selected_read", false))
            assertFalse(data.getBooleanExtra("sibling_read", true))
            assertFalse(data.getBooleanExtra("selected_write", true))
        } finally {
            reply.cancel()
            target.unregisterReceiver(receiver)
        }
    }
    @Test fun intentCarriesOnlySelectedUriWithReadGrant() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val picker = OpenPdfDocument().createIntent(context, Unit)
        assertEquals(Intent.ACTION_OPEN_DOCUMENT, picker.action)
        assertEquals("application/pdf", picker.type)
        assertTrue(picker.hasCategory(Intent.CATEGORY_OPENABLE))
        assertNull(OpenPdfDocument().parseResult(Activity.RESULT_CANCELED, Intent().setData(selected)))
        assertEquals(selected, OpenPdfDocument().parseResult(Activity.RESULT_OK, Intent().setData(selected)))
        val chooser = PdfView.chooser(selected)
        @Suppress("DEPRECATION")
        val view = chooser.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)!!
        assertEquals(Intent.ACTION_VIEW, view.action)
        assertEquals("application/pdf", view.type)
        assertEquals(selected, view.data)
        for (intent in listOf(view, chooser)) {
            assertEquals(1, intent.clipData!!.itemCount)
            assertEquals(selected, intent.clipData!!.getItemAt(0).uri)
            assertNotEquals(0, intent.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION)
            assertEquals(0, intent.flags and Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
            assertEquals(0, intent.flags and Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
            assertEquals(0, intent.flags and Intent.FLAG_GRANT_PREFIX_URI_PERMISSION)
        }
        try { PdfView.chooser(Uri.parse("file:///private/secret.pdf")); fail("file URI accepted") }
        catch (_: IllegalArgumentException) { }
    }
}
