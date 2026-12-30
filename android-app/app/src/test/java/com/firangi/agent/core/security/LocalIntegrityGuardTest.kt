package com.firangi.agent.core.security

import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test

class LocalIntegrityGuardTest {
    @Test fun onlyConfiguredGithubReleaseUrlsAreAllowed() {
        assertNotNull(LocalIntegrityGuard.officialUrl("https://github.com/example/app/releases/download/v1/app.apk"))
        for (url in listOf("http://github.com/example/app/releases/download/v1/app.apk",
            "https://github.com.attacker.invalid/releases/download/v1/app.apk",
            "https://github.com/example/app/releases/download/v1/app.apk?token=bad",
            "https://github.com/example/app/releases/download/v1/app.zip", "")) {
            assertNull(LocalIntegrityGuard.officialUrl(url))
        }
    }
}
