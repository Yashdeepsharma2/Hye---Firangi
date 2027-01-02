package com.firangi.agent.ui.sharing

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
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

/** Explicit external-viewer handoff, not an in-app PDF parser or translator. */
@Composable
fun PdfViewSection() {
    val context = LocalContext.current
    var callback by remember { mutableStateOf<((Uri?) -> Unit)?>(null) }
    val picker = rememberLauncherForActivityResult(OpenPdfDocument()) { uri ->
        callback?.invoke(uri)
        callback = null
    }
    DisposableEffect(Unit) { onDispose { callback = null } }
    PdfViewSectionContent(
        pick = { result ->
            callback = result
            try { picker.launch(Unit) } catch (_: RuntimeException) { callback = null; result(null) }
        },
        canRead = { FileShare.canRead(context, it) },
        openChooser = { context.startActivity(PdfView.chooser(it)) },
    )
}

/** Injection points enable synthetic tests; they do not validate actual providers. */
@Composable
internal fun PdfViewSectionContent(
    pick: (((Uri?) -> Unit) -> Unit),
    canRead: (Uri) -> Boolean,
    openChooser: (Uri) -> Unit,
) {
    val lifecycle = LocalLifecycleOwner.current
    var selected by remember { mutableStateOf<Uri?>(null) }
    var awaiting by remember { mutableStateOf(false) }
    var epoch by remember { mutableLongStateOf(-1L) }
    var generation by remember { mutableLongStateOf(0L) }
    var confirm by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) {
                selected = null; confirm = false
                // Picker itself pauses the activity before delivering a selection.
                if (!awaiting) status = ""
            }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose {
            lifecycle.lifecycle.removeObserver(observer)
            selected = null; awaiting = false; confirm = false; status = ""; generation++
        }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Open a PDF in another app", style = MaterialTheme.typography.titleMedium)
        Text("Choose one document, then confirm before Android opens a viewer chooser. Firangi does not read, inspect, translate or verify the file. The chosen viewer can read it and may save or upload a copy. Choose a viewer you trust; Android's file filter does not prove the contents are safe or are a PDF. The document provider may use the network.")
        OutlinedButton(enabled = !awaiting, onClick = {
            selected = null; confirm = false; status = ""; epoch = StopRegistry.global.snapshot(); awaiting = true
            val expected = epoch
            val current = ++generation
            try {
                pick { uri ->
                    if (awaiting && epoch == expected && generation == current) {
                        awaiting = false
                        selected = if (uri != null && StopRegistry.global.snapshot() == expected && canRead(uri)) uri else null
                        status = if (selected != null) "One document selected. Firangi has not inspected its contents."
                                 else "No readable document selected, or selection expired."
                    }
                }
            } catch (_: RuntimeException) { awaiting = false; status = "Document picker unavailable." }
        }) { Text("Choose PDF") }
        if (selected != null) {
            Button(onClick = { confirm = true }) { Text("Review PDF viewer") }
            OutlinedButton(onClick = { selected = null; confirm = false; status = "Selection cleared." }) { Text("Clear PDF selection") }
        }
        if (status.isNotEmpty()) Text(status)
    }
    if (confirm) AlertDialog(
        onDismissRequest = { confirm = false },
        title = { Text("Open this document in another app?") },
        text = { Text("The viewer you choose can read this document and may retain or transmit it. Firangi cannot verify the viewer or take back copies. Continue?") },
        dismissButton = { TextButton(onClick = { confirm = false }) { Text("Cancel") } },
        confirmButton = { TextButton(onClick = {
            confirm = false
            val uri = selected
            selected = null // One handoff only; never replay an uncertain result.
            if (uri == null || !ForegroundPresence.activityResumed ||
                !lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) ||
                StopRegistry.global.snapshot() != epoch || !canRead(uri)) {
                status = "Selection expired or unavailable. Choose the document again."
            } else {
                status = try {
                    openChooser(uri)
                    "Viewer chooser requested. Opening and viewer behavior are not confirmed."
                } catch (_: RuntimeException) { "Viewer chooser unavailable. No automatic retry was made." }
            }
        }) { Text("Open viewer chooser") } },
    )
}
