package com.firangi.agent.voice

import java.util.Locale

/** Deliberately small typed-command grammar. Speech never feeds this parser. */
enum class LocalCommand(val label: String) {
    BATTERY("Show battery level"), WIFI_SETTINGS("Open Wi-Fi settings"),
    BLUETOOTH_SETTINGS("Open Bluetooth settings"), SOUND_SETTINGS("Open sound settings"),
    DISPLAY_SETTINGS("Open display settings"), SHOW_ALARMS("Open alarms"),
    TIMER("Request a timer in the clock app")
}

/** Immutable proposal binds the reviewed duration to the eventual intent. */
class LocalProposal private constructor(val command: LocalCommand, val minutes: Int?) {
    val label: String get() = if (command == LocalCommand.TIMER)
        "Request a $minutes-minute timer in the clock app" else command.label

    companion object {
        fun simple(command: LocalCommand): LocalProposal? =
            if (command == LocalCommand.TIMER) null else LocalProposal(command, null)
        fun timer(minutes: Int): LocalProposal? =
            if (minutes in 1..60) LocalProposal(LocalCommand.TIMER, minutes) else null
    }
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
        "अलार्म खोलो" to LocalCommand.SHOW_ALARMS
    )
    private val timerFirst = Regex("timer ([1-9]|[1-5][0-9]|60) (minute|minutes)")
    private val durationFirst = Regex("([1-9]|[1-5][0-9]|60) (minute|minutes) timer")

    fun parse(input: String): LocalProposal? {
        if (input.length > 80 || input.any { Character.isISOControl(it) }) return null
        val text = input.trim().lowercase(Locale.ROOT)
        commands[text]?.let { return LocalProposal.simple(it) }
        if (text == "एक मिनट टाइमर" || text == "ek minute timer") return LocalProposal.timer(1)
        val match = timerFirst.matchEntire(text) ?: durationFirst.matchEntire(text) ?: return null
        val minutes = match.groupValues[1].toIntOrNull() ?: return null
        val unit = match.groupValues[2]
        if ((minutes == 1) != (unit == "minute")) return null
        return LocalProposal.timer(minutes)
    }
}
