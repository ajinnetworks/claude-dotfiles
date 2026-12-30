"""Tests for setup/hide-agents.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup" / "hide-agents.py"
HIDDEN = re.findall(r'^    "([^"]+)",$', SCRIPT.read_text(encoding="utf-8"), re.M)
CALLED_BY_REVIEW_PR = {"code-reviewer", "code-simplifier", "comment-analyzer", "pr-test-analyzer",
                       "silent-failure-hunter", "type-design-analyzer"}
NEEDED = {"architect", "planner", "security-reviewer", "tdd-guide", "build-error-resolver", "cpp-reviewer",
          "csharp-reviewer", "python-reviewer", "typescript-reviewer", "react-reviewer"}


class HideAgentsTest(unittest.TestCase):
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

    def read(self) -> dict:
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def test_it_should_deny_every_listed_agent(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.read()["permissions"]["deny"], [f"Agent({name})" for name in HIDDEN])

    def test_it_should_keep_other_settings_and_permission_rules(self):
        self.write(json.dumps({"env": {"A": "한글"}, "permissions": {
            "allow": ["Read"], "deny": ["Bash(rm:*)", "Agent(go-reviewer)"]}}))
        self.assertEqual(self.run_script().returncode, 0)
        settings = self.read()
        self.assertEqual(settings["env"], {"A": "한글"})
        self.assertEqual(settings["permissions"]["allow"], ["Read"])
        self.assertEqual(settings["permissions"]["deny"][0], "Bash(rm:*)")
        self.assertEqual(settings["permissions"]["deny"].count("Agent(go-reviewer)"), 1)

    def test_it_should_change_nothing_on_a_second_run(self):
        self.run_script()
        first = self.read()
        self.run_script()
        self.assertEqual(self.read(), first)

    def test_it_should_fail_without_overwriting_invalid_settings(self):
        self.write("{broken")
        self.assertNotEqual(self.run_script().returncode, 0)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{broken")

    def test_it_should_not_hide_needed_or_repeated_agents(self):
        self.assertEqual((CALLED_BY_REVIEW_PR | NEEDED) & set(HIDDEN), set())
        self.assertEqual(len(HIDDEN), len(set(HIDDEN)))

    def test_install_should_run_it_after_the_parts(self):
        text = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("setup/hide-agents.py", text)
        self.assertGreater(text.index("setup/hide-agents.py"), text.index("for part in $START_PARTS"))


if __name__ == "__main__":
    unittest.main()
