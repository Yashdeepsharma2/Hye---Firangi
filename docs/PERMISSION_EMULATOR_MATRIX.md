# Permission dashboard emulator evidence and limits

Tasks 231–243 include tests that need real device, OEM, OS dialog or independent
accessibility evidence. The checks below are deliberately narrower. Already
checked tasks remain checked on their earlier evidence; a synthetic test is not
used to close the remaining tasks.

The manual Android permission matrix runs on disposable Google API x86_64
emulators at API 28, 32, 33 and 35. On [run #53135591873](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53135591873),
all four targeted matrix jobs passed five cases with zero skips each: initial
microphone/notification dashboard status vs platform APIs, overlay app-op
change with simulated lifecycle resume, independent synthetic notification
channels, dashboard heading/control semantics at 2x font, and explanatory
UI/cancel actions. The full API 35 Android debug suite in the same run passed 108 cases without
skips; the four targeted matrix jobs do not exercise actual permission dialogs, all OS versions, physical
devices or manufacturer settings. Android APIs used by the status checks are
also used by the app, so they are not an independent platform implementation.

The dashboard now explains after a denied runtime-permission callback that an
app-settings change may be needed if the prompt no longer appears. An internal
injected-callback Compose test passed in the full API 35 debug suite in
[run #53135193992](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53135193992).
It does not show a system permission dialog and does not establish permanent
denial behavior. Earlier attempts to automate the actual dialog failed on the
emulator and were removed rather than counted as passing evidence. Attempts to
simulate application-notification blocking with `appops` also failed to change
the reported notification state; that fixture was removed. No claim is made
about why the platform behaved that way. See the failed matrix and debug jobs
in #53134194156 and #53133940533.

Remaining work includes OS-native notification and microphone grant/deny and
permanent-denial flows, feature-channel settings changes and foreground service
behavior, as well as representative physical OEM devices and independent
TalkBack/accessibility and language review. This matrix never starts a real
microphone or reads private notifications. The CI fixture uses no deployment
secrets and does not prove release signing or production readiness.
