# User-directed app identity comparison — limited emulator tests

The local tools source adds an optional read-only identity snapshot for a
manually entered package: package name, Android UID and SHA-256 digest of its
current single APK signing certificate. A subsequent user-initiated check
compares these fields to the in-memory snapshot. Disabled apps, unavailable
packages, ambiguous/multiple signers and invalid records fail closed. No broad
package visibility permission is added: on Android 11+ the system can hide an
installed package, in which case the feature reports it unavailable. Signature
rotation can also change the snapshot. Checking is done off the UI thread; a
pause/disposal, the Clear button and Stop clear visible state and invalidate late results.
A comparison remains bound to the Stop epoch of its original capture. A Stop
callback requests UI clearing on the main thread, so display removal is not
instantaneous. An already-started PackageManager query may finish.

This comparison is **not an independent trust or publisher verification**. An
attacker-controlled package can be consistently signed; a matching UID/signature
is not proof of a benign app, current screen or window, account, field, recipient,
transaction, or user intent. Uninstall/reinstall, Android profiles/shared UIDs,
package visibility, platform behavior, app updates and signing-certificate
rotation must be reviewed and tested. No external trust anchor, signer allowlist,
active-window/node verification, user-selected intent resolution or action
binding is implemented. Results are process-local and are not authorization for
an accessibility action. The setup-only accessibility service still cannot
retrieve windows or perform gestures, and general automation remains disabled.

Run [#53303896275](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303896275)
passed pure comparison/validation tests, six synthetic UI/own-app PackageManager
instrumentation cases and Android debug assembly on API 35. These tests do not
verify third-party packages, OEMs, multi-profile, package updates/reinstalls,
all races, independent security or physical devices.
