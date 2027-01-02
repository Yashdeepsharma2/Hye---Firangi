# Edge handle, glow and avatar previews (Phases 42–45)

**Experimental, not a production assistant.** Selected debug builds and synthetic API 35 emulator tests have run (see tracker); physical-device and production release checks have not. Manual wake, avatar states and border colors are **visual previews only**: they do not start the microphone, listen for speech, process OTPs, run tasks or call the backend. The real wake engine, voice-state wiring, task state machine, capture safety and background reliability remain later work. Do not infer that a preview label describes an actual action.

The older pill/snap descriptions below are historical; the current genie uses
the free-positioning behavior described in the final section.

## Using the short-lived preview

In the Permission dashboard, explicitly grant display-over-other-apps permission and choose **Start edge preview**. The non-exported overlay service starts only from a user action; it is not a foreground service and can be killed by Android, when the app task is removed, on lockout/sign-out, or by its two-minute timer. **Stop overlay** on the dashboard closes it. The panel, floating STOP window and dashboard provide stop controls; the panel also has **Close panel**. Opening system settings from the dashboard and requesting screen-capture consent stops this preview first. This is not universal protection against overlays obscuring other applications or system surfaces; The current no-frame projection session blocks and removes this app's overlay; actual screenshot/action integration and verified capture safety remain pending.

The handle draws a slim colored pill inside a 48dp by 80dp touch window. Drag it to move vertically or across the screen; release snaps to the nearest physical left/right edge. Tap opens the avatar panel and sets the **Listening — preview** visual state, without initiating real listening. After five idle seconds the visible pill dims and partially tucks over 350ms; its touch window remains the same size, which can intercept touches near the edge even when the pill is barely visible. Drag/tap restores it. A screen-reader user is offered tap, move-to-opposite-edge, move-up and move-down actions, but their availability and behavior are **not device-verified**. Edge gestures, gesture navigation, window insets/cutouts, RTL, screen readers, enlarged fonts, rotations and accessibility conflicts need real testing.

Only a side and normalized vertical fraction are stored in ordinary app-private preferences, separately for portrait and landscape; initial default for each orientation is center/right. They are layout preferences, not authorization or sensitive data, and backup is disabled for app preferences by the existing manifest rules. Writes use asynchronous best-effort preferences, so an abrupt process death can lose the latest placement. Positions are clamped on orientation/screen changes using display metrics and safe margins. Multi-window, foldables, dynamic insets and actual screen geometry may differ from those metrics. Preferences are not encrypted; OS/app data clearing or uninstall removes them. The overlay and preferences do not automatically restart after process death.

## Avatar and border

The panel cycles through eight explicit demo states: sleeping, listening, thinking, working, waiting for OTP, confirmation, done and error. Labels say **preview** and a disclosure says voice/OTP/assistant actions are inactive. Color/pulse and a moving gradient border react to these **demo states**, not actual voice state. Sleep or closing the panel requests glow removal. The floating STOP requests local service stops; it is not a guarantee that future automation, speech or remote work has stopped. See [ANDROID_OVERLAY_SAFETY.md](ANDROID_OVERLAY_SAFETY.md). The panel has a multilingual **preview** status pill and quick-chat placeholders, but no real voice-state producer or task integration; future integration must use actual authoritative state, distinguish paused/error conditions, and never present preview data as real activity.

The glow uses four narrow `TYPE_APPLICATION_OVERLAY` windows rather than a full-screen window. Each is configured `FLAG_NOT_TOUCHABLE`/`FLAG_NOT_FOCUSABLE` with window alpha 0.3 and is removed when sleeping or when the service stops. **These flags are not a guarantee that touches reach the app underneath:** Android 12+ may block touches through untrusted overlays based on window opacity, overlapping windows, UID, OEM policy and other circumstances. The handle and demo panel are intentionally touchable and can cover other UI. Do not use this preview during security-sensitive prompts, payments or input; users can stop it. Review real platform behavior, overlay security, captured screenshots, assistive technology and battery/animation costs before release. Animations and visual styling are experimental and not a substitute for accessible controls.

## Verification

- `android-app/tools/run_overlay_host_checks.sh` compiles the actual pure Kotlin geometry/state model and exercises snap, clamping, degenerate screens, fractional restoration and all eight preview states. It passed using Kotlin 2.0.21 and an isolated JDK 17. This does not exercise Android windows or real gestures.
- `android-app/tools/run_overlay_api_check.sh` type-checks the non-Compose `OverlayModel`, `EdgeHandleView` and `GlowBorder` against a caller-supplied Android API jar. It passed against an API 35 jar from the third-party [Sable/android-platforms](https://github.com/Sable/android-platforms) repository (Git blob `2d6652edf0fb6046a23638f3a2f2c6246c745b08`), not a verified official SDK. This is a compile-only check, not an Android Gradle build. `OverlayService` was additionally type-checked with simplified local Compose/lifecycle/flow stubs; that cannot establish compatibility with real dependencies.
- Python host checks inspect source/manifest wiring. Hosted API 35 debug Gradle/JVM and emulator tests exercised synthetic tap/drag, accessibility-action semantics and permission revocation; see `panding.md` for run-specific evidence. These do not verify real touch delivery, physical devices or a release build.

Before acceptance, test APIs 26/32/33/34/35 and representative OEMs: drag/snap/cancel/multitouch, tapping and accessibility actions, idle tuck and animation scale, preference restoration across rotation/restart, all small/large screens, edge/back gestures, system bars/cutouts/RTL/foldables, touch-through and Android 12 obscuring rules, overlay permission revocation, settings/consent interactions, panel/animation cleanup, process kill and two-minute stop. Test real voice state and privacy-safe capture hiding when those integrations exist. Independent security, usability and Play policy review remains necessary.

See [internal overlay risk review](OVERLAY_RISK_REVIEW.md) for source-level security and accessibility limitations; independent review remains open.

## Genie floating avatar — limited emulator verification

The previous edge-pill implementation described above was replaced in the
working source with the user-supplied genie, converted into transparent WebP
mouth-open and mouth-closed frames. The draggable overlay window is 84 × 84 dp;
release keeps its bounded position rather than snapping to an edge. X/Y position
is saved separately by orientation, with migration from the earlier side setting.
It is constrained to Android's reported display area and 32 dp vertical margins;
this is not a guarantee for system bars, gesture regions, cutouts, foldables,
other apps or all OEM/window configurations. The larger touchable window can
obscure/intercept other apps. The dashboard explicitly starts the preview and
it retains the two-minute timeout, permission watch and separate STOP control.

Only Firangi's own fixed-sample TTS and calculator-answer TTS notify the avatar
on their `onStart`, stop, completion, error or timeout paths. While notified as
speaking, the view alternates two mouth images; this is a visual approximation,
not phoneme synchronization, detection of all device audio, or proof that sound
was audible. It carries no speech content. Tapping the avatar opens only the
existing labeled demo panel; it does not start listening, read another app,
type, or execute tasks. Accessibility window retrieval and gestures remain
explicitly disabled. There is no general assistant/automation implementation.

Run [#53303896275](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53303896275)
built the new source and passed 145 API 35 emulator cases without skips. Five
view tests include frame decoding, synthetic drag and accessibility callbacks;
an activity test checks service status through rotation. JVM and fake speech
checks also passed. These do not prove actual overlay touch delivery, position
restoration, audible speech synchronization, TalkBack, placement on all devices,
or physical-device/OEM behavior. Do not present this as production-ready.
