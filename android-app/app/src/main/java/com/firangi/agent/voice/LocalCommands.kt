package com.firangi.agent.voice

import java.util.Locale

/** Deliberately small exact-command grammar; parsing never executes an action. */
enum class LocalCommand(val label: String) {
    BATTERY("Show battery level"), FLASHLIGHT_ON("Request flashlight on"),
    FLASHLIGHT_OFF("Request flashlight off"), WIFI_SETTINGS("Open Wi-Fi settings"),
    BLUETOOTH_SETTINGS("Open Bluetooth settings"), SOUND_SETTINGS("Open sound settings"),
    DISPLAY_SETTINGS("Open display settings"), ACCESSIBILITY_SETTINGS("Open accessibility settings"),
    NOTIFICATION_SETTINGS("Open this app’s notification settings"), LOCATION_SETTINGS("Open location settings"),
    AIRPLANE_MODE_SETTINGS("Open airplane mode settings"), DEVICE_SETTINGS("Open device settings"),
    SHOW_ALARMS("Open alarms"), OPEN_CALCULATOR("Open a calculator app"),
    OPEN_CALENDAR("Open a calendar app"), TIMER("Request a timer in the clock app")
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
        "flashlight on" to LocalCommand.FLASHLIGHT_ON, "torch on" to LocalCommand.FLASHLIGHT_ON,
        "flashlight off" to LocalCommand.FLASHLIGHT_OFF, "torch off" to LocalCommand.FLASHLIGHT_OFF,
        "टॉर्च चालू" to LocalCommand.FLASHLIGHT_ON, "टॉर्च बंद" to LocalCommand.FLASHLIGHT_OFF,
        "battery" to LocalCommand.BATTERY, "battery status" to LocalCommand.BATTERY,
        "बैटरी" to LocalCommand.BATTERY, "बैटरी स्थिति" to LocalCommand.BATTERY,
        "wifi settings" to LocalCommand.WIFI_SETTINGS, "wi-fi settings" to LocalCommand.WIFI_SETTINGS,
        "वाईफाई सेटिंग" to LocalCommand.WIFI_SETTINGS, "wifi kholo" to LocalCommand.WIFI_SETTINGS,
        "bluetooth settings" to LocalCommand.BLUETOOTH_SETTINGS, "ब्लूटूथ सेटिंग" to LocalCommand.BLUETOOTH_SETTINGS,
        "sound settings" to LocalCommand.SOUND_SETTINGS, "volume settings" to LocalCommand.SOUND_SETTINGS,
        "आवाज़ सेटिंग" to LocalCommand.SOUND_SETTINGS, "volume kholo" to LocalCommand.SOUND_SETTINGS,
        "display settings" to LocalCommand.DISPLAY_SETTINGS, "brightness settings" to LocalCommand.DISPLAY_SETTINGS,
        "ब्राइटनेस सेटिंग" to LocalCommand.DISPLAY_SETTINGS, "brightness kholo" to LocalCommand.DISPLAY_SETTINGS,
        "accessibility settings" to LocalCommand.ACCESSIBILITY_SETTINGS,
        "एक्सेसिबिलिटी सेटिंग" to LocalCommand.ACCESSIBILITY_SETTINGS,
        "notification settings" to LocalCommand.NOTIFICATION_SETTINGS,
        "नोटिफिकेशन सेटिंग" to LocalCommand.NOTIFICATION_SETTINGS,
        "location settings" to LocalCommand.LOCATION_SETTINGS,
        "लोकेशन सेटिंग" to LocalCommand.LOCATION_SETTINGS,
        "airplane mode settings" to LocalCommand.AIRPLANE_MODE_SETTINGS,
        "एयरप्लेन मोड सेटिंग" to LocalCommand.AIRPLANE_MODE_SETTINGS,
        "device settings" to LocalCommand.DEVICE_SETTINGS, "settings kholo" to LocalCommand.DEVICE_SETTINGS,
        "डिवाइस सेटिंग" to LocalCommand.DEVICE_SETTINGS,
        "open calculator" to LocalCommand.OPEN_CALCULATOR, "कैलकुलेटर खोलो" to LocalCommand.OPEN_CALCULATOR,
        "open calendar" to LocalCommand.OPEN_CALENDAR, "कैलेंडर खोलो" to LocalCommand.OPEN_CALENDAR,
        "alarms" to LocalCommand.SHOW_ALARMS, "open alarms" to LocalCommand.SHOW_ALARMS,
        "अलार्म खोलो" to LocalCommand.SHOW_ALARMS,
        // Exact review-only Hindi aliases: these propose opening settings, never changing them.
        "बैटरी स्थिति दिखाओ" to LocalCommand.BATTERY,
        "टॉर्च चालू करो" to LocalCommand.FLASHLIGHT_ON, "टॉर्च बंद करो" to LocalCommand.FLASHLIGHT_OFF,
        "वाईफाई सेटिंग खोलो" to LocalCommand.WIFI_SETTINGS,
        "ब्लूटूथ सेटिंग खोलो" to LocalCommand.BLUETOOTH_SETTINGS,
        "आवाज़ सेटिंग खोलो" to LocalCommand.SOUND_SETTINGS,
        "डिस्प्ले सेटिंग खोलो" to LocalCommand.DISPLAY_SETTINGS,
        "एक्सेसिबिलिटी सेटिंग खोलो" to LocalCommand.ACCESSIBILITY_SETTINGS,
        "नोटिफिकेशन सेटिंग खोलो" to LocalCommand.NOTIFICATION_SETTINGS,
        "लोकेशन सेटिंग खोलो" to LocalCommand.LOCATION_SETTINGS,
        "एयरप्लेन मोड सेटिंग खोलो" to LocalCommand.AIRPLANE_MODE_SETTINGS,
        "डिवाइस सेटिंग खोलो" to LocalCommand.DEVICE_SETTINGS
    )
    private val timerFirst = Regex("timer ([1-9]|[1-5][0-9]|60) (minute|minutes)")
    private val durationFirst = Regex("([1-9]|[1-5][0-9]|60) (minute|minutes) timer")
    private val hindiTimerFirst = Regex("टाइमर ([1-9]|[1-5][0-9]|60) मिनट")
    private val hindiDurationFirst = Regex("([1-9]|[1-5][0-9]|60) मिनट टाइमर")

    fun parse(input: String): LocalProposal? {
        if (input.length > 80 || input.any { Character.isISOControl(it) }) return null
        val text = input.trim().lowercase(Locale.ROOT)
        commands[text]?.let { return LocalProposal.simple(it) }
        if (text == "एक मिनट टाइमर" || text == "ek minute timer") return LocalProposal.timer(1)
        // Normalize only Hindi numerals for the exact Hindi phrases. Reject mixed
        // scripts to avoid silently interpreting an ambiguous duration.
        val hasHindiDigits = text.any { it in '०'..'९' }
        val hasAsciiDigits = text.any { it in '0'..'9' }
        if (hasHindiDigits && hasAsciiDigits) return null
        val hindiText = if (hasHindiDigits) text.map { ch ->
            if (ch in '०'..'९') ('0'.code + (ch.code - '०'.code)).toChar() else ch
        }.joinToString("") else text
        val hindiMatch = hindiTimerFirst.matchEntire(hindiText) ?: hindiDurationFirst.matchEntire(hindiText)
        if (hindiMatch != null) return LocalProposal.timer(hindiMatch.groupValues[1].toInt())
        val match = timerFirst.matchEntire(text) ?: durationFirst.matchEntire(text) ?: return null
        val minutes = match.groupValues[1].toIntOrNull() ?: return null
        val unit = match.groupValues[2]
        if ((minutes == 1) != (unit == "minute")) return null
        return LocalProposal.timer(minutes)
    }
}
