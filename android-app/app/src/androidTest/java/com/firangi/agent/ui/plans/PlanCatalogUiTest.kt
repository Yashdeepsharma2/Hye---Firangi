package com.firangi.agent.ui.plans

import android.content.Context
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.unit.Density
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithTag
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.session.SessionState
import com.firangi.agent.core.storage.SecureStore
import java.util.UUID
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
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

/** Synthetic TLS and preferences only; no real catalog, purchase, device or provider. */
@RunWith(AndroidJUnit4::class)
class PlanCatalogUiTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val name = "catalog_ui_" + UUID.randomUUID()
    private lateinit var server: MockWebServer
    private lateinit var transport: OkHttpClient
    private lateinit var store: SecureStore
    private lateinit var client: SessionClient
    private val changed = AtomicBoolean(false)

    @Before fun setup() {
        val cert = HeldCertificate.Builder().addSubjectAlternativeName("localhost").addSubjectAlternativeName("127.0.0.1").build()
        val serverTls = HandshakeCertificates.Builder().heldCertificate(cert).build()
        val clientTls = HandshakeCertificates.Builder().addTrustedCertificate(cert.certificate).build()
        server = MockWebServer().apply { useHttps(serverTls.sslSocketFactory(), false); start() }
        transport = OkHttpClient.Builder().sslSocketFactory(clientTls.sslSocketFactory(), clientTls.trustManager)
            .callTimeout(10, TimeUnit.SECONDS).build()
        store = SecureStore(context, name)
        client = SessionClient(store, server.url("/").toString(), transport)
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        runBlocking { store.saveSession("synthetic-token", "user"); client.restore() }
        assertEquals(SessionState.Active("user"), client.state)
    }

    @After fun cleanup() {
        transport.dispatcher.executorService.shutdown()
        transport.connectionPool.evictAll()
        server.shutdown()
        context.deleteSharedPreferences(name)
    }

    private fun launch() = compose.setContent {
        MaterialTheme { PlanPreviewScreen(client = client, onSessionChanged = { changed.set(true) }, onBack = {}) }
    }

    @Test fun authenticatedCatalogIsClearlySeparateFromExamplesAndCannotPurchase() {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"plans":[{"plan_id":"synthetic","name":"Synthetic Server Plan","price_inr":345,"billing_interval":"month"},{"plan_id":"large","name":"Large Example","price_inr":123456789,"billing_interval":"month"}],"purchase_available":false,"quota_enforced":false}"""))
        launch()
        assertEquals(1, server.requestCount) // No catalog request before explicit tap.
        compose.onNodeWithTag("catalog_load").performScrollTo().performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithTag("server_plan_synthetic").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Synthetic Server Plan").assertExists()
        compose.onNodeWithText("Server-listed: ₹345 / month").assertExists()
        compose.onNodeWithText("Server-listed: ₹12,34,56,789 / month").assertExists()
        compose.onNodeWithText("Server prices are informational only.", substring = true).assertExists()
        compose.onNodeWithText("Planning preview only — not for sale.", substring = true).performScrollTo().assertExists()
        val restore = server.takeRequest(5, TimeUnit.SECONDS)!!
        val list = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/session", restore.path)
        assertEquals("/plans", list.path)
        assertEquals("GET", list.method)
        assertEquals("Bearer synthetic-token", list.getHeader("Authorization"))
        assertEquals(2, server.requestCount)
    }

    @Test fun errorsInvalidBodiesAndEmptyCatalogDoNotShowExampleAsServerData() {
        server.enqueue(MockResponse().setResponseCode(503))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"plans":[{"plan_id":"owner","name":"Forbidden","price_inr":0,"billing_interval":"month"}],"purchase_available":false,"quota_enforced":false}"""))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"plans":[],"purchase_available":false,"quota_enforced":false}"""))
        launch()
        compose.onNodeWithTag("catalog_load").performScrollTo().performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Server catalog unavailable.").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("catalog_load").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Invalid catalog response.").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Forbidden").assertDoesNotExist()
        compose.onNodeWithTag("catalog_load").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("No plans are currently listed.").fetchSemanticsNodes().isNotEmpty() }
        assertEquals(4, server.requestCount)
    }

    @Test fun loadingAndRateLimitAreVisibleWithoutAssumingPurchase() {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"plans":[],"purchase_available":false,"quota_enforced":false}""")
            .setBodyDelay(2, TimeUnit.SECONDS))
        server.enqueue(MockResponse().setResponseCode(429))
        launch()
        compose.onNodeWithTag("catalog_load").performScrollTo().performClick()
        compose.onNodeWithText("Loading…").assertExists()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("No plans are currently listed.").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("catalog_load").performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Too many requests; please wait.").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Server prices are informational only.", substring = true).assertExists()
        assertEquals(3, server.requestCount)
    }

    @Test fun revokedSessionDoesNotRenderCatalogAndNotifiesShell() {
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"error":{"code":"SESSION_REVOKED"}}"""))
        launch()
        compose.onNodeWithTag("catalog_load").performScrollTo().performClick()
        compose.waitUntil(15_000) { changed.get() }
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(runBlocking { store.session() })
        assertEquals(2, server.requestCount)
    }

    @Test fun pausedScreenDiscardsLateCatalogResponse() {
        class Owner : LifecycleOwner {
            val registry = LifecycleRegistry(this)
            override val lifecycle: Lifecycle get() = registry
        }
        val owner = Owner()
        compose.runOnIdle {
            owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_CREATE)
            owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_START)
            owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME)
        }
        server.enqueue(MockResponse().setResponseCode(200)
            .setBody("""{"plans":[{"plan_id":"late","name":"Late Plan","price_inr":5,"billing_interval":"month"}],"purchase_available":false,"quota_enforced":false}""")
            .setBodyDelay(2, TimeUnit.SECONDS))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        compose.setContent {
            CompositionLocalProvider(LocalLifecycleOwner provides owner) {
                MaterialTheme { PlanPreviewScreen(client = client, onBack = {}) }
            }
        }
        compose.onNodeWithTag("catalog_load").performScrollTo().performClick()
        compose.waitUntil(15_000) { server.requestCount >= 2 }
        compose.runOnIdle { owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_PAUSE) }
        // SessionClient serializes requests, so this completes only after the delayed response.
        assertEquals(200, runBlocking { client.protectedCall("/auth/session") }.status)
        compose.runOnIdle { owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME) }
        compose.onNodeWithTag("server_plan_late").assertDoesNotExist()
        compose.onNodeWithTag("catalog_load").performScrollTo().assertHasClickAction()
        assertEquals(3, server.requestCount)
    }

    @Test fun catalogControlsAndStatusHaveSemanticsAtLargeFont() {
        server.enqueue(MockResponse().setResponseCode(503))
        compose.setContent {
            val original = LocalDensity.current
            CompositionLocalProvider(LocalDensity provides Density(original.density, 2f)) {
                MaterialTheme { PlanPreviewScreen(client = client, onSessionChanged = { changed.set(true) }, onBack = {}) }
            }
        }
        compose.onNodeWithText("Server catalog (read only)").performScrollTo()
            .assert(SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
        compose.onNodeWithTag("catalog_load").performScrollTo().assertIsDisplayed().assertHasClickAction().performClick()
        compose.waitUntil(15_000) { compose.onAllNodesWithText("Server catalog unavailable.").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("Server catalog unavailable.").performScrollTo()
            .assert(SemanticsMatcher.expectValue(SemanticsProperties.LiveRegion, LiveRegionMode.Polite))
        compose.onNodeWithText("Do not send payment or enter an activation code.", substring = true).performScrollTo().assertIsDisplayed()
    }

    @Test fun parserRejectsUnsafeOrMisleadingCatalogValues() {
        val prefix = """{"plans":[{"plan_id":"id","name":"Name","price_inr":1,"billing_interval":"month"}],"purchase_available":false,"quota_enforced":false}"""
        assertEquals(1, CatalogPresentation.parse(JSONObject(prefix))!!.size)
        for (bad in listOf(prefix.replace("false", "true"), prefix.replace("\"price_inr\":1", "\"price_inr\":1.5"),
                           prefix.replace("\"name\":\"Name\"", "\"name\":\"a\\u202Eb\""),
                           prefix.replace("\"plan_id\":\"id\"", "\"plan_id\":\"owner\""))) {
            assertNull(CatalogPresentation.parse(JSONObject(bad)))
        }
    }
}
