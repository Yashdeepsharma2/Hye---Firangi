package com.firangi.agent.voice

import android.content.Context
import android.os.Handler
import android.os.Looper
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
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
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.safety.StopRegistry

/** Runs only the existing exact local commands, with separate review for every step. */
@Composable
internal fun LocalTaskPlanSection(context: Context, flashlight: FlashlightControl) {
    val lifecycle = LocalLifecycleOwner.current
    val handler = remember { Handler(Looper.getMainLooper()) }
    var plan by remember { mutableStateOf(LocalTaskPlan()) }
    var revision by remember { mutableIntStateOf(0) }
    var registration by remember { mutableStateOf<Long?>(null) }
    var epoch by remember { mutableLongStateOf(-1L) }
    var input by remember { mutableStateOf("") }
    var review by remember { mutableStateOf<LocalTaskPlan.Review?>(null) }
    var awaiting by remember { mutableStateOf<LocalTaskPlan.Review?>(null) }
    var status by remember { mutableStateOf("") }

    fun reset(message: String = "") {
        plan.stop(); registration?.let { StopRegistry.global.unregister(it) }; registration = null
        plan = LocalTaskPlan(); epoch = -1L; input = ""; review = null; awaiting = null; status = message; revision++
    }
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) reset() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); reset() }
    }

    // Force refresh after mutations in the synchronized plan.
    @Suppress("UNUSED_VARIABLE") val observedRevision = revision
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Reviewed local task steps", style = MaterialTheme.typography.titleMedium)
        Text("Add up to five supported exact local commands. Each step needs its own confirmation and a manual check before the next; no step runs automatically. This is not an AI agent and cannot read, type into or control other apps. Android may start an external app or timer. Leaving this screen clears remaining steps; an action already requested may still finish. Do not enter passwords or codes.")
        OutlinedTextField(value = input, onValueChange = { if (it.length <= 80) input = it },
            enabled = plan.canAdd(), label = { Text("Exact local task step") }, singleLine = true,
            modifier = Modifier.fillMaxWidth())
        OutlinedButton(enabled = plan.canAdd(), onClick = {
            val proposal = LocalCommands.parse(input)
            if (proposal == null) status = "Unsupported step. Use one of the exact local commands listed above."
            else {
                if (registration == null) {
                    val capturedPlan = plan
                    val expected = StopRegistry.global.snapshot()
                    epoch = expected
                    registration = StopRegistry.global.register(expected) {
                        capturedPlan.stop()
                        handler.post {
                            if (plan === capturedPlan) reset("Task stopped. Already-requested actions may still finish.")
                        }
                    }
                }
                if (registration == null || StopRegistry.global.snapshot() != epoch || !plan.add(proposal)) {
                    reset("Task stopped or unavailable. Review it again.")
                } else { input = ""; status = "Step added; nothing has run."; revision++ }
            }
        }) { Text("Add task step") }
        plan.summaries().forEachIndexed { index, step ->
            Text("${index + 1}. ${step.label} — ${if (step.requested) "requested, not verified" else "waiting for review"}")
        }
        if (plan.remaining() > 0 && !plan.needsAcknowledgement()) Button(onClick = {
            if (!ForegroundPresence.activityResumed || !lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) ||
                StopRegistry.global.snapshot() != epoch) reset("Task stopped or inactive. Review it again.")
            else { review = plan.review(); revision++ }
        }) { Text("Review next task step") }
        awaiting?.let { checked ->
            Text("Step ${checked.number} was requested, not verified. Check the result yourself before proceeding. If it failed or you are unsure, stop the task; do not blindly retry.")
            OutlinedButton(onClick = {
                val allowed = ForegroundPresence.activityResumed &&
                    lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) &&
                    StopRegistry.global.snapshot() == epoch
                if (!allowed || !plan.acknowledge(checked)) reset("Task stopped or inactive. Review it again.")
                else {
                    awaiting = null
                    status = if (plan.remaining() == 0) "All steps requested; outcomes are not independently verified."
                             else "You reported checking the result; review the next step separately."
                    revision++
                    if (plan.remaining() == 0) {
                        registration?.let { StopRegistry.global.unregister(it) }; registration = null
                    }
                }
            }) { Text("I checked; continue") }
        }
        OutlinedButton(onClick = {
            try { flashlight.stop() } catch (_: RuntimeException) { }
            reset("Task cleared and flashlight stop requested. Already-requested system actions may still finish.")
        }) { Text("Stop and clear task") }
        if (status.isNotEmpty()) Text(status)
    }
    review?.let { current ->
        AlertDialog(onDismissRequest = { plan.dismiss(current); review = null; revision++ },
            title = { Text("Run step ${current.number} of ${current.total}?") },
            text = { Text("${current.label}. Only this step will be requested. System apps control what happens next; the outcome is not automatically verified. Continue?") },
            dismissButton = { TextButton(onClick = { plan.dismiss(current); review = null; revision++ }) { Text("Cancel") } },
            confirmButton = { TextButton(onClick = {
                review = null
                val allowed = ForegroundPresence.activityResumed &&
                    lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) &&
                    StopRegistry.global.snapshot() == epoch
                val proposal = if (allowed) plan.consume(current) else null
                if (proposal == null) reset("Task stopped or changed. Review it again.")
                else {
                    status = try { LocalCommandExecutor.execute(context, proposal, flashlight, epoch) }
                             catch (_: RuntimeException) { "Action not confirmed. Do not retry without checking the system app." }
                    awaiting = current
                    revision++
                }
            }) { Text("Request this step") } },
        )
    }
}
