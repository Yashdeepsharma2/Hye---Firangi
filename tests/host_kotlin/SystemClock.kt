package android.os
object SystemClock { @JvmField var now = 0L; @JvmStatic fun elapsedRealtime() = now }
