package com.firangi.agent.voice

/** Process-local visual hint from Firangi's own TTS callbacks; never carries speech text. */
object TalkingIndicator {
    private val active = mutableSetOf<Any>()
    private val listeners = mutableSetOf<(Boolean) -> Unit>()

    @Synchronized fun start(token: Any) {
        if (active.add(token)) notifyListeners()
    }
    @Synchronized fun stop(token: Any) {
        if (active.remove(token)) notifyListeners()
    }
    @Synchronized fun subscribe(listener: (Boolean) -> Unit) {
        listeners.add(listener)
        try { listener(active.isNotEmpty()) } catch (_: RuntimeException) { }
    }
    @Synchronized fun unsubscribe(listener: (Boolean) -> Unit) { listeners.remove(listener) }
    private fun notifyListeners() {
        val isTalking = active.isNotEmpty()
        listeners.toList().forEach { try { it(isTalking) } catch (_: RuntimeException) { } }
    }
}
