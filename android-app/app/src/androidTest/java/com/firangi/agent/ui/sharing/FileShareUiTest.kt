package com.firangi.agent.ui.sharing

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.net.Uri
import androidx.core.content.ContextCompat
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import org.junit.After
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.util.concurrent.atomic.AtomicReference

/** Synthetic picker and receiver; these tests do not verify provider or delivery behavior. */
@RunWith(AndroidJUnit4::class)
class FileShareUiTest {
    @get:Rule val compose = createComposeRule()
    private val previousPresence = ForegroundPresence.activityResumed
    private val picked = mutableListOf<(Uri?) -> Unit>()
    private val sent = mutableListOf<Uri>()
    private val file = Uri.parse("content://example.invalid/document/123")
    private var readable = true
    private var failSend = false
    @After fun cleanup() { ForegroundPresence.activityResumed = previousPresence }
    private fun content() {
        compose.setContent {
            FileShareSectionContent(
                pick = { picked.add(it) }, canRead = { readable && it.scheme == "content" },
                openChooser = { if (failSend) throw SecurityException() else sent.add(it) },
            )
        }
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
    }
    private fun select() {
        compose.onNodeWithText("Choose file").performClick()
        compose.runOnIdle { picked.last().invoke(file) }
    }
    private fun confirm() {
        compose.onNodeWithText("Review file share").performClick()
        compose.onNodeWithText("Open share sheet").performClick()
    }
    @Test fun selectionAndExplicitConfirmationAreRequiredForEachHandoff() {
        content()
        select()
        compose.runOnIdle { assertTrue(sent.isEmpty()) }
        compose.onNodeWithText("Review file share").performClick()
        compose.onNodeWithText("Cancel").performClick()
        compose.runOnIdle { assertTrue(sent.isEmpty()) }
        confirm()
        compose.runOnIdle { assertEquals(listOf(file), sent) }
        compose.onNodeWithText("Review file share").assertDoesNotExist()
        select(); confirm()
        compose.runOnIdle { assertEquals(listOf(file, file), sent) }
    }
    @Test fun stopAndLostPermissionInvalidateSelection() {
        content(); select()
        compose.runOnIdle { StopRegistry.global.stop() }
        confirm()
        compose.runOnIdle { assertTrue(sent.isEmpty()) }
        select()
        compose.runOnIdle { readable = false }
        confirm()
        compose.runOnIdle { assertTrue(sent.isEmpty()) }
        compose.onNodeWithText("Selection expired or permission is unavailable. Choose the file again.").assertExists()
    }
    @Test fun stalePickerCallbackAndChooserErrorsDoNotSend() {
        content()
        compose.onNodeWithText("Choose file").performClick()
        compose.runOnIdle { picked[0].invoke(null) }
        compose.onNodeWithText("Choose file").performClick()
        compose.runOnIdle { picked[0].invoke(file) }
        compose.onNodeWithText("Review file share").assertDoesNotExist()
        compose.runOnIdle { picked[1].invoke(file); failSend = true }
        confirm()
        compose.onNodeWithText("Could not open the share sheet. Choose the file again.").assertExists()
        compose.runOnIdle { assertTrue(sent.isEmpty()) }
    }
    @Test fun receiverGetsOnlySelectedReadGrantOnEmulator() {
        val target = ApplicationProvider.getApplicationContext<Context>()
        val testPackage = InstrumentationRegistry.getInstrumentation().context.packageName
        val uri = Uri.parse("content://${target.packageName}.sharefixture/selected")
        val result = AtomicReference<Intent?>(null)
        val action = "${target.packageName}.SHARE_FIXTURE_RESULT"
        val receiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context, intent: Intent) { result.set(intent) }
        }
        ContextCompat.registerReceiver(target, receiver, IntentFilter(action), ContextCompat.RECEIVER_NOT_EXPORTED)
        val reply = PendingIntent.getBroadcast(target, 0, Intent(action).setPackage(target.packageName),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE)
        try {
            @Suppress("DEPRECATION")
            val send = FileShare.chooser(uri).getParcelableExtra<Intent>(Intent.EXTRA_INTENT)!!
            send.component = ComponentName(testPackage, ShareProbeActivity::class.java.name)
            send.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            send.putExtra("fixture_result", reply)
            target.startActivity(send)
            compose.waitUntil(15_000) { result.get() != null }
            val data = result.get()!!
            assertTrue(data.getBooleanExtra("contents_ok", false))
            assertTrue(data.getBooleanExtra("selected_read", false))
            assertFalse(data.getBooleanExtra("sibling_read", true))
            assertFalse(data.getBooleanExtra("selected_write", true))
        } finally {
            reply.cancel()
            target.unregisterReceiver(receiver)
        }
    }
    @Test fun pickerAndShareIntentsAreNarrowAndDoNotGrantWrite() {
        val base = ApplicationProvider.getApplicationContext<Context>()
        val picker = OpenOneDocument().createIntent(base, Unit)
        assertEquals(Intent.ACTION_OPEN_DOCUMENT, picker.action)
        assertTrue(picker.categories!!.contains(Intent.CATEGORY_OPENABLE))
        @Suppress("DEPRECATION")
        val chooser = FileShare.chooser(file)
        @Suppress("DEPRECATION")
        val send = chooser.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)!!
        assertEquals(Intent.ACTION_CHOOSER, chooser.action)
        assertEquals(Intent.ACTION_SEND, send.action)
        assertEquals("*/*", send.type)
        @Suppress("DEPRECATION")
        assertEquals(file, send.getParcelableExtra<Uri>(Intent.EXTRA_STREAM))
        assertEquals(1, send.clipData!!.itemCount)
        assertEquals(file, send.clipData!!.getItemAt(0).uri)
        assertEquals(file, chooser.clipData!!.getItemAt(0).uri)
        assertNull(send.data)
        assertNull(send.component)
        assertNull(send.`package`)
        for (intent in listOf(send, chooser)) {
            assertTrue(intent.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION != 0)
            assertEquals(0, intent.flags and (Intent.FLAG_GRANT_WRITE_URI_PERMISSION or
                Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or Intent.FLAG_GRANT_PREFIX_URI_PERMISSION))
        }
        val fake = object : ContextWrapper(base) {
            override fun checkUriPermission(uri: Uri, pid: Int, uid: Int, modeFlags: Int) =
                if (readable) PackageManager.PERMISSION_GRANTED else PackageManager.PERMISSION_DENIED
        }
        assertTrue(FileShare.canRead(fake, file))
        assertFalse(FileShare.canRead(fake, Uri.parse("file:///private/data")))
        assertFalse(FileShare.canRead(fake, Uri.parse("content://user@authority/path")))
        readable = false
        assertFalse(FileShare.canRead(fake, file))
    }
}
