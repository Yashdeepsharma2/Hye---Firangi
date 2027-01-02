#!/usr/bin/env python3
"""Report synthetic emulator test failures and reject empty/skipped test runs."""
import re
from collections import Counter
import sys
from pathlib import Path
from xml.etree import ElementTree


def annotation(message):
    message = re.sub(r"[\x00-\x1f\x7f]", " ", message)[:800].replace("%", "%25")
    print(f"::error title=Emulator instrumentation::{message}")


# Full names prevent a similarly named test in another package from satisfying coverage.
REQUIRED_CLASSES = {
    "com.firangi.agent.core.notifications.NotificationListenerLifecycleTest": 1,
    "com.firangi.agent.core.safety.ForegroundShortcutTest": 1,
    "com.firangi.agent.core.session.SessionClientNetworkTest": 12,
    "com.firangi.agent.core.supabase.SupabaseAuthClientTest": 13,
    "com.firangi.agent.ui.supabase.SupabaseAuthScreenTest": 2,
    "com.firangi.agent.ui.supabase.SupabaseModeLaunchTest": 1,
    "com.firangi.agent.ui.plans.PlanCatalogUiTest": 7,
    "com.firangi.agent.ui.profile.ProfileUiTest": 8,
    "com.firangi.agent.ui.math.MathToolsUiTest": 8,
    "com.firangi.agent.ui.math.MathSpeechPreflightTest": 1,
    "com.firangi.agent.ui.format.IndianNumberFormatInstrumentedTest": 1,
    "com.firangi.agent.overlay.OverlayTaskRemovalTest": 2,
    "com.firangi.agent.overlay.AvatarPreviewAccessibilityTest": 1,
    "com.firangi.agent.ui.permissions.RealSettingsReturnTest": 1,
    "com.firangi.agent.voice.MicrophoneConsentUiTest": 2,
    "com.firangi.agent.voice.RecognitionPreflightTest": 2,
    "com.firangi.agent.ui.security.SecureWindowTest": 1,
    "com.firangi.agent.voice.LocalCommandsUiTest": 9,
    "com.firangi.agent.ui.sharing.FileShareUiTest": 5,
    "com.firangi.agent.ui.sharing.DownloadUiTest": 8,
    "com.firangi.agent.ui.sharing.PdfViewUiTest": 6,
    "com.firangi.agent.ui.sharing.TextShareUiTest": 4,
    "com.firangi.agent.voice.LocalTaskPlanUiTest": 3,
    "com.firangi.agent.ui.targets.AppIdentityUiTest": 6,
    "com.firangi.agent.ui.math.MathAnswerHistoryTest": 2,
    "com.firangi.agent.ui.sharing.DownloadManagerNetworkTest": 1,
    "com.firangi.agent.ui.security.LockoutAccessibilityTest": 2,
    "com.firangi.agent.ui.permissions.PermissionAccessibilityTest": 1,
    "com.firangi.agent.ui.permissions.PermissionDenialUiTest": 1,
    "com.firangi.agent.ui.permissions.PermissionSnapshotTest": 1,
}


def main(directory, supabase_only=False):
    reports = list(Path(directory).rglob("TEST-*.xml"))
    cases = []
    for report in reports:
        cases.extend(ElementTree.parse(report).getroot().iter("testcase"))
    if not cases:
        annotation("No instrumentation test cases were reported")
        raise SystemExit(1)
    failed = []
    skipped = []
    for case in cases:
        name = (case.get("classname") or "") + "." + (case.get("name") or "")
        if case.find("skipped") is not None:
            skipped.append(name)
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        if failure is not None:
            failed.append(name)
            annotation("Failed: " + name)
            # Android test fixtures contain only synthetic inputs, not secrets.
            lines = (failure.text or "").splitlines()
            relevant = [line for line in lines if "com.firangi.agent" in line][:2]
            for line in lines[:3] + relevant:
                annotation(line)
    for name in skipped:
        annotation("Skipped: " + name)
    identities = [(case.get("classname") or "", case.get("name") or "") for case in cases]
    if len(identities) != len(set(identities)):
        annotation("Duplicate instrumentation test identities")
        failed.append("duplicate test identities")
    full_counts = Counter(classname for classname, _ in identities)
    required = ({key: value for key, value in REQUIRED_CLASSES.items()
                 if key.startswith("com.firangi.agent.core.supabase.") or key.startswith("com.firangi.agent.ui.supabase.")}
                if supabase_only else REQUIRED_CLASSES)
    for name, minimum in required.items():
        if full_counts[name] < minimum:
            annotation(f"Required instrumentation class missing cases: {name}")
            failed.append(name)
    # Short, fixed-name coverage evidence remains visible through check-run
    # annotations even where runner log archives cannot be retrieved.
    tracked = ("OverlayPermissionTest", "OverlaySettingsNavigatorTest", "OverlayResumeTest",
               "PermissionDisclosureTest", "PermissionDenialUiTest", "PermissionSnapshotTest", "AccessibilityBindingTest", "EdgeHandleViewTest",
               "FeatureChannelsTest", "FeedbackPreferencesTest", "FeedbackControlsTest", "SignOutUiTest",
               "NotificationListenerLifecycleTest", "ForegroundShortcutTest", "MicrophoneConsentUiTest",
               "LockoutAccessibilityTest", "PermissionAccessibilityTest", "OverlayTaskRemovalTest",
               "AvatarPreviewAccessibilityTest", "RealSettingsReturnTest", "SessionClientNetworkTest", "SupabaseAuthClientTest", "SupabaseAuthScreenTest", "SupabaseModeLaunchTest", "PlanCatalogUiTest", "ProfileUiTest", "IndianNumberFormatInstrumentedTest", "MathToolsUiTest", "MathSpeechPreflightTest", "MathAnswerHistoryTest", "LocalCommandsUiTest", "FileShareUiTest", "DownloadUiTest", "PdfViewUiTest", "TextShareUiTest", "LocalTaskPlanUiTest", "AppIdentityUiTest", "DownloadManagerNetworkTest", "RecognitionPreflightTest", "SecureWindowTest")
    counts = Counter((case.get("classname") or "").rsplit(".", 1)[-1] for case in cases)
    coverage = ", ".join(f"{name}={counts[name]}" for name in tracked)
    print(f"::notice title=Emulator coverage::cases={len(cases)}, failed={len(failed)}, skipped={len(skipped)}; {coverage}")
    if failed or skipped:
        raise SystemExit(1)
    print(f"Emulator reported {len(cases)} passing instrumentation tests with no skips")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--supabase-only"):
        raise SystemExit("Expected instrumentation report directory and optional --supabase-only")
    main(sys.argv[1], supabase_only=len(sys.argv) == 3)
