package com.firangi.agent.ui.sharing

import android.app.Activity
import android.content.ClipData
import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.activity.result.contract.ActivityResultContract

/** A single SAF selection; provider MIME filtering is not proof of file contents. */
internal class OpenPdfDocument : ActivityResultContract<Unit, Uri?>() {
    override fun createIntent(context: Context, input: Unit): Intent =
        Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/pdf")

    override fun parseResult(resultCode: Int, intent: Intent?): Uri? =
        if (resultCode == Activity.RESULT_OK) intent?.data else null
}

/** A read-only, one-URI system chooser. The receiving app can retain or upload a copy. */
internal object PdfView {
    fun chooser(uri: Uri): Intent {
        require(uri.scheme == "content" && !uri.authority.isNullOrBlank() && !uri.authority!!.contains('@'))
        val clip = ClipData.newRawUri("", uri)
        val view = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/pdf")
            clipData = clip
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        return Intent.createChooser(view, "Choose a PDF viewer").apply {
            clipData = clip
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
    }
}
