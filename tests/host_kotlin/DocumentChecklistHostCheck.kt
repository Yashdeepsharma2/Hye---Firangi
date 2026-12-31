import com.firangi.agent.ui.privacy.*

fun main() {
    val initial = DocumentChecklist()
    check(initial.kind == DocumentKind.NOT_SELECTED)
    check(initial.reminders().any { it.contains("does not inspect") })
    check(initial.reminders().any { it.contains("verify the recipient") })
    check(initial.selectIdentity(IdentityChoice.FULL) == initial)
    check(initial.selectPassword(PasswordChoice.PASSWORD_PROTECTED) == initial)

    val id = initial.selectKind(DocumentKind.IDENTITY).selectIdentity(IdentityChoice.MASKED)
    check(id.reminders().any { it.contains("actually concealed") })
    val full = id.selectIdentity(IdentityChoice.FULL).copy(recipientReviewedByUser = true)
    check(full.reminders().any { it.contains("only when necessary") })
    check(full.reminders().any { it.contains("has not verified") })

    val pdf = full.selectKind(DocumentKind.PDF)
    check(pdf.identity == IdentityChoice.NOT_SELECTED && !pdf.recipientReviewedByUser)
    check(pdf.reminders().any { it.contains("Check whether") })
    val protected = pdf.selectPassword(PasswordChoice.PASSWORD_PROTECTED)
    check(protected.reminders().any { it.contains("separately") && it.contains("do not enter") })
    check(protected.reminders(ChecklistLanguage.HINDI).any { it.contains("पासवर्ड") && it.contains("यहाँ न डालें") })
    val unprotected = pdf.selectPassword(PasswordChoice.NOT_PASSWORD_PROTECTED)
    check(unprotected.reminders().any { it.contains("anyone who receives") })
    val other = unprotected.selectKind(DocumentKind.OTHER)
    check(other.password == PasswordChoice.NOT_SELECTED)
    check(other.reminders().any { it.contains("sensitive information") })
    println("Document reminder checks passed (no Android UI, file, recipient, encryption or sharing).")
}
