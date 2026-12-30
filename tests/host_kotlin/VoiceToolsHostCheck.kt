import com.firangi.agent.voice.*
import com.firangi.agent.core.safety.CooperativeStopRegistry
import java.util.Locale

fun main() {
    val commands = listOf(
        "battery" to LocalCommand.BATTERY, "बैटरी" to LocalCommand.BATTERY,
        " WIFI SETTINGS " to LocalCommand.WIFI_SETTINGS, "wifi kholo" to LocalCommand.WIFI_SETTINGS,
        "ब्लूटूथ सेटिंग" to LocalCommand.BLUETOOTH_SETTINGS,
        "volume settings" to LocalCommand.SOUND_SETTINGS,
        "brightness settings" to LocalCommand.DISPLAY_SETTINGS,
        "accessibility settings" to LocalCommand.ACCESSIBILITY_SETTINGS,
        "एक्सेसिबिलिटी सेटिंग" to LocalCommand.ACCESSIBILITY_SETTINGS,
        "notification settings" to LocalCommand.NOTIFICATION_SETTINGS,
        "नोटिफिकेशन सेटिंग" to LocalCommand.NOTIFICATION_SETTINGS,
        "location settings" to LocalCommand.LOCATION_SETTINGS,
        "लोकेशन सेटिंग" to LocalCommand.LOCATION_SETTINGS,
        "airplane mode settings" to LocalCommand.AIRPLANE_MODE_SETTINGS,
        "एयरप्लेन मोड सेटिंग" to LocalCommand.AIRPLANE_MODE_SETTINGS,
        "device settings" to LocalCommand.DEVICE_SETTINGS, "settings kholo" to LocalCommand.DEVICE_SETTINGS,
        "अलार्म खोलो" to LocalCommand.SHOW_ALARMS
    )
    commands.forEach { (phrase, command) -> check(LocalCommands.parse(phrase)?.command == command) }
    val timers = listOf("timer 1 minute" to 1, "1 minute timer" to 1, "एक मिनट टाइमर" to 1,
        "ek minute timer" to 1, "timer 2 minutes" to 2, "60 minutes timer" to 60,
        "टाइमर २ मिनट" to 2, "३० मिनट टाइमर" to 30, "टाइमर 60 मिनट" to 60)
    timers.forEach { (phrase, minutes) ->
        val proposal = LocalCommands.parse(phrase)!!
        check(proposal.command == LocalCommand.TIMER && proposal.minutes == minutes)
        check(proposal.label.contains("$minutes-minute"))
    }
    for (minutes in 1..60) {
        val unit = if (minutes == 1) "minute" else "minutes"
        check(LocalCommands.parse("timer $minutes $unit")?.minutes == minutes)
        check(LocalCommands.parse("$minutes $unit timer")?.minutes == minutes)
    }
    check(LocalProposal.timer(0) == null && LocalProposal.timer(61) == null)
    check(LocalProposal.simple(LocalCommand.TIMER) == null)
    check(LocalProposal.simple(LocalCommand.BATTERY)?.minutes == null)
    val original = Locale.getDefault()
    try { Locale.setDefault(Locale.forLanguageTag("tr-TR")); check(LocalCommands.parse("WIFI SETTINGS")?.command == LocalCommand.WIFI_SETTINGS) }
    finally { Locale.setDefault(original) }
    listOf("enable location", "turn on airplane mode", "disable notifications", "accessibility settings and wifi settings", "battery and timer 1 minute", "do wifi settings", "wifi settings\n", "timer 0 minutes", "timer 61 minutes", "timer 01 minute", "timer 1 minutes", "timer 2 minute",
        "टाइमर ० मिनट", "६१ मिनट टाइमर", "टाइमर ०१ मिनट", "टाइमर ६0 मिनट", "timer -1 minute", "timer 1.5 minutes", "timer 999999999999999999 minutes", "timer 1 minute and wifi settings", "", "a".repeat(81), "बैटरी\u0000").forEach {
        check(LocalCommands.parse(it) == null)
    }
    check(SpeechOptions(SpeechSample.ENGLISH).valid())
    check(SpeechOptions(SpeechSample.HINDI, .5f, 1.5f).valid())
    check(!SpeechOptions(SpeechSample.HINDI, Float.NaN, 1f).valid())
    check(!SpeechOptions(SpeechSample.ENGLISH, 1f, 1.51f).valid())
    check(SpeechSample.ENGLISH.locale.toLanguageTag() == "en-IN")
    check(SpeechSample.HINDI.locale.toLanguageTag() == "hi-IN")
    val stop = CooperativeStopRegistry()
    val consent = stop.snapshot(); stop.stop()
    var cancelled = false
    check(stop.register(consent) { cancelled = true } == null && cancelled)
    println("Local exact command, sample options and stale-consent host checks passed (no Android execution).")
}
