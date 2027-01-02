package com.firangi.agent.ui.sharing

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence

/** Explicit request only; the system owns any download already submitted. */
@Composable
fun DownloadSection() {
    val context = LocalContext.current
    DownloadSectionContent { AndroidDownload.enqueue(context, it) != null }
}

@Composable
internal fun DownloadSectionContent(enqueue: (DownloadSpec) -> Boolean) {
    val lifecycle = LocalLifecycleOwner.current
    var url by remember { mutableStateOf("") }
    var filename by remember { mutableStateOf("") }
    var pending by remember { mutableStateOf<DownloadSpec?>(null) }
    var epoch by remember { mutableLongStateOf(-1L) }
    var status by remember { mutableStateOf("") }
    fun clear() { url = ""; filename = ""; pending = null; status = "" }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) clear() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); clear() }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Download a file", style = MaterialTheme.typography.titleMedium)
        Text("Android 10 or newer. Enter an HTTPS link without a query, password or fragment and choose a filename. Android Download Manager receives the link, may follow redirects (including to insecure connections) and saves to the shared Downloads folder. Firangi does not verify the source, file size, contents or integrity. Do not download or install files you do not trust.")
        Text("A download already requested may continue after leaving Firangi or pressing Stop. Use Android Downloads to monitor or cancel it. Your keyboard may process what you type.")
        OutlinedTextField(url, { if (it.length <= 2048) { url = it; pending = null; status = "" } },
            label = { Text("HTTPS download link") }, singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), modifier = Modifier.fillMaxWidth())
        OutlinedTextField(filename, { if (it.length <= 80) { filename = it; pending = null; status = "" } },
            label = { Text("Download filename") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        Button(onClick = {
            pending = DownloadSpec.parse(url, filename)
            epoch = StopRegistry.global.snapshot()
            status = if (pending == null) "Use a valid HTTPS link without query or fragment and a simple filename." else ""
        }) { Text("Review download") }
        OutlinedButton(onClick = { clear() }) { Text("Clear download form") }
        if (status.isNotEmpty()) Text(status)
    }
    pending?.let { spec ->
        AlertDialog(onDismissRequest = { pending = null }, title = { Text("Request download?") },
            text = { Column(Modifier.heightIn(max = 240.dp).verticalScroll(rememberScrollState())) {
                Text("Host: ${spec.host}")
                Text("Filename: ${spec.filename}")
                Text("Link: ${spec.url}")
                Text("Android controls redirects and the transfer. DNS and redirect destinations are not checked by Firangi. The file may be unsafe. Existing filenames may cause the download to fail. Continue?")
            } },
            dismissButton = { TextButton(onClick = { pending = null }) { Text("Cancel") } },
            confirmButton = { TextButton(onClick = {
                pending = null
                val allowed = ForegroundPresence.activityResumed &&
                    lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) &&
                    StopRegistry.global.snapshot() == epoch && DownloadSpec.parse(url, filename) == spec
                url = ""; filename = ""
                status = if (!allowed) "Download cancelled; review it again."
                         else if (enqueue(spec)) "Download requested. Check Android Downloads for progress or failure."
                         else "Download could not be requested. No retry was started."
            }) { Text("Request download") } },
        )
    }
}
