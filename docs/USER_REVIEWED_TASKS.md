# Reviewed local steps and text handoff — limited emulator tests

This is **not a general assistant**, autonomous agent or cross-app automation.
The accessibility service still cannot read windows or dispatch gestures and no
component types or submits into a different app. Agent endpoints remain disabled.

## Local task steps

The local tools source can queue up to five of the existing exact local commands
(e.g. battery, flashlight, settings, timer). It stores parsed proposals in memory,
not an AI plan. The user must separately review and confirm each action; no next
step is started automatically. A reviewed step is consumed before dispatch and
is never automatically retried. Output reports a request, not proof of the
system app's outcome. A user must acknowledge having personally checked the
result before reviewing another step; this is still not independent proof of
success. Stop rather than proceeding if the result is uncertain. Starting a
system activity can pause the screen; remaining steps are then cleared. Stop invalidates the queue/review and requests the local
flashlight to stop; actions already sent to Android can still complete or fail.
A Stop race immediately after a preflight check cannot undo an external action.

This is not comprehensive authorization, a guarantee about recipient or app
identity, a task completion check, persistent task history, a scheduler, or
natural-language task understanding. User confirmation does not make payments,
messages, calls or arbitrary automation safe; none are implemented here.

## User-controlled text handoff

The local tools source lets the user enter and review bounded Unicode text and
explicitly ask Android to show a plain-text share sheet. It never uses the
clipboard, chooses a recipient, types into a field or submits a form. The user
chooses the receiving app; Android, the keyboard, receiving app and recipient may
retain/transmit copies. No secret-detection or recipient-authentication claim is
made. Do not enter passwords, OTPs or confidential information. Form and pending
review clear on pause/dispose or request; immutable strings and OS copies cannot
be securely erased. A stale Stop epoch rejects confirmation; an already-requested
handoff cannot be recalled. No automatic retry or delivery confirmation is made.

Run [#53303896275](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303896275)
passed Android debug/JVM checks and API 35 emulator cases, including four
injected text-share UI and three fake local-task UI cases. Actual chooser and
recipient apps, IME, general accessibility, lifecycle races, OEM behavior and
physical devices remain unverified. Do not treat these changes as a completed production task
system or proof that a user-facing action happened.

## App identity comparison

A separate optional, read-only app-package identity comparison is described in
`docs/APP_TARGET_IDENTITY.md`. It is not bound to the command queue or to an
active window, and cannot authorize, type or click in another app.
