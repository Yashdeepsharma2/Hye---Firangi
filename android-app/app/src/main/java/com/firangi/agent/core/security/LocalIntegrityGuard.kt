package com.firangi.agent.core.security

import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.os.Build
import android.os.Debug
import com.firangi.agent.BuildConfig
import java.io.File
import java.io.ByteArrayOutputStream
import java.net.URI
import java.security.MessageDigest
import org.json.JSONObject

/** All observations are mutable client-side heuristics, not attestation. */
enum class BlockReason { CONFIGURATION, PACKAGE, SIGNATURE, DEBUGGABLE, DEBUGGER, INSTRUMENTATION, DEX, UNAVAILABLE, SERVER }
sealed interface LocalVerdict {
    data object Allowed : LocalVerdict
    data class Blocked(val reason: BlockReason, val officialUrl: String?) : LocalVerdict
}

object LocalIntegrityGuard {
    private val digest = Regex("[0-9a-f]{64}")

    fun evaluate(context: Context): LocalVerdict {
        var safeUrl: String? = null
        return try {
            val metadata = context.assets.open("integrity_expectations.json").use { input ->
                val output = ByteArrayOutputStream()
                val buffer = ByteArray(1024)
                while (true) {
                    val read = input.read(buffer)
                    if (read < 0) break
                    check(output.size() + read <= 4096)
                    output.write(buffer, 0, read)
                }
                output.toString(Charsets.UTF_8.name())
            }
            val expected = JSONObject(metadata)
            val signer = expected.getString("signer_sha256")
            val dex = expected.getString("dex_sha256")
            safeUrl = officialUrl(expected.optString("official_url"))
            if (!digest.matches(signer) || !digest.matches(dex) || safeUrl == null)
                return LocalVerdict.Blocked(BlockReason.CONFIGURATION, safeUrl)
            if (context.packageName != BuildConfig.APPLICATION_ID ||
                (BuildConfig.FLAVOR == "prod" && context.packageName != "com.firangi.agent"))
                return LocalVerdict.Blocked(BlockReason.PACKAGE, safeUrl)
            if ((context.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0)
                return LocalVerdict.Blocked(BlockReason.DEBUGGABLE, safeUrl)
            if (Debug.isDebuggerConnected() || Debug.waitingForDebugger())
                return LocalVerdict.Blocked(BlockReason.DEBUGGER, safeUrl)
            val actualSigner = signingDigest(context)
            if (actualSigner != signer) return LocalVerdict.Blocked(BlockReason.SIGNATURE, safeUrl)
            val native = NativeGuard.inspect(actualSigner, signer)
                ?: return LocalVerdict.Blocked(BlockReason.UNAVAILABLE, safeUrl)
            if (native.unavailable) return LocalVerdict.Blocked(BlockReason.UNAVAILABLE, safeUrl)
            if (native.signerMismatch) return LocalVerdict.Blocked(BlockReason.SIGNATURE, safeUrl)
            if (native.debuggerDetected) return LocalVerdict.Blocked(BlockReason.DEBUGGER, safeUrl)
            if (native.instrumentationDetected) return LocalVerdict.Blocked(BlockReason.INSTRUMENTATION, safeUrl)
            // Split APK digests need an explicit, separately reviewed release format.
            if (!context.applicationInfo.splitSourceDirs.isNullOrEmpty())
                return LocalVerdict.Blocked(BlockReason.UNAVAILABLE, safeUrl)
            if (DexDigests.aggregate(File(context.applicationInfo.sourceDir)) != dex)
                return LocalVerdict.Blocked(BlockReason.DEX, safeUrl)
            LocalVerdict.Allowed
        } catch (_: Exception) {
            LocalVerdict.Blocked(BlockReason.UNAVAILABLE, safeUrl)
        }
    }

    @Suppress("DEPRECATION")
    private fun signingDigest(context: Context): String {
        val pm = context.packageManager
        val signatures = if (Build.VERSION.SDK_INT >= 28) {
            val signing = pm.getPackageInfo(context.packageName, PackageManager.GET_SIGNING_CERTIFICATES).signingInfo
                ?: error("Missing signing information")
            check(!signing.hasMultipleSigners())
            signing.apkContentsSigners
        } else {
            pm.getPackageInfo(context.packageName, PackageManager.GET_SIGNATURES).signatures
        }
        check(signatures != null && signatures.size == 1)
        return MessageDigest.getInstance("SHA-256").digest(signatures[0].toByteArray()).hex()
    }

    fun configuredOfficialUrl(context: Context): String? = try {
        val bytes = context.assets.open("integrity_expectations.json").use { input ->
            val output = ByteArrayOutputStream()
            val buffer = ByteArray(1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                check(output.size() + count <= 4096)
                output.write(buffer, 0, count)
            }
            output.toByteArray()
        }
        if (bytes.size > 4096) null else officialUrl(JSONObject(bytes.toString(Charsets.UTF_8)).optString("official_url"))
    } catch (_: Exception) { null }

    fun officialUrl(value: String): String? = try {
        val url = URI(value)
        if (value.length <= 2048 && url.scheme == "https" && url.host == "github.com" &&
            url.port in listOf(-1, 443) && url.userInfo == null && url.query == null && url.fragment == null &&
            url.path.contains("/releases/download/") && url.path.endsWith(".apk")) value else null
    } catch (_: Exception) { null }
}
