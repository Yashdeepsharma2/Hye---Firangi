package com.firangi.agent.ui.navigation

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.R
import com.firangi.agent.core.safety.EmergencyStop
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.core.session.ApiResult
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.session.SessionState
import com.firangi.agent.ui.permissions.PermissionDashboard
import com.firangi.agent.ui.plans.PlanPreviewScreen
import com.firangi.agent.ui.math.MathToolsScreen
import com.firangi.agent.ui.profile.ProfileScreen
import com.firangi.agent.voice.VoiceToolsScreen
import kotlinx.coroutines.launch
import org.json.JSONObject

private enum class Page { LOGIN, SIGNUP, VERIFY, RESET_REQUEST, RESET_CONFIRM, TRANSFER, OWNER_OTP, HOME, PERMISSIONS, LOCAL_TOOLS, PLANS, SETTINGS, MATH, PROFILE }

@Composable
fun AppShell(client: SessionClient, secureStore: SecureStore, debug: Boolean, onLocked: () -> Unit) {
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current
    var session by remember { mutableStateOf<SessionState>(SessionState.Loading) }
    var page by remember { mutableStateOf(Page.LOGIN) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var showTransfer by remember { mutableStateOf(false) }
    var showForgetLocal by remember { mutableStateOf(false) }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var otp by remember { mutableStateOf("") }
    var name by remember { mutableStateOf("") }
    var age by remember { mutableStateOf("") }
    var mobile by remember { mutableStateOf("") }
    var owner by remember { mutableStateOf(false) }

    // UI strings cannot be securely erased, and an already-sent request can
    // still complete. Clearing here only reduces their visible/in-memory lifetime.
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) { password = ""; otp = "" }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); password = ""; otp = "" }
    }

    fun update() {
        val previous = session
        session = client.state
        when (session) {
            is SessionState.Active -> page = Page.HOME
            SessionState.SignedOut -> {
                page = Page.LOGIN
                if (previous is SessionState.Active) {
                    EmergencyStop.trigger(context)
                    message = "Session ended. Please sign in again."
                }
            }
            SessionState.Locked -> onLocked()
            else -> Unit
        }
    }
    LaunchedEffect(client) { client.restore(); update() }
    BackHandler(enabled = page != Page.LOGIN && page != Page.HOME && session !is SessionState.Loading && session !is SessionState.Unavailable) {
        if (!busy) {
            password = ""; otp = ""; message = ""
            page = if (session is SessionState.Active) Page.HOME else Page.LOGIN
        }
    }
    fun run(action: suspend () -> Unit) {
        if (busy) return
        busy = true
        scope.launch {
            try { action() } finally { busy = false }
        }
    }
    fun call(path: String, data: JSONObject, role: String? = null, next: (ApiResult) -> Unit) {
        run {
            val result = client.publicCall(path, data, role)
            if (client.state is SessionState.Active) {
                password = ""; otp = ""; message = ""; update()
            } else next(result)
        }
    }
    fun common() = JSONObject().put("email", email.trim()).put("password", password)
    fun explainError(result: ApiResult): String = when (result.status) {
        0, 503 -> "Service unavailable. Please try again; a previous request may still have completed."
        429 -> "Too many requests. Please wait before trying again."
        401 -> "Email or password invalid."
        400, 422 -> "Details or code invalid/expired. Check and try again."
        else -> "Request could not be completed. Please try again."
    }
    if (session is SessionState.Loading) { Text("Starting…", Modifier.padding(24.dp)); return }
    if (session is SessionState.Locked) return
    if (page == Page.PERMISSIONS) { PermissionDashboard(secureStore) { page = if (session is SessionState.Active) Page.HOME else Page.LOGIN }; return }
    if (page == Page.LOCAL_TOOLS) { VoiceToolsScreen { page = if (session is SessionState.Active) Page.HOME else Page.LOGIN }; return }
    if (page == Page.PLANS) {
        PlanPreviewScreen(client = if ((session as? SessionState.Active)?.role == "user") client else null,
            onSessionChanged = { update() }, onBack = { page = if (session is SessionState.Active) Page.HOME else Page.LOGIN })
        return
    }
    if (page == Page.MATH) { MathToolsScreen(client, onBack = { page = Page.HOME }, onSessionChanged = { update() }); return }
    if (page == Page.PROFILE) { ProfileScreen(client, onBack = { page = Page.HOME }, onSessionChanged = { update() }); return }
    if (session is SessionState.Unavailable) {
        Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Session could not be checked. No account access is available offline.")
            Text(stringResource(R.string.screen_capture_notice))
            Button(enabled = !busy, onClick = { run { client.restore(); update() } }) { Text("Retry") }
            OutlinedButton(enabled = !busy, onClick = { showForgetLocal = true }) { Text("Forget local session") }
            if (message.isNotEmpty()) Text(message, color = MaterialTheme.colorScheme.error)
            OutlinedButton(enabled = !busy, onClick = { page = Page.LOCAL_TOOLS }) { Text("Experimental local tools") }
            TextButton(enabled = !busy, onClick = { page = Page.PERMISSIONS }) { Text("Permission dashboard") }
        }
        if (showForgetLocal) AlertDialog(
            onDismissRequest = { if (!busy) showForgetLocal = false },
            title = { Text("Forget this device's session?") },
            text = { Text("This removes the local session only. It does not contact the server or confirm server sign-out. The server session may remain active. For a user account, a later sign-in conflict may offer password and email-code transfer.") },
            dismissButton = { TextButton(enabled = !busy, onClick = { showForgetLocal = false }) { Text("Cancel") } },
            confirmButton = { TextButton(enabled = !busy, onClick = { run {
                showForgetLocal = false
                EmergencyStop.trigger(context)
                client.forgetLocal(); update()
                message = if (client.state == SessionState.SignedOut)
                    "Local session removed. Server sign-out was not checked; a user account may need password and email-code transfer at sign-in."
                else "Local session could not be removed. Try again; server sign-out was not checked."
            } }) { Text("Forget on this device") } }
        )
        return
    }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        if (page == Page.LOGIN || page == Page.HOME) {
            // The adjacent text supplies the accessible app name.
            Image(painter = painterResource(R.drawable.firangi_logo), contentDescription = null,
                modifier = Modifier.size(104.dp))
        }
        Text("Firangi", style = MaterialTheme.typography.headlineLarge)
        Text(stringResource(R.string.screen_capture_notice))
        if (debug) Text("Development build: integrity is not verified.")
        if (message.isNotEmpty()) Text(message, color = MaterialTheme.colorScheme.error)
        if (busy) Text("Please wait…")
        when (page) {
            Page.HOME -> {
                val role = (session as? SessionState.Active)?.role
                Text(if (role == "owner") "Owner dashboard" else "Welcome", style = MaterialTheme.typography.headlineMedium)
                Text("Features are under development. Server authorization is required for protected actions.")
                if (role == "owner") Text("Owner controls, purchase ledger and approvals are not available.")
                if (role == "user") OutlinedButton(enabled = !busy, onClick = { page = Page.PROFILE }) { Text("Account details") }
                if (role == "user") OutlinedButton(enabled = !busy, onClick = { page = Page.MATH }) { Text("Study calculator") }
                OutlinedButton(enabled = !busy, onClick = { page = Page.PLANS }) { Text("Plan examples") }
                OutlinedButton(enabled = !busy, onClick = { page = Page.SETTINGS }) { Text("Settings") }
                Button(enabled = !busy, onClick = { page = Page.PERMISSIONS }) { Text("Permission dashboard") }
                OutlinedButton(enabled = !busy, onClick = { page = Page.LOCAL_TOOLS }) { Text("Experimental local tools") }
                OutlinedButton(enabled = !busy, onClick = { run {
                    val r = client.protectedCall(if (role == "owner") "/owner/session" else "/auth/session")
                    update(); if (r.signal == null) message = if (r.status == 200) "Session active." else explainError(r)
                } }) { Text("Check session") }
                OutlinedButton(enabled = !busy, onClick = { run {
                    // Request local cancellation before waiting for the network.
                    // Server work already in flight may still complete.
                    EmergencyStop.trigger(context)
                    val revoked = client.signOut(); update()
                    message = when {
                        client.state != SessionState.SignedOut -> "Sign-out could not be completed on this device. Check local session storage."
                        revoked -> "Signed out."
                        role == "owner" -> "Local sign-out only. Server sign-out was not confirmed. Sign in again when service is available."
                        else -> "Local sign-out only. Server sign-out was not confirmed. If sign-in reports an active session, use password and email-code transfer."
                    }
                } }) { Text("Sign out") }
            }
            Page.LOGIN -> {
                Text(if (owner) "Owner sign in" else "Sign in", style = MaterialTheme.typography.headlineMedium)
                Text("The password and code are cleared when the app pauses. A request already sent may still complete.")
                Input("Email", email, { email = it }, KeyboardType.Email)
                Input("Password", password, { password = it }, password = true)
                Button(enabled = !busy, modifier = Modifier.testTag("submit_login"), onClick = {
                    call(if (owner) "/auth/owner/login" else "/auth/login", common(), if (owner) "owner" else "user") { result ->
                        when {
                            owner && result.status == 202 && result.body?.optBoolean("verification_required") == true -> { page = Page.OWNER_OTP; message = "If eligible, a code may be sent." }
                            !owner && result.status == 409 && result.body?.optJSONObject("error")?.optString("code") == "SESSION_ALREADY_ACTIVE" -> { showTransfer = true; message = "" }
                            else -> message = explainError(result)
                        }
                    }
                }) { Text("Sign in") }
                TextButton(enabled = !busy, onClick = { owner = !owner; password = ""; message = "" }) { Text(if (owner) "User sign in" else "Owner sign in") }
                if (!owner) {
                    TextButton(enabled = !busy, onClick = { page = Page.SIGNUP; message = "" }) { Text("Create account") }
                    TextButton(enabled = !busy, onClick = { page = Page.RESET_REQUEST; password = ""; message = "" }) { Text("Forgot password?") }
                }
                TextButton(enabled = !busy, onClick = { page = Page.PLANS }) { Text("Plan examples") }
                TextButton(enabled = !busy, onClick = { page = Page.SETTINGS }) { Text("Settings") }
                TextButton(enabled = !busy, onClick = { page = Page.PERMISSIONS }) { Text("Permission dashboard") }
                TextButton(enabled = !busy, onClick = { page = Page.LOCAL_TOOLS }) { Text("Experimental local tools") }
            }
            Page.SIGNUP -> {
                Text("Create account", style = MaterialTheme.typography.headlineMedium)
                Input("Name", name, { name = it }); Input("Age", age, { age = it }, KeyboardType.Number)
                Input("Mobile", mobile, { mobile = it }, KeyboardType.Phone); Input("Email", email, { email = it }, KeyboardType.Email)
                Input("Password (12+ characters)", password, { password = it }, password = true)
                Button(enabled = !busy, onClick = {
                    val number = age.toIntOrNull()
                    if (number == null) message = "Enter a valid age." else call("/auth/signup", common().put("name", name).put("age", number).put("mobile", mobile).put("language_pref", "en")) { result ->
                        if (result.status == 202) { password = ""; page = Page.VERIFY; message = "If eligible, a verification code may be sent." }
                        else message = explainError(result)
                    }
                }) { Text("Request verification") }
                BackToLogin(busy) { page = Page.LOGIN; password = ""; message = "" }
            }
            Page.VERIFY -> {
                Text("Verify signup", style = MaterialTheme.typography.headlineMedium)
                Input("Email", email, { email = it }, KeyboardType.Email); Input("Six-digit code", otp, { otp = it }, KeyboardType.Number)
                Button(enabled = !busy, onClick = { call("/auth/signup/verify", JSONObject().put("email", email.trim()).put("otp", otp).put("phone_label", "My phone"), "user") { message = explainError(it) } }) { Text("Verify") }
                TextButton(enabled = !busy, onClick = { call("/auth/signup/resend", JSONObject().put("email", email.trim())) { message = if (it.status == 202) "If eligible, a verification code may be sent." else explainError(it) } }) { Text("Resend code") }
                BackToLogin(busy) { page = Page.LOGIN; otp = ""; message = "" }
            }
            Page.RESET_REQUEST -> {
                Text("Reset password", style = MaterialTheme.typography.headlineMedium)
                Input("Email", email, { email = it }, KeyboardType.Email)
                Button(enabled = !busy, onClick = { call("/auth/password/reset/request", JSONObject().put("email", email.trim())) {
                    if (it.status == 202) { page = Page.RESET_CONFIRM; message = "If eligible, a code may be sent." } else message = explainError(it)
                } }) { Text("Request code") }
                BackToLogin(busy) { page = Page.LOGIN; message = "" }
            }
            Page.RESET_CONFIRM -> {
                Text("Choose new password", style = MaterialTheme.typography.headlineMedium)
                Input("Email", email, { email = it }, KeyboardType.Email); Input("Six-digit code", otp, { otp = it }, KeyboardType.Number)
                Input("New password (12+ characters)", password, { password = it }, password = true)
                Button(enabled = !busy, onClick = { call("/auth/password/reset/confirm", JSONObject().put("email", email.trim()).put("otp", otp).put("new_password", password)) {
                    if (it.status == 204) { password = ""; otp = ""; page = Page.LOGIN; message = "Password reset. Sign in again." } else message = explainError(it)
                } }) { Text("Reset password") }
                BackToLogin(busy) { page = Page.LOGIN; password = ""; otp = ""; message = "" }
            }
            Page.TRANSFER, Page.OWNER_OTP -> {
                val transfer = page == Page.TRANSFER
                Text(if (transfer) "Transfer session" else "Owner verification", style = MaterialTheme.typography.headlineMedium)
                Text(if (transfer) "Confirmation replaces the old session. Enter the emailed code and your password." else "Enter the emailed code and your password to continue.")
                Text("Your password is sent again for confirmation. Password and code clear on app pause; a request already sent may still complete.")
                Input("Password", password, { password = it }, password = true)
                Input("Six-digit code", otp, { otp = it }, KeyboardType.Number)
                Button(enabled = !busy, onClick = { call(if (transfer) "/auth/session/transfer/confirm" else "/auth/owner/login/confirm",
                    common().put("otp", otp).apply { if (transfer) put("phone_label", "My phone") }, if (transfer) "user" else "owner") { message = explainError(it) } }) { Text("Confirm") }
                BackToLogin(busy) { page = Page.LOGIN; password = ""; otp = ""; message = "" }
            }
            Page.SETTINGS -> {
                Text("Settings", style = MaterialTheme.typography.headlineMedium)
                if (session is SessionState.Active) {
                    Text("To sign in as a different account, sign out first. Owner controls are not available.")
                } else {
                    Text("Owner access requires server authentication; signing in does not enable administrative controls.")
                    Button(enabled = !busy, onClick = { owner = true; password = ""; otp = ""; message = ""; page = Page.LOGIN }) { Text("Owner sign in") }
                }
                TextButton(enabled = !busy, onClick = { page = if (session is SessionState.Active) Page.HOME else Page.LOGIN }) { Text("Back") }
            }
            Page.PERMISSIONS, Page.LOCAL_TOOLS, Page.PLANS, Page.MATH, Page.PROFILE -> Unit
        }
    }
    if (showTransfer) AlertDialog(onDismissRequest = { if (!busy) { showTransfer = false; password = "" } }, title = { Text("Session already active") },
        text = { Text("Requesting a code does not sign out the previous device. If you then confirm with your password and emailed code, the previous session will be replaced. Delivery and request outcomes can be uncertain.") },
        dismissButton = { TextButton(enabled = !busy, onClick = { showTransfer = false; password = "" }) { Text("Cancel") } },
        confirmButton = { TextButton(enabled = !busy, onClick = {
            call("/auth/session/transfer/request", common()) { result ->
                showTransfer = false; password = ""; otp = ""
                if (result.status == 202) { page = Page.TRANSFER; message = "If eligible, a code may be sent." } else message = explainError(result)
            }
        }) { Text("Request code") } })
}

@Composable
private fun Input(label: String, value: String, changed: (String) -> Unit, type: KeyboardType = KeyboardType.Text, password: Boolean = false) {
    OutlinedTextField(value = value, onValueChange = { if (it.length <= 1024) changed(it) }, label = { Text(label) },
        singleLine = true, modifier = Modifier.fillMaxWidth(), keyboardOptions = KeyboardOptions(keyboardType = if (password) KeyboardType.Password else type),
        visualTransformation = if (password) PasswordVisualTransformation() else androidx.compose.ui.text.input.VisualTransformation.None)
}
@Composable private fun BackToLogin(busy: Boolean, action: () -> Unit) { TextButton(enabled = !busy, onClick = action) { Text("Back to sign in") } }
