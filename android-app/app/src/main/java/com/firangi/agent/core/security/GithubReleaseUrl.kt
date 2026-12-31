package com.firangi.agent.core.security

import java.net.URI

/** Syntax only: does not verify repository ownership, provenance or APK signing. */
internal object GithubReleaseUrl {
    private val path = Regex(
        "/[A-Za-z0-9][A-Za-z0-9_-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}" +
            "/releases/download/[A-Za-z0-9][A-Za-z0-9._+-]{0,127}/[A-Za-z0-9][A-Za-z0-9._-]{0,199}\\.apk",
        RegexOption.IGNORE_CASE,
    )

    fun validate(value: String): String? = try {
        val url = URI(value)
        if (value.length <= 2048 && value.all { it.code in 33..126 } &&
            value.none { it in "?#%\\\\" } && url.scheme == "https" &&
            url.rawAuthority?.lowercase() in setOf("github.com", "github.com:443") &&
            url.host?.lowercase() == "github.com" && url.port in listOf(-1, 443) &&
            url.rawUserInfo == null && url.rawQuery == null && url.rawFragment == null &&
            path.matches(url.rawPath ?: "")) value else null
    } catch (_: Exception) { null }
}
