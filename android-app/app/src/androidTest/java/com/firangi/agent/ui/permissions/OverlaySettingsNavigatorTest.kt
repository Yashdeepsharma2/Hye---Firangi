package com.firangi.agent.ui.permissions

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.provider.Settings
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class OverlaySettingsNavigatorTest {
    private val context = ApplicationProvider.getApplicationContext<Context>()

    @Test fun dedicatedSettingsAreTriedFirstAndArePackageScoped() {
        val seen = mutableListOf<Intent>()
        assertTrue(openOverlaySettings(context) { seen.add(it) })
        assertEquals(1, seen.size)
        assertEquals(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, seen[0].action)
        assertEquals("package:${context.packageName}", seen[0].data.toString())
    }

    @Test fun unavailableDedicatedScreenFallsBackToAppDetails() {
        val seen = mutableListOf<Intent>()
        assertTrue(openOverlaySettings(context) {
            seen.add(it)
            if (seen.size == 1) throw ActivityNotFoundException()
        })
        assertEquals(listOf(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Settings.ACTION_APPLICATION_DETAILS_SETTINGS),
            seen.map { it.action })
        assertEquals("package:${context.packageName}", seen.last().data.toString())
    }

    @Test fun missingOrForbiddenScreensFailWithoutLeakingErrors() {
        var calls = 0
        assertFalse(openOverlaySettings(context) { calls++; throw SecurityException("private") })
        assertEquals(2, calls)
    }
}
