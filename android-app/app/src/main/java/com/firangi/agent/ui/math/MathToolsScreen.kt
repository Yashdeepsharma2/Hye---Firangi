package com.firangi.agent.ui.math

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
import org.json.JSONObject

/** Manual calculator. It sends only submitted form fields to the backend, never the agent or a model. */
@Composable
fun MathToolsScreen(client: SessionClient, onBack: () -> Unit, onSessionChanged: () -> Unit) {
    val scope = rememberCoroutineScope()
    val lifecycle = LocalLifecycleOwner.current
    var operation by remember { mutableStateOf(MathOperation.ARITHMETIC) }
    var language by remember { mutableStateOf("en") }
    var first by remember { mutableStateOf("") }
    var second by remember { mutableStateOf("") }
    var third by remember { mutableStateOf("") }
    var inclusive by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var output by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var epoch by remember { mutableLongStateOf(0L) }

    fun clear() { first = ""; second = ""; third = ""; status = ""; output = ""; epoch++ }
    fun t(en: String, hi: String): String = if (language == "hi") hi else en
    DisposableEffect(lifecycle) {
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
        Text(t("Calculation: ${operation.label}", "गणना: ${operation.labelHi}"))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            TextButton(enabled = !busy, onClick = {
                clear(); operation = MathOperation.entries[(operation.ordinal + 1) % MathOperation.entries.size]
            }) { Text(t("Change calculation", "गणना बदलें")) }
            TextButton(enabled = !busy, onClick = { language = if (language == "en") "hi" else "en"; output = ""; status = "" }) {
                Text(t("Language: English", "भाषा: हिंदी"))
            }
        }
        OutlinedTextField(value = first, onValueChange = { if (it.length <= limit) { first = it; output = "" } },
            label = { Text(labels[0]) }, enabled = !busy, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (labels.size > 1) OutlinedTextField(value = second, onValueChange = { if (it.length <= 20) { second = it; output = "" } },
            label = { Text(labels[1]) }, enabled = !busy, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (labels.size > 2) OutlinedTextField(value = third, onValueChange = { if (it.length <= 20) { third = it; output = "" } },
            label = { Text(labels[2]) }, enabled = !busy, singleLine = true, modifier = Modifier.fillMaxWidth())
        if (operation == MathOperation.GST) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Switch(checked = inclusive, onCheckedChange = { inclusive = it; output = "" }, enabled = !busy)
            Text(t("Amount already includes GST", "राशि में जीएसटी पहले से शामिल है"))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(enabled = !busy, onClick = {
                val fields = MathForm.build(operation, language, first, second, third, inclusive)
                if (fields == null) status = t("Check the values and supported format.", "मान और समर्थित प्रारूप जाँचें।")
                else {
                    val submittedAt = epoch
                    busy = true; status = t("Calculating…", "गणना हो रही है…"); output = ""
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
            OutlinedButton(enabled = !busy, onClick = { clear() }) { Text(t("Clear", "साफ़ करें")) }
        }
        if (status.isNotEmpty()) Text(status)
        if (output.isNotEmpty()) Text(output)
        OutlinedButton(enabled = !busy, onClick = onBack) { Text(t("Back", "वापस")) }
    }
}
