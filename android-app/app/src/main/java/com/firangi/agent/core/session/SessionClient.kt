package com.firangi.agent.core.session

import com.firangi.agent.BuildConfig
import com.firangi.agent.core.network.ApiNetwork
import com.firangi.agent.core.storage.SecureStore
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.MediaType
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.Request
import okhttp3.RequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import okio.BufferedSink
import okhttp3.Response
import org.json.JSONObject
import javax.inject.Inject
import javax.inject.Singleton
import java.util.concurrent.TimeUnit

/** Tags are attached only when this client actually sends a bearer token. */
// OkHttp can follow a 503 Retry-After: 0 even with connection retries disabled.
// A one-shot body prevents replay of a potentially committed session mutation.
internal class OneShotBody(private val original: RequestBody) : RequestBody() {
    override fun contentType(): MediaType? = original.contentType()
    override fun contentLength(): Long = original.contentLength()
    override fun writeTo(sink: BufferedSink) = original.writeTo(sink)
    override fun isOneShot(): Boolean = true
}

internal class ProtectedCall { var signal: Signal? = null }
internal enum class Signal { REVOKED, INVALID_APP }
internal class SessionInterceptor : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val response = chain.proceed(chain.request())
        val tag = chain.request().tag(ProtectedCall::class.java) ?: return response
        // Peek is bounded and does not consume the body; never log it or trust arbitrary messages.
        val code = try { JSONObject(response.peekBody(16_384).string()).optJSONObject("error")?.optString("code") }
                   catch (_: Exception) { null }
        tag.signal = classifySignal(response.code, code)
        return response
    }
}

internal fun classifySignal(status: Int, code: String?): Signal? = when {
    status == 401 && code in setOf("SESSION_REVOKED", "INVALID_ACCESS_TOKEN") -> Signal.REVOKED
    status == 403 && code == "INVALID_APP_INTEGRITY" -> Signal.INVALID_APP
    else -> null
}

sealed interface SessionState {
    data object Loading : SessionState
    data object SignedOut : SessionState
    data object Unavailable : SessionState
    data object Locked : SessionState
    data class Active(val role: String) : SessionState
}
data class ApiResult(val status: Int, val body: JSONObject?, val signal: String? = null)

/** Serializes calls and persistent session transitions; no token/response is logged. */
@Singleton
class SessionClient private constructor(
    private val store: SecureStore,
    private val origin: String,
    clientFactory: () -> OkHttpClient,
) {
    @Inject constructor(store: SecureStore) : this(store, BuildConfig.API_BASE_URL, {
        ApiNetwork.create(BuildConfig.API_BASE_URL, BuildConfig.API_PIN_PRIMARY, BuildConfig.API_PIN_BACKUP)
            .newBuilder().callTimeout(30, TimeUnit.SECONDS).addInterceptor(SessionInterceptor()).build()
    })

    // Only instrumentation/debug builds may inject a local synthetic transport.
    // Production remains bound to ApiNetwork's HTTPS origin and pins.
    internal constructor(store: SecureStore, testOrigin: String, testClient: OkHttpClient) :
        this(store, testOrigin, debugClient(testClient))

    private companion object {
        fun debugClient(testClient: OkHttpClient): () -> OkHttpClient {
            check(BuildConfig.DEBUG) { "Test transport is unavailable" }
            return { testClient.newBuilder().retryOnConnectionFailure(false).addInterceptor(SessionInterceptor()).build() }
        }
    }

    private val mutex = Mutex()
    private var credentials: Pair<String, String>? = null
    // A failed lock-marker write must not unlock this instance on restore or sign-in.
    // A process restart after failed persistence is not protected by this flag.
    private var lockedForInstance = false
    var state: SessionState = SessionState.Loading
        private set
    private val client by lazy(clientFactory)

    private fun execute(path: String, data: JSONObject?, token: String? = null): Pair<ApiResult, Signal?> {
        check(path.startsWith("/") && !path.startsWith("//") && !path.contains("?") && !path.contains("#"))
        val tag = if (token != null) ProtectedCall() else null
        val builder = Request.Builder().url(origin.trimEnd('/') + path)
            .header("Accept", "application/json").header("Cache-Control", "no-store")
        if (token != null) builder.header("Authorization", "Bearer $token").tag(ProtectedCall::class.java, tag)
        if (data != null) builder.post(OneShotBody(data.toString().toRequestBody("application/json; charset=utf-8".toMediaType())))
        else builder.get()
        client.newCall(builder.build()).execute().use { response ->
            val raw = response.peekBody(32_768).string()
            val json = try { JSONObject(raw) } catch (_: Exception) { null }
            return ApiResult(response.code, json) to tag?.signal
        }
    }

    private suspend fun clearLocal() {
        credentials = null
        try { store.clearSession(); state = if (lockedForInstance) SessionState.Locked else SessionState.SignedOut }
        catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { state = if (lockedForInstance) SessionState.Locked else SessionState.Unavailable }
    }

    private suspend fun processSignal(signal: Signal?) {
        when (signal) {
            Signal.REVOKED -> clearLocal()
            Signal.INVALID_APP -> {
                credentials = null
                lockedForInstance = true
                // Keep the current build blocked across process restarts if secure storage works.
                state = SessionState.Locked
                try { store.markInvalidApp(BuildConfig.VERSION_CODE.toLong()) }
                catch (cancelled: CancellationException) { throw cancelled }
                catch (_: Exception) { /* Remain blocked in this process. */ }
            }
            null -> Unit
        }
    }

    suspend fun restore() = withContext(Dispatchers.IO) { mutex.withLock {
        if (lockedForInstance) { state = SessionState.Locked; return@withLock }
        state = SessionState.Loading
        try {
            if (store.invalidAppVersion() == BuildConfig.VERSION_CODE.toLong()) {
                credentials = null
                lockedForInstance = true
                state = SessionState.Locked
                return@withLock
            }
            credentials = store.session()
            val current = credentials
            if (current == null) { state = SessionState.SignedOut; return@withLock }
            val (result, signal) = execute(if (current.second == "owner") "/owner/session" else "/auth/session", null, current.first)
            processSignal(signal)
            if (signal == null) state = if (result.status == 200 && result.body?.optBoolean("active") == true)
                SessionState.Active(current.second) else SessionState.Unavailable
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { credentials = null; state = SessionState.Unavailable }
    } }

    suspend fun publicCall(path: String, data: JSONObject, tokenRole: String? = null): ApiResult =
        withContext(Dispatchers.IO) { mutex.withLock {
            if (lockedForInstance) { state = SessionState.Locked; return@withLock ApiResult(0, null) }
            // A new client must check the persisted lock before any public network call.
            val persistedLock = try { store.invalidAppVersion() }
                catch (cancelled: CancellationException) { throw cancelled }
                catch (_: Exception) {
                    credentials = null
                    state = SessionState.Unavailable
                    return@withLock ApiResult(0, null)
                }
            if (persistedLock == BuildConfig.VERSION_CODE.toLong()) {
                credentials = null
                lockedForInstance = true
                state = SessionState.Locked
                return@withLock ApiResult(0, null)
            }
            try {
                val (result, _) = execute(path, data)
                if (tokenRole != null && result.status == 200) {
                    val token = result.body?.optString("access_token") ?: ""
                    if (result.body?.optString("token_type") != "bearer" || token.isEmpty()) return@withLock ApiResult(0, null)
                    store.saveSession(token, tokenRole)
                    credentials = token to tokenRole
                    state = SessionState.Active(tokenRole)
                }
                result
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (_: Exception) { ApiResult(0, null) }
        } }

    /** Future authenticated endpoints must use this method to apply the interceptor. */
    suspend fun protectedCall(path: String, data: JSONObject? = null): ApiResult =
        withContext(Dispatchers.IO) { mutex.withLock {
            if (lockedForInstance) { state = SessionState.Locked; return@withLock ApiResult(0, null) }
            val current = credentials ?: return@withLock ApiResult(0, null)
            try {
                val (result, signal) = execute(path, data, current.first)
                processSignal(signal)
                result.copy(signal = signal?.name)
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (_: Exception) { ApiResult(0, null) }
        } }

    suspend fun forgetLocal() = withContext(Dispatchers.IO) { mutex.withLock { clearLocal() } }

    /** Clear locally even offline; server revocation is confirmed only by a successful logout or revoked signal. */
    suspend fun signOut(): Boolean = withContext(Dispatchers.IO) { mutex.withLock {
        val current = credentials
        var serverRevoked = false
        if (current != null) try {
            val path = if (current.second == "owner") "/owner/logout" else "/auth/logout"
            val (result, signal) = execute(path, JSONObject(), current.first)
            serverRevoked = result.status == 204 || signal == Signal.REVOKED
            if (signal == Signal.INVALID_APP) { processSignal(signal); return@withLock false }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { }
        clearLocal()
        serverRevoked
    } }
}
