package com.firangi.agent.overlay

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

/** Preview artwork only: no voice, OTP, tasks or user data are connected. */
@Composable
fun AvatarPreview(state: AvatarState, language: PreviewLanguage, onLanguage: () -> Unit,
                  onNext: () -> Unit, onSleep: () -> Unit, onDismiss: () -> Unit,
                  onOpenApp: () -> Unit, onStop: () -> Unit) {
    val target = when (state) {
        AvatarState.SLEEPING -> Color(0xFF718097)
        AvatarState.LISTENING -> Color(0xFF4CDDFF)
        AvatarState.THINKING -> Color(0xFFA378FF)
        AvatarState.WORKING -> Color(0xFF4AA8FF)
        AvatarState.WAITING_OTP, AvatarState.CONFIRM -> Color(0xFFFFC644)
        AvatarState.DONE -> Color(0xFF44E79E)
        AvatarState.ERROR -> Color(0xFFFF666E)
    }
    val color by animateColorAsState(target, label = "avatar color")
    val pulse = if (state == AvatarState.SLEEPING) 0.86f else {
        val animated by rememberInfiniteTransition(label = "avatar pulse").animateFloat(
            initialValue = 0.86f, targetValue = 1f,
            animationSpec = infiniteRepeatable(tween(900), RepeatMode.Reverse), label = "avatar scale")
        animated
    }
    Surface(color = Color(0xFF151C2B), contentColor = Color.White, tonalElevation = 6.dp) {
        Column(Modifier.width(256.dp).heightIn(max = 260.dp).verticalScroll(rememberScrollState()).padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Canvas(Modifier.size(52.dp).semantics { contentDescription = "Avatar preview: ${state.label}" }) {
                val factor = if (state == AvatarState.SLEEPING) 0.86f else pulse
                drawCircle(color = color.copy(alpha = 0.22f), radius = size.minDimension * 0.5f * factor)
                drawCircle(color = color, radius = size.minDimension * 0.30f * factor)
            }
            Surface(color = Color(0xFF26364A), shape = MaterialTheme.shapes.medium,
                modifier = Modifier.fillMaxWidth().testTag("preview_status_pill").semantics { liveRegion = LiveRegionMode.Polite }) {
                Text(previewStatus(state, language), modifier = Modifier.padding(8.dp), style = MaterialTheme.typography.labelLarge)
            }
            Text("Demo only. Voice, OTP and assistant actions are not active.", style = MaterialTheme.typography.bodySmall)
            Button(onClick = onStop, colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFA61E2D)),
                modifier = Modifier.fillMaxWidth()) { Text("EMERGENCY STOP") }
            Text("Quick chat preview", style = MaterialTheme.typography.titleSmall)
            Text("Recognized text: voice not connected", style = MaterialTheme.typography.bodySmall)
            Text("Response: no assistant connected", style = MaterialTheme.typography.bodySmall)
            OutlinedButton(onClick = onOpenApp) { Text("Open app") }
            TextButton(onClick = onLanguage) { Text("Language: ${language.label}") }
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Button(onClick = onNext) { Text("Next state") }
                OutlinedButton(onClick = onSleep) { Text("Sleep") }
            }
            TextButton(onClick = onDismiss) { Text("Close panel") }
        }
    }
}
