package com.firangi.agent.core.manifest

import android.content.ComponentName
import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.content.res.XmlResourceParser
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.xmlpull.v1.XmlPullParser

/** Checks the installed merged dev-debug manifest, not a signed release artifact. */
@RunWith(AndroidJUnit4::class)
class MergedManifestTest {
    @Suppress("DEPRECATION")
    @Test fun mergedDebugManifestRetainsPrivacyAndComponentBoundaries() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val pm = context.packageManager
        val info = pm.getPackageInfo(context.packageName, PackageManager.GET_PERMISSIONS)
        val permissions = requireNotNull(info.requestedPermissions).toSet()
        assertTrue("Internet required", "android.permission.INTERNET" in permissions)
        for (restricted in listOf("android.permission.READ_SMS", "android.permission.SEND_SMS",
            "android.permission.READ_CONTACTS", "android.permission.READ_CALL_LOG")) {
            assertFalse("Unexpected sensitive permission: $restricted", restricted in permissions)
        }
        val app = info.applicationInfo!!
        assertEquals(0, app.flags and ApplicationInfo.FLAG_ALLOW_BACKUP)
        assertEquals(0, app.flags and ApplicationInfo.FLAG_USES_CLEARTEXT_TRAFFIC)
        assertFalse(android.security.NetworkSecurityPolicy.getInstance().isCleartextTrafficPermitted)

        fun service(name: String): ServiceInfo = pm.getServiceInfo(
            ComponentName(context.packageName, "com.firangi.agent.$name"), PackageManager.GET_META_DATA)
        val accessibility = service("core.accessibility.FirangiAccessibilityService")
        assertTrue(accessibility.exported)
        assertEquals("android.permission.BIND_ACCESSIBILITY_SERVICE", accessibility.permission)
        val listener = service("core.notifications.OtpNotificationListener")
        assertTrue(listener.exported)
        assertEquals("android.permission.BIND_NOTIFICATION_LISTENER_SERVICE", listener.permission)
        for (name in listOf("core.capture.ProjectionService", "overlay.OverlayService", "voice.MicSelfTestService")) {
            assertFalse("Internal service exported: $name", service(name).exported)
        }
        val config: XmlResourceParser = accessibility.loadXmlMetaData(pm, "android.accessibilityservice")!!
        try {
            while (config.next() != XmlPullParser.START_TAG && config.eventType != XmlPullParser.END_DOCUMENT) { }
            assertEquals("accessibility-service", config.name)
            assertFalse(config.getAttributeBooleanValue("http://schemas.android.com/apk/res/android", "canRetrieveWindowContent", true))
            assertFalse(config.getAttributeBooleanValue("http://schemas.android.com/apk/res/android", "canPerformGestures", true))
        } finally { config.close() }
    }
}
