package com.firangi.agent.ui.sharing

import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Process

/** Android receives only the one user-selected content URI, with read access. */
internal object FileShare {
    fun canRead(context: Context, uri: Uri): Boolean = try {
        uri.scheme == "content" && !uri.authority.isNullOrBlank() &&
            !uri.authority!!.contains('@') &&
            context.checkUriPermission(uri, Process.myPid(), Process.myUid(),
                Intent.FLAG_GRANT_READ_URI_PERMISSION) == PackageManager.PERMISSION_GRANTED
    } catch (_: RuntimeException) { false }

    fun chooser(uri: Uri): Intent {
        require(uri.scheme == "content" && !uri.authority.isNullOrBlank() && !uri.authority!!.contains('@'))
        val clip = ClipData.newRawUri("", uri)
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "*/*"
            putExtra(Intent.EXTRA_STREAM, uri)
            clipData = clip
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        return Intent.createChooser(send, "Choose an app to share with").apply {
            clipData = clip
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
    }
}
