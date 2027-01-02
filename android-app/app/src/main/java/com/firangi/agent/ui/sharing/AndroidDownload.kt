package com.firangi.agent.ui.sharing

import android.app.DownloadManager
import android.content.Context
import android.net.Uri
import android.os.Build
import android.os.Environment

/** Android's DownloadManager owns the transfer, storage, redirects and notification. */
internal object AndroidDownload {
    fun enqueue(context: Context, spec: DownloadSpec): Long? {
        if (Build.VERSION.SDK_INT < 29 || DownloadSpec.parse(spec.url, spec.filename) != spec) return null
        return try {
            val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as? DownloadManager ?: return null
            val request = DownloadManager.Request(Uri.parse(spec.url))
                .setTitle(spec.filename)
                .setDescription("Download requested by you")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, spec.filename)
            manager.enqueue(request)
        } catch (_: RuntimeException) { null }
    }
}
