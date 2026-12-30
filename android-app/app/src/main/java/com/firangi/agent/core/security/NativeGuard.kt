package com.firangi.agent.core.security

/** Heuristic signals only, never proof of integrity or an authorization decision. */
object NativeGuard {
    private val loaded: Boolean = try {
        System.loadLibrary("firangi_guard")
        true
    } catch (_: LinkageError) {
        false
    } catch (_: SecurityException) {
        false
    }

    private external fun nativeConfigurationVersion(): Int
    private external fun nativePublicLabel(): String
    private external fun nativeInspect(signer: String, expected: String): Int

    fun configuration(): NativeConfiguration? {
        if (!loaded) return null
        return try {
            NativeConfiguration(nativeConfigurationVersion(), nativePublicLabel())
        } catch (_: LinkageError) { null }
    }

    fun inspect(signer: String, expected: String): NativeSignals? {
        if (!loaded) return null
        return try {
            val flags = nativeInspect(signer, expected)
            if (flags < 0 || (flags and 15) != flags) null else NativeSignals(
                signerMismatch = (flags and 1) != 0,
                debuggerDetected = (flags and 2) != 0,
                instrumentationDetected = (flags and 4) != 0,
                unavailable = (flags and 8) != 0,
            )
        } catch (_: LinkageError) { null }
    }
}

data class NativeConfiguration(val version: Int, val publicLabel: String)
data class NativeSignals(val signerMismatch: Boolean, val debuggerDetected: Boolean,
                         val instrumentationDetected: Boolean, val unavailable: Boolean)
