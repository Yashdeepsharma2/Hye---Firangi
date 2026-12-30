package com.firangi.agent.core.notifications

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

/** Reads only notifications posted by the selected package during an explicit in-memory task. */
class OtpNotificationListener : NotificationListenerService() {
    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return
        OtpWindow.accept(sbn.packageName) {
            val extras = sbn.notification.extras
            val text = extras?.getCharSequence(Notification.EXTRA_BIG_TEXT)
                ?: extras?.getCharSequence(Notification.EXTRA_TEXT)
            text?.toString()
        }
    }
    override fun onListenerDisconnected() { OtpWindow.cancel(); super.onListenerDisconnected() }
    override fun onDestroy() { OtpWindow.cancel(); super.onDestroy() }
}
