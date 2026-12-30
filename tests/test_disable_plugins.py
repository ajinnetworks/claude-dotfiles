"""Tests for setup/disable-plugins.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup" / "disable-plugins.py"


class DisablePluginsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.claude = pathlib.Path(self.tmp.name) / ".claude"
        self.settings = self.claude / "settings.json"
        self.add_skill("council")

    def add_skill(self, name: str):
        folder = self.claude / "skills" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("x", encoding="utf-8")

    def run_script(self) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT)], env={**os.environ, "HOME": self.tmp.name},
                              capture_output=True, text=True, check=False)

    def plugins(self) -> dict:
        return json.loads(self.settings.read_text(encoding="utf-8"))["enabledPlugins"]

    def test_it_should_disable_the_plugin_when_the_personal_skill_exists(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.assertIs(self.plugins()["council@synced"], False)

    def test_it_should_keep_the_plugin_when_the_personal_skill_is_missing(self):
        result = self.run_script()
        self.assertNotIn("code-tour@synced", self.plugins())
        self.assertIn("code-tour", result.stdout)

    def test_it_should_keep_plugins_whose_replacement_is_another_plugin(self):
        # Synced plugins arrive after install.sh, so a replacing plugin (slack, competitors) cannot be checked here
        self.run_script()
        self.assertNotIn("slack-by-salesforce@synced", self.plugins())
        self.assertNotIn("competitor-alternatives@synced", self.plugins())

    def test_it_should_disable_nothing_when_no_personal_skill_is_installed(self):
        (self.claude / "skills" / "council" / "SKILL.md").unlink()
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.plugins(), {})

    def test_it_should_keep_v1_when_the_personal_taste_skill_is_missing(self):
        self.run_script()
        self.assertNotIn("design-taste-frontend-v1@synced", self.plugins())
        self.add_skill("design-taste-frontend")
        self.run_script()
        self.assertIs(self.plugins()["design-taste-frontend-v1@synced"], False)

    def test_it_should_keep_other_settings_and_explicit_choices(self):
        self.settings.write_text(json.dumps({"env": {"A": "한글"}, "enabledPlugins": {
            "egm@egm": True, "council@synced": True}}), encoding="utf-8")
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(json.loads(self.settings.read_text(encoding="utf-8"))["env"], {"A": "한글"})
        self.assertIs(self.plugins()["egm@egm"], True)
        self.assertIs(self.plugins()["council@synced"], True)

    def test_it_should_change_nothing_on_a_second_run(self):
        self.run_script()
        first = self.settings.read_text(encoding="utf-8")
        self.run_script()
        self.assertEqual(self.settings.read_text(encoding="utf-8"), first)

    def test_it_should_fail_without_overwriting_invalid_settings(self):
        self.settings.write_text("{broken", encoding="utf-8")
        self.assertNotEqual(self.run_script().returncode, 0)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{broken")

    def test_install_should_run_it_after_the_parts(self):
        text = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("setup/disable-plugins.py", text)
        self.assertGreater(text.index("setup/disable-plugins.py"), text.index("for part in $START_PARTS"))


if __name__ == "__main__":
    unittest.main()
