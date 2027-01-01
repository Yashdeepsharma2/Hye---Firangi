package com.firangi.agent.ui.profile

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
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.unit.Density
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.session.SessionState
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.ui.navigation.AppShell
import java.util.UUID
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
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

/** Synthetic TLS and isolated preferences, not production or physical-device privacy evidence. */
@RunWith(AndroidJUnit4::class)
class ProfileUiTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val name = "profile_ui_" + UUID.randomUUID()
    private lateinit var server: MockWebServer
    private lateinit var transport: OkHttpClient
    private lateinit var store: SecureStore
    private lateinit var client: SessionClient
    private val changed = AtomicBoolean(false)
    private val profile = """{"name":"Example Name","email":"example@example.test","language_pref":"en-IN"}"""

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
        MaterialTheme { ProfileScreen(client, onBack = {}, onSessionChanged = { changed.set(true) }) }
    }
    private fun waitFor(text: String) = compose.waitUntil(15_000) {
        compose.onAllNodesWithText(text, substring = true).fetchSemanticsNodes().isNotEmpty()
    }

    @Test fun profileRequiresExplicitLoadAndClearRemovesVisibleValues() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(profile))
        launch()
        assertEquals(1, server.requestCount)
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        waitFor("Example Name")
        compose.onNodeWithText("example@example.test", substring = true).assertExists()
        val restore = server.takeRequest(5, TimeUnit.SECONDS)!!
        val read = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/session", restore.path)
        assertEquals("/auth/profile", read.path)
        assertEquals("GET", read.method)
        assertEquals("Bearer synthetic-token", read.getHeader("Authorization"))
        compose.onNodeWithText("Clear").performScrollTo().performClick()
        compose.onNodeWithText("Example Name", substring = true).assertDoesNotExist()
        compose.onNodeWithText("example@example.test", substring = true).assertDoesNotExist()
        assertEquals(2, server.requestCount)
    }

    @Test fun malformedAndRateLimitedResponsesShowNoAccountData() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(profile.replace("Example Name", "Example\\u202eName")))
        server.enqueue(MockResponse().setResponseCode(429))
        launch()
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        waitFor("Account details unavailable")
        compose.onNodeWithText("example@example.test", substring = true).assertDoesNotExist()
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        waitFor("Too many requests")
        compose.onNodeWithText("Example", substring = true).assertDoesNotExist()
        assertEquals(3, server.requestCount)
    }

    @Test fun revokedSessionNotifiesShellAndClearsCredentials() {
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"error":{"code":"SESSION_REVOKED"}}"""))
        launch()
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        compose.waitUntil(15_000) { changed.get() }
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(runBlocking { store.session() })
        compose.onNodeWithText("example@example.test", substring = true).assertDoesNotExist()
    }

    @Test fun pauseClearsVisibleValuesAndIgnoresInFlightResponse() {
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
        server.enqueue(MockResponse().setResponseCode(200).setBody(profile))
        server.enqueue(MockResponse().setResponseCode(200).setBody(profile).setBodyDelay(2, TimeUnit.SECONDS))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        compose.setContent {
            CompositionLocalProvider(LocalLifecycleOwner provides owner) {
                MaterialTheme { ProfileScreen(client, onBack = {}, onSessionChanged = {}) }
            }
        }
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        waitFor("Example Name")
        compose.onNodeWithText("Refresh details").performScrollTo().performClick()
        compose.waitUntil(15_000) { server.requestCount >= 3 }
        compose.runOnIdle { owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_PAUSE) }
        compose.onNodeWithText("example@example.test", substring = true).assertDoesNotExist()
        assertEquals(200, runBlocking { client.protectedCall("/auth/session") }.status)
        compose.runOnIdle { owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME) }
        compose.onNodeWithText("Example Name", substring = true).assertDoesNotExist()
        assertEquals(4, server.requestCount)
    }

    @Test fun headingControlsAndStatusAreAccessibleAtLargeFont() {
        server.enqueue(MockResponse().setResponseCode(503))
        compose.setContent {
            val original = LocalDensity.current
            CompositionLocalProvider(LocalDensity provides Density(original.density, 2f)) {
                MaterialTheme { ProfileScreen(client, onBack = {}, onSessionChanged = {}) }
            }
        }
        compose.onNodeWithText("Account details").performScrollTo().assert(SemanticsMatcher.keyIsDefined(SemanticsProperties.Heading))
        compose.onNodeWithText("Load details").performScrollTo().assertIsDisplayed().assertHasClickAction().performClick()
        waitFor("Account details unavailable")
        compose.onNodeWithText("Account details unavailable", substring = true).performScrollTo()
            .assert(SemanticsMatcher.expectValue(SemanticsProperties.LiveRegion, LiveRegionMode.Polite))
        compose.onNodeWithText("Clear").performScrollTo().assertHasClickAction()
        compose.onNodeWithText("Back").performScrollTo().assertHasClickAction()
    }

    @Test fun clearWhileRequestIsInFlightPreventsLateDisplay() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(profile).setBodyDelay(2, TimeUnit.SECONDS))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        launch()
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        compose.waitUntil(15_000) { server.requestCount >= 2 }
        compose.onNodeWithText("Clear").performScrollTo().performClick()
        // SessionClient serializes requests, so the probe ends after the delayed response.
        assertEquals(200, runBlocking { client.protectedCall("/auth/session") }.status)
        compose.waitForIdle()
        compose.onNodeWithText("Example Name", substring = true).assertDoesNotExist()
        compose.onNodeWithText("example@example.test", substring = true).assertDoesNotExist()
        assertEquals(3, server.requestCount)
    }

    @Test fun userCanNavigateAwayAndReopenWithoutRetainingProfile() {
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        server.enqueue(MockResponse().setResponseCode(200).setBody(profile))
        compose.setContent { MaterialTheme { AppShell(client, store, debug = true, onLocked = {}) } }
        waitFor("Welcome")
        compose.onNodeWithText("Account details").performScrollTo().performClick()
        assertEquals(2, server.requestCount) // Navigation does not itself fetch profile.
        compose.onNodeWithText("Load details").performScrollTo().performClick()
        waitFor("Example Name")
        compose.onNodeWithText("Back").performScrollTo().performClick()
        compose.onNodeWithText("Account details").performScrollTo().performClick()
        compose.onNodeWithText("Example Name", substring = true).assertDoesNotExist()
        compose.onNodeWithText("Load details").assertExists()
        assertEquals(3, server.requestCount)
    }

    @Test fun ownerHomeDoesNotOfferUserProfileOrLoadIt() {
        runBlocking { store.saveSession("synthetic-owner-token", "owner") }
        client = SessionClient(store, server.url("/").toString(), transport)
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        compose.setContent { MaterialTheme { AppShell(client, store, debug = true, onLocked = {}) } }
        waitFor("Owner dashboard")
        compose.onNodeWithText("Account details").assertDoesNotExist()
        assertEquals(2, server.requestCount)
        assertEquals("/auth/session", server.takeRequest(5, TimeUnit.SECONDS)!!.path)
        assertEquals("/owner/session", server.takeRequest(5, TimeUnit.SECONDS)!!.path)
    }
}
