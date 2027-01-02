package android.speech.tts

import android.content.Context
import android.os.Bundle
import java.util.Locale

class Voice(val name: String, val locale: Locale, val isNetworkConnectionRequired: Boolean)
abstract class UtteranceProgressListener {
    abstract fun onStart(utteranceId: String?)
    abstract fun onDone(utteranceId: String?)
    abstract fun onError(utteranceId: String?)
    open fun onError(utteranceId: String?, errorCode: Int) { onError(utteranceId) }
    open fun onStop(utteranceId: String?, interrupted: Boolean) { }
}
class TextToSpeech(context: Context, private val initialize: (Int) -> Unit) {
    companion object {
        const val SUCCESS = 0
        const val ERROR = -1
        const val QUEUE_FLUSH = 0
        var last: TextToSpeech? = null
        var offeredVoices: Set<Voice> = emptySet()
    }
    init { last = this }
    val voices: Set<Voice> get() = offeredVoices
    var selected: Voice? = null
    var utterance: String? = null
    var stopped = false
    var shutdown = false
    var listener: UtteranceProgressListener? = null
    fun init(status: Int = SUCCESS) { initialize(status) }
    fun setVoice(voice: Voice): Int { selected = voice; return SUCCESS }
    fun setOnUtteranceProgressListener(value: UtteranceProgressListener): Int { listener = value; return SUCCESS }
    fun speak(text: String, queueMode: Int, params: Bundle?, utteranceId: String): Int { utterance = text; return SUCCESS }
    fun stop(): Int { stopped = true; return SUCCESS }
    fun shutdown() { shutdown = true }
}
