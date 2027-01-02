package com.firangi.agent.core.storage

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton
import com.firangi.agent.voice.WakeConfig
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/** Keystore-backed storage. Never log values; this does not make a compromised process trustworthy. */
@Singleton
class SecureStore internal constructor(
    private val context: Context,
    private val fileName: String,
    private val preferencesForTest: (() -> SharedPreferences)? = null,
) {
    @Inject constructor(@ApplicationContext context: Context) : this(context, "firangi_secure_preferences")

    private val lock = Mutex()
    private var preferences: SharedPreferences? = null

    private fun open(): SharedPreferences = preferences ?: run {
        preferencesForTest?.let { return it().also { opened -> preferences = opened } }
        val key = MasterKey.Builder(context).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build()
        EncryptedSharedPreferences.create(
            context, fileName, key,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM,
        ).also { preferences = it }
    }

    private suspend fun <T> access(action: (SharedPreferences) -> T): T = withContext(Dispatchers.IO) {
        lock.withLock {
            try {
                action(open())
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                // No exception details: some providers may include paths or values.
                throw SecureStoreUnavailable()
            }
        }
    }

    suspend fun saveSessionToken(token: String) {
        require(validToken(token)) { "Invalid token" }
        access { check(it.edit().putString(TOKEN, token).commit()) }
    }

    suspend fun sessionToken(): String? = access {
        it.getString(TOKEN, null)?.also { token -> check(validToken(token)) }
    }

    /** Token and role are stored atomically; the role only chooses a server guard, never grants access. */
    suspend fun saveSession(token: String, role: String) {
        require(validToken(token) && role in setOf("user", "owner"))
        access { check(it.edit().putString(TOKEN, token).putString(ROLE, role).commit()) }
    }

    suspend fun session(): Pair<String, String>? = access {
        val token = it.getString(TOKEN, null)
        val role = it.getString(ROLE, null)
        if (token == null && role == null) null
        else { check(token != null && validToken(token) && role in setOf("user", "owner")); token to role!! }
    }

    suspend fun markInvalidApp(versionCode: Long) = access {
        check(it.edit().remove(TOKEN).remove(ROLE).remove(SUPABASE_TOKEN).putLong(INVALID_APP_VERSION, versionCode).commit())
    }

    suspend fun invalidAppVersion(): Long = access { it.getLong(INVALID_APP_VERSION, -1L) }

    suspend fun clearSession() = access { check(it.edit().remove(TOKEN).remove(ROLE).commit()) }

    /** Separate Supabase user token; it must never be sent to the legacy API. */
    suspend fun saveSupabaseToken(token: String) {
        require(validToken(token)) { "Invalid token" }
        access { check(it.edit().putString(SUPABASE_TOKEN, token).commit()) }
    }

    suspend fun supabaseToken(): String? = access {
        it.getString(SUPABASE_TOKEN, null)?.also { token -> check(validToken(token)) }
    }

    suspend fun clearSupabaseToken() = access { check(it.edit().remove(SUPABASE_TOKEN).commit()) }

    suspend fun saveLanguage(language: String) {
        require(language in LANGUAGES) { "Unsupported language" }
        access { check(it.edit().putString(LANGUAGE, language).commit()) }
    }

    suspend fun language(): String = access {
        (it.getString(LANGUAGE, "en") ?: error("Missing language")).also { value -> check(value in LANGUAGES) }
    }

    /** A normalized preference only; no wake-word model or detection is implemented. */
    suspend fun saveWakeSensitivity(value: Float) {
        require(value.isFinite() && value in 0.0f..1.0f) { "Invalid sensitivity" }
        access { check(it.edit().putFloat(SENSITIVITY, value).commit()) }
    }

    suspend fun wakeSensitivity(): Float = access {
        it.getFloat(SENSITIVITY, 0.5f).also { value -> check(value.isFinite() && value in 0.0f..1.0f) }
    }

    suspend fun saveWakeConfiguration(config: WakeConfig) {
        require(config.valid()) { "Invalid wake configuration" }
        access { check(it.edit().putFloat(SENSITIVITY, config.sensitivity).putString(WAKE_VARIANT, config.variant)
            .putInt(WAKE_DEBOUNCE, config.debounceMs).putInt(WAKE_COOLDOWN, config.cooldownMs).commit()) }
    }

    suspend fun wakeConfiguration(): WakeConfig = access {
        WakeConfig(it.getFloat(SENSITIVITY, 0.5f), it.getString(WAKE_VARIANT, "hey") ?: error("Missing variant"),
            it.getInt(WAKE_DEBOUNCE, 400), it.getInt(WAKE_COOLDOWN, 4000)).also { config -> check(config.valid()) }
    }

    private companion object {
        const val SUPABASE_TOKEN = "supabase_user_access_token"
        const val TOKEN = "session_token"
        const val ROLE = "session_role"
        const val INVALID_APP_VERSION = "invalid_app_version"
        const val LANGUAGE = "language"
        const val SENSITIVITY = "wake_sensitivity"
        const val WAKE_VARIANT = "wake_variant"
        const val WAKE_DEBOUNCE = "wake_debounce"
        const val WAKE_COOLDOWN = "wake_cooldown"
        val LANGUAGES = setOf("en", "hi")
        fun validToken(value: String): Boolean = value.isNotEmpty() && value.length <= 8192 &&
            value.all { it.code in 33..126 }
    }
}

class SecureStoreUnavailable : IllegalStateException("Secure storage is unavailable")
