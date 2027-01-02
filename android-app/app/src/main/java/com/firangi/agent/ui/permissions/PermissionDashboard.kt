package com.firangi.agent.ui.permissions

import android.Manifest
import android.app.Activity
import android.app.NotificationManager
import android.content.ActivityNotFoundException
import android.content.ComponentName
import android.content.Intent
import android.content.Context
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.PowerManager
import android.provider.Settings
import android.view.accessibility.AccessibilityManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.accessibility.FirangiAccessibilityService
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.voice.WakeSettingsSection
import com.firangi.agent.voice.MicSelfTestService
import com.firangi.agent.core.capture.ProjectionService
import com.firangi.agent.core.capture.ProjectionStatus
import com.firangi.agent.core.notifications.OtpState
import com.firangi.agent.core.notifications.OtpWindow
import com.firangi.agent.overlay.OverlayService
import com.firangi.agent.overlay.OverlaySafety
import com.firangi.agent.overlay.FeedbackPlayer
import com.firangi.agent.core.safety.EmergencyStop
import com.firangi.agent.overlay.OverlayStatus
import kotlinx.coroutines.delay

private data class PermissionSnapshot(val mic: Boolean, val notifications: Boolean, val overlay: Boolean,
                                      val accessibility: Boolean, val listener: Boolean, val batteryExempt: Boolean,
                                      val projectionChannel: Boolean, val microphoneChannel: Boolean)

@Composable
fun PermissionDashboard(secureStore: SecureStore, onBack: () -> Unit) {
    PermissionDashboardContent(secureStore, onBack, null)
}

/** Optional permission launcher is internal for deterministic UI tests only. */
@Composable
internal fun PermissionDashboardContent(secureStore: SecureStore, onBack: () -> Unit,
                                        permissionRequestOverride: ((String, (Boolean) -> Unit) -> Unit)?) {
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current
    var explanation by remember { mutableStateOf<String?>(null) }
    var error by remember { mutableStateOf("") }
    var warning by remember { mutableStateOf("") }
    var selectedPackage by remember { mutableStateOf("") }
    var previewSound by remember { mutableStateOf(FeedbackPlayer.soundEnabled(context)) }
    var previewHaptic by remember { mutableStateOf(FeedbackPlayer.hapticEnabled(context)) }
    var volumeStop by remember { mutableStateOf(context.getSharedPreferences(EmergencyStop.FILE, Context.MODE_PRIVATE).getBoolean(EmergencyStop.VOLUME_ENABLED, false)) }
    val otp by OtpWindow.state.collectAsState()
    val projection by ProjectionStatus.state.collectAsState()
    val overlay by OverlayStatus.state.collectAsState()

    fun readStatus(): PermissionSnapshot {
        val accessibility = context.getSystemService(AccessibilityManager::class.java)
            .getEnabledAccessibilityServiceList(android.accessibilityservice.AccessibilityServiceInfo.FEEDBACK_ALL_MASK)
            .any { it.resolveInfo.serviceInfo.let { service ->
                ComponentName(service.packageName, service.name) == ComponentName(context, FirangiAccessibilityService::class.java)
            } }
        return PermissionSnapshot(
            ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED,
            NotificationManagerCompat.from(context).areNotificationsEnabled() &&
                (Build.VERSION.SDK_INT < 33 || ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED),
            Settings.canDrawOverlays(context), accessibility,
            context.packageName in NotificationManagerCompat.getEnabledListenerPackages(context),
            context.getSystemService(PowerManager::class.java).isIgnoringBatteryOptimizations(context.packageName),
            FeatureChannels.available(context.getSystemService(NotificationManager::class.java), FeatureChannels.PROJECTION),
            FeatureChannels.available(context.getSystemService(NotificationManager::class.java), FeatureChannels.MICROPHONE))
    }
    var status by remember { mutableStateOf(readStatus()) }
    fun refresh() {
        val now = readStatus()
        val lost = listOfNotNull(
            if (status.mic && !now.mic) "microphone" else null,
            if (status.notifications && !now.notifications) "notifications" else null,
            if (status.overlay && !now.overlay) "overlay" else null,
            if (status.accessibility && !now.accessibility) "accessibility" else null,
            if (status.listener && !now.listener) "notification access" else null,
            if (status.projectionChannel && !now.projectionChannel) "screen-session channel" else null,
            if (status.microphoneChannel && !now.microphoneChannel) "microphone-test channel" else null)
        if (lost.isNotEmpty()) warning = "Permission badli ya revoke hui: ${lost.joinToString()}. Related feature ruk sakta hai."
        if (!now.overlay) context.stopService(Intent(context, OverlayService::class.java))
        if (!now.listener) OtpWindow.cancel()
        if (!now.notifications || !now.projectionChannel) context.stopService(Intent(context, ProjectionService::class.java))
        if (!now.notifications || !now.microphoneChannel || !now.mic) context.stopService(Intent(context, MicSelfTestService::class.java))
        status = now
    }
    fun permissionResult(granted: Boolean) {
        refresh()
        if (!granted) error = "Permission allow nahi hui. Agar request dobara na dikhe, App settings se permission badlein."
    }
    val request = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        permissionResult(granted)
    }
    fun requestPermission(permission: String) {
        if (permissionRequestOverride == null) request.launch(permission)
        else permissionRequestOverride(permission, ::permissionResult)
    }
    val projectionRequest = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        if (result.resultCode == Activity.RESULT_OK && result.data != null) {
            try {
                val command = Intent(context, ProjectionService::class.java).setAction(ProjectionService.ACTION_START)
                    .putExtra(ProjectionService.EXTRA_CODE, result.resultCode).putExtra(ProjectionService.EXTRA_RESULT, result.data)
                ContextCompat.startForegroundService(context, command)
            } catch (_: RuntimeException) { error = "Screen session start nahi hua. Dobara consent dein." }
        } else error = "Screen sharing consent nahi diya gaya."
    }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) refresh()
            if (event == Lifecycle.Event.ON_STOP) OtpWindow.cancel()
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); OtpWindow.cancel() }
    }
    LaunchedEffect(otp) {
        val observed = otp
        if (observed is OtpState.Waiting || observed is OtpState.Found) {
            delay(60_000)
            OtpWindow.cancelIfCurrent(observed)
        }
    }
    fun open(intent: Intent) {
        // Avoid our preview overlay covering Settings opened from this dashboard.
        context.stopService(Intent(context, OverlayService::class.java))
        try { context.startActivity(intent) } catch (_: ActivityNotFoundException) { error = "Settings nahi khul saki. Device Settings mein Firangi ko kholein." }
        catch (_: SecurityException) { error = "Settings nahi khul saki. Device Settings mein Firangi ko kholein." }
    }
    fun appSettings() = open(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${context.packageName}")))
    fun notificationChannelAvailable(): Boolean {
        return FeatureChannels.available(context.getSystemService(NotificationManager::class.java), FeatureChannels.PROJECTION)
    }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Permission dashboard", modifier = Modifier.semantics { heading() }, style = MaterialTheme.typography.headlineMedium)
        Text("Permissions optional hain. Sirf zaroorat par allow karein; app bina permission ke bhi chal sakti hai.")
        if (warning.isNotEmpty()) { Text(warning, color = MaterialTheme.colorScheme.error); TextButton(onClick = { warning = "" }) { Text("Dismiss warning") } }
        if (error.isNotEmpty()) { Text(error, color = MaterialTheme.colorScheme.error); TextButton(onClick = { error = "" }) { Text("Dismiss") } }
        PermissionCard("Microphone", status.mic, "Microphone optional hai. Aapki confirmation par local mic test ya system recognition preview chal sakta hai; wake listening abhi available nahi hai.", statusTag = "mic_permission_status", actionTag = "mic_setup") { explanation = "mic" }
        WakeSettingsSection(secureStore, status.mic, status.notifications)
        PermissionCard("Notifications", status.notifications, "Updates aur screen-session controls ke liye notifications chahiye. Individual channels bhi check karein.", statusTag = "notification_permission_status", actionTag = "notifications_setup") { explanation = "notifications" }
        Text("Screen-session channel: ${if (status.projectionChannel) "available or not created" else "blocked"}")
        Text("Microphone-test channel: ${if (status.microphoneChannel) "available or not created" else "blocked"}")
        PermissionCard("Display over other apps", status.overlay, "Floating avatar doosri apps ke upar dikhega aur screen par drag ho sakta hai. Tap sirf visual preview hai, voice start nahi hoti. Firangi ke speech sample ya calculator speech ke dauran mouth animation dikh sakti hai. Preview 2 minute mein band hota hai.", statusTag = "overlay_permission_status", actionTag = "overlay_setup") { explanation = "overlay" }
        Text("Overlay: $overlay")
        if (!OverlaySafety.mayShow()) Text("Floating avatar preview screen session ke dauran band rahega; notification ya neeche se stop karein.")
        Button(enabled = status.overlay && OverlaySafety.mayShow(), onClick = {
            try { context.startService(Intent(context, OverlayService::class.java)) }
            catch (_: RuntimeException) { error = "Overlay start nahi hua. App ko saamne rakhein aur phir koshish karein." }
        }) { Text("Start floating avatar preview") }
        OutlinedButton(onClick = { context.stopService(Intent(context, OverlayService::class.java)) }) { Text("Stop overlay") }
        Button(onClick = { EmergencyStop.trigger(context) }) { Text("EMERGENCY STOP") }
        Text("Stop preview, mic test, speech previews, projection aur OTP task band karne ki koshish karta hai. Wake listening/automation abhi implement nahi hain.")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Switch(checked = previewSound, onCheckedChange = { previewSound = it; FeedbackPlayer.setSoundEnabled(context, it) }, modifier = Modifier.testTag("preview_sound").semantics { contentDescription = "Preview sounds" })
            Text("Preview sounds (optional, default off)")
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Switch(checked = previewHaptic, onCheckedChange = { previewHaptic = it; FeedbackPlayer.setHapticEnabled(context, it) }, modifier = Modifier.testTag("preview_haptic").semantics { contentDescription = "Preview haptics" })
            Text("Preview haptics (optional, default off)")
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Switch(checked = volumeStop, onCheckedChange = {
                volumeStop = it
                context.getSharedPreferences(EmergencyStop.FILE, Context.MODE_PRIVATE).edit().putBoolean(EmergencyStop.VOLUME_ENABLED, it).apply()
            }, modifier = Modifier.testTag("volume_stop").semantics { contentDescription = "Foreground volume-down stop shortcut" })
            Text("Optional double volume-down stop: only while Firangi is focused; volume also changes.")
        }
        PermissionCard("Accessibility setup", status.accessibility, "Setup-only service: abhi screen content nahi padhti aur actions nahi karti.", actionTag = "accessibility_setup") { explanation = "accessibility" }
        PermissionCard("Notification access", status.listener, "System access se app notifications dekh sakti hai; neeche diya gaya task sirf aapke chune app ki nayi notification check karta hai.", actionTag = "listener_setup") { explanation = "listener" }
        OutlinedTextField(value = selectedPackage, onValueChange = { if (it.length <= 200) selectedPackage = it },
            label = { Text("Trusted app package (e.g. com.example.app)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        Text("Optional OTP task: sirf is screen ke saamne rehne par, maximum 60 seconds tak ek nayi matching notification dekhi jayegi. Result screen par alag se lagbhag 60 seconds reh sakta hai; auto-submit ya upload nahi hota. Package match sender ya login request ko verify nahi karta. Original app/site mein khud jaanch kar hi code use karein; kisi aur ko share na karein.")
        when (val task = otp) {
            OtpState.Idle -> Text("OTP task inactive")
            is OtpState.Waiting -> Text("Waiting for a new notification from ${task.packageName}")
            is OtpState.Found -> Text("Possible code: ${task.code}. Verify it yourself; clear it or leave the screen. It clears after about a minute while this screen is active.")
        }
        Button(enabled = status.listener && otp !is OtpState.Waiting, onClick = { explanation = "otp" }) { Text("Start one-time OTP task") }
        OutlinedButton(onClick = { OtpWindow.cancel() }) { Text("Stop / clear OTP") }
        Text("Screen consent session", style = MaterialTheme.typography.titleMedium)
        Text("Android consent har session ke liye zaroori hai. Abhi screen frames collect, save ya send nahi hote. Status: $projection")
        Button(onClick = { explanation = "projection" }, modifier = Modifier.testTag("projection_setup")) { Text("Request screen consent") }
        OutlinedButton(onClick = { context.stopService(Intent(context, ProjectionService::class.java)) }) { Text("Stop screen session") }
        Text("Battery optimization: ${if (status.batteryExempt) "unrestricted" else "optimized"}. Exemption optional hai; OEM background restrictions alag ho sakte hain.")
        OutlinedButton(onClick = { explanation = "battery" }, modifier = Modifier.testTag("battery_setup")) { Text("Battery settings") }
        Text("Future optional permissions", style = MaterialTheme.typography.titleMedium)
        Text("Contacts, calls, camera, photos/files, calendar aur SMS features abhi implement nahi hain; inke permissions abhi request nahi hote. Jahan mumkin ho system picker/dialer use hoga.")
        OutlinedButton(onClick = { appSettings() }) { Text("App settings") }
        TextButton(onClick = onBack) { Text("Back") }
    }
    explanation?.let { kind ->
        val rationale = when (kind) {
            "mic" -> "Microphone optional hai. Aap mana kar sakte hain; explicit confirmation se 10-second mic test ya alag system recognition preview shuru ho sakta hai."
            "notifications" -> "Updates aur visible screen-session controls ke liye notifications chahiye. Aap mana kar sakte hain."
            "overlay" -> "Overlay future floating controls ko doosri apps ke upar dikhane dega. Settings mein khud allow ya deny karein."
            "accessibility" -> "Android accessibility access bahut sensitive hai. Filhaal service kuch read ya automate nahi karti. Sirf aap Settings se enable kar sakte hain."
            "listener" -> "Notification access se system app ko private messages aur OTPs tak pahunch de sakta hai. Firangi sirf explicit one-time task mein chune package ki nayi notification padhta hai; koi upload ya history nahi. Kabhi bhi Settings se revoke karein."
            "otp" -> "Ek minute ke liye sirf aapke diye package ki nayi notification mein possible OTP dhoondha jayega. Package match sender ya login request verify nahi karta; original app/site mein khud jaanch karein. Code auto-submit nahi hoga. Screen chhodne par task band hoga."
            "projection" -> "Screen content sensitive ho sakta hai. Android se har baar consent maanga jayega. Is experimental session mein koi frame read, save ya send nahi hota; notification se pause/stop karein."
            else -> "Battery optimization settings optional hain; badalne se battery zyada kharch ho sakti hai. Koi exemption automatic nahi di jayegi."
        }
        AlertDialog(onDismissRequest = { explanation = null }, title = { Text("Pehle samjhein") }, text = { Text(rationale) },
            dismissButton = { TextButton(onClick = { explanation = null }) { Text("Not now") } },
            confirmButton = { TextButton(onClick = {
                explanation = null
                when (kind) {
                    "mic" -> if (status.mic) appSettings() else requestPermission(Manifest.permission.RECORD_AUDIO)
                    "notifications" -> if (Build.VERSION.SDK_INT >= 33 && !status.notifications &&
                        ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                        requestPermission(Manifest.permission.POST_NOTIFICATIONS) else appSettings()
                    "overlay" -> {
                        context.stopService(Intent(context, OverlayService::class.java))
                        if (!openOverlaySettings(context) { context.startActivity(it) }) {
                            error = "Settings nahi khul saki. Device Settings mein Firangi ko kholein."
                        }
                    }
                    "accessibility" -> open(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                    "listener" -> open(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
                    "otp" -> try { if (!status.listener) throw IllegalStateException("Not enabled"); OtpWindow.begin(selectedPackage.trim()) }
                             catch (_: Exception) { error = "Pehle valid trusted package aur notification access dein." }
                    "projection" -> if (!status.notifications || !notificationChannelAvailable()) {
                        error = "Screen session se pehle app notifications aur screen-session channel enable karein."
                    } else try {
                        context.stopService(Intent(context, OverlayService::class.java))
                        val manager = context.getSystemService(MediaProjectionManager::class.java)
                        projectionRequest.launch(manager.createScreenCaptureIntent())
                    } catch (_: RuntimeException) { error = "Screen consent dialog available nahi hai." }
                    "battery" -> open(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
                }
            }) { Text(if (kind in setOf("otp", "projection")) "Continue" else "Open / continue") } })
    }
}

@Composable
private fun PermissionCard(title: String, granted: Boolean, description: String, statusTag: String = "", actionTag: String = "", onClick: () -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            Text(if (granted) "Allowed" else "Not allowed", modifier = Modifier.testTag(statusTag))
            Text(description)
            OutlinedButton(onClick = onClick, modifier = Modifier.testTag(actionTag).semantics {
                contentDescription = "$title permission: ${if (granted) "manage" else "set up"}"
            }) { Text(if (granted) "Manage" else "Set up") }
        }
    }
}
