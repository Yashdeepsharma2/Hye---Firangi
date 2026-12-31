package com.firangi.agent.ui.plans

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

/** Informational only: no account data, checkout, code entry or network requests. */
@Composable
fun PlanPreviewScreen(onBack: () -> Unit) {
    var hindi by remember { mutableStateOf(false) }
    fun t(en: String, hi: String) = if (hindi) hi else en
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(t("Plan examples", "प्लान के उदाहरण"), style = MaterialTheme.typography.headlineMedium,
            modifier = Modifier.semantics { heading() })
        OutlinedButton(onClick = { hindi = !hindi }) { Text(t("Language: English (change)", "भाषा: हिंदी (बदलें)")) }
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
                    Text(t("Example: ₹${plan.priceRupees} / month", "उदाहरण: ₹${plan.priceRupees} / महीना"))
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
