# Android foundation (Phases 21–22)

**Experimental source scaffold; not a tested or releasable APK.** The launcher includes an experimental sign-in shell, permission dashboard, session-response handling and experimental temporary sensitive-permission services; none has been Android-built or device-tested. Assistant actions, wake-word detection, functional owner administration and trustworthy app attestation are not implemented. See [ANDROID_AUTH_PERMISSIONS.md](ANDROID_AUTH_PERMISSIONS.md). Experimental local integrity signals and a fail-closed release screen are described in [INTEGRITY_SIGNALS.md](INTEGRITY_SIGNALS.md). Do not use this app for real accounts, payments, or secrets.

## Build configuration

The Kotlin/Compose Material 3 app uses Hilt, `compileSdk`/`targetSdk` 35 and `minSdk` 26. Product flavors are `dev` (`com.firangi.agent.dev`) and `prod` (`com.firangi.agent`), combined with `debug` or `release` build types. The production release variant is `prodRelease`; Android Gradle Plugin does not allow a flavor and build type to share the name `release`. Release builds enable R8 and resource shrinking. No signing key or release signing configuration is included; configure signing securely outside this repository. The launcher label and foundation messages have English and Hindi resources; the dev flavor has a separate label.

The manifest disables backup and cleartext, and includes explicit Android 12+ cloud/device transfer exclusions. Behavior can vary by Android/OEM version: validate backup and restore on target devices. The app only requests Internet permission. R8 rules strip selected Android `Log` calls in release and preserve JNI names. They do not prevent platform, dependency, proxy, native, crash-reporting or debug-build logging; never log secrets. Review R8 side effects and the final APK separately.

The included Gradle 8.10.2 wrapper scripts/JAR are from the Gradle project's `v8.10.2` GitHub tag. The wrapper JAR SHA-256 is `2db75c40782f5e8ba1fc278a5574bab070adccb2d21ca5a6e5ed840888448046`; distribution SHA-256 is pinned in `gradle-wrapper.properties`. This identifies the downloaded files, not an independent dependency audit.

## Local verification on a properly provisioned machine

Install JDK 17, Android SDK platform/build tools for API 35, an Android NDK and CMake 3.22.1 using trusted SDK tools. Gradle must reach Gradle distributions, Google Maven and Maven Central; this workspace's network does not allow those hosts. From `android-app/`:

```sh
./gradlew :app:assembleDevDebug :app:testDevDebugUnitTest
./gradlew :app:connectedDevDebugAndroidTest
```

Run instrumentation only on a disposable emulator/device. The test creates temporary encrypted preference files and interacts with that app's Keystore. A `prodRelease` build requires a real HTTPS origin and independently verified primary/backup pins before the release pre-build task; signer, DEX and official URL metadata are also required. See [ANDROID_NETWORK_SECURITY.md](ANDROID_NETWORK_SECURITY.md) and [INTEGRITY_SIGNALS.md](INTEGRITY_SIGNALS.md). Supplying those public properties does not configure signing. Avoid putting credentials in Gradle properties, APKs, shell history, CI logs or source control.

No JDK, Android SDK, NDK, CMake or emulator is available in this environment. `./gradlew --version` stopped because Java was missing; neither Gradle dependency resolution nor Kotlin/Android compilation, R8, installation, backup, emulator, signing or device tests ran. Host Python checks parse XML and inspect source; a host C++ shim compiles and exercises the JNI entry points, but is not an NDK build. See [ANDROID_SECURE_STORAGE.md](ANDROID_SECURE_STORAGE.md), [ANDROID_NETWORK_SECURITY.md](ANDROID_NETWORK_SECURITY.md) and [ANDROID_NATIVE_SCAFFOLD.md](ANDROID_NATIVE_SCAFFOLD.md).
