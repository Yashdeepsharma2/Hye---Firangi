package com.firangi.agent.voice

import android.content.Context
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.ui.privacy.DocumentChecklistSection
import com.firangi.agent.ui.sharing.FileShareSection
import com.firangi.agent.ui.sharing.DownloadSection
import com.firangi.agent.ui.sharing.PdfViewSection
import com.firangi.agent.ui.sharing.TextShareSection
import com.firangi.agent.ui.targets.AppIdentitySection

/** Manual tools only. One-shot transcripts can be explicitly reviewed; there is no wake listener. */
@Composable
fun VoiceToolsScreen(onBack: () -> Unit) {
    VoiceToolsScreenContent(onBack) { context, report -> OnDeviceSpeechPreview(context, report) }
}

@Composable
internal fun VoiceToolsScreenContent(
    onBack: () -> Unit,
    flashlightFactory: (Context) -> FlashlightControl = { AndroidFlashlight.create(it) },
    recognitionFactory: (Context, (String, String?) -> Unit) -> RecognitionControl,
) {
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current
    var status by remember { mutableStateOf("") }
    var speechStatus by remember { mutableStateOf("Not playing") }
    var recognitionStatus by remember { mutableStateOf("Not listening") }
    var transcript by remember { mutableStateOf("") }
    val recognition = remember(context, recognitionFactory) {
        recognitionFactory(context) { message, text -> recognitionStatus = message; transcript = text.orEmpty() }
    }
    val speech = remember(context) { SpeechPreview(context) { speechStatus = it } }
    val flashlight = remember(context) { flashlightFactory(context) }
    var sample by remember { mutableStateOf(SpeechSample.ENGLISH) }
    var speed by remember { mutableFloatStateOf(1f) }
    var pitch by remember { mutableFloatStateOf(1f) }
    var confirmSpeech by remember { mutableStateOf(false) }
    var speechEpoch by remember { mutableLongStateOf(-1L) }
    var confirmRecognition by remember { mutableStateOf(false) }
    var recognitionEpoch by remember { mutableLongStateOf(-1L) }
    var recognitionLanguage by remember { mutableStateOf(SpeechSample.ENGLISH) }
    var input by remember { mutableStateOf("") }
    var pending by remember { mutableStateOf<LocalProposal?>(null) }
    var pendingEpoch by remember { mutableLongStateOf(-1L) }
    DisposableEffect(lifecycle, speech, recognition, flashlight) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) {
                speech.stop("Speech preview stopped."); recognition.cancel("Recognition stopped."); flashlight.stop()
                transcript = ""; input = ""; status = ""; pending = null; confirmSpeech = false; confirmRecognition = false
            }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); speech.stop(); recognition.cancel(); flashlight.stop(); transcript = ""; input = ""; status = ""; pending = null }
    }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Experimental voice & local tools", style = MaterialTheme.typography.headlineSmall)
        Text("Manual tools only. No wake listener, backend audio fallback, or automatic voice action is connected.")
        Text("One-shot recognition preview", style = MaterialTheme.typography.titleMedium)
        Text("Android 12+ and microphone permission required. The system on-device recognizer receives audio; its privacy behavior cannot be independently enforced. You may choose to review the transcript as an exact local command; no action runs without a separate confirmation. The transcript is not sent to Firangi's backend. Language packs and Hinglish support vary.")
        TextButton(onClick = { recognitionLanguage = if (recognitionLanguage == SpeechSample.ENGLISH) SpeechSample.HINDI else SpeechSample.ENGLISH }) {
            Text("Recognition language: ${if (recognitionLanguage == SpeechSample.ENGLISH) "English (India)" else "Hindi (India)"}")
        }
        Text("Recognition: $recognitionStatus")
        if (transcript.isNotEmpty()) {
            Text(transcript)
            OutlinedButton(onClick = {
                // Recognition is not authorization; only an explicit tap can
                // propose an exact local command, followed by separate confirmation.
                pending = null
                if (!ForegroundPresence.activityResumed || StopRegistry.global.snapshot() != recognitionEpoch) {
                    input = ""; transcript = ""
                    status = "Recognition is no longer current. Start again."
                } else if (transcript.length > 80) {
                    input = ""
                    status = "Transcript is too long to review as a command. No action was performed."
                } else {
                    input = transcript
                    pending = LocalCommands.parse(transcript)
                    pendingEpoch = recognitionEpoch
                    status = if (pending == null) "Recognized phrase is not supported. No action was performed."
                             else "Review the recognized action below; recognition can be wrong."
                }
            }) { Text("Review transcript as a command") }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = {
                pending = null; input = ""; status = ""; transcript = ""
                recognitionEpoch = StopRegistry.global.snapshot(); confirmRecognition = true
            }) { Text("Start one-shot recognition") }
            OutlinedButton(onClick = {
                recognition.cancel("Recognition stopped."); transcript = ""; pending = null; input = ""; status = ""
            }) { Text("Stop / clear") }
        }
        Text("Speech preview", style = MaterialTheme.typography.titleMedium)
        Text("Fixed public sample only. A system speech engine receives the sample; its privacy and network use are outside Firangi's control. Do not use this as a privacy guarantee.")
        TextButton(onClick = { sample = if (sample == SpeechSample.ENGLISH) SpeechSample.HINDI else SpeechSample.ENGLISH }) {
            Text("Sample: ${if (sample == SpeechSample.ENGLISH) "English" else "Hindi"} (tap to change)")
        }
        Text("Speed: ${"%.1f".format(java.util.Locale.ROOT, speed)}×")
        Slider(value = speed, onValueChange = { speed = it }, valueRange = 0.5f..1.5f)
        Text("Pitch: ${"%.1f".format(java.util.Locale.ROOT, pitch)}×")
        Slider(value = pitch, onValueChange = { pitch = it }, valueRange = 0.5f..1.5f)
        Text("Speech: $speechStatus")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { speechEpoch = StopRegistry.global.snapshot(); confirmSpeech = true }) { Text("Play sample") }
            OutlinedButton(onClick = { speech.stop("Speech preview stopped.") }) { Text("Stop speech") }
        }
        Text("Reviewed local commands", style = MaterialTheme.typography.titleMedium)
        Text("Exact phrases only: flashlight on, flashlight off, torch on, torch off, टॉर्च चालू, टॉर्च बंद, battery, wifi settings, bluetooth settings, sound settings, display settings, accessibility settings, notification settings, location settings, airplane mode settings, device settings, alarms, open calculator, open calendar, timer 1 minute, timer 2 minutes (1–60), टाइमर २ मिनट. Some Hindi/Hinglish aliases are supported, including वाईफाई सेटिंग खोलो, डिवाइस सेटिंग खोलो, टॉर्च चालू करो and टॉर्च बंद करो. Notification settings opens this app’s settings. Flashlight commands request the rear torch only after confirmation; Firangi requests off on leaving this screen, emergency stop or after one minute. Device controls remain available if that fails. Settings are opened only; no setting is changed automatically. App commands ask Android to choose a compatible app, which may receive that request. Review each action before running it.")
        Text("Text stays in this screen's memory; your keyboard provider may process it. Do not enter secrets.")
        OutlinedTextField(value = input, onValueChange = {
            if (it.length <= 80) { input = it; pending = null }
        }, label = { Text("Type a supported phrase") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        Button(onClick = {
            pending = LocalCommands.parse(input)
            pendingEpoch = StopRegistry.global.snapshot()
            status = if (pending == null) "Phrase not supported. No action was performed." else "Review the action below."
        }) { Text("Review command") }
        pending?.let { command ->
            Text("Confirm: ${command.label}. ${if (command.command == LocalCommand.TIMER) "The clock app might start the timer immediately." else ""}")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = {
                    pending = null
                    if (!ForegroundPresence.activityResumed || StopRegistry.global.snapshot() != pendingEpoch) status = "Action cancelled; review it again."
                    else status = LocalCommandExecutor.execute(context, command, flashlight, pendingEpoch)
                }) { Text("Confirm action") }
                OutlinedButton(onClick = { pending = null; status = "Action cancelled." }) { Text("Cancel") }
            }
        }
        if (status.isNotEmpty()) Text(status)
        LocalTaskPlanSection(context, flashlight)
        AppIdentitySection()
        Text("Human verification: complete any CAPTCHA yourself in the original app or site, or use its accessibility option. Firangi does not read, solve, fill or submit it.")
        DocumentChecklistSection()
        PdfViewSection()
        FileShareSection()
        TextShareSection()
        DownloadSection()
        Text("Camera math, PDF reading or translation, and task history are not available in this preview.")
        OutlinedButton(onClick = onBack) { Text("Back") }
    }
    if (confirmRecognition) AlertDialog(onDismissRequest = { confirmRecognition = false }, title = { Text("Start recognition?") },
        text = { Text("The selected system on-device recognition service will receive microphone audio for one utterance and may display a transcript here. Firangi requests a stop after 20 seconds. Firangi requests on-device recognition but cannot verify the provider's behavior or network use. No backend fallback or automatic commands. Leaving this screen or Stop / clear requests cancellation and clears the displayed transcript. The mic self-test will be stopped.") },
        dismissButton = { TextButton(onClick = { confirmRecognition = false }) { Text("Cancel") } },
        confirmButton = { TextButton(onClick = {
            confirmRecognition = false
            speech.stop("Speech preview stopped.")
            recognition.start(recognitionLanguage, recognitionEpoch)
        }) { Text("Start") } })
    if (confirmSpeech) AlertDialog(onDismissRequest = { confirmSpeech = false }, title = { Text("Play speech sample?") },
        text = { Text("The selected system text-to-speech engine receives a fixed sample. Firangi requests a voice marked as not requiring a network, but cannot enforce how that engine handles data. Leaving this screen or Stop speech requests playback stop. Continue?") },
        dismissButton = { TextButton(onClick = { confirmSpeech = false }) { Text("Cancel") } },
        confirmButton = { TextButton(onClick = {
            confirmSpeech = false
            recognition.cancel("Recognition stopped."); transcript = ""
            if (ForegroundPresence.activityResumed) speech.play(SpeechOptions(sample, speed, pitch), speechEpoch)
            else speechStatus = "Open the screen to play a sample."
        }) { Text("Play") } })
}
