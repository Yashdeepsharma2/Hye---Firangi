"""Host checks only; not an Android Gradle build, TLS test, or device test."""
import hashlib
import json
import sys
import zipfile
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "android-app/app"
ANDROID = "{http://schemas.android.com/apk/res/android}"


class AndroidFoundationTests(unittest.TestCase):
    def test_manifest_and_backup_config(self):
        manifest = ET.parse(APP / "src/main/AndroidManifest.xml").getroot()
        application = manifest.find("application")
        self.assertEqual(application.get(ANDROID + "allowBackup"), "false")
        self.assertEqual(application.get(ANDROID + "fullBackupContent"), "false")
        self.assertEqual(application.get(ANDROID + "usesCleartextTraffic"), "false")
        self.assertEqual(application.get(ANDROID + "networkSecurityConfig"), "@xml/network_security_config")
        self.assertEqual(application.get(ANDROID + "dataExtractionRules"), "@xml/data_extraction_rules")
        self.assertEqual(application.find("activity").get(ANDROID + "exported"), "true")
        rules = ET.parse(APP / "src/main/res/xml/data_extraction_rules.xml").getroot()
        for name in ("cloud-backup", "device-transfer"):
            domains = {item.get("domain") for item in rules.find(name).findall("exclude")}
            self.assertIn("sharedpref", domains)
            self.assertIn("device_sharedpref", domains)
        network = ET.parse(APP / "src/main/res/xml/network_security_config.xml").getroot()
        self.assertEqual(network.find("base-config").get("cleartextTrafficPermitted"), "false")
        self.assertEqual(network.find("base-config/trust-anchors/certificates").get("src"), "system")

    def test_optional_sensitive_permissions_absent_from_all_source_manifests(self):
        restricted = {"READ_CONTACTS", "WRITE_CONTACTS", "GET_ACCOUNTS", "CALL_PHONE", "READ_CALL_LOG",
                      "WRITE_CALL_LOG", "READ_PHONE_STATE", "READ_PHONE_NUMBERS", "PROCESS_OUTGOING_CALLS",
                      "CAMERA", "READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO", "READ_MEDIA_AUDIO",
                      "READ_MEDIA_VISUAL_USER_SELECTED", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE",
                      "ACCESS_MEDIA_LOCATION", "MANAGE_EXTERNAL_STORAGE", "READ_CALENDAR", "WRITE_CALENDAR",
                      "READ_SMS", "SEND_SMS", "RECEIVE_SMS", "RECEIVE_MMS", "RECEIVE_WAP_PUSH"}
        manifests = list((APP / "src").rglob("AndroidManifest.xml"))
        self.assertTrue(manifests)
        for path in manifests:
            root = ET.parse(path).getroot()
            names = {node.get(ANDROID + "name") for node in root if node.tag in ("uses-permission", "uses-permission-sdk-23")}
            self.assertTrue(names.isdisjoint({"android.permission." + permission for permission in restricted}), str(path))

    def test_build_contract_and_wrapper_integrity(self):
        build = (APP / "build.gradle.kts").read_text()
        for fragment in ("compileSdk = 35", "minSdk = 26", "targetSdk = 35", 'create("dev")',
                         'create("prod")', "isMinifyEnabled = true", "isShrinkResources = true",
                         "validateReleaseNetworkConfig", "pre.+ReleaseBuild", "pinPrimary.get() != pinBackup.get()",
                         'assets.srcDir(generateIntegrityAsset)', 'name.contains("lint", ignoreCase = true)'):
            self.assertIn(fragment, build)
        jar = ROOT / "android-app/gradle/wrapper/gradle-wrapper.jar"
        self.assertEqual(hashlib.sha256(jar.read_bytes()).hexdigest(),
                         "2db75c40782f5e8ba1fc278a5574bab070adccb2d21ca5a6e5ed840888448046")
        props = (ROOT / "android-app/gradle/wrapper/gradle-wrapper.properties").read_text()
        self.assertIn("gradle-8.10.2-bin.zip", props)
        self.assertIn("distributionSha256Sum=31c55713e40233a8303827ceb42ca48a47267a0ad4bab9177123121e71524c26", props)

    def test_storage_network_and_native_are_wired(self):
        src = APP / "src/main/java/com/firangi/agent"
        storage = (src / "core/storage/SecureStore.kt").read_text()
        for fragment in ("MasterKey.Builder", "EncryptedSharedPreferences.create", "AES256_GCM", "AES256_SIV",
                         "saveSessionToken", "clearSession", "saveLanguage", "saveWakeSensitivity"):
            self.assertIn(fragment, storage)
        network = (src / "core/network/ApiNetwork.kt").read_text()
        for fragment in ("CertificatePinner.Builder()", "validPin(primary)", "primary != backup",
                         ".followRedirects(false)", ".followSslRedirects(false)", "target.host != host"):
            self.assertIn(fragment, network)
        self.assertIn('System.loadLibrary("firangi_guard")', (src / "core/security/NativeGuard.kt").read_text())
        self.assertIn("@HiltAndroidApp", (src / "FirangiApp.kt").read_text())
        self.assertIn("@AndroidEntryPoint", (src / "MainActivity.kt").read_text())

    def test_integrity_and_lockout_source_wiring(self):
        src = APP / "src/main/java/com/firangi/agent"
        activity = (src / "MainActivity.kt").read_text()
        self.assertIn("BackHandler(enabled = verdict !is LocalVerdict.Allowed)", activity)
        self.assertIn("finishAndRemoveTask()", activity)
        self.assertIn("LocalIntegrityGuard.evaluate", activity)
        self.assertIn("window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)", activity)
        self.assertIn("screen_capture_notice", activity)
        guard = (src / "core/security/LocalIntegrityGuard.kt").read_text()
        self.assertIn("GET_SIGNING_CERTIFICATES", guard)
        self.assertIn("FLAG_DEBUGGABLE", guard)
        self.assertIn("DexDigests.aggregate", guard)
        self.assertIn("splitSourceDirs", guard)
        build = (APP / "build.gradle.kts").read_text()
        for value in ("firangiSignerSha256", "firangiDexSha256", "firangiOfficialApkUrl", "validateReleaseIntegrity"):
            self.assertIn(value, build)

    def test_session_shell_and_permission_source_contract(self):
        manifest = ET.parse(APP / "src/main/AndroidManifest.xml").getroot()
        permissions = {entry.get(ANDROID + "name") for entry in manifest.findall("uses-permission")}
        self.assertTrue({"android.permission.RECORD_AUDIO", "android.permission.POST_NOTIFICATIONS", "android.permission.SYSTEM_ALERT_WINDOW"}.issubset(permissions))
        root = APP / "src/main/java/com/firangi/agent"
        shell = (root / "ui/navigation/AppShell.kt").read_text()
        for path in ("/auth/login", "/auth/signup", "/auth/signup/verify", "/auth/signup/resend", "/auth/password/reset/request", "/auth/password/reset/confirm", "/auth/session/transfer/request", "/auth/session/transfer/confirm", "/auth/owner/login", "/auth/owner/login/confirm", "/owner/session", "/auth/session"):
            self.assertIn(path, shell)
        transport = (root / "core/session/SessionClient.kt").read_text()
        for fragment in ("ProtectedCall", "SessionInterceptor", "response.peekBody", "SESSION_REVOKED", "INVALID_ACCESS_TOKEN", "INVALID_APP_INTEGRITY", "store.markInvalidApp", "store.saveSession", "mutex.withLock"):
            self.assertIn(fragment, transport)
        dashboard = (root / "ui/permissions/PermissionDashboard.kt").read_text()
        for fragment in ("ON_RESUME", "RequestPermission", "RECORD_AUDIO", "POST_NOTIFICATIONS", "canDrawOverlays", "openOverlaySettings", "ACTION_APPLICATION_DETAILS_SETTINGS"):
            self.assertIn(fragment, dashboard)
        navigator = (root / "ui/permissions/OverlaySettingsNavigator.kt").read_text()
        for fragment in ("ACTION_MANAGE_OVERLAY_PERMISSION", "ACTION_APPLICATION_DETAILS_SETTINGS", "ActivityNotFoundException", "SecurityException"):
            self.assertIn(fragment, navigator)

    def test_sensitive_services_manifest_and_privacy_guards(self):
        manifest = ET.parse(APP / "src/main/AndroidManifest.xml").getroot()
        permissions = {p.get(ANDROID + "name") for p in manifest.findall("uses-permission")}
        self.assertTrue({"android.permission.FOREGROUND_SERVICE", "android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION"}.issubset(permissions))
        self.assertTrue({"android.permission.READ_SMS", "android.permission.RECEIVE_SMS", "android.permission.READ_CONTACTS", "android.permission.CALL_PHONE", "android.permission.CAMERA"}.isdisjoint(permissions))
        services = {s.get(ANDROID + "name"): s for s in manifest.find("application").findall("service")}
        accessibility = services[".core.accessibility.FirangiAccessibilityService"]
        self.assertEqual(accessibility.get(ANDROID + "permission"), "android.permission.BIND_ACCESSIBILITY_SERVICE")
        listener = services[".core.notifications.OtpNotificationListener"]
        self.assertEqual(listener.get(ANDROID + "permission"), "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE")
        projection = services[".core.capture.ProjectionService"]
        self.assertEqual(projection.get(ANDROID + "exported"), "false")
        self.assertEqual(projection.get(ANDROID + "foregroundServiceType"), "mediaProjection")
        self.assertEqual(services[".overlay.OverlayService"].get(ANDROID + "exported"), "false")
        config = ET.parse(APP / "src/main/res/xml/accessibility_service_config.xml").getroot()
        self.assertEqual(config.get(ANDROID + "canRetrieveWindowContent"), "false")
        src = APP / "src/main/java/com/firangi/agent"
        otp = (src / "core/notifications/OtpWindow.kt").read_text()
        self.assertLess(otp.index("if (packageName != expected) return"), otp.index("text()?.let(::findOtp)"))
        for fragment in ("60_000L", "expectedPackage = null", "SystemClock.elapsedRealtime()"):
            self.assertIn(fragment, otp)
        capture = (src / "core/capture/ProjectionService.kt").read_text()
        for fragment in ("ServiceCompat.startForeground", "FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION", "registerCallback", "onCapturedContentResize", "ACTION_PAUSE", "ACTION_STOP", "VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, null", "START_NOT_STICKY"):
            self.assertIn(fragment, capture)
        overlay = (src / "overlay/OverlayService.kt").read_text()
        for fragment in ("TYPE_APPLICATION_OVERLAY", "setViewTreeLifecycleOwner", "setViewTreeSavedStateRegistryOwner", "onConfigurationChanged", "120_000L", "disposeComposition"):
            self.assertIn(fragment, overlay)
        dashboard = (src / "ui/permissions/PermissionDashboard.kt").read_text()
        for fragment in ("ACTION_ACCESSIBILITY_SETTINGS", "ACTION_NOTIFICATION_LISTENER_SETTINGS", "createScreenCaptureIntent", "ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS", "Lifecycle.Event.ON_STOP", "Permission badli"):
            self.assertIn(fragment, dashboard)

    def test_edge_avatar_preview_source_contract(self):
        root = APP / "src/main/java/com/firangi/agent/overlay"
        model = (root / "OverlayModel.kt").read_text()
        for name in ("SLEEPING", "LISTENING", "THINKING", "WORKING", "WAITING_OTP", "CONFIRM", "DONE", "ERROR"):
            self.assertIn(name, model)
        for feature in ("nearestSide", "clampY", "fromFraction", "fraction"):
            self.assertIn(feature, model)
        handle = (root / "EdgeHandleView.kt").read_text()
        for feature in ("ACTION_DOWN", "ACTION_MOVE", "ACTION_UP", "ACTION_CANCEL", "performClick", "firangi_genie_open", "firangi_genie_closed", "setTalking", "ACTION_LONG_CLICK", "ACTION_SCROLL_FORWARD"):
            self.assertIn(feature, handle)
        service = (root / "OverlayService.kt").read_text()
        for feature in ("manualWakePreview", "AvatarState.LISTENING", "nextPreview", "orientationKey", "${key}_side", "${key}_x", "${key}_y", "savePosition", "TalkingIndicator.subscribe", "120_000L", "glow.close()"):
            self.assertIn(feature, service)
        border = (root / "GlowBorder.kt").read_text()
        for feature in ("FLAG_NOT_TOUCHABLE", "FLAG_NOT_FOCUSABLE", "alpha = 0.3f", "LinearGradient", "ValueAnimator", "removeViewImmediate"):
            self.assertIn(feature, border)
        avatar = (root / "AvatarPreview.kt").read_text()
        self.assertIn("Demo only. Voice, OTP and assistant actions are not active.", avatar)
        self.assertNotIn("MediaRecorder", service + handle + border + avatar)

    def test_status_stop_feedback_and_capture_safety_source_contract(self):
        src = APP / "src/main/java/com/firangi/agent"
        overlay = src / "overlay"
        ui = (overlay / "AvatarPreview.kt").read_text()
        for part in ("previewStatus(state, language)", "LiveRegionMode.Polite", "Recognized text: voice not connected", "Response: no assistant connected", "EMERGENCY STOP", "Open app"):
            self.assertIn(part, ui)
        phrases = (overlay / "PreviewText.kt").read_text()
        for value in ("ENGLISH", "HINDI", "HINGLISH", "पूर्वावलोकन:"):
            self.assertIn(value, phrases)
        service = (overlay / "OverlayService.kt").read_text()
        for value in ("OverlaySafety.attach()", "OverlaySafety.mayShow()", "detachAfterVerifiedRemoval", "EmergencyStop.trigger", "addEmergencyStop", "FeedbackEvent.WAKE", "FeedbackEvent.DONE", "FeedbackEvent.CONFIRM", "FeedbackEvent.ERROR"):
            self.assertIn(value, service)
        safety = (overlay / "OverlaySafety.kt").read_text()
        for value in ("blockAndHide", "withTimeout(2_500)", "awaitFrame()", "withOverlayHidden", "finally { release(token) }"):
            self.assertIn(value, safety)
        capture = (src / "core/capture/ProjectionService.kt").read_text()
        self.assertLess(capture.index("OverlaySafety.blockAndHide"), capture.index("OverlaySafety.awaitHidden()"))
        self.assertLess(capture.index("OverlaySafety.awaitHidden()"), capture.index("getMediaProjection(Activity.RESULT_OK"))
        self.assertIn("teardownUncertain", capture)
        feedback = (overlay / "FeedbackPlayer.kt").read_text()
        for value in ("getBoolean(SOUND, false)", "getBoolean(HAPTIC, false)", "RINGER_MODE_NORMAL", "performHapticFeedback", "TONE_PROP_ACK", "TONE_PROP_BEEP2", "TONE_PROP_BEEP", "TONE_PROP_NACK"):
            self.assertIn(value, feedback)
        emergency = (src / "core/safety/EmergencyStop.kt").read_text()
        for value in ("OtpWindow.cancel()", "ProjectionService::class.java", "OverlayService::class.java"):
            self.assertIn(value, emergency)
        activity = (src / "MainActivity.kt").read_text()
        for value in ("KEYCODE_VOLUME_DOWN", "EmergencyStop.VOLUME_ENABLED", "EmergencyStop.trigger(this)", "super.dispatchKeyEvent(event)"):
            self.assertIn(value, activity)

    def test_mic_self_test_source_contract(self):
        src = APP / "src/main/java/com/firangi/agent"
        manifest = (APP / "src/main/AndroidManifest.xml").read_text()
        self.assertIn('android.permission.FOREGROUND_SERVICE_MICROPHONE', manifest)
        self.assertIn('android:name=".voice.MicSelfTestService" android:exported="false" android:foregroundServiceType="microphone"', manifest)
        service = (src / "voice/MicSelfTestService.kt").read_text()
        for part in ("START_NOT_STICKY", "ForegroundPresence.activityResumed", "RECORD_AUDIO", "POST_NOTIFICATIONS", "StopRegistry.global.register(epoch)", "READ_NON_BLOCKING", "10_000L", "PcmRingBuffer(4_000)", "frame.fill(0); ring.clear()", "local?.release()", "isClientSilenced", "ACTION_STOP"):
            self.assertIn(part, service)
        for forbidden in ("java.net", "okhttp", "FileOutputStream", "MediaRecorder("):
            self.assertNotIn(forbidden, service)
        settings = (src / "voice/WakeSettingsSection.kt").read_text()
        for part in ("No Hey Firangi model is installed", "AlertDialog", "Start 10-second local mic test", "Stop mic test", "saveWakeConfiguration"):
            self.assertIn(part, settings)
        self.assertIn("MicSelfTestService::class.java", (src / "core/safety/EmergencyStop.kt").read_text())

    def test_voice_tools_source_contract(self):
        src = APP / "src/main/java/com/firangi/agent"
        manifest = ET.parse(APP / "src/main/AndroidManifest.xml").getroot()
        permissions = {entry.get(ANDROID + "name") for entry in manifest.findall("uses-permission")}
        self.assertIn("com.android.alarm.permission.SET_ALARM", permissions)
        queries = {a.get(ANDROID + "name") for a in manifest.findall("queries/intent/action")}
        self.assertTrue({"android.intent.action.TTS_SERVICE", "android.speech.RecognitionService"}.issubset(queries))
        recognition = (src / "voice/OnDeviceSpeechPreview.kt").read_text()
        for part in ("isOnDeviceRecognitionAvailable", "createOnDeviceSpeechRecognizer", "RECORD_AUDIO", "ForegroundPresence.activityResumed", "register(expectedEpoch)", "EXTRA_PREFER_OFFLINE", "20_000", "recognizer?.cancel()", "recognizer?.destroy()"):
            self.assertIn(part, recognition)
        for forbidden in ("LocalCommands.parse", "okhttp", "java.net", "FileOutputStream",
                          "SessionClient", "ApiNetwork", "HttpURLConnection", "WebView", "createSpeechRecognizer("):
            self.assertNotIn(forbidden, recognition)
        self.assertIn("No backend fallback or automatic commands.", (src / "voice/VoiceToolsScreen.kt").read_text())
        speech = (src / "voice/SpeechPreview.kt").read_text()
        for part in ("isNetworkConnectionRequired", "register(expectedEpoch)", "options.sample.words", "engine?.stop()", "engine?.shutdown()", "15_000"):
            self.assertIn(part, speech)
        screen = (src / "voice/VoiceToolsScreen.kt").read_text()
        for part in ("AlertDialog", "ON_PAUSE", "recognition.cancel", "speech.stop", "Confirm action", "LocalCommands.parse(input)", "StopRegistry.global.snapshot() != pendingEpoch"):
            self.assertIn(part, screen)
        executor = (src / "voice/LocalCommandExecutor.kt").read_text()
        commands = (src / "voice/LocalCommands.kt").read_text()
        self.assertIn("EXTRA_SKIP_UI, false", executor)
        self.assertIn("minutes * 60", executor)
        self.assertIn("minutes !in 1..60", executor)
        self.assertIn("class LocalProposal private constructor", commands)
        self.assertIn('input = ""; status = ""; pending = null', screen)

    def test_manual_recognition_review_and_math_speech_source_contract(self):
        # Source wiring only: not a Compose, provider, race or device test.
        src = APP / "src/main/java/com/firangi/agent"
        recognition = (src / "voice/OnDeviceSpeechPreview.kt").read_text()
        voice = (src / "voice/VoiceToolsScreen.kt").read_text()
        math = (src / "ui/math/MathToolsScreen.kt").read_text()
        speech = (src / "ui/math/MathSpeech.kt").read_text()
        for part in ("safeRecognitionText(raw)", "raw.length > 300", "Character.isISOControl"):
            self.assertIn(part, recognition)
        for part in ("Review transcript as a command", "LocalCommands.parse(transcript)",
                     "StopRegistry.global.snapshot() != recognitionEpoch", "pendingEpoch = recognitionEpoch",
                     "Confirm action", "StopRegistry.global.snapshot() != pendingEpoch"):
            self.assertIn(part, voice)
        for part in ("Read answer aloud", "Read answer aloud?", "speechUiEpoch == epoch",
                     "spokenResult === confirmation", "speech.play(confirmation.answer", "liveRegion"):
            self.assertIn(part, math)
        for part in ("MathSpeechText.build", "register(expectedEpoch)", "isNetworkConnectionRequired",
                     "engine?.stop()", "engine?.shutdown()", "20_000"):
            self.assertIn(part, speech)

    def test_clear_is_available_during_profile_and_math_requests_source(self):
        # Source checks are not runtime/lifecycle or network-cancellation tests.
        src = APP / "src/main/java/com/firangi/agent"
        profile = (src / "ui/profile/ProfileScreen.kt").read_text()
        math = (src / "ui/math/MathToolsScreen.kt").read_text()
        for screen in (profile, math):
            self.assertIn("OutlinedButton(onClick = { clear() })", screen)
            self.assertIn("epoch == submittedAt", screen)
            self.assertIn("Lifecycle.State.RESUMED", screen)
        self.assertIn("request already sent may still complete", profile)
        self.assertIn("submitted request may still finish on the server", math)

    def test_auth_secrets_cleared_on_pause_source(self):
        # Source contract only; not an Android lifecycle or sign-in test.
        shell = (APP / "src/main/java/com/firangi/agent/ui/navigation/AppShell.kt").read_text()
        self.assertIn('Lifecycle.Event.ON_PAUSE) { password = ""; otp = "" }', shell)
        self.assertIn('onDispose { lifecycle.lifecycle.removeObserver(observer); password = ""; otp = "" }', shell)
        self.assertIn('Your password is sent again for confirmation.', shell)
        self.assertIn('Input("Password", password, { password = it }, password = true)', shell)

    def test_document_checklist_is_local_and_clears_on_pause_source(self):
        # Source contract only; no Compose lifecycle, file or privacy verification.
        src = APP / "src/main/java/com/firangi/agent"
        screen = (src / "ui/privacy/DocumentChecklistScreen.kt").read_text()
        checklist = (src / "ui/privacy/DocumentChecklist.kt").read_text()
        voice = (src / "voice/VoiceToolsScreen.kt").read_text()
        self.assertIn("DocumentChecklistSection()", voice)
        for fragment in ("Lifecycle.Event.ON_PAUSE", "DocumentChecklist()", "Clear reminder choices"):
            self.assertIn(fragment, screen)
        for fragment in ("does not inspect, redact, encrypt or share", "has not verified", "do not enter it here"):
            self.assertIn(fragment, checklist)
        for forbidden in ("ContentResolver", "ACTION_SEND", "Intent(", "openInputStream", "java.net", "okhttp"):
            self.assertNotIn(forbidden, screen + checklist)

    def test_owner_logout_and_math_screen_source_wiring(self):
        src = APP / "src/main/java/com/firangi/agent"
        transport = (src / "core/session/SessionClient.kt").read_text()
        self.assertIn('if (current.second == "owner") "/owner/logout" else "/auth/logout"', transport)
        self.assertIn('execute(path, JSONObject(), current.first)', transport)
        shell = (src / "ui/navigation/AppShell.kt").read_text()
        self.assertIn('if (role == "user") OutlinedButton', shell)
        self.assertIn('MathToolsScreen(client', shell)
        screen = (src / "ui/math/MathToolsScreen.kt").read_text()
        for fragment in ('client.protectedCall("/tools/math", body)', 'Lifecycle.Event.ON_PAUSE',
                         'epoch == submittedAt', 'not financial or tax advice', 'not a model',
                         'MathResultPresentation.parse', 'result.body.opt("approximate")', 'लगभग उत्तर', 'operation.labelHi'):
            self.assertIn(fragment, screen)
        self.assertNotIn('client.publicCall', screen)

    def test_profile_is_explicit_read_only_and_cleared_on_pause(self):
        src = APP / "src/main/java/com/firangi/agent"
        shell = (src / "ui/navigation/AppShell.kt").read_text()
        self.assertIn('if (role == "user") OutlinedButton(enabled = !busy, onClick = { page = Page.PROFILE })', shell)
        screen = (src / "ui/profile/ProfileScreen.kt").read_text()
        for fragment in ('client.protectedCall("/auth/profile")', 'Lifecycle.Event.ON_PAUSE',
                         'epoch == submittedAt', 'onSessionChanged()', 'ProfilePresentation.parse'):
            self.assertIn(fragment, screen)
        self.assertNotIn('client.publicCall', screen)
        self.assertNotIn('rememberSaveable', screen)
        presentation = (src / "ui/profile/ProfilePresentation.kt").read_text()
        self.assertIn('ProfileDetails(<redacted>)', presentation)

    def test_otp_ui_clears_only_unchanged_results(self):
        src = APP / "src/main/java/com/firangi/agent"
        window = (src / "core/notifications/OtpWindow.kt").read_text()
        ui = (src / "ui/permissions/PermissionDashboard.kt").read_text()
        self.assertIn('mutable.value === observed', window)
        self.assertIn('OtpWindow.cancelIfCurrent(observed)', ui)
        self.assertIn('observed is OtpState.Waiting || observed is OtpState.Found', ui)
        self.assertIn('Lifecycle.Event.ON_STOP', ui)

    def test_update_digest_is_disconnected_from_installation(self):
        src = APP / "src/main/java/com/firangi/agent"
        preview = (src / "core/security/UpdateDigestPreview.kt").read_text()
        self.assertIn("DexDigests.apkDigest(file)", preview)
        self.assertIn("independently authenticated", preview)
        self.assertIn("neither downloads nor authorizes installation", preview)
        for forbidden in ("PackageInstaller", "ACTION_INSTALL_PACKAGE", "DownloadManager", "URL("):
            self.assertNotIn(forbidden, preview)

    def test_selected_secret_filename_ignores_are_present(self):
        root_ignore = (ROOT / ".gitignore").read_text().splitlines()
        docker_ignore = (ROOT / "backend-api/.dockerignore").read_text().splitlines()
        for pattern in ("*.p12", "*.pfx", "*.p8", "*.key", "*.keystore", "*.jks"):
            self.assertIn(pattern, root_ignore)
            self.assertIn(pattern, docker_ignore)

    def test_plan_and_settings_are_explicitly_non_transactional(self):
        src = APP / "src/main/java/com/firangi/agent"
        shell = (src / "ui/navigation/AppShell.kt").read_text()
        preview = (src / "ui/plans/PlanPreviewScreen.kt").read_text()
        self.assertIn("PlanPreviewScreen", shell)
        self.assertIn("Page.SETTINGS", shell)
        self.assertIn('owner = true; password = ""; otp = ""', shell)
        self.assertIn("Owner controls, purchase ledger and approvals are not available", shell)
        self.assertIn("not for sale", preview)
        self.assertIn("Do not send payment or enter an activation code", preview)
        self.assertIn("Language: English (change)", preview)
        self.assertIn("modifier = Modifier.semantics { heading() }", preview)
        self.assertIn('client.protectedCall("/plans")', preview)
        self.assertIn('?.role == "user"', shell)
        self.assertIn("Purchasing, activation and quota enforcement are not available", preview)
        for dangerous in ("publicCall", "OutlinedTextField", "Intent("):
            self.assertNotIn(dangerous, preview)

    def test_otp_state_redacts_repr_and_extractor_stays_local(self):
        src = APP / "src/main/java/com/firangi/agent/core/notifications"
        state = (src / "OtpWindow.kt").read_text()
        extractor = (src / "OtpExtractor.kt").read_text()
        listener = (src / "OtpNotificationListener.kt").read_text()
        self.assertIn('Found(code=<redacted>)', state)
        self.assertIn('value.take(2048)', extractor)
        self.assertNotIn('android.', extractor)
        self.assertIn('OtpWindow.accept(sbn.packageName)', listener)
        self.assertNotIn('getActiveNotifications', listener)

    def test_synthetic_automation_does_not_enable_live_accessibility(self):
        src = APP / "src/main/java/com/firangi/agent"
        service = (src / "core/accessibility/FirangiAccessibilityService.kt").read_text()
        self.assertIn("override fun onAccessibilityEvent(event: AccessibilityEvent?) = Unit", service)
        config = ET.parse(APP / "src/main/res/xml/accessibility_service_config.xml").getroot()
        self.assertEqual(config.get(ANDROID + "canRetrieveWindowContent"), "false")
        self.assertEqual(config.get(ANDROID + "canPerformGestures"), "false")
        preview = src / "automation"
        combined = "\n".join(path.read_text() for path in preview.glob("*.kt"))
        for forbidden in ("android.accessibilityservice", "android.view.accessibility", "dispatchGesture(", "performAction(", "rootInActiveWindow", "getInstalledPackages(", "getLaunchIntentForPackage("):
            self.assertNotIn(forbidden, combined)
        self.assertIn("fun execute(review: ActionReview): Boolean = false", combined)
        self.assertIn("No challenge content, OCR, network, fill or submit", combined)
        screen = (src / "voice/VoiceToolsScreen.kt").read_text()
        self.assertIn("complete any CAPTCHA yourself", screen)

    def test_local_apk_evidence_digest_matches_documented_format(self):
        with tempfile.TemporaryDirectory() as directory:
            apk = Path(directory) / "fixture.apk"
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("classes2.dex", b"two")
                archive.writestr("classes.dex", b"one")
            script = ROOT / "android-app/tools/apk_evidence.py"
            output = subprocess.check_output([sys.executable, str(script), str(apk)], text=True)
            result = json.loads(output)
            aggregate = hashlib.sha256()
            for name, data in (("classes.dex", b"one"), ("classes2.dex", b"two")):
                aggregate.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
            self.assertEqual(result["dex_sha256"], aggregate.hexdigest())
            self.assertEqual(result["apk_sha256"], hashlib.sha256(apk.read_bytes()).hexdigest())
            self.assertEqual(result["dex_count"], 2)
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("classes1.dex", b"invalid")
            self.assertNotEqual(subprocess.run([sys.executable, str(script), str(apk)], capture_output=True).returncode, 0)

    @unittest.skipUnless(shutil.which("g++"), "host C++ compiler unavailable")
    def test_native_jni_scaffold_compiles_and_returns_public_constants(self):
        cpp = APP / "src/main/cpp"
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            (tmp / "jni.h").write_text('''#pragma once
#define JNIEXPORT
#define JNICALL
using jint = int;
using jstring = const char*;
using jobject = void*;
struct JNIEnv {
    jstring NewStringUTF(const char* value) { return value; }
    const char* GetStringUTFChars(jstring value, void*) { return value; }
    void ReleaseStringUTFChars(jstring, const char*) {}
};
''')
            (tmp / "test.cpp").write_text('''#include <cassert>
#include <cstring>
#include "firangi_guard.cpp"
int main() {
    JNIEnv env;
    assert(Java_com_firangi_agent_core_security_NativeGuard_nativeConfigurationVersion(&env, nullptr) == 1);
    assert(std::strcmp(Java_com_firangi_agent_core_security_NativeGuard_nativePublicLabel(&env, nullptr), "firangi-native-v1") == 0);
    const char* signer = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    const char* other = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
    assert((Java_com_firangi_agent_core_security_NativeGuard_nativeInspect(&env, nullptr, signer, other) & 1) != 0);
    assert((Java_com_firangi_agent_core_security_NativeGuard_nativeInspect(&env, nullptr, signer, signer) & 1) == 0);
}
''')
            executable = tmp / "native-test"
            subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-I", str(tmp), "-I", str(cpp), str(tmp / "test.cpp"), "-o", str(executable)], check=True)
            subprocess.run([str(executable)], check=True)


if __name__ == "__main__":
    unittest.main()
