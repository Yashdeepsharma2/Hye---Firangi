package com.firangi.agent.core.security

import java.io.File
import java.io.IOException
import java.security.MessageDigest

/** Local comparison only. This neither downloads nor authorizes installation. */
object UpdateDigestPreview {
    private val sha256 = Regex("[0-9a-f]{64}")

    /**
     * The expected digest must come from an independently authenticated release source.
     * A match does not verify APK signing, publisher, freshness or protect against file replacement.
     */
    fun matches(file: File, expected: String): Boolean {
        if (!sha256.matches(expected)) return false
        return try {
            if (!file.isFile) return false
            val actual = DexDigests.apkDigest(file)
            MessageDigest.isEqual(actual.toByteArray(Charsets.US_ASCII), expected.toByteArray(Charsets.US_ASCII))
        } catch (_: IOException) { false }
          catch (_: SecurityException) { false }
          catch (_: IllegalStateException) { false }
    }
}
