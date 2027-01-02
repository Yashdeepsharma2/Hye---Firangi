package com.firangi.agent.ui.targets

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import java.security.MessageDigest

/** Local comparison data, not proof that an app, UI, recipient or transaction is trustworthy. */
internal class AppIdentity(val packageName: String, val uid: Int, val signerDigest: String) {
    override fun toString(): String = "AppIdentity(<redacted>)"
    fun sameAs(other: AppIdentity): Boolean = packageName == other.packageName && uid == other.uid && signerDigest == other.signerDigest
}

/** Read-only installed-package snapshot. Android package visibility may deny even installed apps. */
internal object AppIdentityVerifier {
    private val packagePattern = Regex("[A-Za-z][A-Za-z0-9_]*(?:\\.[A-Za-z][A-Za-z0-9_]*)+")

    fun validPackage(packageName: String): Boolean =
        packageName.length in 3..200 && packagePattern.matches(packageName)

    @Suppress("DEPRECATION")
    fun snapshot(context: Context, packageName: String): AppIdentity? {
        if (!validPackage(packageName)) return null
        return try {
            val manager = context.packageManager
            val info = if (Build.VERSION.SDK_INT >= 28)
                manager.getPackageInfo(packageName, PackageManager.GET_SIGNING_CERTIFICATES)
            else manager.getPackageInfo(packageName, PackageManager.GET_SIGNATURES)
            val app = info.applicationInfo ?: return null
            if (info.packageName != packageName || app.packageName != packageName || !app.enabled || app.uid <= 0) return null
            // Compare the currently signing certificate only. Ambiguous multi-signer packages fail closed.
            val signers = if (Build.VERSION.SDK_INT >= 28) info.signingInfo?.apkContentsSigners else info.signatures
            if (signers == null || signers.size != 1) return null
            val encoded = signers.single().toByteArray()
            if (encoded.size !in 1..16384) return null
            val digest = MessageDigest.getInstance("SHA-256").digest(encoded)
                .joinToString("") { "%02x".format(it.toInt() and 0xff) }
            AppIdentity(packageName, app.uid, digest)
        } catch (_: Exception) { null }
    }
}
