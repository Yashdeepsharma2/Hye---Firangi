package com.firangi.agent.ui.sharing

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence

@Composable
fun TextShareSection() {
    val context = LocalContext.current
    TextShareSectionContent { context.startActivity(TextShare.chooser(it)) }
}

/** User-confirmed text handoff; never auto-fills fields, chooses a recipient or submits a form. */
@Composable
internal fun TextShareSectionContent(openChooser: (TextShareSpec) -> Unit) {
    val lifecycle = LocalLifecycleOwner.current
    var input by remember { mutableStateOf("") }
    var pending by remember { mutableStateOf<TextShareSpec?>(null) }
    var epoch by remember { mutableLongStateOf(-1L) }
    var status by remember { mutableStateOf("") }
    fun clear() { input = ""; pending = null; status = "" }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) clear() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); clear() }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Send text to another app", style = MaterialTheme.typography.titleMedium)
        Text("Enter text and review it before Android's share sheet opens. You choose the receiving app and any recipient there; that app can keep or send a copy. This does not automatically type, submit, or verify delivery. Do not enter passwords, OTPs or other secrets. Your keyboard and Android may process the text.")
        OutlinedTextField(value = input, onValueChange = { if (it.length <= 2000) { input = it; pending = null; status = "" } },
            label = { Text("Text to share") }, modifier = Modifier.fillMaxWidth(), minLines = 2, maxLines = 5)
        Button(onClick = {
            pending = TextShareSpec.parse(input)
            epoch = StopRegistry.global.snapshot()
            status = if (pending == null) "Enter non-empty text without unsupported controls (up to 2000 UTF-16 units)." else ""
        }) { Text("Review text share") }
        OutlinedButton(onClick = { clear() }) { Text("Clear text") }
        if (status.isNotEmpty()) Text(status)
    }
    pending?.let { spec ->
        AlertDialog(onDismissRequest = { pending = null }, title = { Text("Share this text?") },
            text = { Column(Modifier.heightIn(max = 220.dp).verticalScroll(rememberScrollState())) {
                Text("Review the complete text below. The app you choose can keep or transmit it; Firangi cannot recall copies or verify the recipient.")
                Text(spec.text)
            } },
            dismissButton = { TextButton(onClick = { pending = null }) { Text("Cancel") } },
            confirmButton = { TextButton(onClick = {
                pending = null
                val allowed = ForegroundPresence.activityResumed &&
                    lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) &&
                    StopRegistry.global.snapshot() == epoch && TextShareSpec.parse(input)?.text == spec.text
                input = ""
                status = if (!allowed) "Text share cancelled; review it again."
                else try { openChooser(spec); "Share sheet requested. Delivery is not verified." }
                     catch (_: RuntimeException) { "Share sheet unavailable. No automatic retry was made." }
            }) { Text("Open text share sheet") } },
        )
    }
}
