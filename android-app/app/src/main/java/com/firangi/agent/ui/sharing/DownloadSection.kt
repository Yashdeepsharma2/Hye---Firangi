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
import androidx.compose.runtime.rememberCoroutineScope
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
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Explicit request only; Android owns any transfer already submitted. */
@Composable
fun DownloadSection() {
    val context = LocalContext.current
    DownloadSectionContent(
        enqueue = { AndroidDownload.enqueue(context, it) },
        getStatus = { AndroidDownloadControls.status(context, it) },
        remove = { AndroidDownloadControls.remove(context, it) },
    )
}

@Composable
internal fun DownloadSectionContent(
    enqueue: (DownloadSpec) -> Long?,
    getStatus: (Long) -> DownloadState?,
    remove: (Long) -> Boolean,
) {
    val lifecycle = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    var url by remember { mutableStateOf("") }
    var filename by remember { mutableStateOf("") }
    var pending by remember { mutableStateOf<DownloadSpec?>(null) }
    var epoch by remember { mutableLongStateOf(-1L) }
    var downloadId by remember { mutableStateOf<Long?>(null) }
    var removePending by remember { mutableStateOf<Long?>(null) }
    var removeEpoch by remember { mutableLongStateOf(-1L) }
    var generation by remember { mutableLongStateOf(0L) }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    fun clearForm() { url = ""; filename = ""; pending = null; status = "" }
    fun clearOnLeave() {
        clearForm(); downloadId = null; removePending = null; busy = false; generation++
    }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) clearOnLeave() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); clearOnLeave() }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Download a file", style = MaterialTheme.typography.titleMedium)
        Text("Android 10 or newer. Enter an HTTPS link without a query, password or fragment and choose a filename. Android Download Manager receives the link, may follow redirects (including to insecure connections) and saves to the shared Downloads folder. Firangi does not verify the source, file size, contents or integrity. Do not download or install files you do not trust.")
        Text("An already requested download may continue after leaving Firangi or pressing Stop. While this screen remains open you can check or request removal of the latest download. The ID is not saved; later use Android Downloads. A removal can delete a finished file too and is not secure erasure. Your keyboard may process what you type.")
        OutlinedTextField(url, { if (it.length <= 2048) { url = it; pending = null; status = "" } },
            label = { Text("HTTPS download link") }, singleLine = true, enabled = !busy,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), modifier = Modifier.fillMaxWidth())
        OutlinedTextField(filename, { if (it.length <= 80) { filename = it; pending = null; status = "" } },
            label = { Text("Download filename") }, singleLine = true, enabled = !busy, modifier = Modifier.fillMaxWidth())
        Button(enabled = !busy && downloadId == null, onClick = {
            pending = DownloadSpec.parse(url, filename)
            epoch = StopRegistry.global.snapshot()
            status = if (pending == null) "Use a valid HTTPS link without query or fragment and a simple filename." else ""
        }) { Text("Review download") }
        OutlinedButton(enabled = !busy, onClick = { clearForm() }) { Text("Clear download form") }
        downloadId?.let { id ->
            OutlinedButton(enabled = !busy, onClick = {
                busy = true
                val current = generation
                scope.launch {
                    val result = withContext(Dispatchers.IO) { try { getStatus(id) } catch (_: RuntimeException) { null } }
                    if (generation == current && downloadId == id) {
                        busy = false
                        status = when (result) {
                            DownloadState.PENDING -> "Android reports this download is pending."
                            DownloadState.RUNNING -> "Android reports this download is running."
                            DownloadState.PAUSED -> "Android reports this download is paused."
                            DownloadState.COMPLETE -> "Android reports this download is complete; its contents are not verified."
                            DownloadState.FAILED -> "Android reports this download failed. No retry was started."
                            null -> "Download status unavailable. Check Android Downloads."
                        }
                    }
                }
            }) { Text("Check latest download") }
            OutlinedButton(enabled = !busy, onClick = {
                removePending = id; removeEpoch = StopRegistry.global.snapshot()
            }) { Text("Remove latest download") }
            OutlinedButton(enabled = !busy, onClick = {
                downloadId = null; generation++; status = "Control cleared. The download may continue in Android Downloads."
            }) { Text("Forget download control") }
        }
        if (busy) Text("Contacting Android Download Manager…")
        if (status.isNotEmpty()) Text(status)
    }
    pending?.let { spec ->
        AlertDialog(onDismissRequest = { pending = null }, title = { Text("Request download?") },
            text = { Column(Modifier.heightIn(max = 240.dp).verticalScroll(rememberScrollState())) {
                Text("Host: ${spec.host}"); Text("Filename: ${spec.filename}"); Text("Link: ${spec.url}")
                Text("Android controls redirects and the transfer. DNS and redirect destinations are not checked by Firangi. The file may be unsafe. Existing filenames may cause the download to fail. Continue?")
            } },
            dismissButton = { TextButton(onClick = { pending = null }) { Text("Cancel") } },
            confirmButton = { TextButton(onClick = {
                pending = null
                val allowed = ForegroundPresence.activityResumed &&
                    lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) &&
                    StopRegistry.global.snapshot() == epoch && DownloadSpec.parse(url, filename) == spec
                url = ""; filename = ""
                if (!allowed) status = "Download cancelled; review it again."
                else {
                    val expectedEpoch = epoch
                    val current = ++generation
                    busy = true; status = ""
                    scope.launch {
                        val id = withContext(Dispatchers.IO) {
                            if (!ForegroundPresence.activityResumed || StopRegistry.global.snapshot() != expectedEpoch) null
                            else try { enqueue(spec) } catch (_: RuntimeException) { null }
                        }
                        if (generation == current) {
                            busy = false
                            downloadId = id?.takeIf { it > 0 }
                            status = if (downloadId != null) "Download requested. Check Android Downloads for progress or failure."
                                     else "Request not confirmed. Check Android Downloads before trying again."
                        }
                    }
                }
            }) { Text("Request download") } },
        )
    }
    removePending?.let { id ->
        AlertDialog(onDismissRequest = { removePending = null }, title = { Text("Remove this download?") },
            text = { Text("Android will cancel the transfer and may delete its file, even if it has finished. This cannot be undone and does not guarantee secure erasure. Continue?") },
            dismissButton = { TextButton(onClick = { removePending = null }) { Text("Keep download") } },
            confirmButton = { TextButton(onClick = {
                removePending = null
                val allowed = downloadId == id && ForegroundPresence.activityResumed &&
                    lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) &&
                    StopRegistry.global.snapshot() == removeEpoch
                if (!allowed) status = "Removal cancelled; review it again."
                else {
                    val expectedEpoch = removeEpoch
                    downloadId = null // Never automatically replay an uncertain removal.
                    val current = ++generation
                    busy = true; status = ""
                    scope.launch {
                        val removed = withContext(Dispatchers.IO) {
                            if (!ForegroundPresence.activityResumed || StopRegistry.global.snapshot() != expectedEpoch) false
                            else try { remove(id) } catch (_: RuntimeException) { false }
                        }
                        if (generation == current) {
                            busy = false
                            status = if (removed) "Android reports the download was removed."
                                     else "Removal not confirmed. Check Android Downloads before trying again."
                        }
                    }
                }
            }) { Text("Remove download and file") } },
        )
    }
}
