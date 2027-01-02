package com.firangi.agent.ui.supabase

import android.content.Context
import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.core.supabase.SupabaseAuthClient
import java.util.UUID
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.runBlocking
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Compose against a synthetic TLS endpoint, not the user's project or email. */
@RunWith(AndroidJUnit4::class)
class SupabaseAuthScreenTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val name = "supabase_ui_" + UUID.randomUUID()
    private lateinit var server: MockWebServer
    private lateinit var network: OkHttpClient
    private lateinit var store: SecureStore
    private lateinit var client: SupabaseAuthClient
    private val session = JSONObject().put("access_token", "synthetic-ui-token").put("token_type", "bearer").put("expires_in", 3600)
        .put("user", JSONObject().put("id", "6be3b73b-9c7a-442f-b66c-5095bd6f9f24").put("email_confirmed_at", "yes")).toString()
    @Before fun setup() {
        val cert = HeldCertificate.Builder().addSubjectAlternativeName("localhost").addSubjectAlternativeName("127.0.0.1").build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(cert).build()
        val clientTls = HandshakeCertificates.Builder().addTrustedCertificate(cert.certificate).build()
        server = MockWebServer().apply { useHttps(serverTls.sslSocketFactory(), false); start() }
        network = OkHttpClient.Builder().sslSocketFactory(clientTls.sslSocketFactory(), clientTls.trustManager)
            .callTimeout(8, TimeUnit.SECONDS).build()
        store = SecureStore(context, name)
        client = SupabaseAuthClient.forTest(store, server.url("/").toString(), "sb_publishable_synthetic_only", network)
    }
    @After fun cleanup() {
        network.dispatcher.executorService.shutdown(); network.connectionPool.evictAll(); server.shutdown()
        context.deleteSharedPreferences(name)
    }
    private fun content() {
        compose.setContent { MaterialTheme { SupabaseAuthScreen(client, store, onLocked = {}) } }
        compose.waitUntil(10_000) { compose.onAllNodesWithText("Create account").fetchSemanticsNodes().isNotEmpty() }
    }
    private fun waitFor(text: String) = compose.waitUntil(10_000) { compose.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty() }
    @Test fun signInReachesUserHomeAndSignOutClearsToken() {
        content(); server.enqueue(MockResponse().setResponseCode(200).setBody(session))
        compose.onNodeWithText("Email").performScrollTo().performTextInput("user@example.test")
        compose.onNodeWithText("Password").performScrollTo().performTextInput("synthetic-password")
        compose.onNodeWithTag("supabase_auth_submit").performScrollTo().performClick()
        waitFor("Sign out"); assertEquals("synthetic-ui-token", runBlocking { store.supabaseToken() })
        server.enqueue(MockResponse().setResponseCode(204))
        compose.onNodeWithText("Sign out").performScrollTo().performClick()
        waitFor("Signed out locally. An issued access token may remain valid until it expires.")
        assertNull(runBlocking { store.supabaseToken() })
    }
    @Test fun signupRequiresEmailCodeBeforeSession() {
        content(); compose.onNodeWithText("Create account").performScrollTo().performClick()
        compose.onNodeWithText("Email").performScrollTo().performTextInput("user@example.test")
        compose.onNodeWithText("New password (12+ characters)").performScrollTo().performTextInput("synthetic-password")
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"id":"6be3b73b-9c7a-442f-b66c-5095bd6f9f24"}"""))
        compose.onNodeWithText("Request confirmation").performScrollTo().performClick()
        waitFor("Verify code"); assertNull(runBlocking { store.supabaseToken() })
        compose.onNodeWithText("Email confirmation code").performScrollTo().performTextInput("123456")
        server.enqueue(MockResponse().setResponseCode(200).setBody(session))
        compose.onNodeWithText("Verify code").performScrollTo().performClick()
        waitFor("Sign out"); assertEquals("synthetic-ui-token", runBlocking { store.supabaseToken() })
    }
}
