package android.speech
import android.content.Context
import android.content.Intent
import android.os.Bundle
interface RecognitionListener {
    fun onReadyForSpeech(params: Bundle?)
    fun onBeginningOfSpeech()
    fun onRmsChanged(rmsdB: Float)
    fun onBufferReceived(buffer: ByteArray?)
    fun onEndOfSpeech()
    fun onError(error: Int)
    fun onResults(results: Bundle?)
    fun onPartialResults(partialResults: Bundle?)
    fun onEvent(eventType: Int, params: Bundle?)
}
object RecognizerIntent {
    const val ACTION_RECOGNIZE_SPEECH = "recognize"
    const val EXTRA_LANGUAGE_MODEL = "model"
    const val LANGUAGE_MODEL_FREE_FORM = "free"
    const val EXTRA_LANGUAGE = "language"
    const val EXTRA_PREFER_OFFLINE = "offline"
    const val EXTRA_PARTIAL_RESULTS = "partial"
    const val EXTRA_MAX_RESULTS = "max"
}
class SpeechRecognizer {
    companion object {
        const val RESULTS_RECOGNITION = "results"
        var available = true
        var last: SpeechRecognizer? = null
        fun isOnDeviceRecognitionAvailable(context: Context) = available
        fun createOnDeviceSpeechRecognizer(context: Context) = SpeechRecognizer().also { last = it }
    }
    lateinit var listener: RecognitionListener
    var cancelled = false
    var destroyed = false
    var started = false
    fun setRecognitionListener(value: RecognitionListener) { listener = value }
    fun startListening(intent: Intent) { started = true }
    fun cancel() { cancelled = true }
    fun destroy() { destroyed = true }
}
