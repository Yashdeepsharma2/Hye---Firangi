# Performance and OEM test plan (phases 92–93)

No performance measurements or OEM tests have been run. The current build has no wake-word engine or continuous wake listening; it is not possible to measure wake-word idle power. The projection session creates a virtual display with a **null surface**, so it reads no frames; there is currently no ImageReader to profile or close. The bitmap helper accepts caller-supplied bitmaps and is not connected to capture. An optimization should not be claimed effective without representative device measurements.

## Resource review and measurements (92)

The bitmap helper bounds source geometry and JPEG buffer size, clears its temporary encoded sink, and recycles distinct intermediate bitmaps in `finally`. Fake-bitmap host tests cover crop, scaling, codec-failure and output-limit control flow; fake recycle flags do not demonstrate native memory release, codec behavior or zeroization. Projection source calls `VirtualDisplay.release`, unregisters the callback and stops projection during teardown; failure preserves overlay suppression where possible. Source inspection is not proof of device lifecycle cleanup. No ImageReader is currently constructed. No latency, memory, battery or thermal target has been measured or promised.

Before a release, use dedicated physical devices and a controlled signed test build. Record device model, Android/OEM build, app version, charging state, battery health, screen brightness, thermal state, network conditions and permissions. With user consent and synthetic data:

1. Capture an idle baseline with the app stopped, then an equal-duration foreground idle period and each implemented opt-in preview separately; record memory, process count, CPU, wakeups and battery/thermal behavior with Android Studio/OS tools. Repeat runs in randomized order and report elapsed time and uncertainty, not just a single battery percentage.
2. Exercise repeated start, pause, resume-with-new-consent and stop of the no-frame projection, overlay dismissal, rotation, backgrounding, task removal, permission revocation and process death. Observe foreground notifications and controls; compare memory/threads before and after, including native/graphics allocations. No automatic restart or persistent background capability should be assumed.
3. On synthetic bitmaps, profile bounded crop/resize/JPEG at supported device sizes, failure cases and repeated operations. Confirm memory returns toward baseline after references are released; inspect native allocations as well as JVM heap. Do not use private screenshots or rely on garbage collection as secure deletion.
4. If real capture or wake detection is later implemented, separately measure ImageReader/image/surface cleanup, wake model memory/CPU/power and false positives/negatives. Define budgets and acceptance criteria before sampling. Do not infer these values from the current no-frame/no-wake prototypes.

Record results in a controlled test report: **device/build, scenario, run count/duration, baseline, peak and post-stop memory, CPU, battery measurement method, temperature, outcome, logs with sensitive data removed, issue and retest**. Until then every performance target is **not measured**.

## OEM compatibility matrix (93)

| Family | Device / OS build | Permissions, overlay, listener, projection | Wake / real actions | Status |
| --- | --- | --- | --- | --- |
| Samsung | Not selected | Not tested | Not implemented | Not tested |
| Xiaomi / Redmi / POCO (including HyperOS) | Not selected | Not tested | Not implemented | Not tested |
| Oppo / Realme | Not selected | Not tested | Not implemented | Not tested |
| Vivo | Not selected | Not tested | Not implemented | Not tested |

For each available device, test explicit grant, denial, revoke in Settings and app resume; separately test Android notification permission/channel, notification listener, overlay, setup-only accessibility and one-time projection consent. Verify background/foreground transitions, screen lock, process death, task removal, stop controls and power restrictions. Verify no screen frames or automatic accessibility actions occur in this build. Record exact OS and vendor build, steps, expected and observed results, evidence with sensitive data removed, and severity. OS and vendor settings vary; do not generalize one device's results across a family or require users to disable platform security. Optional battery exemptions need explicit informed choice and are not a guarantee of operation. See `OEM_PERMISSION_GUIDE.md`.
