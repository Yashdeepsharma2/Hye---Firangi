package com.firangi.agent.voice

import android.content.Intent
import android.os.Build
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.core.storage.SecureStore
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import kotlin.math.roundToInt

@Composable
fun WakeSettingsSection(store: SecureStore, micGranted: Boolean, notificationsGranted: Boolean) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val testStatus by MicTestStatus.state.collectAsState()
    var config by remember { mutableStateOf<WakeConfig?>(null) }
    var message by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var showTestConsent by remember { mutableStateOf(false) }
    LaunchedEffect(store) {
        try { config = store.wakeConfiguration() }
        catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { message = "Wake settings unavailable; secure storage could not be read." }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Wake settings (not active)", style = MaterialTheme.typography.titleMedium)
        Text("No Hey Firangi model is installed. These saved preferences do not enable wake detection or change this microphone test.")
        config?.let { current ->
            Text("Future sensitivity: ${(current.sensitivity * 100).roundToInt()}%")
            Slider(value = current.sensitivity, onValueChange = { config = current.copy(sensitivity = it) }, enabled = !busy)
            TextButton(enabled = !busy, onClick = {
                val next = when (current.variant) { "hey" -> "hye"; "hye" -> "hi"; "hi" -> "hai"; "hai" -> "aye"; else -> "hey" }
                config = current.copy(variant = next)
            }) { Text("Planned pronunciation: ${current.variant} Firangi (tap to change)") }
            Text("Future debounce: ${current.debounceMs} ms")
            Slider(value = current.debounceMs.toFloat(), onValueChange = { config = current.copy(debounceMs = it.roundToInt()) },
                valueRange = 200f..1500f, enabled = !busy)
            Text("Future cooldown: ${current.cooldownMs / 1000} seconds")
            Slider(value = current.cooldownMs / 1000f, onValueChange = { config = current.copy(cooldownMs = it.roundToInt() * 1000) },
                valueRange = 1f..30f, steps = 28, enabled = !busy)
            OutlinedButton(enabled = !busy, onClick = {
                val value = config ?: return@OutlinedButton
                busy = true
                scope.launch {
                    try { store.saveWakeConfiguration(value); message = "Preferences saved; keyword detection is still unavailable." }
                    catch (cancelled: CancellationException) { throw cancelled }
                    catch (_: Exception) { message = "Wake settings could not be saved." }
                    finally { busy = false }
                }
            }) { Text("Save wake preferences") }
        }
        if (message.isNotEmpty()) Text(message)
        Text("Mic self-test: $testStatus")
        Button(enabled = !busy && micGranted && notificationsGranted && Build.VERSION.SDK_INT >= 29,
            onClick = { showTestConsent = true }) { Text("Start 10-second local mic test") }
        OutlinedButton(onClick = { context.stopService(Intent(context, MicSelfTestService::class.java)) }) { Text("Stop mic test") }
        Text("Requires Android 10+, microphone and notifications. No wake word, recording file, transcription or upload is produced.")
    }
    if (showTestConsent) AlertDialog(onDismissRequest = { showTestConsent = false }, title = { Text("Microphone self-test") },
        text = { Text("Firangi will access the microphone for up to 10 seconds, including if you briefly leave the app. A short audio buffer is kept in memory and cleared after the test; no audio is saved or sent. Sound-energy detection is experimental and does not recognize speech. Interruptions may not always be detectable. Stop from the notification or dashboard.") },
        dismissButton = { TextButton(onClick = { showTestConsent = false }) { Text("Cancel") } },
        confirmButton = { TextButton(onClick = {
            showTestConsent = false
            if (!ForegroundPresence.activityResumed || !micGranted || !notificationsGranted || Build.VERSION.SDK_INT < 29) {
                message = "Test needs a visible app and granted permissions."
            } else try {
                val intent = Intent(context, MicSelfTestService::class.java).setAction(MicSelfTestService.ACTION_START)
                    .putExtra(MicSelfTestService.EXTRA_STOP_EPOCH, StopRegistry.global.snapshot())
                ContextCompat.startForegroundService(context, intent)
            } catch (_: RuntimeException) { message = "Could not start the microphone test." }
        }) { Text("Start test") } })
}
