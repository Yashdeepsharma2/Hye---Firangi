package com.firangi.agent.ui.sharing

import android.app.Activity
import android.app.PendingIntent
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.os.Process

/** Receiver in the test APK/UID, not a production share target. */
class ShareProbeActivity : Activity() {
    @Suppress("DEPRECATION")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val selected = intent.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)
        val sibling = selected?.buildUpon()?.path("/sibling")?.build()
        fun granted(uri: Uri?, flag: Int) = uri != null &&
            checkUriPermission(uri, Process.myPid(), Process.myUid(), flag) == PackageManager.PERMISSION_GRANTED
        val contents = try { selected?.let { contentResolver.openInputStream(it)?.bufferedReader()?.use { reader -> reader.readText() } } }
                       catch (_: Exception) { null }
        val result = Intent().putExtra("selected_read", granted(selected, Intent.FLAG_GRANT_READ_URI_PERMISSION))
            .putExtra("sibling_read", granted(sibling, Intent.FLAG_GRANT_READ_URI_PERMISSION))
            .putExtra("selected_write", granted(selected, Intent.FLAG_GRANT_WRITE_URI_PERMISSION))
            .putExtra("contents_ok", contents == "Synthetic fixture only")
        intent.getParcelableExtra<PendingIntent>("fixture_result")?.send(this, 0, result)
        finish()
    }
}
