package com.firangi.agent.ui.permissions

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID

@RunWith(AndroidJUnit4::class)
class FeatureChannelsTest {
    @Test fun distinctChannelsReflectBlockedAllowedAndNotYetCreated() {
        val manager = ApplicationProvider.getApplicationContext<Context>().getSystemService(NotificationManager::class.java)
        val id = "synthetic_" + UUID.randomUUID().toString()
        val blocked = "${id}_blocked"
        val allowed = "${id}_allowed"
        assertNotEquals(FeatureChannels.PROJECTION, FeatureChannels.MICROPHONE)
        try {
            assertTrue(FeatureChannels.available(manager, id))
            manager.createNotificationChannel(NotificationChannel(blocked, "Synthetic blocked", NotificationManager.IMPORTANCE_NONE))
            manager.createNotificationChannel(NotificationChannel(allowed, "Synthetic allowed", NotificationManager.IMPORTANCE_LOW))
            assertFalse(FeatureChannels.available(manager, blocked))
            assertTrue(FeatureChannels.available(manager, allowed))
        } finally {
            manager.deleteNotificationChannel(blocked)
            manager.deleteNotificationChannel(allowed)
        }
    }
}
