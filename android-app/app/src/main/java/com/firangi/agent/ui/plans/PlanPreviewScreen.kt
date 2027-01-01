package com.firangi.agent.ui.plans

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.firangi.agent.core.session.SessionClient
import com.firangi.agent.ui.format.IndianNumberFormat
import kotlinx.coroutines.launch
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

/** Examples remain separate from the optional authenticated, read-only server catalog. */
@Composable
fun PlanPreviewScreen(client: SessionClient? = null, onSessionChanged: () -> Unit = {}, onBack: () -> Unit) {
    var hindi by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    val lifecycle = LocalLifecycleOwner.current
    var catalog by remember(client) { mutableStateOf<List<CatalogPlan>?>(null) }
    var catalogMessage by remember(client) { mutableStateOf("") }
    var busy by remember(client) { mutableStateOf(false) }
    var epoch by remember(client) { mutableLongStateOf(0) }
    DisposableEffect(lifecycle, client) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) { epoch++; catalog = null; catalogMessage = ""; busy = false }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); epoch++ }
    }
    fun t(en: String, hi: String) = if (hindi) hi else en
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(t("Plan examples", "प्लान के उदाहरण"), style = MaterialTheme.typography.headlineMedium,
            modifier = Modifier.semantics { heading() })
        OutlinedButton(onClick = { hindi = !hindi }) { Text(t("Language: English (change)", "भाषा: हिंदी (बदलें)")) }
        if (client != null) {
            Text(t("Server catalog (read only)", "सर्वर सूची (केवल देखने के लिए)"),
                style = MaterialTheme.typography.titleLarge, modifier = Modifier.semantics { heading() })
            Text(t("Server prices are informational only. Purchasing, activation and quota enforcement are not available. Do not send payment.",
                "सर्वर की कीमतें केवल जानकारी के लिए हैं। खरीद, सक्रियण और कोटा लागू करना उपलब्ध नहीं है। भुगतान न भेजें।"))
            OutlinedButton(enabled = !busy, modifier = Modifier.testTag("catalog_load"), onClick = {
                busy = true; catalog = null; catalogMessage = ""; epoch++
                val requested = epoch
                scope.launch {
                    val response = client.protectedCall("/plans")
                    if (response.signal != null) onSessionChanged()
                    if (epoch == requested && lifecycle.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED)) {
                        catalog = if (response.status == 200) CatalogPresentation.parse(response.body) else null
                        catalogMessage = when {
                            response.status == 429 -> "rate"
                            response.status != 200 -> "unavailable"
                            catalog == null -> "invalid"
                            catalog!!.isEmpty() -> "empty"
                            else -> ""
                        }
                        busy = false
                    }
                }
            }) { Text(if (busy) t("Loading…", "लोड हो रहा है…") else t("Load server catalog", "सर्वर सूची देखें")) }
            val message = when (catalogMessage) {
                "rate" -> t("Too many requests; please wait.", "बहुत अधिक अनुरोध हैं; कृपया प्रतीक्षा करें।")
                "unavailable" -> t("Server catalog unavailable.", "सर्वर सूची उपलब्ध नहीं है।")
                "invalid" -> t("Invalid catalog response.", "सर्वर सूची का उत्तर अमान्य है।")
                "empty" -> t("No plans are currently listed.", "अभी कोई प्लान सूचीबद्ध नहीं है।")
                else -> ""
            }
            if (message.isNotEmpty()) Text(message, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            catalog?.forEach { plan ->
                Card(Modifier.fillMaxWidth().testTag("server_plan_${plan.id}")) {
                    Column(Modifier.padding(16.dp)) {
                        Text(plan.name, style = MaterialTheme.typography.titleMedium, modifier = Modifier.semantics { heading() })
                        Text(t("Server-listed: ${IndianNumberFormat.rupees(plan.priceRupees)} / month", "सर्वर सूची: ${IndianNumberFormat.rupees(plan.priceRupees)} / महीना"))
                    }
                }
            }
        }
        Text(t("Planning preview only — not for sale. These sample prices and limits may change and do not reflect your account or an active subscription.",
            "केवल योजना का उदाहरण — बिक्री के लिए नहीं। ये नमूना कीमतें और सीमाएँ बदल सकती हैं और आपके खाते या सक्रिय सदस्यता को नहीं दर्शातीं।"))
        PlanPreviewData.examples.forEach { plan ->
            val name = if (!hindi) plan.name else when (plan.name) {
                "Starter" -> "स्टार्टर"
                "Pro" -> "प्रो"
                "Ultra" -> "अल्ट्रा"
                else -> plan.name
            }
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(name, style = MaterialTheme.typography.titleLarge, modifier = Modifier.semantics { heading() })
                    Text(t("Example: ${IndianNumberFormat.rupees(plan.priceRupees.toLong())} / month", "उदाहरण: ${IndianNumberFormat.rupees(plan.priceRupees.toLong())} / महीना"))
                    Text(t("Planning limits: ${plan.tasks} tasks / month; ${plan.steps} steps / task",
                        "योजना की उदाहरण सीमाएँ: ${plan.tasks} कार्य / महीना; ${plan.steps} चरण / कार्य"))
                    Text(t("No entitlement or expiry information available.", "अधिकार या समाप्ति की जानकारी उपलब्ध नहीं है।"))
                }
            }
        }
        Text(t("UPI, purchase, activation codes, quotas, expiry and purchase history are not available. Do not send payment or enter an activation code.",
            "UPI, खरीद, सक्रियण कोड, कोटा, समाप्ति और खरीद इतिहास उपलब्ध नहीं हैं। भुगतान न भेजें या सक्रियण कोड न डालें।"))
        OutlinedButton(onClick = onBack) { Text(t("Back", "वापस")) }
    }
}
