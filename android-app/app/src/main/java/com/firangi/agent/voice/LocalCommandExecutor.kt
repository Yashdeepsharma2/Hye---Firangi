package com.firangi.agent.voice

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.provider.AlarmClock
import android.provider.Settings
import com.firangi.agent.core.safety.StopRegistry

/** Must only be called after explicit confirmation, from a visible activity. */
object LocalCommandExecutor {
    fun execute(context: Context, proposal: LocalProposal, flashlight: FlashlightControl? = null,
                expectedEpoch: Long = -1L): String {
        // Best-effort final check: an external action can still race a subsequent stop.
        if (expectedEpoch >= 0 && StopRegistry.global.snapshot() != expectedEpoch) return "Action cancelled; review it again."
        val command = proposal.command
        if (command == LocalCommand.FLASHLIGHT_ON) return flashlight?.turnOn(expectedEpoch) ?: "Flashlight unavailable on this device."
        if (command == LocalCommand.FLASHLIGHT_OFF) return flashlight?.turnOff() ?: "Flashlight unavailable on this device."
        if (command == LocalCommand.BATTERY) {
            return try {
                val battery = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
                    ?: return "Battery information unavailable."
                val level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
                val scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, -1)
                if (scale <= 0 || level < 0 || level > scale) "Battery information unavailable."
                else "Battery: ${(level.toLong() * 100 / scale)}%."
            } catch (_: RuntimeException) { "Battery information unavailable." }
        }
        val intent = when (command) {
            LocalCommand.WIFI_SETTINGS -> Intent(Settings.ACTION_WIFI_SETTINGS)
            LocalCommand.BLUETOOTH_SETTINGS -> Intent(Settings.ACTION_BLUETOOTH_SETTINGS)
            LocalCommand.SOUND_SETTINGS -> Intent(Settings.ACTION_SOUND_SETTINGS)
            LocalCommand.DISPLAY_SETTINGS -> Intent(Settings.ACTION_DISPLAY_SETTINGS)
            LocalCommand.ACCESSIBILITY_SETTINGS -> Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)
            LocalCommand.NOTIFICATION_SETTINGS -> Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
            LocalCommand.LOCATION_SETTINGS -> Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS)
            LocalCommand.AIRPLANE_MODE_SETTINGS -> Intent(Settings.ACTION_AIRPLANE_MODE_SETTINGS)
            LocalCommand.DEVICE_SETTINGS -> Intent(Settings.ACTION_SETTINGS)
            LocalCommand.SHOW_ALARMS -> Intent(AlarmClock.ACTION_SHOW_ALARMS)
            // System resolver chooses an installed app; no arbitrary package, URL,
            // data, extras, or action inside that app is supplied.
            LocalCommand.OPEN_CALCULATOR -> Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_APP_CALCULATOR)
            LocalCommand.OPEN_CALENDAR -> Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_APP_CALENDAR)
            LocalCommand.TIMER -> {
                val minutes = proposal.minutes ?: return "Timer unavailable."
                if (minutes !in 1..60) return "Timer unavailable."
                Intent(AlarmClock.ACTION_SET_TIMER)
                    .putExtra(AlarmClock.EXTRA_LENGTH, minutes * 60).putExtra(AlarmClock.EXTRA_SKIP_UI, false)
            }
            LocalCommand.BATTERY -> return "Battery information unavailable."
            LocalCommand.FLASHLIGHT_ON, LocalCommand.FLASHLIGHT_OFF -> return "Flashlight unavailable on this device."
        }
        if (expectedEpoch >= 0 && StopRegistry.global.snapshot() != expectedEpoch) return "Action cancelled; review it again."
        return try { context.startActivity(intent); "Requested ${proposal.label.lowercase(java.util.Locale.ROOT)}. The system app controls what happens next." }
        catch (_: ActivityNotFoundException) { "No compatible system app is available." }
        catch (_: SecurityException) { "The system did not allow this action." }
        catch (_: RuntimeException) { "The system action could not be opened." }
    }
}
