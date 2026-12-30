package com.firangi.agent.core.session

import androidx.test.ext.junit.runners.AndroidJUnit4
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Protocol
import okhttp3.Request
import okhttp3.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class SessionInterceptorTest {
    @Test fun signalsOnlyTaggedRequestsAndPreservesBody() {
        var status = 401
        var body = """{"error":{"code":"SESSION_REVOKED"}}"""
        // A terminal interceptor produces a response without network or a cleartext exception.
        val client = OkHttpClient.Builder().addInterceptor(SessionInterceptor()).addInterceptor { chain ->
            Response.Builder().request(chain.request()).protocol(Protocol.HTTP_1_1).code(status).message("test")
                .body(body.toResponseBody("application/json".toMediaType())).build()
        }.build()
        val tag = ProtectedCall()
        client.newCall(Request.Builder().url("https://example.test/").tag(ProtectedCall::class.java, tag).build()).execute().use {
            assertEquals(body, it.body?.string())
            assertEquals(Signal.REVOKED, tag.signal)
        }
        status = 403
        body = """{"error":{"code":"INVALID_APP_INTEGRITY"}}"""
        val lock = ProtectedCall()
        client.newCall(Request.Builder().url("https://example.test/").tag(ProtectedCall::class.java, lock).build()).execute().close()
        assertEquals(Signal.INVALID_APP, lock.signal)
        status = 401
        client.newCall(Request.Builder().url("https://example.test/").build()).execute().use {
            assertNull(it.request.tag(ProtectedCall::class.java))
        }
    }
}
