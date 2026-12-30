"""Tests for setup/deny-legalize-mcp.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "setup" / "deny-legalize-mcp.py"
PLUGIN = "legalize-kr@legalize-kr-marketplace"
FALLBACK = ["uvx", "--from", "legalize-cli[mcp]==0.5.3", "legalize-mcp"]


class DenyLegalizeMcpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = pathlib.Path(self.tmp.name)
        self.settings = self.home / ".claude" / "settings.json"

    def run_script(self) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT)], env={**os.environ, "HOME": self.tmp.name},
                              capture_output=True, text=True, check=False)

    def write_settings(self, text: str):
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        self.settings.write_text(text, encoding="utf-8")

    def install_plugin(self, args: list, write_mcp_json: bool = True) -> str:
        """Lay out installed_plugins.json and the plugin's .mcp.json the way Claude Code does."""
        root = self.home / ".claude" / "plugins" / "cache" / "legalize-kr-marketplace" / "legalize-kr" / "9.9.9"
        root.mkdir(parents=True)
        if write_mcp_json:
            mcp = {"mcpServers": {"legalize-kr": {"command": "uvx", "args": args}}}
            (root / ".mcp.json").write_text(json.dumps(mcp), encoding="utf-8")
        installed = {"version": 2, "plugins": {PLUGIN: [{"scope": "user", "installPath": str(root), "version": "9.9.9"}]}}
        (self.home / ".claude" / "plugins" / "installed_plugins.json").write_text(json.dumps(installed), encoding="utf-8")
        return str(root)

    def denied(self) -> list:
        return [e["serverCommand"] for e in json.loads(self.settings.read_text(encoding="utf-8"))["deniedMcpServers"]
                if "serverCommand" in e]

    def test_it_should_deny_the_command_of_the_installed_version(self):
        self.install_plugin(["--from", "legalize-cli[mcp]==0.6.0", "legalize-mcp"])
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.denied(), [["uvx", "--from", "legalize-cli[mcp]==0.6.0", "legalize-mcp"]])

    def test_it_should_deny_both_raw_and_expanded_plugin_root(self):
        root = self.install_plugin(["--from", "legalize-cli[mcp]", "legalize-mcp", "--root", "${CLAUDE_PLUGIN_ROOT}"])
        self.run_script()
        self.assertIn(["uvx", "--from", "legalize-cli[mcp]", "legalize-mcp", "--root", "${CLAUDE_PLUGIN_ROOT}"], self.denied())
        self.assertIn(["uvx", "--from", "legalize-cli[mcp]", "legalize-mcp", "--root", root], self.denied())

    def test_it_should_fall_back_when_the_plugin_is_not_installed(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.denied(), [FALLBACK])

    def test_it_should_fall_back_when_mcp_json_is_missing(self):
        self.install_plugin([], write_mcp_json=False)
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.denied(), [FALLBACK])

    def test_it_should_keep_other_settings_and_existing_entries(self):
        self.write_settings(json.dumps({"env": {"A": "한글"}, "deniedMcpServers": [{"serverName": "Close"}]}))
        self.run_script()
        data = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(data["env"], {"A": "한글"})
        self.assertEqual(data["deniedMcpServers"][0], {"serverName": "Close"})
        self.assertIn({"serverCommand": FALLBACK}, data["deniedMcpServers"])

    def test_it_should_change_nothing_on_a_second_run(self):
        self.install_plugin(["--from", "legalize-cli[mcp]==0.6.0", "legalize-mcp"])
        self.run_script()
        first = self.settings.read_text(encoding="utf-8")
        self.run_script()
        self.assertEqual(self.settings.read_text(encoding="utf-8"), first)

    def test_it_should_fail_without_overwriting_invalid_settings(self):
        self.write_settings("{broken")
        self.assertNotEqual(self.run_script().returncode, 0)
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{broken")


if __name__ == "__main__":
    unittest.main()
