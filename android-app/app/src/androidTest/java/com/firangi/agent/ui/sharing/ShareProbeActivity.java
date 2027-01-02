package com.firangi.agent.ui.sharing;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Process;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

/** Receiver in the test APK/UID. Uses only platform classes in its separate process. */
public final class ShareProbeActivity extends Activity {
    @SuppressWarnings("deprecation")
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        Uri selected = getIntent().getParcelableExtra(Intent.EXTRA_STREAM);
        if (selected == null && Intent.ACTION_VIEW.equals(getIntent().getAction())) selected = getIntent().getData();
        Uri sibling = selected == null ? null : selected.buildUpon().path("/sibling").build();
        boolean contentsOk = false;
        try (InputStream in = getContentResolver().openInputStream(selected);
             ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[64];
            int n;
            while ((n = in.read(buffer)) != -1) out.write(buffer, 0, n);
            contentsOk = "Synthetic fixture only".equals(new String(out.toByteArray(), StandardCharsets.UTF_8));
        } catch (Exception ignored) { }
        Intent result = new Intent()
            .putExtra("selected_read", granted(selected, Intent.FLAG_GRANT_READ_URI_PERMISSION))
            .putExtra("sibling_read", granted(sibling, Intent.FLAG_GRANT_READ_URI_PERMISSION))
            .putExtra("selected_write", granted(selected, Intent.FLAG_GRANT_WRITE_URI_PERMISSION))
            .putExtra("contents_ok", contentsOk);
        PendingIntent reply = getIntent().getParcelableExtra("fixture_result");
        try { if (reply != null) reply.send(this, 0, result); } catch (PendingIntent.CanceledException ignored) { }
        finish();
    }
    private boolean granted(Uri uri, int flag) {
        return uri != null && checkUriPermission(uri, Process.myPid(), Process.myUid(), flag) == PackageManager.PERMISSION_GRANTED;
    }
}
