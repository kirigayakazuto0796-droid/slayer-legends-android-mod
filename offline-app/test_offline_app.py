from pathlib import Path
import re
import unittest


APP = Path(__file__).with_name("index.html")
ANDROID_MANIFEST = APP.parents[1] / "android-app/app/src/main/AndroidManifest.xml"
ANDROID_ACTIVITY = (
    APP.parents[1]
    / "android-app/app/src/main/java/org/slayerlegends/offlineprofile/MainActivity.java"
)
ANDROID_GRADLE = APP.parents[1] / "android-app/app/build.gradle.kts"


class OfflineAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = APP.read_text(encoding="utf-8")

    def test_app_is_self_contained_and_has_no_network_clients(self):
        html = self.html
        self.assertIn("localStorage.getItem", html)
        self.assertIn("localStorage.setItem", html)
        for network_api in ("fetch(", "XMLHttpRequest", "WebSocket", "EventSource"):
            with self.subTest(api=network_api):
                self.assertNotIn(network_api, html)
        self.assertNotRegex(html, r"(?:src|href)=['\"]https?://")

    def test_app_has_local_profile_and_backup_actions(self):
        for action in (
            'id="load"',
            'id="save"',
            'id="create-snapshot"',
            'id="restore-snapshot"',
            'id="import-profile"',
            'id="export-profile"',
            'id="delete-profile"',
        ):
            with self.subTest(action=action):
                self.assertIn(action, self.html)

    def test_content_security_policy_blocks_network_access(self):
        self.assertRegex(
            self.html,
            re.compile(r"default-src 'none'.*form-action 'none'", re.DOTALL),
        )

    def test_android_wrapper_is_offline_and_persists_locally(self):
        manifest = ANDROID_MANIFEST.read_text(encoding="utf-8")
        activity = ANDROID_ACTIVITY.read_text(encoding="utf-8")
        self.assertNotIn("android.permission.INTERNET", manifest)
        self.assertIn('setBlockNetworkLoads(true)', activity)
        self.assertIn('public String getProfiles()', activity)
        self.assertIn('public boolean setProfiles(String json)', activity)
        self.assertIn('getPreferences(MODE_PRIVATE)', activity)
        self.assertIn('setBlockNetworkLoads(true)', activity)

    def test_android_build_bundles_the_offline_html(self):
        gradle_file = ANDROID_GRADLE.read_text(encoding="utf-8")
        self.assertIn('"../../offline-app/index.html"', gradle_file)
        self.assertIn("dependsOn(copyOfflineUi)", gradle_file)


if __name__ == "__main__":
    unittest.main()
