import java.net.URI
import java.util.Base64
import groovy.json.JsonOutput
import groovy.json.JsonSlurper

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.kapt")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.google.dagger.hilt.android")
}

// Public deployment configuration only. These values are embedded in the APK;
// never pass a password, bearer token, private key or API credential here.
// Direct Supabase Auth is an explicit DEBUG-only experiment; this file contains
// public project settings, never a service key, database password or user secret.
val supabaseMode = providers.gradleProperty("firangiSupabaseMode").orElse("false")
val publicProjectFile = rootProject.file("../supabase/project.public.json")
val publicProject: Map<*, *> = if (supabaseMode.get() == "true") {
    require(publicProjectFile.isFile) { "Supabase public project config is missing" }
    (JsonSlurper().parse(publicProjectFile) as? Map<*, *>) ?: error("Invalid Supabase public configuration")
} else emptyMap<Any, Any>()
val supabaseUrl = publicProject["project_url"] as? String ?: ""
val supabaseKey = publicProject["publishable_key"] as? String ?: ""
if (supabaseMode.get() == "true") {
    require(publicProject.keys == setOf("project_url", "publishable_key") &&
        supabaseUrl.matches(Regex("https://[a-z0-9]{1,63}\\.supabase\\.co/?")) &&
        supabaseKey.matches(Regex("sb_publishable_[A-Za-z0-9_-]{10,200}"))) {
        "Invalid Supabase public project configuration"
    }
}
val apiBase = providers.gradleProperty("firangiApiBaseUrl").orElse("")
val pinPrimary = providers.gradleProperty("firangiApiPinPrimary").orElse("")
val pinBackup = providers.gradleProperty("firangiApiPinBackup").orElse("")
val signerDigest = providers.gradleProperty("firangiSignerSha256").orElse("")
val dexDigest = providers.gradleProperty("firangiDexSha256").orElse("")
val officialApk = providers.gradleProperty("firangiOfficialApkUrl").orElse("")
val integrityAssets = layout.buildDirectory.dir("generated/integrityAssets")
val generateIntegrityAsset = tasks.register("generateIntegrityAsset") {
    inputs.property("signerDigest", signerDigest)
    inputs.property("dexDigest", dexDigest)
    inputs.property("officialApk", officialApk)
    outputs.dir(integrityAssets)
    doLast {
        val dir = integrityAssets.get().asFile
        dir.mkdirs()
        dir.resolve("integrity_expectations.json").writeText(JsonOutput.toJson(mapOf(
            "signer_sha256" to signerDigest.get(), "dex_sha256" to dexDigest.get(),
            "official_url" to officialApk.get(),
        )))
    }
}
fun quoted(value: String): String = "\"" + value.replace("\\", "\\\\").replace("\"", "\\\"")
    .replace("\n", "\\n").replace("\r", "\\r") + "\""

fun validPin(value: String): Boolean = try {
    value.startsWith("sha256/") && value.length == 51 &&
        Base64.getDecoder().decode(value.substring(7)).let { bytes ->
            bytes.size == 32 && Base64.getEncoder().encodeToString(bytes) == value.substring(7)
        }
} catch (_: IllegalArgumentException) { false }

fun validOrigin(value: String): Boolean = try {
    val uri = URI(value)
    val host = uri.host ?: ""
    val labels = host.split('.')
    uri.scheme == "https" && uri.rawUserInfo == null && uri.rawQuery == null && uri.rawFragment == null &&
        (uri.port == -1 || uri.port == 443) && (uri.rawPath.isNullOrEmpty() || uri.rawPath == "/") &&
        host == host.lowercase() && host.length <= 253 && labels.size >= 2 &&
        !host.matches(Regex("[0-9.]+")) && labels.all {
            it.length in 1..63 && it.matches(Regex("[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"))
        }
} catch (_: Exception) { false }

android {
    namespace = "com.firangi.agent"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.firangi.agent"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        buildConfigField("boolean", "SUPABASE_AUTH_EXPERIMENT", (supabaseMode.get() == "true").toString())
        buildConfigField("String", "SUPABASE_PROJECT_URL", quoted(supabaseUrl))
        buildConfigField("String", "SUPABASE_PUBLISHABLE_KEY", quoted(supabaseKey))
        buildConfigField("String", "API_BASE_URL", quoted(apiBase.get()))
        buildConfigField("String", "API_PIN_PRIMARY", quoted(pinPrimary.get()))
        buildConfigField("String", "API_PIN_BACKUP", quoted(pinBackup.get()))
        externalNativeBuild { cmake { cppFlags += listOf("-std=c++17", "-Wall", "-Wextra") } }
    }
    flavorDimensions += "environment"
    productFlavors {
        create("dev") {
            dimension = "environment"
            applicationIdSuffix = ".dev"
            versionNameSuffix = "-dev"
        }
        create("prod") { dimension = "environment" }
    }
    buildTypes {
        debug { isMinifyEnabled = false }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            // Signing is deliberately not configured in source. Release APK is unsigned until supplied externally.
        }
    }
    // The producing task is the asset source. Lint model tasks also get an
    // explicit dependency below because AGP does not propagate this to them.
    sourceSets.getByName("main").assets.srcDir(generateIntegrityAsset)
    buildFeatures { compose = true; buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    externalNativeBuild { cmake { path = file("src/main/cpp/CMakeLists.txt"); version = "3.22.1" } }
    packaging { resources.excludes += setOf("/META-INF/{AL2.0,LGPL2.1}") }
}

// Same narrow URL shape as the backend release metadata and runtime guard.
// Syntax alone does not establish repository ownership or artifact authenticity.
fun validReleaseUrl(value: String): Boolean = try {
    val uri = URI(value)
    val path = Regex(
        "/[A-Za-z0-9][A-Za-z0-9_-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}" +
            "/releases/download/[A-Za-z0-9][A-Za-z0-9._+-]{0,127}/[A-Za-z0-9][A-Za-z0-9._-]{0,199}\\.apk",
        RegexOption.IGNORE_CASE,
    )
    value.length <= 2048 && value.all { it.code in 33..126 } && value.none { it in "?#%\\\\" } &&
        uri.scheme == "https" && uri.rawAuthority?.lowercase() in setOf("github.com", "github.com:443") &&
        uri.host?.lowercase() == "github.com" && uri.port in listOf(-1, 443) && uri.rawUserInfo == null &&
        uri.rawQuery == null && uri.rawFragment == null && path.matches(uri.rawPath ?: "")
} catch (_: Exception) { false }

// Synthetic validation cases run without configuring or producing a release.
tasks.register("testReleaseUrlValidation") {
    doLast {
        check(validReleaseUrl("https://github.com/example/repo/releases/download/v1/app.apk"))
        check(validReleaseUrl("https://github.com:443/example/repo/releases/download/v1.0+rc/app.APK"))
        for (url in listOf(
            "https://github.com/example/repo/extra/releases/download/v1/app.apk",
            "https://github.com/example/repo/releases/download/v1/%61pp.apk",
            "https://github.com/example/repo/releases/download/v1/app.apk?",
            "https://github.com/example/repo/releases/download/../app.apk",
            "https://user@github.com/example/repo/releases/download/v1/app.apk",
            "https://github.com:444/example/repo/releases/download/v1/app.apk",
            "https://github.com.evil.invalid/example/repo/releases/download/v1/app.apk",
        )) check(!validReleaseUrl(url)) { "Unsafe release URL accepted" }
    }
}

// Applies to both devRelease and prodRelease and their test/package dependencies.
// Debug may start without configuration, but the network factory still fails closed.
val validateReleaseNetworkConfig = tasks.register("validateReleaseNetworkConfig") {
    inputs.property("apiBase", apiBase)
    inputs.property("pinPrimary", pinPrimary)
    inputs.property("pinBackup", pinBackup)
    doLast {
        check(validOrigin(apiBase.get()) && validPin(pinPrimary.get()) && validPin(pinBackup.get()) &&
            pinPrimary.get() != pinBackup.get()) {
            "Release requires a valid HTTPS origin and two distinct SHA-256 SPKI pins. See docs/ANDROID_NETWORK_SECURITY.md."
        }
    }
}
val validateReleaseIntegrity = tasks.register("validateReleaseIntegrity") {
    inputs.property("signerDigest", signerDigest)
    inputs.property("dexDigest", dexDigest)
    inputs.property("officialApk", officialApk)
    doLast {
        check(signerDigest.get().matches(Regex("[0-9a-f]{64}")) &&
            dexDigest.get().matches(Regex("[0-9a-f]{64}")) && validReleaseUrl(officialApk.get())) { "Release requires verified signer, DEX digest and official GitHub APK URL." }
    }
}
tasks.configureEach {
    if (name.matches(Regex("pre.+ReleaseBuild"))) dependsOn(validateReleaseNetworkConfig, validateReleaseIntegrity)
    if (name.matches(Regex("merge.+Assets")) || name.contains("lint", ignoreCase = true)) dependsOn(generateIntegrityAsset)
}

kapt { correctErrorTypes = true }

dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    implementation("androidx.lifecycle:lifecycle-viewmodel:2.8.7")
    implementation("androidx.savedstate:savedstate:1.2.1")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("com.google.dagger:hilt-android:2.52")
    kapt("com.google.dagger:hilt-compiler:2.52")
    implementation("androidx.security:security-crypto:1.1.0")
    // Tink references these annotations; keep them available to release R8.
    implementation("com.google.errorprone:error_prone_annotations:2.36.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    debugImplementation("androidx.compose.ui:ui-tooling")
    testImplementation("junit:junit:4.13.2")
    // Instrumentation tests run on an API 35 emulator in the manual debug workflow; physical-device testing is separate.
    androidTestImplementation(platform("androidx.compose:compose-bom:2024.12.01"))
    androidTestImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    androidTestImplementation("androidx.test:core-ktx:1.6.1")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.9.0")
    androidTestImplementation("com.squareup.okhttp3:mockwebserver:4.12.0")
    androidTestImplementation("com.squareup.okhttp3:okhttp-tls:4.12.0")
}
