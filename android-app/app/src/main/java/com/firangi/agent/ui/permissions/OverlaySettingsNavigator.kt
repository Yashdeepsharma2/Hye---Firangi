package com.firangi.agent.ui.permissions

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.provider.Settings

/** Open a system screen only after explicit user action; never grants permissions. */
internal fun openOverlaySettings(context: Context, launch: (Intent) -> Unit): Boolean {
    val packageUri = Uri.parse("package:${context.packageName}")
    val candidates = listOf(
        Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, packageUri),
        Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, packageUri),
    )
    for (intent in candidates) {
        try {
            launch(intent)
            return true
        } catch (_: ActivityNotFoundException) {
            // Some OEMs do not expose a dedicated overlay settings screen.
        } catch (_: SecurityException) {
            // Fallback may still be accessible; do not expose exception data.
        }
    }
    return false
}
