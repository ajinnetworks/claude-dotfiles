"""Tests for setup/deny-connectors.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "setup" / "deny-connectors.py"


class DenyConnectorsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.settings = pathlib.Path(self.tmp.name) / ".claude" / "settings.json"

    def run_script(self) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT)], env={**os.environ, "HOME": self.tmp.name},
                              capture_output=True, text=True, check=False)

    def write(self, text: str):
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        self.settings.write_text(text, encoding="utf-8")

    def denied(self) -> list:
        return json.loads(self.settings.read_text(encoding="utf-8"))["deniedMcpServers"]

    def test_it_should_create_settings_when_missing(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.assertIn({"serverName": "Close"}, self.denied())

    def test_it_should_keep_other_settings_and_existing_entries(self):
        legalize = {"serverCommand": ["uvx", "legalize-mcp"]}
        self.write(json.dumps({"env": {"A": "한글"}, "deniedMcpServers": [legalize, {"serverName": "Close"}]}))
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(json.loads(self.settings.read_text(encoding="utf-8"))["env"], {"A": "한글"})
        self.assertEqual(self.denied()[0], legalize)
        self.assertEqual(self.denied().count({"serverName": "Close"}), 1)

    def test_it_should_change_nothing_on_a_second_run(self):
        self.run_script()
        first = self.settings.read_text(encoding="utf-8")
        self.run_script()
        self.assertEqual(self.settings.read_text(encoding="utf-8"), first)

    def test_it_should_fail_without_overwriting_invalid_settings(self):
        self.write("{broken")
        self.assertNotEqual(self.run_script().returncode, 0)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{broken")

    def test_it_should_use_names_as_claude_code_reports_them(self):
        self.run_script()
        for entry in self.denied():
            self.assertRegex(entry["serverName"], r"^[A-Za-z0-9_-]+$")


if __name__ == "__main__":
    unittest.main()
