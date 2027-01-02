package com.firangi.agent.core.supabase

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.BuildConfig
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.runBlocking
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic loopback TLS only: no Supabase project, real email or user is contacted. */
@RunWith(AndroidJUnit4::class)
class SupabaseAuthClientTest {
    private val email = "user@example.test"
    private val password = "synthetic-password"
    private val userId = "6be3b73b-9c7a-442f-b66c-5095bd6f9f24"
    private val key = "sb_publishable_synthetic_only"
    private fun session(confirmed: Boolean = true): String = JSONObject()
        .put("access_token", "synthetic-access-token").put("refresh_token", "not-stored-refresh-token")
        .put("expires_in", 3600).put("token_type", "bearer")
        .put("user", JSONObject().put("id", userId).put("email_confirmed_at", if (confirmed) "2027-01-01T00:00:00Z" else JSONObject.NULL))
        .toString()
    private fun withClient(block: suspend (MockWebServer, SecureStore, SupabaseAuthClient) -> Unit) = runBlocking {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "supabase_test_" + UUID.randomUUID()
        val cert = HeldCertificate.Builder().addSubjectAlternativeName("localhost").addSubjectAlternativeName("127.0.0.1").build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(cert).build()
        val clientTls = HandshakeCertificates.Builder().addTrustedCertificate(cert.certificate).build()
        val server = MockWebServer().apply { useHttps(serverTls.sslSocketFactory(), false); start() }
        val network = OkHttpClient.Builder().sslSocketFactory(clientTls.sslSocketFactory(), clientTls.trustManager)
            .callTimeout(8, TimeUnit.SECONDS).build()
        try {
            val store = SecureStore(context, name)
            val client = SupabaseAuthClient.forTest(store, server.url("/").toString(), key, network)
            block(server, store, client)
        } finally {
            network.dispatcher.executorService.shutdown(); network.connectionPool.evictAll()
            server.shutdown(); context.deleteSharedPreferences(name)
        }
    }
    @Test fun signupDoesNotCreateSessionAndUsesPublishableKey() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody("""{"id":"$userId"}"""))
        assertEquals(SupabaseResult.VERIFICATION_REQUIRED, client.signup(email, password))
        assertNull(store.supabaseToken()); assertEquals(SupabaseState.SIGNED_OUT, client.state)
        val req = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/v1/signup", req.path); assertEquals(key, req.getHeader("apikey"))
        assertNull(req.getHeader("Authorization")); assertEquals(email, JSONObject(req.body.readUtf8()).getString("email"))
    }
    @Test fun validLoginSavesOnlyAccessTokenInSeparateStore() = withClient { server, store, client ->
        client.restore(); store.saveSession("legacy-token", "user")
        server.enqueue(MockResponse().setResponseCode(200).setBody(session()))
        assertEquals(SupabaseResult.OK, client.login(email, password)); assertEquals(SupabaseState.ACTIVE, client.state)
        assertEquals("synthetic-access-token", store.supabaseToken()); assertEquals("legacy-token" to "user", store.session())
        val req = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/v1/token?grant_type=password", req.path); assertEquals(key, req.getHeader("apikey"))
    }
    @Test fun verifyAndRestoreCallSupabaseInsteadOfLegacyBackend() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody(session()))
        assertEquals(SupabaseResult.OK, client.verify(email, "123456"))
        val verify = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/v1/verify", verify.path); assertEquals("signup", JSONObject(verify.body.readUtf8()).getString("type"))
        server.enqueue(MockResponse().setResponseCode(200).setBody(JSONObject().put("id", userId).put("email_confirmed_at", "yes").toString()))
        client.restore(); assertEquals(SupabaseState.ACTIVE, client.state)
        val current = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/v1/user", current.path); assertEquals("Bearer synthetic-access-token", current.getHeader("Authorization"))
        assertEquals("synthetic-access-token", store.supabaseToken())
    }
    @Test fun invalidOrUnconfirmedLoginNeverStoresToken() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody(session(confirmed = false)))
        assertEquals(SupabaseResult.UNAVAILABLE, client.login(email, password)); assertNull(store.supabaseToken())
        server.enqueue(MockResponse().setResponseCode(401))
        assertEquals(SupabaseResult.INVALID_CREDENTIALS, client.login(email, password)); assertNull(store.supabaseToken())
    }
    @Test fun signupAutoConfirmedSessionIsNotAccepted() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody(session()))
        assertEquals(SupabaseResult.CONFIGURATION, client.signup(email, password)); assertNull(store.supabaseToken())
    }
    @Test fun invalidInputAndLockDoNotSendRequests() = withClient { server, store, client ->
        client.restore(); assertEquals(SupabaseResult.INVALID_INPUT, client.signup(email, "short"))
        assertEquals(SupabaseResult.INVALID_INPUT, client.verify(email, "abc123")); assertEquals(0, server.requestCount)
        store.markInvalidApp(BuildConfig.VERSION_CODE.toLong())
        assertEquals(SupabaseResult.LOCKED, client.login(email, password)); client.restore()
        assertEquals(SupabaseState.LOCKED, client.state); assertEquals(0, server.requestCount)
    }
    @Test fun restoreUnavailableKeepsTokenButRevokedClearsIt() = withClient { server, store, client ->
        store.saveSupabaseToken("synthetic-access-token")
        server.enqueue(MockResponse().setResponseCode(503)); client.restore()
        assertEquals(SupabaseState.UNAVAILABLE, client.state); assertEquals("synthetic-access-token", store.supabaseToken())
        server.enqueue(MockResponse().setResponseCode(401)); client.restore()
        assertEquals(SupabaseState.SIGNED_OUT, client.state); assertNull(store.supabaseToken())
    }
    @Test fun logoutFailureClearsLocalTokenWithoutClaimingRemoteSuccess() = withClient { server, store, client ->
        store.saveSupabaseToken("synthetic-access-token")
        server.enqueue(MockResponse().setResponseCode(200).setBody(JSONObject().put("id", userId).put("email_confirmed_at", "yes").toString()))
        client.restore(); server.enqueue(MockResponse().setResponseCode(503))
        assertFalse(client.signOut()); assertNull(store.supabaseToken()); assertEquals(SupabaseState.SIGNED_OUT, client.state)
        server.takeRequest(5, TimeUnit.SECONDS)
        assertEquals("/auth/v1/logout?scope=local", server.takeRequest(5, TimeUnit.SECONDS)!!.path)
    }
    @Test fun resendAndRateLimitDoNotLeakTokens() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(429))
        assertEquals(SupabaseResult.RATE_LIMITED, client.resend(email)); assertNull(store.supabaseToken())
        val req = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/v1/resend", req.path); assertNull(req.getHeader("Authorization"))
    }
    @Test fun anExistingAccountMayUseItsOwnShorterCorrectPassword() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody(session()))
        assertEquals(SupabaseResult.OK, client.login(email, "short"))
        assertEquals("synthetic-access-token", store.supabaseToken())
    }
    @Test fun malformedSuccessResponseDoesNotAuthenticate() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody("not-json"))
        assertEquals(SupabaseResult.UNAVAILABLE, client.login(email, password)); assertNull(store.supabaseToken())
    }
    @Test fun oversizedResponseDoesNotAuthenticate() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(200).setBody("a".repeat(65_537)))
        assertEquals(SupabaseResult.UNAVAILABLE, client.login(email, password)); assertNull(store.supabaseToken())
    }
    @Test fun redirectsAreNotFollowed() = withClient { server, store, client ->
        client.restore(); server.enqueue(MockResponse().setResponseCode(302).addHeader("Location", server.url("/unexpected")))
        assertEquals(SupabaseResult.UNAVAILABLE, client.login(email, password)); assertEquals(1, server.requestCount); assertNull(store.supabaseToken())
    }
}
