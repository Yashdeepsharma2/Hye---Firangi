package com.firangi.agent.ui.sharing

import android.app.DownloadManager
import android.content.Context
import android.os.Build
import android.os.SystemClock
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

/** Public fixed URL, not user data; real emulator system download, never installation. */
@RunWith(AndroidJUnit4::class)
class DownloadManagerNetworkTest {
    @Test fun systemDownloadsPublicHttpsFileAndCleanupRemovesRequest() {
        assertTrue(Build.VERSION.SDK_INT >= 29)
        val context = ApplicationProvider.getApplicationContext<Context>()
        val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
        val name = "firangi-test-${UUID.randomUUID()}.ico"
        val spec = requireNotNull(DownloadSpec.parse("https://github.com/favicon.ico", name))
        val id = requireNotNull(AndroidDownload.enqueue(context, spec)) { "DownloadManager unavailable" }
        try {
            val deadline = SystemClock.elapsedRealtime() + 90_000
            var success = false
            while (SystemClock.elapsedRealtime() < deadline && !success) {
                manager.query(DownloadManager.Query().setFilterById(id)).use { cursor ->
                    assertTrue("Download request disappeared", cursor.moveToFirst())
                    val status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    if (status == DownloadManager.STATUS_FAILED) {
                        val reason = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))
                        fail("Synthetic HTTPS download failed with Android reason $reason")
                    }
                    success = status == DownloadManager.STATUS_SUCCESSFUL
                }
                if (!success) SystemClock.sleep(250)
            }
            assertTrue("Synthetic HTTPS download timed out", success)
            assertEquals(DownloadState.COMPLETE, AndroidDownloadControls.status(context, id))
            manager.openDownloadedFile(id).use { file -> assertTrue(file.statSize > 0) }
            assertTrue(AndroidDownloadControls.remove(context, id))
            assertNull(AndroidDownloadControls.status(context, id))
        } finally {
            // Cleanup is best effort even if an assertion above fails.
            manager.remove(id)
        }
        manager.query(DownloadManager.Query().setFilterById(id)).use { cursor -> assertFalse(cursor.moveToFirst()) }
    }
}
