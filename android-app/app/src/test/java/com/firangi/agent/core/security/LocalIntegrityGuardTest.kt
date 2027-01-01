package com.firangi.agent.core.security

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class LocalIntegrityGuardTest {
    @Test fun splitInstallPolicyFailsClosedUntilDigestFormatSupportsSplits() {
        org.junit.Assert.assertTrue(LocalIntegrityGuard.supportsSingleApk(null))
        org.junit.Assert.assertTrue(LocalIntegrityGuard.supportsSingleApk(emptyArray()))
        org.junit.Assert.assertFalse(LocalIntegrityGuard.supportsSingleApk(arrayOf("/data/app/split_config.en.apk")))
        org.junit.Assert.assertFalse(LocalIntegrityGuard.supportsSingleApk(arrayOf("", "split_config.arm64.apk")))
    }

    @Test fun acceptsOnlyNarrowGithubReleasePathShape() {
        for (url in listOf(
            "https://github.com/example/app/releases/download/v1/app.apk",
            "https://GITHUB.COM:443/owner-2/repo.name/releases/download/v1.2+rc/app-release.APK",
        )) assertEquals(url, LocalIntegrityGuard.officialUrl(url))
        for (url in listOf(
            "http://github.com/example/app/releases/download/v1/app.apk",
            "https://github.com.attacker.invalid/releases/download/v1/app.apk",
            "https://github.com/example/app/releases/download/v1/app.apk?token=bad",
            "https://github.com/example/app/releases/download/v1/app.apk?",
            "https://github.com/example/app/releases/download/v1/app.apk#",
            "https://github.com/example/app/releases/download/v1/app.zip",
            "https://github.com/example/app/extra/releases/download/v1/app.apk",
            "https://github.com/releases/download/v1/app.apk",
            "https://github.com/example/app/releases/download/../app.apk",
            "https://github.com/example/app/releases/download/v1/%61pp.apk",
            "https://github.com/example/app/releases/download/v1/app.apk%0a",
            "https://github.com/example/app/releases/download/v1/app.apk\\other",
            "https://github.com:444/example/app/releases/download/v1/app.apk",
            "https://github.com@evil.example/example/app/releases/download/v1/app.apk",
            "https://user@github.com/example/app/releases/download/v1/app.apk",
            "https://github.com/example/app/releases/download/v1/app apk",
            "https://github.com/example/app/releases/download/v1/app.apk\n",
            "",
        )) assertNull("Unexpected valid URL: $url", LocalIntegrityGuard.officialUrl(url))
    }
}
