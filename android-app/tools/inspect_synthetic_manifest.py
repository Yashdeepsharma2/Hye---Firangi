#!/usr/bin/env python3
"""Selected merged-manifest checks for the throwaway prod-flavor fixture."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID = "{http://schemas.android.com/apk/res/android}"


def inspect(path: Path) -> None:
    root = ET.parse(path).getroot()
    if root.get("package") != "com.firangi.agent":
        raise ValueError("Unexpected package")
    application = root.find("application")
    if application is None:
        raise ValueError("Missing application")
    for key, value in {"allowBackup": "false", "fullBackupContent": "false", "usesCleartextTraffic": "false",
                       "networkSecurityConfig": "@xml/network_security_config", "dataExtractionRules": "@xml/data_extraction_rules"}.items():
        if application.get(ANDROID + key) != value:
            raise ValueError("Unexpected application attribute")
    if application.get(ANDROID + "debuggable", "false") != "false" or application.get(ANDROID + "testOnly", "false") != "false":
        raise ValueError("Synthetic release is debuggable or test-only")
    permissions = {element.get(ANDROID + "name") for element in root if element.tag in ("uses-permission", "uses-permission-sdk-23")}
    forbidden = {"CAMERA", "READ_CONTACTS", "CALL_PHONE", "READ_SMS", "SEND_SMS", "RECEIVE_SMS", "MANAGE_EXTERNAL_STORAGE"}
    if permissions & {"android.permission." + name for name in forbidden}:
        raise ValueError("Unexpected sensitive permission")
    services = {node.get(ANDROID + "name"): node for node in application.findall("service")}
    def component(suffix: str):
        absolute = services.get("com.firangi.agent." + suffix)
        return absolute if absolute is not None else services.get("." + suffix)
    for name, permission in (("core.accessibility.FirangiAccessibilityService", "android.permission.BIND_ACCESSIBILITY_SERVICE"),
                             ("core.notifications.OtpNotificationListener", "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE")):
        node = component(name)
        if node is None or node.get(ANDROID + "exported") != "true" or node.get(ANDROID + "permission") != permission:
            raise ValueError("Unexpected protected service boundary")
    for name in ("core.capture.ProjectionService", "overlay.OverlayService", "voice.MicSelfTestService"):
        node = component(name)
        if node is None or node.get(ANDROID + "exported") != "false":
            raise ValueError("Unexpected internal service boundary")
    activities = application.findall("activity")
    main = [node for node in activities if node.get(ANDROID + "name") in (".MainActivity", "com.firangi.agent.MainActivity")]
    if len(main) != 1 or main[0].get(ANDROID + "exported") != "true":
        raise ValueError("Unexpected main activity")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected merged synthetic manifest")
    try:
        inspect(Path(sys.argv[1]))
    except ValueError as exc:
        print("::error title=Synthetic manifest inspection::" + str(exc)[:200].replace("%", "%25"))
        raise SystemExit(1) from None
    except (OSError, ET.ParseError):
        raise SystemExit("Synthetic manifest inspection failed") from None
    print("::notice title=Synthetic merged manifest::Selected package, backup, cleartext, permission and component boundaries checked; not a full review")
