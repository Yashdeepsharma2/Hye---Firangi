package com.firangi.agent.ui.navigation

import android.content.Context
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import java.util.concurrent.TimeUnit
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
}
