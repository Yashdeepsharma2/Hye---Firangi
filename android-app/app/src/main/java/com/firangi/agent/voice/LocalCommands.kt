package com.firangi.agent.voice

import java.util.Locale

/** Deliberately tiny exact-match grammar. Never interpret arbitrary text or speech as an action. */
enum class LocalCommand(val label: String) {
    BATTERY("Show battery level"), WIFI_SETTINGS("Open Wi-Fi settings"),
    BLUETOOTH_SETTINGS("Open Bluetooth settings"), SOUND_SETTINGS("Open sound settings"),
    DISPLAY_SETTINGS("Open display settings"), SHOW_ALARMS("Open alarms"),
    TIMER_ONE_MINUTE("Request a one-minute timer in the clock app")
}
object LocalCommands {
    private val commands = mapOf(
        "battery" to LocalCommand.BATTERY, "battery status" to LocalCommand.BATTERY,
        "बैटरी" to LocalCommand.BATTERY, "बैटरी स्थिति" to LocalCommand.BATTERY,
        "wifi settings" to LocalCommand.WIFI_SETTINGS, "wi-fi settings" to LocalCommand.WIFI_SETTINGS,
        "वाईफाई सेटिंग" to LocalCommand.WIFI_SETTINGS, "wifi kholo" to LocalCommand.WIFI_SETTINGS,
        "bluetooth settings" to LocalCommand.BLUETOOTH_SETTINGS, "ब्लूटूथ सेटिंग" to LocalCommand.BLUETOOTH_SETTINGS,
        "sound settings" to LocalCommand.SOUND_SETTINGS, "volume settings" to LocalCommand.SOUND_SETTINGS,
        "आवाज़ सेटिंग" to LocalCommand.SOUND_SETTINGS, "volume kholo" to LocalCommand.SOUND_SETTINGS,
        "display settings" to LocalCommand.DISPLAY_SETTINGS, "brightness settings" to LocalCommand.DISPLAY_SETTINGS,
        "ब्राइटनेस सेटिंग" to LocalCommand.DISPLAY_SETTINGS, "brightness kholo" to LocalCommand.DISPLAY_SETTINGS,
        "alarms" to LocalCommand.SHOW_ALARMS, "open alarms" to LocalCommand.SHOW_ALARMS,
        "अलार्म खोलो" to LocalCommand.SHOW_ALARMS,
        "timer 1 minute" to LocalCommand.TIMER_ONE_MINUTE, "1 minute timer" to LocalCommand.TIMER_ONE_MINUTE,
        "एक मिनट टाइमर" to LocalCommand.TIMER_ONE_MINUTE, "ek minute timer" to LocalCommand.TIMER_ONE_MINUTE
    )
    fun parse(input: String): LocalCommand? {
        if (input.length > 80 || input.any { Character.isISOControl(it) }) return null
        return commands[input.trim().lowercase(Locale.ROOT)]
    }
}
