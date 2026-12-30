import android.content.Context
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.speech.SpeechRecognizer
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.*

fun main() {
    val context = Context()
    var message = ""
    var text: String? = null
    val preview = OnDeviceSpeechPreview(context) { a, b -> message = a; text = b }
    ForegroundPresence.activityResumed = true
    SpeechRecognizer.available = false
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    check(message.contains("No on-device")); check(SpeechRecognizer.last == null)
    SpeechRecognizer.available = true
    Build.VERSION.SDK_INT = 30
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    check(message.contains("Android 12")); check(SpeechRecognizer.last == null)
    Build.VERSION.SDK_INT = 35
    context.permission = -1
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    check(SpeechRecognizer.last == null)
    context.permission = 0
    val stale = StopRegistry.global.snapshot(); StopRegistry.global.stop()
    preview.start(SpeechSample.HINDI, stale); Handler.drain()
    check(message == "Recognition stopped."); check(SpeechRecognizer.last == null)
    preview.start(SpeechSample.HINDI, StopRegistry.global.snapshot())
    val first = SpeechRecognizer.last!!; check(first.started)
    first.listener.onReadyForSpeech(null); check(message == "Listening once…")
    first.listener.onResults(Bundle(arrayListOf("abc\u0000" + "x".repeat(400))))
    check(first.cancelled && first.destroyed); check(text == null)
    first.listener.onResults(Bundle(arrayListOf("stale"))); check(text == null)
    check(safeRecognitionText("  नमस्ते 👋  ") == "नमस्ते 👋")
    check(safeRecognitionText("x".repeat(301)) == null)
    check(safeRecognitionText("alarm\u0000") == null)
    check(safeRecognitionText("timer\u202e 1 minute") == null)
    check(safeRecognitionText("\uD800") == null)
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    val valid = SpeechRecognizer.last!!
    valid.listener.onResults(Bundle(arrayListOf("timer 2 minutes")))
    check(valid.cancelled && valid.destroyed && text == "timer 2 minutes")
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    val stopped = SpeechRecognizer.last!!; StopRegistry.global.stop()
    // Results arriving before the queued cancellation must also be rejected.
    stopped.listener.onResults(Bundle(arrayListOf("secret"))); Handler.drain()
    check(text == null); check(stopped.destroyed)
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    val old = SpeechRecognizer.last!!; StopRegistry.global.stop()
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    val fresh = SpeechRecognizer.last!!; Handler.drain()
    check(old.destroyed && fresh.started && !fresh.destroyed)
    old.listener.onResults(Bundle(arrayListOf("old result")))
    check(!fresh.destroyed)
    preview.cancel("Stopped explicitly.")
    check(fresh.destroyed)
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    val timed = SpeechRecognizer.last!!; Handler.fireTimeouts()
    check(timed.destroyed && message == "Recognition timed out.")
    preview.start(SpeechSample.ENGLISH, StopRegistry.global.snapshot())
    val paused = SpeechRecognizer.last!!; ForegroundPresence.activityResumed = false
    paused.listener.onResults(Bundle(arrayListOf("hidden")))
    check(paused.destroyed && text == null)
    println("Recognition controller host fakes passed (no Android provider or microphone execution).")
}
