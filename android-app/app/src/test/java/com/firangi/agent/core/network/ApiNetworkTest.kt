package com.firangi.agent.core.network

import java.util.Base64
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Test

class ApiNetworkTest {
    private val pin1 = "sha256/" + Base64.getEncoder().encodeToString(ByteArray(32) { 1 })
    private val pin2 = "sha256/" + Base64.getEncoder().encodeToString(ByteArray(32) { 2 })

    @Test fun requiresHttpsAndDistinctPins() {
        for (base in listOf("", "http://example.com/", "https://127.0.0.1/", "https://example.com:8443/", "https://example.com/api")) {
            assertThrows(IllegalStateException::class.java) { ApiNetwork.create(base, pin1, pin2) }
        }
        assertThrows(IllegalStateException::class.java) { ApiNetwork.create("https://example.com/", pin1, pin1) }
        assertThrows(IllegalStateException::class.java) { ApiNetwork.create("https://example.com/", "sha256/invalid", pin2) }
        val client = ApiNetwork.create("https://example.com/", pin1, pin2)
        assertFalse(client.retryOnConnectionFailure)
        assertFalse(client.followRedirects)
        assertFalse(client.followSslRedirects)
    }
}
