package com.firangi.agent.ui.sharing

import android.content.Intent
import com.firangi.agent.automation.safeUnicode

/** Bounded text supplied by the user; validation is not secret detection or recipient authentication. */
internal class TextShareSpec private constructor(val text: String) {
    override fun toString(): String = "TextShareSpec(<redacted>)"
    companion object {
        fun parse(text: String): TextShareSpec? =
            if (text.isBlank() || text.length > 2000 || !safeUnicode(text, allowWhitespace = true)) null
            else TextShareSpec(text)
    }
}

/** Only explicit sharing; does not type into other apps or select a recipient. */
internal object TextShare {
    fun chooser(spec: TextShareSpec): Intent {
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, spec.text)
        }
        return Intent.createChooser(send, "Choose an app for this text")
    }
}
