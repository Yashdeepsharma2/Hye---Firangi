package com.firangi.agent.ui.sharing

import org.junit.Assert.*
import org.junit.Test

class DownloadRequestTest {
    @Test fun acceptsBoundedHttpsLinkAndSimpleFilename() {
        val spec = DownloadSpec.parse("https://example.com/files/manual.pdf", "manual.pdf")!!
        assertEquals("example.com", spec.host)
        assertEquals("https://example.com/files/manual.pdf", spec.url)
        assertEquals("manual.pdf", spec.filename)
        assertNotNull(DownloadSpec.parse("https://downloads.example.com:443/a%20b", "My document 1.txt"))
    }

    @Test fun rejectsUnsafeOrAmbiguousLinks() {
        for (url in listOf("http://example.com/file", "https://user:pass@example.com/file",
                "https://example.com/file?secret=1", "https://example.com/file#secret",
                "https://example.com:444/file", "https://127.0.0.1/file", "https://localhost/file",
                "https://device.local/file", "https://Example.com/file", "https://example.com/hi there",
                "https://example.com/file\n", "https://example.com/\\\\evil", "https://example.com/%zz",
                "https://example.com/" + "x".repeat(2049))) {
            assertNull(url.take(64), DownloadSpec.parse(url, "file.txt"))
        }
    }

    @Test fun rejectsPathsAndInvalidFilenames() {
        for (name in listOf("", ".", "..", "../x", "x/y", "x\\\\y", ".hidden", "x.", "x ",
                "x\n", "मेरा.pdf", "x".repeat(81))) {
            assertNull(name, DownloadSpec.parse("https://example.com/file", name))
        }
    }
}
