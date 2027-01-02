package com.firangi.agent.ui.sharing

import java.net.URI
import java.util.Locale

/** Bounded, user-entered initial URL and local filename; not a trust verdict on the source. */
internal data class DownloadSpec private constructor(val url: String, val host: String, val filename: String) {
    companion object {
        fun parse(url: String, filename: String): DownloadSpec? {
            if (url.length !in 1..2048 || url.any { it.code !in 33..126 } ||
                url.any { it in "?#\\\\" } || !filename.matches(Regex("[A-Za-z0-9][A-Za-z0-9._ -]{0,79}")) ||
                filename.endsWith('.') || filename.endsWith(' ')) return null
            return try {
                val parsed = URI(url)
                val host = parsed.host ?: return null
                val labels = host.split('.')
                if (parsed.scheme != "https" || parsed.rawUserInfo != null || parsed.port !in listOf(-1, 443) ||
                    parsed.rawQuery != null || parsed.rawFragment != null || labels.size < 2 || host.length > 253 ||
                    host.any { it.isUpperCase() } || host.matches(Regex("[0-9.]+")) ||
                    labels.any { !it.matches(Regex("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")) } ||
                    labels.last() in setOf("local", "localhost", "internal", "test", "invalid")) null
                else DownloadSpec(url, host.lowercase(Locale.ROOT), filename)
            } catch (_: IllegalArgumentException) { null }
              catch (_: java.net.URISyntaxException) { null }
        }
    }
}
