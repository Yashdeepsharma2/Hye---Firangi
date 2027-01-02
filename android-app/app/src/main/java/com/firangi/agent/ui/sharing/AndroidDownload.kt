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

/** A status snapshot, not a guarantee about what happens after the query. */
internal enum class DownloadState { PENDING, RUNNING, PAUSED, COMPLETE, FAILED }

/** Only call with the ID returned by this screen's own successful enqueue. */
internal object AndroidDownloadControls {
    fun status(context: Context, id: Long): DownloadState? {
        if (id <= 0) return null
        return try {
            val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as? DownloadManager ?: return null
            manager.query(DownloadManager.Query().setFilterById(id))?.use { cursor ->
                if (!cursor.moveToFirst()) return null
                when (cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))) {
                    DownloadManager.STATUS_PENDING -> DownloadState.PENDING
                    DownloadManager.STATUS_RUNNING -> DownloadState.RUNNING
                    DownloadManager.STATUS_PAUSED -> DownloadState.PAUSED
                    DownloadManager.STATUS_SUCCESSFUL -> DownloadState.COMPLETE
                    DownloadManager.STATUS_FAILED -> DownloadState.FAILED
                    else -> null
                }
            }
        } catch (_: RuntimeException) { null }
    }

    /** Android may delete a completed file too; this is not secure erasure. */
    fun remove(context: Context, id: Long): Boolean {
        if (id <= 0) return false
        return try {
            val manager = context.getSystemService(Context.DOWNLOAD_SERVICE) as? DownloadManager ?: return false
            manager.remove(id) == 1
        } catch (_: RuntimeException) { false }
    }
}
