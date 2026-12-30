package com.firangi.agent.core.security

import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class DexDigestsTest {
    private fun apk(entries: Map<String, String>): File {
        val file = File.createTempFile("dex-test", ".apk")
        ZipOutputStream(file.outputStream()).use { zip ->
            entries.forEach { (name, value) ->
                zip.putNextEntry(ZipEntry(name))
                zip.write(value.toByteArray())
                zip.closeEntry()
            }
        }
        return file
    }

    @Test fun deterministicAndDetectsContentChanges() {
        val first = apk(mapOf("classes.dex" to "one", "classes2.dex" to "two"))
        val reordered = apk(mapOf("classes2.dex" to "two", "classes.dex" to "one"))
        val changed = apk(mapOf("classes.dex" to "changed", "classes2.dex" to "two"))
        try {
            assertEquals(DexDigests.aggregate(first), DexDigests.aggregate(reordered))
            assertNotEquals(DexDigests.aggregate(first), DexDigests.aggregate(changed))
            val expected = MessageDigest.getInstance("SHA-256")
            expected.update("classes.dex".toByteArray()); expected.update(0.toByte())
            expected.update(MessageDigest.getInstance("SHA-256").digest("one".toByteArray()))
            expected.update("classes2.dex".toByteArray()); expected.update(0.toByte())
            expected.update(MessageDigest.getInstance("SHA-256").digest("two".toByteArray()))
            assertEquals(expected.digest().hex(), DexDigests.aggregate(first))
        } finally { first.delete(); reordered.delete(); changed.delete() }
    }

    @Test fun rejectsMissingOrOddDexNames() {
        val missing = apk(mapOf("classes2.dex" to "two"))
        val odd = apk(mapOf("classes.dex" to "one", "classes1.dex" to "one"))
        try {
            assertThrows(IllegalStateException::class.java) { DexDigests.aggregate(missing) }
            assertThrows(IllegalStateException::class.java) { DexDigests.aggregate(odd) }
        } finally { missing.delete(); odd.delete() }
    }
}
