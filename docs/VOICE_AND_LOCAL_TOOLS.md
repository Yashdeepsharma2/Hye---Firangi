# Experimental voice and local tools (phases 56–60)

**Source only, not a production assistant.** No official Android Gradle build, instrumentation, emulator or device run has validated these features. There is no wake phrase/model, continuous listening, speech-to-command bridge, backend speech fallback or autonomous actions. Entry is **Experimental local tools** on the login/home screen and session-unavailable screen (subject to the existing local integrity lockout and initial session-loading state). Microphone permission is optional and is requested separately in the permission dashboard. No feature starts merely by opening the tools screen.

## One-shot recognition preview (56)

On Android 12+ an explicit confirmation requests one utterance using the OS `createOnDeviceSpeechRecognizer` only when Android reports an on-device recognizer. The user chooses en-IN or hi-IN; a device must have a compatible service and language data installed. Hinglish/code-switch recognition, accent coverage and accuracy are **not established**. There is no network/remote fallback implemented in Firangi and no automatic command execution from the returned transcript. The app displays at most the first 300 characters in screen memory, strips ISO controls, does not intentionally log/store/send the result and clears the display on stop or activity pause. Text may still be visible to anyone viewing the screen, accessibility services, screenshots, the OS or provider. Avoid sensitive speech.

The external system recognition provider receives microphone audio. Android's on-device API and `EXTRA_PREFER_OFFLINE` express the requested mode; this app cannot independently audit or enforce a provider's network behavior, retention or data processing. The user is told this before starting. The provider or OS may handle data differently; do not promise confidentiality or network isolation. There is no bundled model. The screen requests cancellation on pause, user stop, emergency stop or a 20-second handler timeout, destroys the recognizer and rejects stale callbacks. It asks the separate mic self-test to stop first. Callbacks, timeouts, microphone release, provider behavior and races are not hard real-time guarantees; a recognizer may fail, become unavailable, or not stop immediately. An emergency-stop epoch rejects a stale pre-stop confirmation. Only currently active jobs are registered; an already displayed result is cleared via Stop/clear or on leaving the screen, not retroactively erased from other components.

## Fixed text-to-speech preview (57)

After confirmation, the app submits **only a fixed non-sensitive sample** in English or Hindi to the selected system TTS engine, with temporary speed/pitch controls (0.5–1.5). The sample spells out ₹123 and 2 + 2 in both languages; this is not a general-purpose Indian-number, currency or mathematical expression formatter. It selects a voice for the requested language that the provider marks as not requiring a network, preferring an India locale. A missing language/voice or engine failure is reported rather than falling back to an explicitly network-required voice. The provider's label is **not proof** that it does not transmit or retain data; engine behavior and availability vary. Controls and samples are not persisted. Stop, pause, emergency stop, completion and a 15-second timeout request engine shutdown; OS/provider scheduling and cancellation need device verification. No general assistant response is spoken.

## Interruption, bridge and command limits (58–59)

Starting a recognition preview requests stopping preview speech, and starting speech requests cancelling recognition. Manual stop controls and the existing foreground-focused volume/emergency stop registry request cancellation. No spoken Stop/Ruko, wake phrase detection, audio barge-in, avatar-to-mic reopening, continuous conversation, real wake-to-screen bridge, or single-/two-step voice task flow exists. The overlay/avatar remains a disconnected visual demo. A stop cannot undo already launched system activities or a clock app's action. Registry epoch checks and lifecycle callbacks are best effort, not transactional guarantees across Android processes.

## Typed local commands (60)

A bounded, exact-match grammar proposes one action only. The user sees its description and separately confirms; editing input, leaving the screen or a prior emergency-stop epoch invalidates the pending proposal. There is **no** fuzzy matching, NLP, arbitrary app launching, multi-command parsing, transcript integration or network request by the parser. Supported phrases include:

| Phrase examples | Confirmed behavior |
| --- | --- |
| `battery`, `बैटरी` | Display current battery percentage when the OS provides it. |
| `wifi settings`, `wifi kholo`, `वाईफाई सेटिंग` | Request Android Wi-Fi settings. |
| `bluetooth settings`, `ब्लूटूथ सेटिंग` | Request Android Bluetooth settings. |
| `volume settings`, `आवाज़ सेटिंग`, `brightness settings`, `ब्राइटनेस सेटिंग` | Open sound or display settings; no direct volume/brightness mutation. |
| `alarms`, `अलार्म खोलो` | Request the clock app's alarms screen. |
| `timer 1 minute`, `timer 2 minutes`, `60 minutes timer`, `एक मिनट टाइमर`, `ek minute timer` | Request a 1–60 minute timer with `EXTRA_SKIP_UI=false`. The exact integer duration is shown for confirmation and bound to the request. The receiving clock app may nevertheless start it immediately; the confirmation warns about this. |

These system intents may be handled by an installed third-party app, rejected by Android, or unavailable on a device; their subsequent behavior and network use are outside Firangi's control. The normal `SET_ALARM` permission is declared. The screen does not persist typed input, but the selected keyboard/IME can see and process it; do not type secrets. Stop is checked before launching but cannot atomically cancel an already dispatched external intent. Typed input, status and pending confirmation are cleared on activity pause or disposal; the IME/OS and JVM may retain copies. No flashlight control, arbitrary app open, direct volume/brightness setting, free-form alarm/timer parsing or connectivity toggle is implemented.

## Verification and outstanding acceptance work

- `android-app/tools/run_voice_tools_host_checks.sh`: pure Kotlin exact-match grammar, option validation and stale-consent registry checks with synthetic inputs; no Android runtime, language accuracy or privacy verification.
- `android-app/tools/run_local_command_fake_checks.sh`: intent action, exact timer duration, skip-UI flag, battery and failure mapping using synthetic Android stubs; no OS, clock app, lifecycle or device execution.
- `android-app/tools/run_recognition_fake_checks.sh`: controller lifecycle/epoch/result tests using minimal fake Android APIs; no actual microphone, provider, OS lifecycle or Android runtime is exercised.
- `android-app/tools/run_voice_tools_api_check.sh`: compile-only check for selected non-Compose Android-facing sources with an injected mic-service stub and a supplied API jar. A third-party API 35 jar was used here; this is not an official SDK/Gradle/Compose/Hilt build.
- Python source/XML tests verify limited wiring, not actual cancellation, permissions, device behavior or privacy.
- Before real use: official build and instrumentation; provider/language-pack installation and Hindi/Hinglish recognition evaluation; offline/network observation; microphone permission denial and revocation; background/foreground/process-death and rapid restart races; OS privacy controls, audio focus/call/meeting behavior, OEM/clock apps, stop during recognition or TTS, accessibility, timer side effects, battery and thermal testing; consent, provider policies and independent privacy/safety review. A real wake model, validated command VAD, safe assistant integration, full local actions and dependable barge-in remain future work.
