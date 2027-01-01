# User-controlled file sharing

The experimental local tools screen allows a user to pick one openable document,
review a warning and explicitly request Android's share sheet. The user selects
the recipient app in Android; they must verify the final recipient inside that
app. Firangi does not identify or validate the recipient, inspect the document,
redact it, encrypt it or guarantee deletion. A recipient can copy or forward it.
The picker, chooser, provider and receiving application are outside Firangi's
control. The checklist above this feature is only a reminder, not enforcement.

The selection is held only in memory and cleared on pause, screen disposal,
explicit clear and before the one-shot handoff; a pending picker may return
across the expected activity pause. A stop epoch invalidates a pending selection.
The app doesn't request persisted access or automatically retry a failed handoff.
Only a readable `content:` URI with a nonempty authority is accepted. The send
intent and chooser carry a single URI and a read grant; no write, prefix or
persistable grant is requested. Android and the selected provider ultimately
control URI grant behavior. Once handed off, stop or clearing the selection
cannot recall access or copies, or cancel work already performed by another app.

Verification: workflow run 53151657465 built the debug and synthetic release
fixtures and passed 114 API 35 emulator instrumentation cases without skips,
including five file-sharing cases. Synthetic Compose picker/chooser fixtures
cover confirmation, cancel, stale callbacks, stop/expired permission and failure.
An explicit test receiver in the separate test APK read the selected synthetic
URI, while a sibling URI and write grant were denied by Android. This is not an
end-to-end test of the actual document picker or share sheet, third-party
providers/apps, real recipient identity, long-term grants, physical/OEM devices,
accessibility, or an independent privacy review. Debug builds contain a
non-exported synthetic test provider; release builds do not.
