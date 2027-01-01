package com.firangi.agent.ui.sharing

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence

/** User selects a single document; Firangi does not read, persist or upload it. */
@Composable
fun FileShareSection() {
    val context = LocalContext.current
    var callback by remember { mutableStateOf<((Uri?) -> Unit)?>(null) }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        callback?.invoke(uri)
        callback = null
    }
    DisposableEffect(Unit) { onDispose { callback = null } }
    FileShareSectionContent(
        pick = { result ->
            callback = result
            try { picker.launch(arrayOf("*/*")) } catch (_: RuntimeException) { callback = null; result(null) }
        },
        canRead = { FileShare.canRead(context, it) },
        openChooser = { uri -> context.startActivity(FileShare.chooser(uri)) },
    )
}

/** Injection points allow synthetic UI tests, not a provider or recipient verification. */
@Composable
internal fun FileShareSectionContent(
    pick: (((Uri?) -> Unit) -> Unit),
    canRead: (Uri) -> Boolean,
    openChooser: (Uri) -> Unit,
) {
    val lifecycle = LocalLifecycleOwner.current
    var uri by remember { mutableStateOf<Uri?>(null) }
    var awaiting by remember { mutableStateOf(false) }
    var epoch by remember { mutableLongStateOf(-1L) }
    var pickGeneration by remember { mutableLongStateOf(0L) }
    var confirm by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) {
                uri = null; confirm = false
                // An external document picker pauses us before returning its result.
                if (!awaiting) status = ""
            }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose {
            lifecycle.lifecycle.removeObserver(observer)
            uri = null; awaiting = false; confirm = false; status = ""; pickGeneration++
        }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Share one file", style = MaterialTheme.typography.titleMedium)
        Text("Choose a file in Android, then confirm before opening the system share sheet. Choose the receiving app there and independently verify the recipient in that app. Firangi does not inspect, redact, encrypt or verify the file or recipient. The receiving app may keep a copy; access cannot be recalled after sharing.")
        OutlinedButton(enabled = !awaiting, onClick = {
            uri = null; confirm = false; status = ""; epoch = StopRegistry.global.snapshot(); awaiting = true
            val expected = epoch
            val generation = ++pickGeneration
            try {
                pick { selected ->
                    if (awaiting && epoch == expected && pickGeneration == generation) {
                        awaiting = false
                        uri = if (selected != null && StopRegistry.global.snapshot() == expected && canRead(selected)) selected else null
                        status = if (uri != null) "One file selected. Review it in the picker; Firangi does not inspect its contents."
                                 else "No readable file selected, or selection expired."
                    }
                }
            } catch (_: RuntimeException) { awaiting = false; status = "File picker unavailable." }
        }) { Text("Choose file") }
        if (uri != null) {
            Button(onClick = { confirm = true }) { Text("Review file share") }
            OutlinedButton(onClick = { uri = null; confirm = false; status = "Selection cleared." }) { Text("Clear selected file") }
        }
        if (status.isNotEmpty()) Text(status)
    }
    if (confirm) AlertDialog(
        onDismissRequest = { confirm = false },
        title = { Text("Open share sheet?") },
        text = { Text("The chosen app can read the file and may keep or transmit a copy. Choose the app yourself and verify the recipient there. Firangi cannot check the recipient or undo a share. Continue?") },
        dismissButton = { TextButton(onClick = { confirm = false }) { Text("Cancel") } },
        confirmButton = { TextButton(onClick = {
            confirm = false
            val selected = uri
            uri = null // single-use handoff; no automatic retries
            status = if (selected == null || !ForegroundPresence.activityResumed ||
                !lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) ||
                StopRegistry.global.snapshot() != epoch || !canRead(selected)) {
                "Selection expired or permission is unavailable. Choose the file again."
            } else try {
                openChooser(selected)
                "Share sheet requested. Delivery is not verified."
            } catch (_: RuntimeException) {
                "Could not open the share sheet. Choose the file again."
            }
        }) { Text("Open share sheet") } },
    )
}
