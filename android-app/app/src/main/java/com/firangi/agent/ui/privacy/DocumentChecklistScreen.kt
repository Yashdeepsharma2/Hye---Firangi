package com.firangi.agent.ui.privacy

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

/** In-memory self-check only; no document picker, sharing, passwords or persistence. */
@Composable
fun DocumentChecklistSection() {
    val lifecycle = LocalLifecycleOwner.current
    var checklist by remember { mutableStateOf(DocumentChecklist()) }
    var language by remember { mutableStateOf(ChecklistLanguage.ENGLISH) }
    fun t(en: String, hi: String) = if (language == ChecklistLanguage.HINDI) hi else en
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_PAUSE) { checklist = DocumentChecklist(); language = ChecklistLanguage.ENGLISH }
        }
        lifecycle.lifecycle.addObserver(observer)
        onDispose { lifecycle.lifecycle.removeObserver(observer); checklist = DocumentChecklist(); language = ChecklistLanguage.ENGLISH }
    }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(t("Document privacy reminders", "दस्तावेज़ गोपनीयता याद दिलाएँ"), style = MaterialTheme.typography.titleMedium)
        OutlinedButton(onClick = { language = if (language == ChecklistLanguage.ENGLISH) ChecklistLanguage.HINDI else ChecklistLanguage.ENGLISH }) {
            Text(t("Language: English (change)", "भाषा: हिंदी (बदलें)"))
        }
        Text(t("Optional self-check only. Choices stay in this screen's memory and are cleared on pause. Never enter a password or upload a document here.",
            "यह केवल वैकल्पिक स्व-जाँच है। विकल्प स्क्रीन की मेमोरी में रहते हैं और स्क्रीन रुकने पर साफ़ होते हैं। यहाँ पासवर्ड न डालें या दस्तावेज़ अपलोड न करें।"))
        OutlinedButton(onClick = {
            val next = when (checklist.kind) {
                DocumentKind.NOT_SELECTED -> DocumentKind.IDENTITY
                DocumentKind.IDENTITY -> DocumentKind.PDF
                DocumentKind.PDF -> DocumentKind.OTHER
                DocumentKind.OTHER -> DocumentKind.NOT_SELECTED
            }
            checklist = checklist.selectKind(next)
        }) { Text(t("Document type", "दस्तावेज़ का प्रकार") + ": " + when (checklist.kind) {
            DocumentKind.NOT_SELECTED -> t("not selected", "नहीं चुना")
            DocumentKind.IDENTITY -> t("identity document", "पहचान पत्र")
            DocumentKind.PDF -> "PDF"
            DocumentKind.OTHER -> t("other", "अन्य")
        } + t(" (tap to change)", " (बदलने के लिए दबाएँ)")) }
        if (checklist.kind == DocumentKind.IDENTITY) OutlinedButton(onClick = {
            checklist = checklist.selectIdentity(when (checklist.identity) {
                IdentityChoice.NOT_SELECTED -> IdentityChoice.MASKED
                IdentityChoice.MASKED -> IdentityChoice.FULL
                IdentityChoice.FULL -> IdentityChoice.NOT_SELECTED
            })
        }) { Text(t("Intended ID version", "पहचान पत्र का इच्छित रूप") + ": " + when (checklist.identity) {
            IdentityChoice.NOT_SELECTED -> t("not selected", "नहीं चुना")
            IdentityChoice.MASKED -> t("masked", "छिपे विवरण वाला")
            IdentityChoice.FULL -> t("full", "पूरा")
        } + t(" (tap to change)", " (बदलने के लिए दबाएँ)")) }
        if (checklist.kind == DocumentKind.PDF) OutlinedButton(onClick = {
            checklist = checklist.selectPassword(when (checklist.password) {
                PasswordChoice.NOT_SELECTED -> PasswordChoice.PASSWORD_PROTECTED
                PasswordChoice.PASSWORD_PROTECTED -> PasswordChoice.NOT_PASSWORD_PROTECTED
                PasswordChoice.NOT_PASSWORD_PROTECTED -> PasswordChoice.NOT_SELECTED
            })
        }) { Text(t("PDF password status", "PDF पासवर्ड स्थिति") + ": " + when (checklist.password) {
            PasswordChoice.NOT_SELECTED -> t("not selected", "नहीं चुना")
            PasswordChoice.PASSWORD_PROTECTED -> t("password-protected", "पासवर्ड लगा है")
            PasswordChoice.NOT_PASSWORD_PROTECTED -> t("not password-protected", "पासवर्ड नहीं लगा है")
        } + t(" (tap to change)", " (बदलने के लिए दबाएँ)")) }
        OutlinedButton(onClick = { checklist = checklist.copy(recipientReviewedByUser = !checklist.recipientReviewedByUser) }) {
            Text(if (checklist.recipientReviewedByUser)
                t("I marked the recipient reviewed (tap to undo)", "मैंने प्राप्तकर्ता जाँचने का संकेत दिया (वापस लेने के लिए दबाएँ)")
            else t("I have not marked the recipient reviewed (tap to change)", "मैंने प्राप्तकर्ता जाँचने का संकेत नहीं दिया (बदलने के लिए दबाएँ)"))
        }
        checklist.reminders(language).forEach { Text(it) }
        OutlinedButton(onClick = { checklist = DocumentChecklist() }) { Text(t("Clear reminder choices", "चुने गए विकल्प साफ़ करें")) }
    }
}
