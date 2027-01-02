import android.content.Context
import android.os.Handler
import android.speech.tts.TextToSpeech
import android.speech.tts.Voice
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.ui.math.MathSpeech
import com.firangi.agent.ui.math.MathSpeechStatus
import com.firangi.agent.voice.ForegroundPresence
import com.firangi.agent.voice.TalkingIndicator
import java.util.Locale

fun main() {
    var status: MathSpeechStatus? = null
    val talking = mutableListOf<Boolean>()
    val listener: (Boolean) -> Unit = { talking.add(it) }
    TalkingIndicator.subscribe(listener)
    val speech = MathSpeech(Context()) { status = it }
    val localEnglish = Voice("english-india", Locale("en", "IN"), false)
    val networkHindi = Voice("network-hindi", Locale("hi", "IN"), true)
    TextToSpeech.offeredVoices = setOf(localEnglish, networkHindi)
    ForegroundPresence.activityResumed = true

    speech.play("private string", false, "en", StopRegistry.global.snapshot())
    check(status == MathSpeechStatus.UNAVAILABLE && TextToSpeech.last == null)
    val stale = StopRegistry.global.snapshot()
    StopRegistry.global.stop()
    speech.play("25", false, "en", stale)
    Handler.drain()
    check(status == MathSpeechStatus.STOPPED && TextToSpeech.last == null)

    speech.play("25", false, "en", StopRegistry.global.snapshot())
    val first = TextToSpeech.last!!
    first.init(); Handler.drain()
    check(first.selected === localEnglish && first.utterance == "Result 25")
    check(status == MathSpeechStatus.READING && talking.last() == false)
    first.listener!!.onStart("other-utterance"); Handler.drain()
    check(!talking.last())
    first.listener!!.onStart("firangi-math-answer"); Handler.drain()
    check(talking.last())
    StopRegistry.global.stop(); Handler.drain()
    check(first.stopped && first.shutdown && status == MathSpeechStatus.STOPPED && !talking.last())
    first.listener!!.onStart("firangi-math-answer"); first.listener!!.onDone("firangi-math-answer"); Handler.drain()
    check(status == MathSpeechStatus.STOPPED && !talking.last())

    speech.play("1", false, "hi", StopRegistry.global.snapshot())
    val noVoice = TextToSpeech.last!!
    noVoice.init(); Handler.drain()
    check(noVoice.utterance == null && noVoice.shutdown && status == MathSpeechStatus.NO_VOICE)

    speech.play("2", false, "en", StopRegistry.global.snapshot())
    val timed = TextToSpeech.last!!
    Handler.fireTimeouts()
    check(timed.shutdown && status == MathSpeechStatus.TIMED_OUT)
    timed.init(); Handler.drain()
    check(timed.utterance == null)

    speech.play("3", true, "en", StopRegistry.global.snapshot())
    val background = TextToSpeech.last!!
    ForegroundPresence.activityResumed = false
    background.init(); Handler.drain()
    check(background.utterance == null && background.shutdown && status == MathSpeechStatus.STOPPED)
    TalkingIndicator.unsubscribe(listener)
    println("Calculator speech fakes passed (no Android engine, device, privacy or accessibility validation).")
}
