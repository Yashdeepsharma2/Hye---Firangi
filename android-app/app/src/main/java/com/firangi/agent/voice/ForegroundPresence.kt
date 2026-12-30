package com.firangi.agent.voice

/** Process-local hint; Android's while-in-use/foreground-service checks remain authoritative. */
object ForegroundPresence { @Volatile var activityResumed: Boolean = false }
