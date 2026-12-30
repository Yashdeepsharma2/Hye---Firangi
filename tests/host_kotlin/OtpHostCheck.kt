package com.firangi.agent.core.notifications
import android.os.SystemClock
fun main() {
    check(findOtp("Your verification code is 123456") == "123456")
    check(findOtp("OTP: 9876") == "9876")
    check(findOtp("Transaction 123456 completed") == null)
    check(findOtp("OTP 123456, reference 987654") == null)
    check(findOtp("OTP 123456789") == null)
    var read = false
    OtpWindow.cancel()
    OtpWindow.accept("com.example.trusted") { read = true; "OTP 123456" }
    check(!read)
    OtpWindow.begin("com.example.trusted")
    OtpWindow.accept("com.example.other") { read = true; "OTP 123456" }
    check(!read)
    OtpWindow.accept("com.example.trusted") { read = true; "OTP 123456" }
    check(read && (OtpWindow.state.value as? OtpState.Found)?.code == "123456")
    read = false
    OtpWindow.accept("com.example.trusted") { read = true; "OTP 999999" }
    check(!read)
    SystemClock.now = 1
    OtpWindow.begin("com.example.trusted")
    SystemClock.now = 60_001
    OtpWindow.accept("com.example.trusted") { read = true; "OTP 123456" }
    check(!read && OtpWindow.state.value == OtpState.Idle)
    SystemClock.now = 70_000
    OtpWindow.begin("com.example.trusted")
    val staleWaiting = OtpWindow.state.value
    OtpWindow.begin("com.example.trusted")
    val newerWaiting = OtpWindow.state.value
    check(newerWaiting !== staleWaiting)
    OtpWindow.cancelIfCurrent(staleWaiting)
    check(OtpWindow.state.value === newerWaiting)
    OtpWindow.accept("com.example.trusted") { "OTP 123456" }
    val firstResult = OtpWindow.state.value
    OtpWindow.cancelIfCurrent(staleWaiting)
    check(OtpWindow.state.value === firstResult)
    OtpWindow.begin("com.example.trusted")
    OtpWindow.accept("com.example.trusted") { "OTP 123456" }
    val secondResult = OtpWindow.state.value
    check(secondResult !== firstResult && (secondResult as OtpState.Found).code == (firstResult as OtpState.Found).code)
    OtpWindow.cancelIfCurrent(firstResult)
    check(OtpWindow.state.value === secondResult)
    OtpWindow.cancelIfCurrent(secondResult)
    check(OtpWindow.state.value == OtpState.Idle)
    check(runCatching { OtpWindow.begin("bad package") }.isFailure)
    println("OTP parser and task gate host checks passed (mock clock and flow)")
}
