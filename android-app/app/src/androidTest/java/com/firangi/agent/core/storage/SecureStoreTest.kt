package com.firangi.agent.core.storage

import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import android.content.Context
import com.firangi.agent.voice.WakeConfig
import java.util.UUID
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** Run on a disposable emulator/device only; uses a unique preference file. */
@RunWith(AndroidJUnit4::class)
class SecureStoreTest {
    @Test fun encryptedValuesPersistAcrossInstancesAndSessionCanBeCleared() = runTest {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "test_secure_" + UUID.randomUUID().toString()
        try {
            val store = SecureStore(context, name)
            store.saveSessionToken("test-token")
            store.saveLanguage("hi")
            store.saveWakeSensitivity(0.75f)
            val reopened = SecureStore(context, name)
            assertEquals("test-token", reopened.sessionToken())
            assertEquals("hi", reopened.language())
            assertEquals(0.75f, reopened.wakeSensitivity(), 0.0001f)
            reopened.clearSession()
            assertNull(store.sessionToken())
        } finally {
            context.deleteSharedPreferences(name)
        }
    }

    @Test fun sessionAndInvalidVersionArePersistedTogether() = runTest {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "test_secure_" + UUID.randomUUID().toString()
        try {
            val store = SecureStore(context, name)
            store.saveSession("test-token", "owner")
            val reopened = SecureStore(context, name)
            assertEquals("test-token" to "owner", reopened.session())
            reopened.markInvalidApp(7L)
            assertNull(reopened.session())
            assertEquals(7L, SecureStore(context, name).invalidAppVersion())
        } finally {
            context.deleteSharedPreferences(name)
        }
    }

    @Test fun tamperingFailsClosedWithoutReturningStoredValue() = runTest {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "test_secure_" + UUID.randomUUID().toString()
        try {
            val store = SecureStore(context, name)
            store.saveSessionToken("test-token-sensitive")
            val raw = context.getSharedPreferences(name, Context.MODE_PRIVATE)
            assertFalse(raw.all.toString().contains("test-token-sensitive"))
            val encryptedKey = raw.all.keys.single { !it.startsWith("__androidx_security_crypto_encrypted_prefs") }
            check(raw.edit().putString(encryptedKey, "invalid-ciphertext").commit())
            val result = runCatching { SecureStore(context, name).sessionToken() }
            assertTrue(result.exceptionOrNull() is SecureStoreUnavailable)
        } finally {
            context.deleteSharedPreferences(name)
        }
    }

    @Test fun invalidPreferenceValuesAreRejected() = runTest {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "test_secure_" + UUID.randomUUID().toString()
        try {
            val store = SecureStore(context, name)
            assertTrue(runCatching { store.saveSessionToken("bad token") }.isFailure)
            assertTrue(runCatching { store.saveLanguage("unknown") }.isFailure)
            assertTrue(runCatching { store.saveWakeSensitivity(Float.NaN) }.isFailure)
        } finally {
            context.deleteSharedPreferences(name)
        }
    }

    @Test fun sensitivityOnlyWakePreferencesGetSafeDefaultsAndPersistNewConfiguration() = runTest {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val name = "test_wake_upgrade_" + UUID.randomUUID()
        try {
            // Simulate a partial sensitivity-only preference record; this is not an APK upgrade test.
            val partial = SecureStore(context, name)
            partial.saveWakeSensitivity(0.75f)
            val reopened = SecureStore(context, name)
            assertEquals(WakeConfig(sensitivity = 0.75f), reopened.wakeConfiguration())
            val updated = WakeConfig(sensitivity = 0.2f, variant = "hai", debounceMs = 600, cooldownMs = 8_000)
            reopened.saveWakeConfiguration(updated)
            reopened.saveSession("synthetic-token", "user")
            reopened.clearSession()
            val afterRestart = SecureStore(context, name)
            assertEquals(updated, afterRestart.wakeConfiguration())
            assertNull(afterRestart.session())
            assertTrue(runCatching { afterRestart.saveWakeConfiguration(updated.copy(variant = "invalid")) }.isFailure)
            assertEquals(updated, SecureStore(context, name).wakeConfiguration())
        } finally { context.deleteSharedPreferences(name) }
    }

}
