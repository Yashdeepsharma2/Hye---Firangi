package com.firangi.agent.core.session

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.BuildConfig
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.SocketPolicy
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.json.JSONObject
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic loopback TLS and disposable encrypted preferences, debug builds only. */
@RunWith(AndroidJUnit4::class)
class SessionClientNetworkTest {
    private fun withClient(
        makeStore: (Context, String) -> SecureStore = { context, name -> SecureStore(context, name) },
        block: suspend (MockWebServer, SecureStore, SessionClient) -> Unit,
    ) = runBlocking {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "test_session_client_" + UUID.randomUUID()
        val certificate = HeldCertificate.Builder().addSubjectAlternativeName("localhost")
            .addSubjectAlternativeName("127.0.0.1").build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(certificate).build()
        val clientTls = HandshakeCertificates.Builder().addTrustedCertificate(certificate.certificate).build()
        val server = MockWebServer()
        server.useHttps(serverTls.sslSocketFactory(), false)
        server.start()
        val transport = OkHttpClient.Builder()
            .sslSocketFactory(clientTls.sslSocketFactory(), clientTls.trustManager)
            .callTimeout(10, TimeUnit.SECONDS).build()
        try {
            val store = makeStore(context, name)
            val client = SessionClient(store, server.url("/").toString(), transport)
            block(server, store, client)
        } finally {
            transport.dispatcher.executorService.shutdown()
            transport.connectionPool.evictAll()
            server.shutdown()
            context.deleteSharedPreferences(name)
        }
    }

    @Test fun revokedResponseClearsStoredCredentialsAndBlocksNextCall() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        assertEquals(SessionState.Active("user"), client.state)
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"error":{"code":"SESSION_REVOKED"}}"""))
        val result = client.protectedCall("/auth/session")
        assertEquals("REVOKED", result.signal)
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(store.session())
        assertEquals(0, client.protectedCall("/auth/session").status)
        assertEquals(2, server.requestCount)
        assertEquals("Bearer synthetic-token", server.takeRequest(5, TimeUnit.SECONDS)!!.getHeader("Authorization"))
        assertEquals("Bearer synthetic-token", server.takeRequest(5, TimeUnit.SECONDS)!!.getHeader("Authorization"))
    }

    @Test fun malformedResponseCannotEraseOrLockCredentials() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        server.enqueue(MockResponse().setResponseCode(401).setBody("not json"))
        val result = client.protectedCall("/auth/session")
        assertEquals(401, result.status)
        assertNull(result.signal)
        assertEquals(SessionState.Active("user"), client.state)
        assertEquals("synthetic-token" to "user", store.session())
    }

    @Test fun invalidAppSignalPersistsLockAndClearsSession() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "owner")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        server.enqueue(MockResponse().setResponseCode(403).setBody("""{"error":{"code":"INVALID_APP_INTEGRITY"}}"""))
        assertEquals("INVALID_APP", client.protectedCall("/owner/session").signal)
        assertEquals(SessionState.Locked, client.state)
        assertNull(store.session())
        assertEquals(BuildConfig.VERSION_CODE.toLong(), store.invalidAppVersion())
        client.restore()
        assertEquals(SessionState.Locked, client.state)
        // A new client instance consults the persisted lock before any network call.
        val reopened = SessionClient(store, server.url("/").toString(), OkHttpClient())
        assertEquals(0, reopened.publicCall("/auth/login", JSONObject(), tokenRole = "user").status)
        assertEquals(SessionState.Locked, reopened.state)
        reopened.restore()
        assertEquals(SessionState.Locked, reopened.state)
        assertEquals(2, server.requestCount)
    }

    @Test fun persistedLockBlocksPublicCallsEvenBeforeRestore() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        store.markInvalidApp(BuildConfig.VERSION_CODE.toLong())
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"access_token":"synthetic-new","token_type":"bearer"}"""))
        assertEquals(0, client.publicCall("/auth/login", JSONObject(), tokenRole = "user").status)
        assertEquals(SessionState.Locked, client.state)
        client.forgetLocal()
        assertEquals(SessionState.Locked, client.state)
        assertFalse(client.signOut())
        assertEquals(SessionState.Locked, client.state)
        client.restore()
        assertEquals(SessionState.Locked, client.state)
        assertEquals(0, server.requestCount)
    }

    @Test fun failedLockPersistenceCannotUnlockSameClientInstance() {
        val failCommit = AtomicBoolean(false)
        withClient(makeStore = { context, name ->
            val key = MasterKey.Builder(context).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build()
            val encrypted = EncryptedSharedPreferences.create(context, name, key,
                EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
                EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM)
            val faulty = object : SharedPreferences by encrypted {
                override fun edit(): SharedPreferences.Editor {
                    val editor = encrypted.edit()
                    return object : SharedPreferences.Editor by editor {
                        override fun remove(key: String?): SharedPreferences.Editor { editor.remove(key); return this }
                        override fun putLong(key: String?, value: Long): SharedPreferences.Editor { editor.putLong(key, value); return this }
                        override fun commit(): Boolean = if (failCommit.get()) false else editor.commit()
                    }
                }
            }
            SecureStore(context, name) { faulty }
        }) { server, store, client ->
            store.saveSession("synthetic-token", "user")
            server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
            client.restore()
            assertEquals(SessionState.Active("user"), client.state)
            failCommit.set(true)
            server.enqueue(MockResponse().setResponseCode(403).setBody("""{"error":{"code":"INVALID_APP_INTEGRITY"}}"""))
            assertEquals("INVALID_APP", client.protectedCall("/auth/session").signal)
            assertEquals(SessionState.Locked, client.state)
            // Simulates commit failure, not a real Keystore failure or process restart.
            failCommit.set(false)
            client.restore()
            assertEquals(SessionState.Locked, client.state)
            assertEquals(0, client.publicCall("/auth/login", JSONObject(), tokenRole = "user").status)
            assertEquals(0, client.protectedCall("/auth/session").status)
            client.forgetLocal()
            assertEquals(SessionState.Locked, client.state)
            assertFalse(client.signOut())
            assertEquals(SessionState.Locked, client.state)
            assertEquals(2, server.requestCount)
        }
    }

    @Test fun queuedCallCannotReuseCredentialsAfterConcurrentRevocation() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        server.takeRequest(5, TimeUnit.SECONDS)!!
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"error":{"code":"SESSION_REVOKED"}}""")
            .setBodyDelay(1, TimeUnit.SECONDS))
        coroutineScope {
            val first = async(Dispatchers.Default) { client.protectedCall("/auth/session") }
            assertEquals("/auth/session", withContext(Dispatchers.IO) { server.takeRequest(5, TimeUnit.SECONDS) }!!.path)
            val queued = async(Dispatchers.Default) { client.protectedCall("/auth/session") }
            assertEquals("REVOKED", first.await().signal)
            assertEquals(0, queued.await().status)
        }
        assertEquals(2, server.requestCount)
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(store.session())
    }

    @Test fun unknownLogoutOutcomeStillClearsOnlyLocalState() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.DISCONNECT_AFTER_REQUEST))
        assertFalse(client.signOut()) // No claim that the server revoked the session.
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(store.session())
        assertEquals(2, server.requestCount)
    }

    @Test fun retryAfterZeroDoesNotReplayLogout() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        server.enqueue(MockResponse().setResponseCode(503).addHeader("Retry-After", "0"))
        server.enqueue(MockResponse().setResponseCode(204)) // A replay could falsely report success.
        assertFalse(client.signOut())
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(store.session())
        assertEquals(2, server.requestCount)
    }

    @Test fun ownerLogoutUsesOwnerRouteAndClearsLocalCredentials() = withClient { server, store, client ->
        store.saveSession("synthetic-owner-token", "owner")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        assertEquals(SessionState.Active("owner"), client.state)
        server.enqueue(MockResponse().setResponseCode(204))
        assertEquals(true, client.signOut())
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(store.session())
        val session = server.takeRequest(5, TimeUnit.SECONDS)!!
        val logout = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/owner/session", session.path)
        assertEquals("/owner/logout", logout.path)
        assertEquals("POST", logout.method)
        assertEquals("Bearer synthetic-owner-token", logout.getHeader("Authorization"))
        assertEquals(2, server.requestCount)
    }

    @Test fun ownerLogoutUnknownOutcomeNeverClaimsRevocationOrReplays() = withClient { server, store, client ->
        store.saveSession("synthetic-owner-token", "owner")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore()
        server.enqueue(MockResponse().setResponseCode(503).addHeader("Retry-After", "0"))
        server.enqueue(MockResponse().setResponseCode(204))
        assertFalse(client.signOut())
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(store.session())
        assertEquals(2, server.requestCount)
    }

    @Test fun retryAfterZeroDoesNotReplayPublicMutation() = withClient { server, _, client ->
        server.enqueue(MockResponse().setResponseCode(503).addHeader("Retry-After", "0"))
        server.enqueue(MockResponse().setResponseCode(200).setBody("{}"))
        val result = client.publicCall("/auth/signup", JSONObject().put("email", "synthetic@example.com"))
        assertEquals(503, result.status)
        assertEquals(1, server.requestCount)
    }

    @Test fun tlsHandshakeFailurePreservesSessionUntilExplicitRecovery() = withClient { server, store, client ->
        store.saveSession("synthetic-token", "user")
        server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.FAIL_HANDSHAKE))
        client.restore()
        assertEquals(SessionState.Unavailable, client.state)
        assertEquals("synthetic-token" to "user", store.session())
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        client.restore() // Deliberate later attempt, not an automatic replay.
        assertEquals(SessionState.Active("user"), client.state)
        assertEquals("synthetic-token" to "user", store.session())
    }
}
