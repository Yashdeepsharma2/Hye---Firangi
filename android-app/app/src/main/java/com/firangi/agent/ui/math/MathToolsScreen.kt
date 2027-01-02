package com.firangi.agent.ui.math

import android.content.Context
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.core.safety.StopRegistry
import com.firangi.agent.voice.ForegroundPresence
import kotlinx.coroutines.launch
import org.json.JSONObject

/** Manual calculator. It sends only submitted form fields to the backend, never the agent or a model. */
@Composable
fun MathToolsScreen(client: SessionClient, onBack: () -> Unit, onSessionChanged: () -> Unit) {
    val factory = remember { { context: Context, report: (MathSpeechStatus) -> Unit -> MathSpeech(context, report) } }
    MathToolsScreenContent(client, onBack, onSessionChanged, factory)
}

/** Allows controlled speech testing without starting an actual system provider. */
@Composable
internal fun MathToolsScreenContent(client: SessionClient, onBack: () -> Unit, onSessionChanged: () -> Unit,
                                    speechFactory: (Context, (MathSpeechStatus) -> Unit) -> MathSpeechControl) {
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current
    var operation by remember(client) { mutableStateOf(MathOperation.ARITHMETIC) }
    var language by remember(client) { mutableStateOf("en") }
    var first by remember(client) { mutableStateOf("") }
    var second by remember(client) { mutableStateOf("") }
    var third by remember(client) { mutableStateOf("") }
    var inclusive by remember(client) { mutableStateOf(false) }
    var status by remember(client) { mutableStateOf("") }
    var output by remember(client) { mutableStateOf("") }
    var busy by remember(client) { mutableStateOf(false) }
    var epoch by remember(client) { mutableLongStateOf(0L) }
    var spokenResult by remember(client) { mutableStateOf<MathResultDetails?>(null) }
    var speechStatus by remember(client) { mutableStateOf<MathSpeechStatus?>(null) }
    var confirmSpeech by remember(client) { mutableStateOf(false) }
    var speechEpoch by remember(client) { mutableLongStateOf(-1L) }
    var speechUiEpoch by remember(client) { mutableLongStateOf(-1L) }
    var speechLanguage by remember(client) { mutableStateOf("en") }
    val speech = remember(context, speechFactory, client) { speechFactory(context) { speechStatus = it } }

    fun clearResult() {
        output = ""; spokenResult = null; confirmSpeech = false; speechStatus = null; epoch++
        speech.stop()
    }
    fun clear() { first = ""; second = ""; third = ""; status = ""; clearResult() }
    fun t(en: String, hi: String): String = if (language == "hi") hi else en
    DisposableEffect(lifecycle, speech, client) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) clear() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); clear() }
    }

    val labels = when (operation) {
        MathOperation.ARITHMETIC -> listOf(t("Expression (e.g. 2 + 3 * 4)", "व्यंजक (जैसे 2 + 3 * 4)"))
        MathOperation.LINEAR -> listOf(t("a (signed)", "a (धनात्मक या ऋणात्मक)"), t("b (signed)", "b (धनात्मक या ऋणात्मक)"), "c (ax + b = c)")
        MathOperation.PERCENTAGE -> listOf(t("Part", "भाग"), t("Whole", "कुल"))
        MathOperation.GST -> listOf(t("Amount", "राशि"), t("GST rate percent", "जीएसटी दर प्रतिशत"))
        MathOperation.EMI -> listOf(t("Principal", "मूलधन"), t("Annual rate percent", "वार्षिक दर प्रतिशत"), t("Months (1–360)", "महीने (1–360)"))
    }
    val limit = if (operation == MathOperation.ARITHMETIC) 160 else 20
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(t("Study calculator", "अध्ययन कैलकुलेटर"), style = MaterialTheme.typography.headlineMedium)
        Text(t("Submitting sends these values to the Firangi backend, not a model. Do not enter personal or secret information. Your keyboard provider may process input.", "गणना भेजने पर ये मान Firangi सर्वर को जाते हैं, किसी मॉडल को नहीं। निजी या गुप्त जानकारी न डालें। कीबोर्ड प्रदाता इनपुट को प्रोसेस कर सकता है।"))
        Text(t("GST and EMI are estimates, not financial or tax advice. Verify results independently.", "जीएसटी और ईएमआई केवल अनुमान हैं, वित्तीय या कर सलाह नहीं। परिणाम स्वतंत्र रूप से जाँचें।"))
        Text(t("Clear removes the form and current result, not separately saved temporary answers. A submitted request may still finish on the server.", "साफ़ करने से फ़ॉर्म और वर्तमान उत्तर हटते हैं, अलग से रखे अस्थायी उत्तर नहीं। भेजा गया अनुरोध सर्वर पर पूरा हो सकता है।"))
        Text(t("Calculation: ${operation.label}", "गणना: ${operation.labelHi}"))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            TextButton(enabled = !busy, onClick = {
                clear(); operation = MathOperation.entries[(operation.ordinal + 1) % MathOperation.entries.size]
            }) { Text(t("Change calculation", "गणना बदलें")) }
            TextButton(enabled = !busy, onClick = { clearResult(); language = if (language == "en") "hi" else "en"; status = "" }) {
                Text(t("Language: English", "भाषा: हिंदी"))
            }
        }
        OutlinedTextField(value = first, onValueChange = { if (it.length <= limit) { first = it; status = ""; clearResult() } },
            label = { Text(labels[0]) }, enabled = !busy, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (labels.size > 1) OutlinedTextField(value = second, onValueChange = { if (it.length <= 20) { second = it; status = ""; clearResult() } },
            label = { Text(labels[1]) }, enabled = !busy, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (labels.size > 2) OutlinedTextField(value = third, onValueChange = { if (it.length <= 20) { third = it; status = ""; clearResult() } },
            label = { Text(labels[2]) }, enabled = !busy, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (operation == MathOperation.GST) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Switch(checked = inclusive, onCheckedChange = { inclusive = it; status = ""; clearResult() }, enabled = !busy)
            Text(t("Amount already includes GST", "राशि में जीएसटी पहले से शामिल है"))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(enabled = !busy, onClick = {
                val fields = MathForm.build(operation, language, first, second, third, inclusive)
                if (fields == null) status = t("Check the values and supported format.", "मान और समर्थित प्रारूप जाँचें।")
                else {
                    clearResult()
                    val submittedAt = epoch
                    busy = true; status = t("Calculating…", "गणना हो रही है…")
                    scope.launch {
                        try {
                            val body = JSONObject().apply { fields.forEach { (key, value) -> put(key, value) } }
                            val result = client.protectedCall("/tools/math", body)
                            if (result.signal != null) onSessionChanged()
                            if (epoch == submittedAt && lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
                                if (result.status == 200 && result.body != null) {
                                    val steps = result.body.optJSONArray("steps")
                                    val stepValues = if (steps == null || steps.length() !in 1..10) null
                                        else (0 until steps.length()).map { steps.opt(it) }
                                    val parsed = MathResultPresentation.parse(result.body.opt("answer"), stepValues,
                                        result.body.opt("approximate"))
                                    if (parsed == null) {
                                        output = ""
                                        status = t("Calculator returned an invalid response.", "कैलकुलेटर का उत्तर अमान्य है।")
                                    } else {
                                        val answerLabel = if (parsed.approximate) t("Approximate answer", "लगभग उत्तर") else t("Answer", "उत्तर")
                                        output = (listOf("$answerLabel: ${parsed.answer}") + parsed.steps).joinToString("\n")
                                        spokenResult = parsed
                                        status = ""
                                    }
                                } else status = when (result.status) {
                                    400, 422 -> t("Unsupported calculation or values.", "यह गणना या मान समर्थित नहीं हैं।")
                                    429 -> t("Too many requests. Please wait.", "बहुत अधिक अनुरोध हैं। कृपया प्रतीक्षा करें।")
                                    else -> t("Calculator unavailable; check your connection and session.", "कैलकुलेटर उपलब्ध नहीं है; कनेक्शन और सत्र जाँचें।")
                                }
                            }
                        } finally { busy = false }
                    }
                }
            }) { Text(t("Calculate", "गणना करें")) }
            OutlinedButton(onClick = { clear() }) { Text(t("Clear", "साफ़ करें")) }
        }
        if (status.isNotEmpty()) Text(status, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        if (output.isNotEmpty()) Text(output, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        val availableSpeech = spokenResult
        if (availableSpeech != null && MathSpeechText.build(availableSpeech.answer, availableSpeech.approximate, language) != null) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(enabled = !busy, onClick = {
                    speechEpoch = StopRegistry.global.snapshot()
                    speechUiEpoch = epoch
                    speechLanguage = language
                    confirmSpeech = true
                }) { Text(t("Read answer aloud", "उत्तर सुनें")) }
                OutlinedButton(onClick = { speech.stop(MathSpeechStatus.STOPPED) }) { Text(t("Stop speech", "बोलना रोकें")) }
            }
        }
        speechStatus?.let { current ->
            val message = when (current) {
                MathSpeechStatus.UNAVAILABLE -> t("Speech unavailable; review the answer.", "आवाज़ उपलब्ध नहीं है; उत्तर जाँचें।")
                MathSpeechStatus.STOPPED -> t("Answer speech stopped.", "उत्तर सुनाना रोक दिया गया।")
                MathSpeechStatus.STARTING -> t("Starting the system speech engine…", "सिस्टम वॉइस सेवा शुरू हो रही है…")
                MathSpeechStatus.ENGINE_UNAVAILABLE -> t("Speech engine unavailable.", "वॉइस सेवा उपलब्ध नहीं है।")
                MathSpeechStatus.NO_VOICE -> t("No suitable locally marked voice is available.", "उपयुक्त स्थानीय चिह्नित वॉइस उपलब्ध नहीं है।")
                MathSpeechStatus.FINISHED -> t("Answer speech finished.", "उत्तर सुनाना पूरा हुआ।")
                MathSpeechStatus.FAILED -> t("Answer speech failed.", "उत्तर सुनाना असफल हुआ।")
                MathSpeechStatus.READING -> t("Reading the answer using system speech.", "सिस्टम वॉइस से उत्तर सुनाया जा रहा है।")
                MathSpeechStatus.TIMED_OUT -> t("Answer speech timed out.", "उत्तर सुनाने का समय समाप्त हुआ।")
            }
            Text(message, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        }
        key(client) { MathAnswerHistory(spokenResult, language) }
        OutlinedButton(onClick = onBack) { Text(t("Back", "वापस")) }
    }
    val confirmation = spokenResult
    if (confirmSpeech && confirmation != null) AlertDialog(
        onDismissRequest = { confirmSpeech = false },
        title = { Text(t("Read answer aloud?", "उत्तर सुनाएँ?")) },
        text = { Text(t(
            "The selected system speech engine receives this answer and people nearby may hear it. Firangi requests a locally marked voice but cannot verify the provider's privacy or network behavior. Continue?",
            "सिस्टम की वॉइस सेवा को यह उत्तर मिलेगा और आसपास के लोग इसे सुन सकते हैं। Firangi स्थानीय वॉइस का अनुरोध करता है, लेकिन सेवा की गोपनीयता या नेटवर्क उपयोग की गारंटी नहीं दे सकता। आगे बढ़ें?"
        )) },
        dismissButton = { TextButton(onClick = { confirmSpeech = false }) { Text(t("Cancel", "रद्द करें")) } },
        confirmButton = { TextButton(onClick = {
            confirmSpeech = false
            if (speechUiEpoch == epoch && speechLanguage == language && spokenResult === confirmation &&
                StopRegistry.global.snapshot() == speechEpoch && ForegroundPresence.activityResumed && lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED))
                speech.play(confirmation.answer, confirmation.approximate, speechLanguage, speechEpoch)
            else status = t("Answer changed, speech was stopped, or the screen is inactive. Review again.", "उत्तर बदल गया, आवाज़ रोक दी गई या स्क्रीन सक्रिय नहीं है। फिर से जाँचें।")
        }) { Text(t("Read answer", "उत्तर सुनाएँ")) } }
    )
}
