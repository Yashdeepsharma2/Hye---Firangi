package com.firangi.agent.core.session

import androidx.test.ext.junit.runners.AndroidJUnit4
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.mockwebserver.Dispatcher
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.RecordedRequest
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Real loopback TLS sockets on the emulator. The CA is test-only, not a production pin. */
@RunWith(AndroidJUnit4::class)
class SessionInterceptorNetworkTest {
    private fun withServer(block: (MockWebServer, OkHttpClient) -> Unit) {
        val certificate = HeldCertificate.Builder()
            .addSubjectAlternativeName("localhost")
            .addSubjectAlternativeName("127.0.0.1")
            .build()
        val serverCertificates = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val clientCertificates = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        val server = MockWebServer()
        server.useHttps(serverCertificates.sslSocketFactory(), false)
        server.start()
        val client = OkHttpClient.Builder()
            .sslSocketFactory(clientCertificates.sslSocketFactory(), clientCertificates.trustManager)
            .callTimeout(10, TimeUnit.SECONDS)
            .addInterceptor(SessionInterceptor())
            .build()
        try { block(server, client) }
        finally {
            client.dispatcher.executorService.shutdown()
            client.connectionPool.evictAll()
            server.shutdown()
        }
    }

    @Test fun realTlsResponsePreservesBodyAndTagsOnlyProtectedCalls() = withServer { server, client ->
        val body = """{"error":{"code":"SESSION_REVOKED"},"message":"synthetic"}"""
        server.enqueue(MockResponse().setResponseCode(401).setBody(body))
        server.enqueue(MockResponse().setResponseCode(401).setBody(body))
        val tag = ProtectedCall()
        val request = Request.Builder().url(server.url("/auth/session"))
            .header("Authorization", "Bearer synthetic-token")
            .tag(ProtectedCall::class.java, tag).build()
        client.newCall(request).execute().use { response ->
            assertEquals(401, response.code)
            assertEquals(body, response.body?.string())
            assertEquals(Signal.REVOKED, tag.signal)
        }
        val recorded = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("Bearer synthetic-token", recorded.getHeader("Authorization"))
        client.newCall(Request.Builder().url(server.url("/public")).build()).execute().use { response ->
            assertEquals(body, response.body?.string())
            assertNull(response.request.tag(ProtectedCall::class.java))
        }
        assertNull(server.takeRequest(5, TimeUnit.SECONDS)!!.getHeader("Authorization"))
    }

    @Test fun malformedOversizedAndWrongStatusResponsesDoNotSignal() = withServer { server, client ->
        val cases = listOf(
            401 to "not json",
            401 to """{"error":{}}""",
            200 to """{"error":{"code":"SESSION_REVOKED"}}""",
            403 to """{"error":{"code":"SESSION_REVOKED"}}""",
            401 to (" ".repeat(16_384) + """{"error":{"code":"SESSION_REVOKED"}}"""),
        )
        for ((status, body) in cases) {
            server.enqueue(MockResponse().setResponseCode(status).setBody(body))
            val tag = ProtectedCall()
            val request = Request.Builder().url(server.url("/test"))
                .tag(ProtectedCall::class.java, tag).build()
            client.newCall(request).execute().use { response ->
                assertNull(tag.signal)
                assertEquals(body, response.body?.string())
            }
        }
    }

    @Test fun parallelTaggedCallsKeepSignalsSeparate() = withServer { server, client ->
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest): MockResponse = when (request.path) {
                "/revoked" -> MockResponse().setResponseCode(401).setBody("""{"error":{"code":"INVALID_ACCESS_TOKEN"}}""")
                "/invalid" -> MockResponse().setResponseCode(403).setBody("""{"error":{"code":"INVALID_APP_INTEGRITY"}}""")
                else -> MockResponse().setResponseCode(200).setBody("{}")
            }
        }
        val pool = Executors.newFixedThreadPool(6)
        try {
            val calls = (0 until 24).map { index -> Callable {
                val path = listOf("/revoked", "/invalid", "/ok")[index % 3]
                val expected = listOf(Signal.REVOKED, Signal.INVALID_APP, null)[index % 3]
                val tag = ProtectedCall()
                val request = Request.Builder().url(server.url(path)).tag(ProtectedCall::class.java, tag).build()
                client.newCall(request).execute().use { response ->
                    assertTrue(response.body!!.string().isNotEmpty())
                    assertEquals(expected, tag.signal)
                }
            } }
            pool.invokeAll(calls, 30, TimeUnit.SECONDS).forEach { future ->
                assertTrue(!future.isCancelled)
                future.get()
            }
            assertEquals(24, server.requestCount)
        } finally { pool.shutdownNow() }
    }
}
