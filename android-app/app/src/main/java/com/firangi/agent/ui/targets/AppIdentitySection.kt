package com.firangi.agent.ui.targets

import android.os.Handler
import android.os.Looper
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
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
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.safety.StopRegistry
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.util.concurrent.atomic.AtomicBoolean

/** Read-only, user-directed local snapshot; does not inspect another app's UI or authorize actions. */
@Composable
fun AppIdentitySection() {
    val context = LocalContext.current.applicationContext
    AppIdentitySectionContent { packageName -> AppIdentityVerifier.snapshot(context, packageName) }
}

@Composable
internal fun AppIdentitySectionContent(snapshot: (String) -> AppIdentity?) {
    val lifecycle = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()
    val handler = remember { Handler(Looper.getMainLooper()) }
    var input by remember { mutableStateOf("") }
    var baseline by remember { mutableStateOf<AppIdentity?>(null) }
    var status by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var generation by remember { mutableLongStateOf(0L) }
    var session by remember { mutableStateOf<AtomicBoolean?>(null) }
    var sessionEpoch by remember { mutableLongStateOf(-1L) }
    var stopRegistration by remember { mutableStateOf<Long?>(null) }
    fun clear(clearInput: Boolean = true) {
        session?.set(false); session = null; sessionEpoch = -1L
        stopRegistration?.let { StopRegistry.global.unregister(it) }; stopRegistration = null
        if (clearInput) input = ""
        baseline = null; status = ""; busy = false; generation++
    }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) clear() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); clear() }
    }
    fun check(compare: Boolean) {
        if (busy || !lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) return
        val name = input
        val previous = baseline
        if (!AppIdentityVerifier.validPackage(name) || (compare && (previous == null || previous.packageName != name))) {
            status = "Enter a valid package and capture its identity first."
            return
        }
        // A comparison stays bound to the epoch of its original capture. A Stop
        // while replacing the callback must never let an old baseline survive.
        val epoch = if (compare) sessionEpoch else StopRegistry.global.snapshot()
        if (compare && (session?.get() != true || epoch < 0 || StopRegistry.global.snapshot() != epoch)) {
            clear()
            status = "Check cancelled. Capture a new snapshot."
            return
        }
        // Each check gets a fresh cancellation token. Keep its Stop registration
        // while a snapshot is displayed so Stop also clears completed results.
        session?.set(false)
        stopRegistration?.let { StopRegistry.global.unregister(it) }
        stopRegistration = null
        val current = ++generation
        val checkActive = AtomicBoolean(true)
        session = checkActive
        sessionEpoch = epoch
        stopRegistration = StopRegistry.global.register(epoch) {
            checkActive.set(false)
            handler.post {
                if (session === checkActive) {
                    clear()
                    status = "Check cancelled. Capture a new snapshot."
                }
            }
        }
        if (stopRegistration == null || !checkActive.get() || StopRegistry.global.snapshot() != epoch) {
            clear()
            status = "Check cancelled. Capture a new snapshot."
            return
        }
        busy = true; status = "Checking installed app…"
        scope.launch {
            val result = withContext(Dispatchers.IO) {
                if (!checkActive.get() || StopRegistry.global.snapshot() != epoch) null
                else try { snapshot(name) } catch (_: RuntimeException) { null }
            }
            if (generation == current && session === checkActive && lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
                busy = false
                if (!checkActive.get() || StopRegistry.global.snapshot() != epoch) {
                    baseline = null; status = "Check cancelled. Capture a new snapshot."
                } else if (result == null || result.packageName != name) {
                    baseline = null; status = "App identity unavailable. It may not be installed, enabled or visible to Firangi."
                } else if (!compare) {
                    baseline = result; status = "Snapshot captured locally. It is not proof the app is trustworthy."
                } else if (previous != null && previous.sameAs(result)) {
                    status = "Package, UID and current signer match this session's snapshot. This does not verify the screen, recipient or safety."
                } else {
                    baseline = null; status = "Identity changed or could not be confirmed. Capture a new snapshot and independently verify the app."
                }
            }
        }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Inspect app identity", style = MaterialTheme.typography.titleMedium)
        Text("Enter an installed app's package name, capture a local snapshot and compare it again. Android may hide apps from Firangi. Matching package, UID and signing certificate does not prove the app is safe or identify the current screen, account or recipient. This does not authorize or perform actions. Your keyboard may process the package name.")
        OutlinedTextField(value = input, onValueChange = { if (it.length <= 200) { clear(clearInput = false); input = it } },
            enabled = !busy, singleLine = true, label = { Text("App package name") }, modifier = Modifier.fillMaxWidth())
        Button(enabled = !busy, onClick = { check(false) }) { Text("Capture app identity") }
        OutlinedButton(enabled = !busy && baseline != null, onClick = { check(true) }) { Text("Compare app identity") }
        OutlinedButton(onClick = { clear() }) { Text("Clear app identity") }
        baseline?.let { identity ->
            Text("Package: ${identity.packageName}")
            Text("Android UID: ${identity.uid}")
            Text("Current signer SHA-256: ${identity.signerDigest}")
        }
        if (status.isNotEmpty()) Text(status)
    }
}
