# Native symbols use JNI naming. This is not anti-tamper or proof of integrity.
-keepclasseswithmembernames,includedescriptorclasses class * {
    native <methods>;
}
# Avoid app log calls in minified release; never put secrets in logs in any build.
# These rules do not control third-party, platform, proxy, or native logging.
-assumenosideeffects class android.util.Log {
    public static *** v(...);
    public static *** d(...);
    public static *** i(...);
    public static *** w(...);
    public static *** e(...);
}
