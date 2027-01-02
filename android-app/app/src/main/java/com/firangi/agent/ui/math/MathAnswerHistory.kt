package com.firangi.agent.ui.math

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner

/** Explicitly saved answers only, temporary and local to this composition. */
@Composable
internal fun MathAnswerHistory(result: MathResultDetails?, language: String) {
    val lifecycle = LocalLifecycleOwner.current
    var answers by remember { mutableStateOf<List<Pair<String, Boolean>>>(emptyList()) }
    fun t(en: String, hi: String) = if (language == "hi") hi else en
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_PAUSE) answers = emptyList() }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); answers = emptyList() }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(t("Temporary answer list", "अस्थायी उत्तर सूची"), style = MaterialTheme.typography.titleMedium)
        Text(t("Optional: save up to five answers on this screen only. Inputs and steps are not saved in this list. Leaving or pausing clears it; this is not secure erasure or durable history. Do not save sensitive results.",
            "वैकल्पिक: केवल इस स्क्रीन पर पाँच उत्तर तक रखें। इसमें इनपुट और चरण नहीं रखे जाते। स्क्रीन छोड़ने या रुकने पर सूची साफ़ होती है; यह सुरक्षित मिटाना या स्थायी इतिहास नहीं है। संवेदनशील उत्तर न रखें।"))
        OutlinedButton(enabled = result != null && answers.size < 5, onClick = {
            if (result != null && answers.size < 5) answers = answers + (result.answer to result.approximate)
        }) { Text(t("Save current answer temporarily", "वर्तमान उत्तर अस्थायी रूप से रखें")) }
        answers.forEachIndexed { index, answer ->
            Text(t("Saved answer", "सहेजा उत्तर") + " ${index + 1}: " + (if (answer.second) "≈ " else "") + answer.first)
            OutlinedButton(onClick = { answers = answers.filterIndexed { itemIndex, _ -> itemIndex != index } }) {
                Text(t("Remove answer", "उत्तर हटाएँ") + " ${index + 1}")
            }
        }
        if (answers.isNotEmpty()) OutlinedButton(onClick = { answers = emptyList() }) {
            Text(t("Clear saved answers", "सहेजे उत्तर साफ़ करें"))
        }
    }
}
