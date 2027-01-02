package com.firangi.agent

import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.SystemClock
import android.view.KeyEvent
import android.view.WindowManager
import com.firangi.agent.core.safety.EmergencyStop
import com.firangi.agent.core.safety.ForegroundVolumeShortcut
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.firangi.agent.core.security.BlockReason
import com.firangi.agent.core.security.LocalIntegrityGuard
import com.firangi.agent.core.security.LocalVerdict
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.storage.SecureStore
import com.firangi.agent.voice.ForegroundPresence
import com.firangi.agent.ui.navigation.AppShell
import com.firangi.agent.ui.supabase.SupabaseAuthScreen
import com.firangi.agent.core.supabase.SupabaseAuthClient
import javax.inject.Inject
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    @Inject lateinit var client: SessionClient
    @Inject lateinit var secureStore: SecureStore
    private val volumeShortcut = ForegroundVolumeShortcut()
    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (event.action == KeyEvent.ACTION_DOWN && event.keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) {
            val enabled = getSharedPreferences(EmergencyStop.FILE, MODE_PRIVATE).getBoolean(EmergencyStop.VOLUME_ENABLED, false)
            if (volumeShortcut.onDown(SystemClock.elapsedRealtime(), enabled, event.repeatCount)) EmergencyStop.trigger(this)
        }
        // Never consume hardware volume controls; shortcut only works while this activity is focused.
        return super.dispatchKeyEvent(event)
    }
    override fun onResume() { super.onResume(); ForegroundPresence.activityResumed = true }
    override fun onPause() { ForegroundPresence.activityResumed = false; volumeShortcut.reset(); super.onPause() }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Applies to this activity's windows; it is not a guarantee against
        // other apps, external cameras, accessibility or compromised systems.
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize()) {
                    var serverBlocked by remember { mutableStateOf(false) }
                    if (serverBlocked) {
                        LaunchedEffect(Unit) { stopSensitiveServices() }
                        BackHandler { }
                        LockoutScreen(LocalVerdict.Blocked(BlockReason.SERVER, LocalIntegrityGuard.configuredOfficialUrl(applicationContext)),
                            onExit = { finishAndRemoveTask() }, onDownload = ::openOfficialUrl)
                    } else if (BuildConfig.DEBUG) {
                        // Development builds are explicitly unverified and cannot claim trust.
                        if (BuildConfig.SUPABASE_AUTH_EXPERIMENT) {
                            val supabase = remember(secureStore) { SupabaseAuthClient.create(secureStore) }
                            SupabaseAuthScreen(supabase, secureStore, onLocked = { serverBlocked = true })
                        } else AppShell(client, secureStore, debug = true, onLocked = { serverBlocked = true })
                    } else {
                        val verdict by produceState<LocalVerdict?>(initialValue = null) {
                            value = withContext(Dispatchers.IO) { LocalIntegrityGuard.evaluate(applicationContext) }
                        }
                        BackHandler(enabled = verdict !is LocalVerdict.Allowed) { }
                        when (val state = verdict) {
                            null -> Column(Modifier.padding(24.dp)) {
                                Text(stringResource(R.string.integrity_checking))
                                Text(stringResource(R.string.screen_capture_notice))
                                Button(onClick = { finishAndRemoveTask() }) { Text(stringResource(R.string.integrity_exit)) }
                            }
                            is LocalVerdict.Allowed -> AppShell(client, secureStore, debug = false, onLocked = { serverBlocked = true })
                            is LocalVerdict.Blocked -> {
                                LaunchedEffect(Unit) { stopSensitiveServices() }
                                LockoutScreen(state, onExit = { finishAndRemoveTask() }, onDownload = ::openOfficialUrl)
                            }
                        }
                    }
                }
            }
        }
    }

    private fun stopSensitiveServices() {
        EmergencyStop.trigger(this)
    }

    private fun openOfficialUrl(url: String) {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
        catch (_: ActivityNotFoundException) { }
        catch (_: SecurityException) { }
    }
}

@Composable
internal fun LockoutScreen(state: LocalVerdict.Blocked, onExit: () -> Unit, onDownload: (String) -> Unit) {
    val reason = when (state.reason) {
        BlockReason.CONFIGURATION, BlockReason.UNAVAILABLE -> R.string.integrity_reason_unavailable
        BlockReason.PACKAGE -> R.string.integrity_reason_package
        BlockReason.SIGNATURE -> R.string.integrity_reason_signature
        BlockReason.DEBUGGABLE, BlockReason.DEBUGGER -> R.string.integrity_reason_debugger
        BlockReason.INSTRUMENTATION -> R.string.integrity_reason_instrumentation
        BlockReason.DEX -> R.string.integrity_reason_dex
        BlockReason.SERVER -> R.string.integrity_reason_server
    }
    Column(modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(stringResource(R.string.integrity_blocked_title), modifier = Modifier.semantics { heading() }, style = MaterialTheme.typography.headlineMedium)
        Text(stringResource(reason))
        Text(stringResource(R.string.integrity_blocked_message))
        Text(stringResource(R.string.screen_capture_notice))
        if (state.officialUrl != null) {
            Button(onClick = { onDownload(state.officialUrl) }) { Text(stringResource(R.string.integrity_download)) }
        } else {
            Text(stringResource(R.string.integrity_download_unavailable))
        }
        Button(onClick = onExit) { Text(stringResource(R.string.integrity_exit)) }
    }
}
