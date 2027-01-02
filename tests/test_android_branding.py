"""Source-level checks only; Android build and launcher rendering need separate tests."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ANDROID = "{http://schemas.android.com/apk/res/android}"
RES = ROOT / "android-app/app/src/main/res"


class AndroidBrandingTest(unittest.TestCase):
    def test_manifest_and_adaptive_icon_reference_existing_resources(self):
        manifest = ET.parse(ROOT / "android-app/app/src/main/AndroidManifest.xml").getroot()
        application = manifest.find("application")
        self.assertEqual(application.get(ANDROID + "icon"), "@mipmap/ic_launcher")
        self.assertEqual(application.get(ANDROID + "roundIcon"), "@mipmap/ic_launcher")
        adaptive = ET.parse(RES / "mipmap-anydpi-v26/ic_launcher.xml").getroot()
        self.assertEqual(adaptive.tag, "adaptive-icon")
        self.assertEqual(adaptive.find("background").get(ANDROID + "drawable"), "@color/launcher_background")
        self.assertEqual(adaptive.find("foreground").get(ANDROID + "drawable"), "@drawable/ic_launcher_foreground")
        colors = ET.parse(RES / "values/launcher_colors.xml").getroot()
        self.assertEqual(colors.find("color[@name='launcher_background']").text, "#060B20")

    def test_webp_assets_present_for_logo_and_launcher_densities(self):
        assets = [RES / "drawable-nodpi/firangi_logo.webp", RES / "drawable-nodpi/ic_launcher_foreground.webp"]
        assets += [RES / f"mipmap-{density}/ic_launcher.webp" for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi")]
        for path in assets:
            with self.subTest(path=path):
                data = path.read_bytes()
                self.assertGreater(len(data), 20)
                self.assertEqual(data[:4], b"RIFF")
                self.assertEqual(data[8:12], b"WEBP")

    def test_logo_is_decorative_next_to_the_app_name(self):
        shell = (ROOT / "android-app/app/src/main/java/com/firangi/agent/ui/navigation/AppShell.kt").read_text()
        self.assertIn("painterResource(R.drawable.firangi_logo)", shell)
        self.assertIn("contentDescription = null", shell)
        self.assertIn('Text("Firangi", style = MaterialTheme.typography.headlineLarge)', shell)


if __name__ == "__main__":
    unittest.main()
