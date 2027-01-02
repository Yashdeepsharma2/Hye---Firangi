package com.firangi.agent.ui.supabase

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.R
import com.firangi.agent.core.safety.EmergencyStop
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.core.supabase.SupabaseAuthClient
import com.firangi.agent.core.supabase.SupabaseResult
import com.firangi.agent.core.supabase.SupabaseState
import com.firangi.agent.ui.permissions.PermissionDashboard
import com.firangi.agent.voice.VoiceToolsScreen
import kotlinx.coroutines.launch

private enum class Screen { SIGN_IN, SIGN_UP, VERIFY, HOME, PERMISSIONS, LOCAL_TOOLS }

/** Experimental direct user authentication, never an owner or legacy API session. */
@Composable
fun SupabaseAuthScreen(client: SupabaseAuthClient, store: SecureStore, onLocked: () -> Unit) {
    val lifecycle = LocalLifecycleOwner.current
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var session by remember { mutableStateOf(SupabaseState.LOADING) }
    var screen by remember { mutableStateOf(Screen.SIGN_IN) }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var code by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }

    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) { password = ""; code = "" }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); password = ""; code = "" }
    }
    fun sync() {
        session = client.state
        when (session) {
            SupabaseState.ACTIVE -> screen = Screen.HOME
            SupabaseState.LOCKED -> onLocked()
            SupabaseState.SIGNED_OUT -> if (screen == Screen.HOME) screen = Screen.SIGN_IN
            else -> Unit
        }
    }
    fun run(block: suspend () -> Unit) {
        if (busy) return
        busy = true
        scope.launch { try { block() } finally { busy = false } }
    }
    fun explain(result: SupabaseResult): String = when (result) {
        SupabaseResult.OK -> "Signed in."
        SupabaseResult.VERIFICATION_REQUIRED -> "If eligible, a confirmation code may be sent. Check your email."
        SupabaseResult.INVALID_INPUT -> "Check your email and password or code. New passwords need at least 12 characters."
        SupabaseResult.INVALID_CREDENTIALS -> "Email, password or code is invalid, expired, or not verified."
        SupabaseResult.RATE_LIMITED -> "Too many requests. Please wait before trying again."
        SupabaseResult.CONFIGURATION -> "Email confirmation is not configured as expected. The signup may have completed; check before retrying."
        SupabaseResult.LOCKED -> "This app is unavailable."
        SupabaseResult.UNAVAILABLE -> "Service unavailable or response unclear. The request may have completed; check before retrying."
    }
    LaunchedEffect(client) { client.restore(); sync() }
    BackHandler(enabled = screen != Screen.SIGN_IN && screen != Screen.HOME) {
        if (!busy) {
            password = ""; code = ""; message = ""
            screen = if (session == SupabaseState.ACTIVE) Screen.HOME else Screen.SIGN_IN
        }
    }
    if (screen == Screen.PERMISSIONS) { PermissionDashboard(store) { screen = if (session == SupabaseState.ACTIVE) Screen.HOME else Screen.SIGN_IN }; return }
    if (screen == Screen.LOCAL_TOOLS) { VoiceToolsScreen { screen = if (session == SupabaseState.ACTIVE) Screen.HOME else Screen.SIGN_IN }; return }
    if (session == SupabaseState.LOCKED) return
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Image(painterResource(R.drawable.firangi_logo), contentDescription = null, modifier = Modifier.size(104.dp))
        Text("Firangi", style = MaterialTheme.typography.headlineLarge)
        Text("Development build: Supabase user login only. Owner access and server features are not connected.")
        when (session) {
            SupabaseState.LOADING -> Text("Starting…")
            SupabaseState.UNAVAILABLE -> {
                Text("Session could not be checked. No account access is available offline.")
                Button(enabled = !busy, onClick = { run { client.restore(); sync() } }) { Text("Retry session") }
                OutlinedButton(enabled = !busy, onClick = { run {
                    EmergencyStop.trigger(context); client.forgetLocal(); sync()
                    message = if (session == SupabaseState.SIGNED_OUT) "Local session removed; server sign-out was not checked."
                              else "Local session could not be removed. Server sign-out was not checked."
                } }) { Text("Forget local session") }
            }
            else -> when (screen) {
                Screen.HOME -> {
                    Text("Signed in", style = MaterialTheme.typography.headlineMedium)
                    Text("User session only. It does not authorize owner controls, payments, or the old backend. Sign in again when the access token expires.")
                    Button(enabled = !busy, onClick = { screen = Screen.PERMISSIONS }) { Text("Permission dashboard") }
                    OutlinedButton(enabled = !busy, onClick = { screen = Screen.LOCAL_TOOLS }) { Text("Experimental local tools") }
                    OutlinedButton(enabled = !busy, onClick = { run {
                        EmergencyStop.trigger(context)
                        val remote = client.signOut(); sync()
                        message = when {
                            session != SupabaseState.SIGNED_OUT -> "Local session could not be removed. Check storage and retry."
                            remote -> "Signed out locally. An issued access token may remain valid until it expires."
                            else -> "Local sign-out only; server sign-out was not confirmed."
                        }
                    } }) { Text("Sign out") }
                }
                Screen.SIGN_IN, Screen.SIGN_UP, Screen.VERIFY -> {
                    Text(when (screen) { Screen.SIGN_UP -> "Create account"; Screen.VERIFY -> "Verify signup"; else -> "Sign in" },
                        style = MaterialTheme.typography.headlineMedium)
                    OutlinedTextField(value = email, onValueChange = { if (it.length <= 254) email = it },
                        label = { Text("Email") }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                        modifier = Modifier.fillMaxWidth(), enabled = !busy)
                    if (screen != Screen.VERIFY) OutlinedTextField(value = password, onValueChange = { if (it.length <= 1024) password = it },
                        label = { Text(if (screen == Screen.SIGN_UP) "New password (12+ characters)" else "Password") },
                        singleLine = true, visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), modifier = Modifier.fillMaxWidth(), enabled = !busy)
                    else OutlinedTextField(value = code, onValueChange = { if (it.length <= 8) code = it },
                        label = { Text("Email confirmation code") }, singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.fillMaxWidth(), enabled = !busy)
                    Button(enabled = !busy, modifier = Modifier.testTag("supabase_auth_submit"), onClick = { run {
                        val requested = screen
                        val result = when (requested) {
                            Screen.SIGN_UP -> client.signup(email.trim(), password)
                            Screen.VERIFY -> client.verify(email.trim(), code)
                            else -> client.login(email.trim(), password)
                        }
                        password = ""; code = ""; sync(); message = explain(result)
                        if (result == SupabaseResult.VERIFICATION_REQUIRED && requested == Screen.SIGN_UP) screen = Screen.VERIFY
                    } }) { Text(when (screen) { Screen.SIGN_UP -> "Request confirmation"; Screen.VERIFY -> "Verify code"; else -> "Sign in" }) }
                    if (screen == Screen.VERIFY) TextButton(enabled = !busy, onClick = { run {
                        val result = client.resend(email.trim()); sync(); message = explain(result)
                    } }) { Text("Resend confirmation code") }
                    TextButton(enabled = !busy, onClick = {
                        screen = if (screen == Screen.SIGN_IN) Screen.SIGN_UP else Screen.SIGN_IN
                        password = ""; code = ""; message = ""
                    }) { Text(if (screen == Screen.SIGN_IN) "Create account" else "Back to sign in") }
                    Text("Email confirmation must be enabled in Supabase and its email template must include a code. Passwords and codes clear when this screen pauses.")
                    OutlinedButton(enabled = !busy, onClick = { screen = Screen.LOCAL_TOOLS }) { Text("Experimental local tools") }
                    OutlinedButton(enabled = !busy, onClick = { screen = Screen.PERMISSIONS }) { Text("Permission dashboard") }
                }
                else -> Unit
            }
        }
        if (busy) Text("Please wait…")
        if (message.isNotEmpty()) Text(message)
    }
}
