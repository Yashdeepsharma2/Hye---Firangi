package com.firangi.agent.core.notifications

fun main() {
    check(findOtp("Your verification code is 123456") == "123456")
    check(findOtp("One-time password: 6543") == "6543")
    check(findOtp("Order 123456") == null)
    check(findOtp("OTP 123456 or 456789") == null)
    check(findOtp("OTP 123") == null)
    check(findOtp("OTP 123456789") == null)
    check(findOtp("x".repeat(2048) + " OTP 123456") == null)
    check(findOtp("OTP １２３４５６") == null)
    println("OTP extraction heuristic passed on synthetic inputs (no Android listener/device).")
}
