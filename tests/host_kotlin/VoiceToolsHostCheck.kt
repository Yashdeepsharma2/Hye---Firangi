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
        "अलार्म खोलो" to LocalCommand.SHOW_ALARMS,
        "एक मिनट टाइमर" to LocalCommand.TIMER_ONE_MINUTE,
        "ek minute timer" to LocalCommand.TIMER_ONE_MINUTE
    )
    commands.forEach { (phrase, command) -> check(LocalCommands.parse(phrase) == command) }
    val original = Locale.getDefault()
    try { Locale.setDefault(Locale.forLanguageTag("tr-TR")); check(LocalCommands.parse("WIFI SETTINGS") == LocalCommand.WIFI_SETTINGS) }
    finally { Locale.setDefault(original) }
    listOf("battery and timer 1 minute", "do wifi settings", "wifi settings\n", "timer 2 minutes", "", "a".repeat(81), "बैटरी\u0000").forEach {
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
