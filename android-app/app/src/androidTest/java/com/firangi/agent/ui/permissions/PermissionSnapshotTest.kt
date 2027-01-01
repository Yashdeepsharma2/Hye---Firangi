package com.firangi.agent.ui.permissions

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import org.junit.After
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Initial UI state against real platform APIs; does not change runtime permissions. */
@RunWith(AndroidJUnit4::class)
class PermissionSnapshotTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val fileName = "permission_snapshot_" + UUID.randomUUID()
    @After fun cleanup() { context.deleteSharedPreferences(fileName) }

    @Test fun dashboardMatchesCurrentMicrophoneAndNotificationState() {
        val micAllowed = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        val notificationAllowed = NotificationManagerCompat.from(context).areNotificationsEnabled() &&
            (Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED)
        compose.setContent { PermissionDashboard(SecureStore(context, fileName), onBack = {}) }
        compose.onNodeWithTag("mic_permission_status").assertTextEquals(if (micAllowed) "Allowed" else "Not allowed")
        compose.onNodeWithTag("notification_permission_status").assertTextEquals(if (notificationAllowed) "Allowed" else "Not allowed")
    }
}
