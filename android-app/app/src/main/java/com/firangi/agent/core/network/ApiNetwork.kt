package com.firangi.agent.core.network

import java.io.IOException
import java.util.Base64
import okhttp3.CertificatePinner
import okhttp3.OkHttpClient
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull

/** Creates the sole intended backend client; configuration contains no secrets. */
object ApiNetwork {
    fun create(base: String, primary: String, backup: String): OkHttpClient {
        val url = base.toHttpUrlOrNull() ?: throw IllegalStateException("Backend configuration unavailable")
        val host = url.host
        val labels = host.split('.')
        check(url.isHttps && url.port == 443 && url.username.isEmpty() && url.password.isEmpty() &&
            url.encodedPath == "/" && url.query == null && url.fragment == null &&
            host.length <= 253 && labels.size >= 2 && !host.matches(Regex("[0-9.]+")) &&
            labels.all { it.length in 1..63 && it.matches(Regex("[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")) } &&
            validPin(primary) && validPin(backup) && primary != backup) { "Backend configuration unavailable" }
        val pinner = CertificatePinner.Builder().add(host, primary, backup).build()
        return OkHttpClient.Builder()
            .certificatePinner(pinner)
            // A disconnect can follow a committed mutation. Disable OkHttp's
            // connection-failure recovery; other follow-up policies are separate.
            .retryOnConnectionFailure(false)
            .followRedirects(false)
            .followSslRedirects(false)
            .addInterceptor { chain ->
                val target = chain.request().url
                if (!target.isHttps || target.host != host || target.port != 443 ||
                    target.username.isNotEmpty() || target.password.isNotEmpty()) {
                    throw IOException("Request target is not permitted")
                }
                chain.proceed(chain.request())
            }
            .build()
    }

    private fun validPin(pin: String): Boolean = try {
        pin.startsWith("sha256/") && pin.length == 51 && Base64.getDecoder().decode(pin.substring(7)).let {
            it.size == 32 && Base64.getEncoder().encodeToString(it) == pin.substring(7)
        }
    } catch (_: IllegalArgumentException) { false }
}
