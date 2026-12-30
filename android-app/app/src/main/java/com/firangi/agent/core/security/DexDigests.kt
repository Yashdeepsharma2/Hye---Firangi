package com.firangi.agent.core.security

import java.io.File
import java.security.MessageDigest
import java.util.zip.ZipFile

/** sha256(name UTF-8 || NUL || sha256(file), repeated in lexical name order). */
object DexDigests {
    private val dexName = Regex("classes(?:[2-9]|[1-9][0-9]+)?\\.dex")
    private const val MAX_DEX_BYTES = 100L * 1024 * 1024
    private const val MAX_APK_BYTES = 512L * 1024 * 1024

    fun aggregate(apk: File): String {
        ZipFile(apk).use { zip ->
            val names = zip.entries().asSequence().map { it.name }
                .filter { it.startsWith("classes") && it.endsWith(".dex") }.toList()
            check(names.isNotEmpty() && names.size <= 32 && names.toSet().size == names.size &&
                names.all { dexName.matches(it) } && "classes.dex" in names)
            val aggregate = MessageDigest.getInstance("SHA-256")
            for (name in names.sorted()) {
                val digest = MessageDigest.getInstance("SHA-256")
                var size = 0L
                zip.getInputStream(zip.getEntry(name)).use { input ->
                    val buffer = ByteArray(8192)
                    while (true) {
                        val read = input.read(buffer)
                        if (read < 0) break
                        size += read
                        check(size <= MAX_DEX_BYTES)
                        digest.update(buffer, 0, read)
                    }
                }
                aggregate.update(name.toByteArray(Charsets.UTF_8))
                aggregate.update(0.toByte())
                aggregate.update(digest.digest())
            }
            return aggregate.digest().hex()
        }
    }

    fun apkDigest(apk: File): String {
        check(apk.length() in 1..MAX_APK_BYTES)
        val digest = MessageDigest.getInstance("SHA-256")
        apk.inputStream().buffered().use { input ->
            val buffer = ByteArray(8192)
            var size = 0L
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                size += read
                check(size <= MAX_APK_BYTES)
                digest.update(buffer, 0, read)
            }
        }
        return digest.digest().hex()
    }
}

internal fun ByteArray.hex(): String = joinToString("") { "%02x".format(it.toInt() and 0xff) }
