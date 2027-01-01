package com.firangi.agent.core.accessibility

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.view.accessibility.AccessibilityEvent

internal object AccessibilitySetupStatus {
    @Volatile var connected: Boolean = false
}

/** Setup-only service. It does not inspect events, retrieve content or perform actions. */
class FirangiAccessibilityService : AccessibilityService() {
    override fun onServiceConnected() {
        super.onServiceConnected()
        AccessibilitySetupStatus.connected = true
    }
    override fun onUnbind(intent: Intent?): Boolean {
        AccessibilitySetupStatus.connected = false
        return super.onUnbind(intent)
    }
    override fun onDestroy() {
        AccessibilitySetupStatus.connected = false
        super.onDestroy()
    }
    override fun onAccessibilityEvent(event: AccessibilityEvent?) = Unit
    override fun onInterrupt() = Unit
}
