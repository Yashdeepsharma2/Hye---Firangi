package com.firangi.agent.ui.profile

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.session.SessionClient
import kotlinx.coroutines.launch

/** Explicit read-only request; no account data is saved by this screen. */
@Composable
fun ProfileScreen(client: SessionClient, onBack: () -> Unit, onSessionChanged: () -> Unit) {
    val scope = rememberCoroutineScope()
    val lifecycle = LocalLifecycleOwner.current
    var details by remember { mutableStateOf<ProfileDetails?>(null) }
    var status by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var epoch by remember { mutableLongStateOf(0L) }
    fun clear() { details = null; status = ""; epoch++ }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) clear() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); clear() }
    }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Account details", style = MaterialTheme.typography.headlineMedium)
        Text("Read-only account details. Load your name, email and language from the server. Details may be visible to anyone viewing the screen, screenshots or accessibility services. Clear hides visible details, but a request already sent may still complete.")
        Button(enabled = !busy, onClick = {
            val submittedAt = epoch
            busy = true; details = null; status = "Loading…"
            scope.launch {
                try {
                    val result = client.protectedCall("/auth/profile")
                    if (result.signal != null) onSessionChanged()
                    if (epoch == submittedAt && lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
                        val body = result.body
                        val parsed = if (result.status == 200 && body != null)
                            ProfilePresentation.parse(body.opt("name"), body.opt("email"), body.opt("language_pref")) else null
                        details = parsed
                        status = if (parsed != null) "" else when (result.status) {
                            429 -> "Too many requests. Please wait."
                            else -> "Account details unavailable; check your connection and session."
                        }
                    }
                } finally { busy = false }
            }
        }) { Text(if (details == null) "Load details" else "Refresh details") }
        details?.let { profile ->
            Text("Name: ${ProfilePresentation.displayValue(profile.name)}")
            Text("Email: ${ProfilePresentation.displayValue(profile.email)}")
            Text("Language: ${ProfilePresentation.displayValue(profile.language)}")
        }
        if (status.isNotEmpty()) Text(status)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { clear() }) { Text("Clear") }
            OutlinedButton(onClick = onBack) { Text("Back") }
        }
    }
}
