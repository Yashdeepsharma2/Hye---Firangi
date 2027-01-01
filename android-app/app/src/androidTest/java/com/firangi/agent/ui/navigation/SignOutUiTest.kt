package com.firangi.agent.ui.navigation

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import kotlinx.coroutines.runBlocking
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Rule
import org.json.JSONObject
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic TLS server and isolated preferences; no real provider or physical device. */
@RunWith(AndroidJUnit4::class)
class SignOutUiTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val name = "signout_ui_" + UUID.randomUUID()
    private lateinit var server: MockWebServer
    private lateinit var transport: OkHttpClient
    private lateinit var store: SecureStore
    private lateinit var client: SessionClient

    @Before fun setup() {
        val cert = HeldCertificate.Builder().addSubjectAlternativeName("localhost")
            .addSubjectAlternativeName("127.0.0.1").build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(cert).build()
        val clientTls = HandshakeCertificates.Builder().addTrustedCertificate(cert.certificate).build()
        server = MockWebServer().apply { useHttps(serverTls.sslSocketFactory(), false); start() }
        transport = OkHttpClient.Builder().sslSocketFactory(clientTls.sslSocketFactory(), clientTls.trustManager)
            .callTimeout(10, TimeUnit.SECONDS).build()
        store = SecureStore(context, name)
        client = SessionClient(store, server.url("/").toString(), transport)
        runBlocking { store.saveSession("synthetic-token", "user") }
    }
    @After fun cleanup() {
        transport.dispatcher.executorService.shutdown()
        transport.connectionPool.evictAll()
        server.shutdown()
        context.deleteSharedPreferences(name)
    }
    private fun launch() { compose.setContent { AppShell(client, store, debug = true, onLocked = {}) } }

    @Test fun unavailableSessionRequiresConfirmationBeforeLocalForget() {
        server.enqueue(MockResponse().setResponseCode(503))
        launch()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Forget local session").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Forget local session").performClick()
        compose.onNodeWithText("This removes the local session only.", substring = true).assertExists()
        compose.onNodeWithText("Cancel").performClick()
        assertEquals("synthetic-token" to "user", runBlocking { store.session() })
        compose.onNodeWithText("Forget local session").performClick()
        compose.onNodeWithText("Forget on this device").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Local session removed.", substring = true).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Local session removed.", substring = true).assertExists()
        assertNull(runBlocking { store.session() })
        assertEquals(1, server.requestCount)
    }

    @Test fun unconfirmedLogoutWarnsInsteadOfClaimingServerRevocation() {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        server.enqueue(MockResponse().setResponseCode(503))
        launch()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Sign out").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Sign out").performScrollTo().performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Local sign-out only. Server sign-out was not confirmed.", substring = true).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Local sign-out only. Server sign-out was not confirmed.", substring = true).assertExists()
        assertNull(runBlocking { store.session() })
        assertEquals(2, server.requestCount)
    }
    @Test fun ownerUnconfirmedSignOutDoesNotClaimRevocationOrReplay() {
        runBlocking { store.saveSession("synthetic-owner-token", "owner") }
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        server.enqueue(MockResponse().setResponseCode(503))
        launch()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Owner dashboard").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Sign out").performScrollTo().performClick()
        compose.waitUntil(15_000) {
            compose.onAllNodesWithText("Local sign-out only. Server sign-out was not confirmed.", substring = true)
                .fetchSemanticsNodes().isNotEmpty()
        }
        compose.onNodeWithText("Sign in again when service is available.", substring = true).assertExists()
        assertNull(runBlocking { store.session() })
        assertEquals("/owner/session", server.takeRequest(5, TimeUnit.SECONDS)!!.path)
        assertEquals("/owner/logout", server.takeRequest(5, TimeUnit.SECONDS)!!.path)
        assertEquals(2, server.requestCount)
    }

    @Test fun loginConflictRequiresSeparateCodeRequestAndConfirmation() {
        runBlocking { store.clearSession() }
        val conflict = """{"error":{"code":"SESSION_ALREADY_ACTIVE"}}"""
        server.enqueue(MockResponse().setResponseCode(409).setBody(conflict))
        server.enqueue(MockResponse().setResponseCode(409).setBody(conflict))
        server.enqueue(MockResponse().setResponseCode(202).setBody("{}"))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"token_type":"bearer","access_token":"replacement-token"}"""))
        launch()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Email").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Email").performTextInput("user@example.com")
        compose.onNodeWithText("Password").performTextInput("first password")
        compose.onNodeWithTag("submit_login").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Session already active").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Requesting a code does not sign out", substring = true).assertExists()
        compose.onNodeWithText("Cancel").performClick()
        compose.onNodeWithText("Password").performTextInput("second password")
        compose.onNodeWithTag("submit_login").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Session already active").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Request code").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Transfer session").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Password").performScrollTo().performTextInput("third password")
        compose.onNodeWithText("Six-digit code").performScrollTo().performTextInput("123456")
        compose.onNodeWithText("Confirm").performScrollTo().performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Welcome").fetchSemanticsNodes().isNotEmpty() }
        val login1 = server.takeRequest(5, TimeUnit.SECONDS)!!
        val login2 = server.takeRequest(5, TimeUnit.SECONDS)!!
        val request = server.takeRequest(5, TimeUnit.SECONDS)!!
        val confirm = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/login", login1.path)
        assertEquals("second password", JSONObject(login2.body.readUtf8()).getString("password"))
        assertEquals("/auth/session/transfer/request", request.path)
        assertEquals("second password", JSONObject(request.body.readUtf8()).getString("password"))
        assertEquals("/auth/session/transfer/confirm", confirm.path)
        val payload = JSONObject(confirm.body.readUtf8())
        assertEquals("third password", payload.getString("password"))
        assertEquals("123456", payload.getString("otp"))
        assertEquals("replacement-token" to "user", runBlocking { store.session() })
        assertEquals(4, server.requestCount)
    }
    @Test fun signOutRequestsLocalCancellationBeforeSlowServerResponds() {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        server.enqueue(MockResponse().setResponseCode(204).setHeadersDelay(3, TimeUnit.SECONDS))
        launch()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Sign out").fetchSemanticsNodes().isNotEmpty() }
        val cancelled = AtomicInteger()
        val id = StopRegistry.global.register(StopRegistry.global.snapshot()) { cancelled.incrementAndGet() }
        try {
            compose.onNodeWithText("Sign out").performScrollTo().performClick()
            compose.waitUntil(2_000) { cancelled.get() == 1 }
            // Local cancellation precedes the delayed response and cannot prove
            // the fate of work already sent to another process or service.
            compose.waitUntil(15_000) { compose.onAllNodesWithText("Signed out.").fetchSemanticsNodes().isNotEmpty() }
            assertEquals(1, cancelled.get())
        } finally { id?.let(StopRegistry.global::unregister) }
    }
    @Test fun storageWriteFailureNeverClaimsLocalSignOutSucceeded() {
        val failCommit = java.util.concurrent.atomic.AtomicBoolean(false)
        val encrypted = EncryptedSharedPreferences.create(
            context, name, MasterKey.Builder(context).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build(),
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM,
        )
        val faultyPreferences = object : SharedPreferences by encrypted {
            override fun edit(): SharedPreferences.Editor {
                val editor = encrypted.edit()
                return object : SharedPreferences.Editor by editor {
                    override fun remove(key: String?): SharedPreferences.Editor {
                        editor.remove(key)
                        return this
                    }
                    override fun commit(): Boolean = if (failCommit.get()) false else editor.commit()
                }
            }
        }
        store = SecureStore(context, name) { faultyPreferences }
        client = SessionClient(store, server.url("/").toString(), transport)
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        server.enqueue(MockResponse().setResponseCode(204))
        launch()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Sign out").fetchSemanticsNodes().isNotEmpty() }
        failCommit.set(true)
        compose.onNodeWithText("Sign out").performScrollTo().performClick()
        compose.waitUntil(15_000) {
            compose.onAllNodesWithText("Sign-out could not be completed on this device.", substring = true)
                .fetchSemanticsNodes().isNotEmpty()
        }
        assertEquals("synthetic-token" to "user", runBlocking { SecureStore(context, name).session() })
        assertEquals(2, server.requestCount)
    }
}
