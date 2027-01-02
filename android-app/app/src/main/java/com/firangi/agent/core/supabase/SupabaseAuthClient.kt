package com.firangi.agent.core.supabase

import com.firangi.agent.BuildConfig
import com.firangi.agent.core.session.OneShotBody
import com.firangi.agent.core.storage.SecureStore
import java.io.IOException
import java.util.UUID
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

/** Debug-only, user-only Supabase session. It is not a Firangi backend/owner session. */
enum class SupabaseState { LOADING, SIGNED_OUT, ACTIVE, UNAVAILABLE, LOCKED }
enum class SupabaseResult { OK, VERIFICATION_REQUIRED, INVALID_INPUT, INVALID_CREDENTIALS, RATE_LIMITED, UNAVAILABLE, CONFIGURATION, LOCKED }

class SupabaseAuthClient private constructor(
    private val store: SecureStore,
    private val origin: String,
    private val key: String,
    private val transport: OkHttpClient,
) {
    private val mutex = Mutex()
    var state: SupabaseState = SupabaseState.LOADING
        private set

    companion object {
        /** System CA validation and hostname verification only, not certificate pinning. */
        fun create(store: SecureStore): SupabaseAuthClient {
            check(BuildConfig.DEBUG && BuildConfig.SUPABASE_AUTH_EXPERIMENT)
            val origin = BuildConfig.SUPABASE_PROJECT_URL.toHttpUrlOrNull() ?: error("Invalid public configuration")
            val key = BuildConfig.SUPABASE_PUBLISHABLE_KEY
            check(origin.isHttps && origin.port == 443 && origin.username.isEmpty() && origin.password.isEmpty() &&
                origin.encodedPath == "/" && origin.query == null && origin.fragment == null &&
                origin.host.matches(Regex("[a-z0-9]{1,63}\\.supabase\\.co")) &&
                key.matches(Regex("sb_publishable_[A-Za-z0-9_-]{10,200}"))) { "Invalid public configuration" }
            val host = origin.host
            val client = OkHttpClient.Builder().callTimeout(30, TimeUnit.SECONDS)
                .retryOnConnectionFailure(false).followRedirects(false).followSslRedirects(false)
                .addInterceptor { chain ->
                    val target = chain.request().url
                    if (!target.isHttps || target.host != host || target.port != 443 ||
                        target.username.isNotEmpty() || target.password.isNotEmpty()) throw IOException("Target unavailable")
                    chain.proceed(chain.request())
                }.build()
            return SupabaseAuthClient(store, origin.toString(), key, client)
        }

        /** Synthetic loopback transport for instrumentation only; never a release fallback. */
        internal fun forTest(store: SecureStore, origin: String, key: String, client: OkHttpClient): SupabaseAuthClient {
            check(BuildConfig.DEBUG)
            return SupabaseAuthClient(store, origin, key, client.newBuilder().retryOnConnectionFailure(false)
                .followRedirects(false).followSslRedirects(false).build())
        }
    }

    private data class Reply(val code: Int, val data: JSONObject?)
    private fun request(path: String, body: JSONObject?, bearer: String? = null, query: Pair<String, String>? = null): Reply {
        val base = origin.toHttpUrlOrNull() ?: throw IOException("Configuration unavailable")
        val url = base.newBuilder().addPathSegments("auth/v1/$path").apply {
            if (query != null) addQueryParameter(query.first, query.second)
        }.build()
        val builder = Request.Builder().url(url).header("apikey", key).header("Accept", "application/json")
            .header("Cache-Control", "no-store")
        if (bearer != null) builder.header("Authorization", "Bearer $bearer")
        if (body != null) builder.post(OneShotBody(body.toString().toRequestBody("application/json; charset=utf-8".toMediaType())))
        else builder.get()
        transport.newCall(builder.build()).execute().use { response ->
            val bytes = response.peekBody(65_537).bytes()
            if (bytes.size > 65_536) throw IOException("Response unavailable")
            val data = try { JSONObject(bytes.toString(Charsets.UTF_8)) } catch (_: Exception) { null }
            return Reply(response.code, data)
        }
    }

    private suspend fun allowed(): Boolean {
        if (state == SupabaseState.LOCKED) return false
        if (store.invalidAppVersion() == BuildConfig.VERSION_CODE.toLong()) {
            state = SupabaseState.LOCKED
            return false
        }
        return true
    }

    private fun emailValid(email: String) = email.length in 3..254 && email == email.trim() &&
        email.count { it == '@' } == 1 && email.none { it.code < 33 || it.code == 127 }
    private fun passwordValid(password: String, newAccount: Boolean): Boolean = try {
        password.isNotEmpty() && (!newAccount || password.trim().length >= 12) && password.toByteArray(Charsets.UTF_8).size <= 1024 &&
            Charsets.UTF_8.newEncoder().canEncode(password)
    } catch (_: Exception) { false }
    private fun confirmedUser(user: JSONObject?): Boolean {
        if (user == null || user.isNull("email_confirmed_at") || user.optString("email_confirmed_at").isBlank()) return false
        val id = user.optString("id")
        return try { UUID.fromString(id).toString() == id } catch (_: Exception) { false }
    }
    private fun token(data: JSONObject?): String? {
        if (data == null || data.optString("token_type") != "bearer" || !confirmedUser(data.optJSONObject("user"))) return null
        val value = data.optString("access_token")
        val expires = data.opt("expires_in")
        if (expires !is Number || expires.toLong() !in 1..86400 || expires.toDouble() != expires.toLong().toDouble()) return null
        return value.takeIf { it.length in 1..8192 && it.all { ch -> ch.code in 33..126 } }
    }
    private fun mapError(code: Int): SupabaseResult = when (code) {
        400, 401, 403, 422 -> SupabaseResult.INVALID_CREDENTIALS
        429 -> SupabaseResult.RATE_LIMITED
        else -> SupabaseResult.UNAVAILABLE
    }

    suspend fun restore() = withContext(Dispatchers.IO) { mutex.withLock {
        if (state == SupabaseState.LOCKED) return@withLock
        state = SupabaseState.LOADING
        try {
            if (!allowed()) return@withLock
            val access = store.supabaseToken()
            if (access == null) { state = SupabaseState.SIGNED_OUT; return@withLock }
            val response = request("user", null, access)
            when {
                response.code == 200 && confirmedUser(response.data) -> state = SupabaseState.ACTIVE
                response.code == 401 || response.code == 403 -> { store.clearSupabaseToken(); state = SupabaseState.SIGNED_OUT }
                else -> state = SupabaseState.UNAVAILABLE
            }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { state = SupabaseState.UNAVAILABLE }
    } }

    suspend fun signup(email: String, password: String): SupabaseResult = withContext(Dispatchers.IO) { mutex.withLock {
        if (!emailValid(email) || !passwordValid(password, true)) return@withLock SupabaseResult.INVALID_INPUT
        try {
            if (!allowed()) return@withLock SupabaseResult.LOCKED
            val response = request("signup", JSONObject().put("email", email).put("password", password))
            when {
                response.code == 429 -> SupabaseResult.RATE_LIMITED
                response.code !in 200..299 || response.data == null -> SupabaseResult.UNAVAILABLE
                !response.data.isNull("access_token") || !response.data.isNull("session") -> SupabaseResult.CONFIGURATION
                else -> SupabaseResult.VERIFICATION_REQUIRED
            }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { SupabaseResult.UNAVAILABLE }
    } }

    suspend fun login(email: String, password: String): SupabaseResult = withContext(Dispatchers.IO) { mutex.withLock {
        if (!emailValid(email) || !passwordValid(password, false)) return@withLock SupabaseResult.INVALID_INPUT
        try {
            if (!allowed()) return@withLock SupabaseResult.LOCKED
            val response = request("token", JSONObject().put("email", email).put("password", password), query = "grant_type" to "password")
            if (response.code != 200) return@withLock mapError(response.code)
            val access = token(response.data) ?: return@withLock SupabaseResult.UNAVAILABLE
            store.saveSupabaseToken(access); state = SupabaseState.ACTIVE
            SupabaseResult.OK
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { SupabaseResult.UNAVAILABLE }
    } }

    suspend fun verify(email: String, otp: String): SupabaseResult = withContext(Dispatchers.IO) { mutex.withLock {
        if (!emailValid(email) || !otp.matches(Regex("[0-9]{6,8}"))) return@withLock SupabaseResult.INVALID_INPUT
        try {
            if (!allowed()) return@withLock SupabaseResult.LOCKED
            val response = request("verify", JSONObject().put("type", "signup").put("email", email).put("token", otp))
            if (response.code != 200) return@withLock mapError(response.code)
            val access = token(response.data) ?: return@withLock SupabaseResult.UNAVAILABLE
            store.saveSupabaseToken(access); state = SupabaseState.ACTIVE
            SupabaseResult.OK
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { SupabaseResult.UNAVAILABLE }
    } }

    suspend fun resend(email: String): SupabaseResult = withContext(Dispatchers.IO) { mutex.withLock {
        if (!emailValid(email)) return@withLock SupabaseResult.INVALID_INPUT
        try {
            if (!allowed()) return@withLock SupabaseResult.LOCKED
            val response = request("resend", JSONObject().put("type", "signup").put("email", email))
            when { response.code in 200..299 -> SupabaseResult.VERIFICATION_REQUIRED
                response.code == 429 -> SupabaseResult.RATE_LIMITED
                else -> SupabaseResult.UNAVAILABLE }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { SupabaseResult.UNAVAILABLE }
    } }

    /** Always attempts to forget locally; remote success does not instantly invalidate an issued JWT. */
    suspend fun signOut(): Boolean = withContext(Dispatchers.IO) { mutex.withLock {
        var remote = false
        try {
            if (!allowed()) return@withLock false
            val access = store.supabaseToken()
            if (access != null) remote = request("logout", JSONObject(), access, "scope" to "local").code in 200..299
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { }
        try { store.clearSupabaseToken(); state = SupabaseState.SIGNED_OUT }
        catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { state = SupabaseState.UNAVAILABLE }
        remote
    } }

    suspend fun forgetLocal() = withContext(Dispatchers.IO) { mutex.withLock {
        try { if (!allowed()) return@withLock; store.clearSupabaseToken(); state = SupabaseState.SIGNED_OUT }
        catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { state = SupabaseState.UNAVAILABLE }
    } }
}
