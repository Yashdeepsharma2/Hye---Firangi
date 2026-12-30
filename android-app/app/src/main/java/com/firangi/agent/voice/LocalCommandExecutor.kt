package com.firangi.agent.voice

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.provider.AlarmClock
import android.provider.Settings

/** Must only be called after explicit confirmation, from a visible activity. */
object LocalCommandExecutor {
    fun execute(context: Context, command: LocalCommand): String {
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
            LocalCommand.SHOW_ALARMS -> Intent(AlarmClock.ACTION_SHOW_ALARMS)
            LocalCommand.TIMER_ONE_MINUTE -> Intent(AlarmClock.ACTION_SET_TIMER)
                .putExtra(AlarmClock.EXTRA_LENGTH, 60).putExtra(AlarmClock.EXTRA_SKIP_UI, false)
            LocalCommand.BATTERY -> return "Battery information unavailable."
        }
        return try { context.startActivity(intent); "Requested ${command.label.lowercase()}. The system app controls what happens next." }
        catch (_: ActivityNotFoundException) { "No compatible system app is available." }
        catch (_: SecurityException) { "The system did not allow this action." }
        catch (_: RuntimeException) { "The system action could not be opened." }
    }
}
