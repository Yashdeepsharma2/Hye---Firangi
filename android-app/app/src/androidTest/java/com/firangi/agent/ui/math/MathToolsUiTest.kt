package com.firangi.agent.ui.math

import android.content.Context
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTextInput
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.session.SessionState
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.voice.ForegroundPresence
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
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Synthetic TLS, injected speech, and emulator only; no provider or physical-device privacy proof. */
@RunWith(AndroidJUnit4::class)
class MathToolsUiTest {
    @get:Rule val compose = createComposeRule()
    private val context = ApplicationProvider.getApplicationContext<Context>()
    private val name = "math_ui_" + UUID.randomUUID()
    private lateinit var server: MockWebServer
    private lateinit var transport: OkHttpClient
    private lateinit var store: SecureStore
    private lateinit var client: SessionClient
    private val changed = AtomicBoolean(false)
    private val presenceBefore = ForegroundPresence.activityResumed
    private val result = """{"answer":"4","steps":["2 + 2 = 4"],"approximate":false,"spoken_text":"Result 4","notice":null}"""
    private class Speech : MathSpeechControl {
        val played = mutableListOf<Triple<String, Boolean, String>>()
        var stops = 0
        override fun play(answer: String, approximate: Boolean, language: String, expectedEpoch: Long) {
            played.add(Triple(answer, approximate, language))
        }
        override fun stop(message: MathSpeechStatus?) { stops++ }
    }
    private val speech = Speech()
    private val factory: (Context, (MathSpeechStatus) -> Unit) -> MathSpeechControl = { _, _ -> speech }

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
        ForegroundPresence.activityResumed = presenceBefore
        transport.dispatcher.executorService.shutdown()
        transport.connectionPool.evictAll()
        server.shutdown()
        context.deleteSharedPreferences(name)
    }
    private fun launch() = compose.setContent {
        MaterialTheme { MathToolsScreenContent(client, onBack = {}, onSessionChanged = { changed.set(true) }, speechFactory = factory) }
    }
    private fun enterAndCalculate() {
        compose.onNodeWithText("Expression (e.g. 2 + 3 * 4)").performScrollTo().performTextInput("2 + 2")
        compose.onNodeWithText("Calculate").performScrollTo().performClick()
    }
    private fun waitFor(text: String) = compose.waitUntil(15_000) {
        compose.onAllNodesWithText(text, substring = true).fetchSemanticsNodes().isNotEmpty()
    }

    @Test fun calculationIsExplicitAuthenticatedAndClearRemovesVisibleValues() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(result))
        launch()
        assertEquals(1, server.requestCount)
        enterAndCalculate(); waitFor("Answer: 4")
        val restore = server.takeRequest(5, TimeUnit.SECONDS)!!
        val calc = server.takeRequest(5, TimeUnit.SECONDS)!!
        assertEquals("/auth/session", restore.path)
        assertEquals("/tools/math", calc.path)
        assertEquals("POST", calc.method)
        assertEquals("Bearer synthetic-token", calc.getHeader("Authorization"))
        val body = JSONObject(calc.body.readUtf8())
        assertEquals(setOf("kind", "language", "expression"), body.keys().asSequence().toSet())
        assertEquals("arithmetic", body.getString("kind")); assertEquals("2 + 2", body.getString("expression"))
        compose.onNodeWithText("Clear").performScrollTo().performClick()
        compose.onNodeWithText("Answer: 4", substring = true).assertDoesNotExist()
        compose.onNodeWithText("2 + 2", substring = true).assertDoesNotExist()
        assertEquals(2, server.requestCount)
    }

    @Test fun clearDuringRequestRejectsLateResult() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(result).setBodyDelay(2, TimeUnit.SECONDS))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        launch(); enterAndCalculate()
        compose.waitUntil(15_000) { server.requestCount >= 2 }
        compose.onNodeWithText("Clear").performScrollTo().performClick()
        assertEquals(200, runBlocking { client.protectedCall("/auth/session") }.status)
        compose.waitForIdle()
        compose.onNodeWithText("Answer: 4", substring = true).assertDoesNotExist()
        compose.onNodeWithText("Read answer aloud").assertDoesNotExist()
        assertEquals(3, server.requestCount)
    }

    @Test fun pauseClearsInputsAndIgnoresInFlightResponse() {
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
        server.enqueue(MockResponse().setResponseCode(200).setBody(result).setBodyDelay(2, TimeUnit.SECONDS))
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        compose.setContent {
            CompositionLocalProvider(LocalLifecycleOwner provides owner) {
                MaterialTheme { MathToolsScreenContent(client, {}, {}, factory) }
            }
        }
        enterAndCalculate()
        compose.waitUntil(15_000) { server.requestCount >= 2 }
        compose.runOnIdle { owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_PAUSE) }
        assertEquals(200, runBlocking { client.protectedCall("/auth/session") }.status)
        compose.runOnIdle { owner.registry.handleLifecycleEvent(Lifecycle.Event.ON_RESUME) }
        compose.onNodeWithText("Answer: 4", substring = true).assertDoesNotExist()
        compose.onNodeWithText("2 + 2", substring = true).assertDoesNotExist()
        assertTrue(speech.stops > 0)
    }

    @Test fun replacingSessionClientClearsOldAccountInputAndAnswer() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(result))
        val current = mutableStateOf(client)
        compose.setContent {
            MaterialTheme { MathToolsScreenContent(current.value, onBack = {}, onSessionChanged = {}, speechFactory = factory) }
        }
        enterAndCalculate(); waitFor("Answer: 4")
        val next = SessionClient(store, server.url("/").toString(), transport)
        server.enqueue(MockResponse().setResponseCode(200).setBody("""{"active":true}"""))
        runBlocking { next.restore() }
        compose.runOnIdle { current.value = next }
        compose.onNodeWithText("Answer: 4", substring = true).assertDoesNotExist()
        compose.onNodeWithText("2 + 2", substring = true).assertDoesNotExist()
        assertEquals(3, server.requestCount)
    }

    @Test fun revokedSessionClearsCredentialsAndDoesNotShowResult() {
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"error":{"code":"SESSION_REVOKED"}}"""))
        launch(); enterAndCalculate()
        compose.waitUntil(15_000) { changed.get() }
        assertEquals(SessionState.SignedOut, client.state)
        assertNull(runBlocking { store.session() })
        compose.onNodeWithText("Answer: 4", substring = true).assertDoesNotExist()
    }

    @Test fun malformedResponseAndRateLimitNeverBecomeAnswer() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(result.replace("\"approximate\":false", "\"approximate\":\"false\"")))
        server.enqueue(MockResponse().setResponseCode(429))
        launch(); enterAndCalculate(); waitFor("Calculator returned an invalid response.")
        compose.onNodeWithText("Read answer aloud").assertDoesNotExist()
        compose.onNodeWithText("Calculate").performScrollTo().performClick()
        waitFor("Too many requests. Please wait.")
        compose.onNodeWithText("Answer: 4", substring = true).assertDoesNotExist()
        assertEquals(3, server.requestCount)
    }

    @Test fun speechRequiresConfirmationAndOnlyPassesDisplayedAnswer() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(result))
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
        launch(); enterAndCalculate(); waitFor("Answer: 4")
        compose.onNodeWithText("Read answer aloud").performScrollTo().performClick()
        compose.onNodeWithText("system speech engine receives this answer", substring = true).assertExists()
        compose.onNodeWithText("Cancel").performClick()
        assertTrue(speech.played.isEmpty())
        compose.onNodeWithText("Read answer aloud").performScrollTo().performClick()
        compose.onNodeWithText("Read answer", substring = false).performClick()
        assertEquals(listOf(Triple("4", false, "en")), speech.played)
        compose.onNodeWithText("Stop speech").performScrollTo().performClick()
        assertTrue(speech.stops > 0)
    }

    @Test fun stoppedOrBackgroundedConfirmationCannotStartSpeech() {
        server.enqueue(MockResponse().setResponseCode(200).setBody(result))
        compose.runOnIdle { ForegroundPresence.activityResumed = true }
        launch(); enterAndCalculate(); waitFor("Answer: 4")
        compose.onNodeWithText("Read answer aloud").performScrollTo().performClick()
        compose.runOnIdle { ForegroundPresence.activityResumed = false }
        compose.onNodeWithText("Read answer", substring = false).performClick()
        assertTrue(speech.played.isEmpty())
        compose.onNodeWithText("Read answer aloud").performScrollTo().performClick()
        compose.runOnIdle { ForegroundPresence.activityResumed = true; StopRegistry.global.stop() }
        compose.onNodeWithText("Read answer", substring = false).performClick()
        assertTrue(speech.played.isEmpty())
        compose.onNodeWithText("Answer changed, speech was stopped, or the screen is inactive. Review again.").assertExists()
    }
}
