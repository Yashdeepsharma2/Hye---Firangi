package com.firangi.agent.core.network

import androidx.test.ext.junit.runners.AndroidJUnit4
import java.io.IOException
import java.net.InetSocketAddress
import java.net.Proxy
import java.util.concurrent.TimeUnit
import okhttp3.CertificatePinner
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.SocketPolicy
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Test
import org.junit.runner.RunWith

/** Local HTTPS CONNECT proxy and synthetic CA; not a production proxy or pin. */
@RunWith(AndroidJUnit4::class)
class ApiNetworkProxyTest {
    private val host = "api.example.test"

    private fun withProxy(serverHost: String = host, block: (MockWebServer, HeldCertificate, HandshakeCertificates, Proxy) -> Unit) {
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName(serverHost).build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val trusted = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        val server = MockWebServer()
        server.useHttps(serverTls.sslSocketFactory(), true)
        server.start()
        val proxy = Proxy(Proxy.Type.HTTP, InetSocketAddress("127.0.0.1", server.port))
        try { block(server, certificate, trusted, proxy) }
        finally { server.shutdown() }
    }

    private fun client(primary: String, backup: String, trusted: HandshakeCertificates, proxy: Proxy): OkHttpClient =
        ApiNetwork.create("https://$host/", primary, backup).newBuilder()
            .sslSocketFactory(trusted.sslSocketFactory(), trusted.trustManager)
            .proxy(proxy).callTimeout(10, TimeUnit.SECONDS).build()

    private fun close(client: OkHttpClient) {
        client.connectionPool.evictAll()
        client.dispatcher.executorService.shutdown()
    }

    @Test fun connectProxyUsesTlsAndDoesNotFollowRedirectOrLeakBearer() = withProxy { server, certificate, trusted, proxy ->
        val pin = CertificatePinner.pin(certificate.certificate)
        val other = CertificatePinner.pin(HeldCertificate.Builder().build().certificate)
        val client = client(pin, other, trusted, proxy)
        try {
            server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.UPGRADE_TO_SSL_AT_END))
            server.enqueue(MockResponse().setResponseCode(302).addHeader("Location", "https://elsewhere.example.test/steal"))
            val request = Request.Builder().url("https://$host/auth/session")
                .header("Authorization", "Bearer synthetic-token").build()
            client.newCall(request).execute().use { response ->
                assertEquals(302, response.code)
                assertEquals("https://elsewhere.example.test/steal", response.header("Location"))
            }
            val connect = server.takeRequest(5, TimeUnit.SECONDS)!!
            assertEquals("CONNECT", connect.method)
            assertEquals("CONNECT $host:443 HTTP/1.1", connect.requestLine)
            assertEquals(null, connect.getHeader("Authorization"))
            val protected = server.takeRequest(5, TimeUnit.SECONDS)!!
            assertEquals("/auth/session", protected.path)
            assertEquals("Bearer synthetic-token", protected.getHeader("Authorization"))
            assertEquals(2, server.requestCount) // CONNECT + original request; no redirect.
        } finally { close(client) }
    }

    @Test fun backupPinWorksButNeitherMatchingPinFailsClosed() = withProxy { server, certificate, trusted, proxy ->
        val correct = CertificatePinner.pin(certificate.certificate)
        val wrong1 = CertificatePinner.pin(HeldCertificate.Builder().build().certificate)
        val wrong2 = CertificatePinner.pin(HeldCertificate.Builder().build().certificate)
        val backup = client(wrong1, correct, trusted, proxy)
        try {
            server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.UPGRADE_TO_SSL_AT_END))
            server.enqueue(MockResponse().setResponseCode(200).setBody("{}"))
            backup.newCall(Request.Builder().url("https://$host/").build()).execute().use { assertEquals(200, it.code) }
        } finally { close(backup) }
        val neither = client(wrong1, wrong2, trusted, proxy)
        try {
            server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.UPGRADE_TO_SSL_AT_END))
            server.enqueue(MockResponse().setResponseCode(200))
            assertThrows(IOException::class.java) {
                neither.newCall(Request.Builder().url("https://$host/").build()).execute().close()
            }
            // CONNECT succeeded, but TLS pinning prevented the HTTP request.
            val records = mutableListOf<String>()
            while (true) records += server.takeRequest(1, TimeUnit.SECONDS)?.method ?: break
            assertEquals(2, records.count { it == "CONNECT" })
            assertEquals(1, records.count { it == "GET" })
        } finally { close(neither) }
    }

    @Test fun trustedCertificateForWrongHostFailsBeforeHttpRequest() = withProxy("other.example.test") { server, certificate, trusted, proxy ->
        val pin = CertificatePinner.pin(certificate.certificate)
        val other = CertificatePinner.pin(HeldCertificate.Builder().build().certificate)
        val client = client(pin, other, trusted, proxy)
        try {
            server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.UPGRADE_TO_SSL_AT_END))
            server.enqueue(MockResponse().setResponseCode(200))
            assertThrows(IOException::class.java) {
                client.newCall(Request.Builder().url("https://$host/").build()).execute().close()
            }
            val connect = server.takeRequest(5, TimeUnit.SECONDS)!!
            assertEquals("CONNECT $host:443 HTTP/1.1", connect.requestLine)
            assertEquals(1, server.requestCount) // No HTTP request after failed hostname verification.
        } finally { close(client) }
    }

    @Test fun otherTargetsAreRejectedBeforeConnectingToProxy() = withProxy { server, certificate, trusted, proxy ->
        val pin = CertificatePinner.pin(certificate.certificate)
        val other = CertificatePinner.pin(HeldCertificate.Builder().build().certificate)
        val client = client(pin, other, trusted, proxy)
        try {
            for (url in listOf("http://$host/", "https://elsewhere.example.test/", "https://$host:444/")) {
                assertThrows(IOException::class.java) { client.newCall(Request.Builder().url(url).build()).execute().close() }
            }
            assertEquals(0, server.requestCount)
            assertFalse(client.followRedirects)
        } finally { close(client) }
    }
}
