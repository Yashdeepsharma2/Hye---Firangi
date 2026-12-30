package com.firangi.agent.ui.plans

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/** Informational only: no account data, checkout, code entry or network requests. */
@Composable
fun PlanPreviewScreen(onBack: () -> Unit) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Plan examples", style = MaterialTheme.typography.headlineMedium)
        Text("Planning preview only — not for sale. These sample prices and limits may change and do not reflect your account or an active subscription.")
        PlanPreviewData.examples.forEach { plan ->
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(plan.name, style = MaterialTheme.typography.titleLarge)
                    Text("Example: ₹${plan.priceRupees} / month")
                    Text("Planning limits: ${plan.tasks} tasks / month; ${plan.steps} steps / task")
                    Text("No entitlement or expiry information available.")
                }
            }
        }
        Text("UPI, purchase, activation codes, quotas, expiry and purchase history are not available. Do not send payment or enter an activation code.")
        OutlinedButton(onClick = onBack) { Text("Back") }
    }
}
