package com.firangi.agent.core.notifications

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

/** Connection status is observational only; access is still controlled by Android. */
internal object OtpListenerStatus { @Volatile var connected: Boolean = false }

/** Reads only notifications posted by the selected package during an explicit in-memory task. */
class OtpNotificationListener : NotificationListenerService() {
    override fun onListenerConnected() { super.onListenerConnected(); OtpListenerStatus.connected = true }
    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return
        OtpWindow.accept(sbn.packageName) {
            val extras = sbn.notification.extras
            val text = extras?.getCharSequence(Notification.EXTRA_BIG_TEXT)
                ?: extras?.getCharSequence(Notification.EXTRA_TEXT)
            text?.toString()
        }
    }
    override fun onListenerDisconnected() { OtpListenerStatus.connected = false; OtpWindow.cancel(); super.onListenerDisconnected() }
    override fun onDestroy() { OtpListenerStatus.connected = false; OtpWindow.cancel(); super.onDestroy() }
}
