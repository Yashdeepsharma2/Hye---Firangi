import com.firangi.agent.automation.PreviewSafetyTest
import com.firangi.agent.voice.WakeConfigTest

fun main() {
    val preview = PreviewSafetyTest()
    preview.duplicateNodesAndOutOfBoundsAreRejected()
    preview.overlappingActionsAreAmbiguousAndCannotBeDispatched()
    preview.sensitiveLabelsAreSuppressedButNotAGeneralPrivacyGuarantee()
    WakeConfigTest().variantsAreConfigurationValuesNotRecognition()
    println("Preview test methods passed via host JUnit shim; no Android or actual JUnit runner.")
}
