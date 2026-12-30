package com.firangi.agent.ui.privacy

/** Manual planning reminders only; no file, recipient, password, or network is accessed. */
enum class DocumentKind { NOT_SELECTED, IDENTITY, PDF, OTHER }
enum class IdentityChoice { NOT_SELECTED, MASKED, FULL }
enum class PasswordChoice { NOT_SELECTED, PASSWORD_PROTECTED, NOT_PASSWORD_PROTECTED }
enum class ChecklistLanguage { ENGLISH, HINDI }

data class DocumentChecklist(
    val kind: DocumentKind = DocumentKind.NOT_SELECTED,
    val identity: IdentityChoice = IdentityChoice.NOT_SELECTED,
    val password: PasswordChoice = PasswordChoice.NOT_SELECTED,
    val recipientReviewedByUser: Boolean = false,
) {
    /** Switching kind also clears the unverified recipient assertion. */
    fun selectKind(value: DocumentKind): DocumentChecklist = DocumentChecklist(kind = value)

    fun selectIdentity(value: IdentityChoice): DocumentChecklist =
        if (kind == DocumentKind.IDENTITY) copy(identity = value) else this

    fun selectPassword(value: PasswordChoice): DocumentChecklist =
        if (kind == DocumentKind.PDF) copy(password = value) else this

    /** Static guidance reflects user choices, not actual document or recipient verification. */
    fun reminders(language: ChecklistLanguage = ChecklistLanguage.ENGLISH): List<String> {
        fun t(en: String, hi: String) = if (language == ChecklistLanguage.HINDI) hi else en
        return buildList {
            add(t("This is a reminder only. Firangi does not inspect, redact, encrypt or share a document here.",
                "यह केवल याद दिलाने के लिए है। Firangi यहाँ दस्तावेज़ की जाँच, गोपन, एन्क्रिप्शन या साझाकरण नहीं करता।"))
            add(if (recipientReviewedByUser)
                t("You marked the recipient as reviewed; Firangi has not verified their identity or address.",
                    "आपने प्राप्तकर्ता जाँचने का संकेत दिया है; Firangi ने उनकी पहचान या पता सत्यापित नहीं किया है।")
            else t("Before sharing, independently verify the recipient and their address.",
                "साझा करने से पहले प्राप्तकर्ता और उनका पता स्वतंत्र रूप से जाँचें।"))
            when (kind) {
                DocumentKind.NOT_SELECTED -> add(t("Choose a document type to see relevant reminders.",
                    "संबंधित याद दिलाने वाले संदेश देखने के लिए दस्तावेज़ का प्रकार चुनें।"))
                DocumentKind.IDENTITY -> when (identity) {
                    IdentityChoice.NOT_SELECTED -> add(t("Choose masked or full ID only after checking the recipient's requirements.",
                        "प्राप्तकर्ता की ज़रूरत जाँचने के बाद ही छिपे विवरण वाला या पूरा पहचान पत्र चुनें।"))
                    IdentityChoice.MASKED -> add(t("Check that the masked version is accepted and that unwanted details are actually concealed.",
                        "जाँचें कि छिपे विवरण वाला पहचान पत्र स्वीकार है और अनचाही जानकारी सच में छिपी है।"))
                    IdentityChoice.FULL -> add(t("Share a full ID only when necessary; independently review the recipient and contents.",
                        "पूरा पहचान पत्र केवल ज़रूरत होने पर साझा करें; प्राप्तकर्ता और जानकारी स्वतंत्र रूप से जाँचें।"))
                }
                DocumentKind.PDF -> when (password) {
                    PasswordChoice.NOT_SELECTED -> add(t("Check whether the PDF is password-protected before sharing it.",
                        "साझा करने से पहले जाँचें कि PDF पर पासवर्ड है या नहीं।"))
                    PasswordChoice.PASSWORD_PROTECTED -> add(t("Share the password separately through a trusted channel; do not enter it here.",
                        "पासवर्ड किसी भरोसेमंद माध्यम से अलग साझा करें; उसे यहाँ न डालें।"))
                    PasswordChoice.NOT_PASSWORD_PROTECTED -> add(t("The PDF may be readable by anyone who receives it; review its contents before sharing.",
                        "PDF पाने वाला कोई भी व्यक्ति उसे पढ़ सकता है; साझा करने से पहले उसकी जानकारी जाँचें।"))
                }
                DocumentKind.OTHER -> add(t("Review the entire document for sensitive information before sharing.",
                    "साझा करने से पहले पूरे दस्तावेज़ में संवेदनशील जानकारी जाँचें।"))
            }
        }
    }
}
