package com.firangi.agent.ui.permissions

import android.app.NotificationManager

/** IDs shared by the dashboard and foreground services. No notification is posted here. */
object FeatureChannels {
    const val PROJECTION = "projection_session"
    const val MICROPHONE = "mic_self_test"

    /** A missing channel has not been created yet; the service checks it again after creating it. */
    fun available(manager: NotificationManager, id: String): Boolean =
        manager.getNotificationChannel(id)?.importance != NotificationManager.IMPORTANCE_NONE
}
