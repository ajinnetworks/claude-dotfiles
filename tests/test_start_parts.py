"""Parts that install.sh runs at session start. Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGINS = {
    "21st@21st-dev": "21st-dev/magic-mcp",
    "egm@egm": "google/elephant-goldfish-model",
    "humanizer-kr@humanizer-kr-marketplace": "hjongc/humanizer-kr",
}
# Records every call; the list commands print what the test says is already installed
FAKE_CLAUDE = """#!/bin/bash
echo "$*" >>"$CALLS"
case "$*" in "plugin list"|"plugin marketplace list") printf '%s\\n' "$PRESENT" ;; esac
exit "${FAKE_RC:-0}"
"""


def start_parts() -> list[str]:
    match = re.search(r'^START_PARTS="([^"]*)"', (ROOT / "install.sh").read_text(encoding="utf-8"), flags=re.M)
    if match is None:
        raise AssertionError("START_PARTS not found in install.sh")
    return match.group(1).split()


class StartPartsTest(unittest.TestCase):
    def test_each_part_is_executable_and_requires_log(self):
        for part in start_parts():
            with self.subTest(part=part):
                script = ROOT / "setup" / f"{part}.sh"
                self.assertTrue(os.access(script, os.X_OK), f"missing or not executable: {script}")
                self.assertRegex(script.read_text(encoding="utf-8"), r"\$\{LOG:\?\}")

    def test_skill_packs_run_after_own_skills(self):
        parts = start_parts()
        self.assertGreater(parts.index("skill-packs"), parts.index("own-skills"))


class PluginsTest(unittest.TestCase):
    def run_plugins(self, present: str = "", rc: int = 0) -> tuple[list[str], str]:
        """Run setup/plugins.sh with fake claude, npm and codex; return the claude calls and the log."""
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            for name, body in {"claude": FAKE_CLAUDE, "npm": "#!/bin/bash\n", "codex": "#!/bin/bash\n"}.items():
                (home / name).write_text(body, encoding="utf-8")
                (home / name).chmod(0o755)
            env = {
                "HOME": tmp, "PATH": f"{tmp}:{os.environ['PATH']}", "DOTFILES_DIR": str(ROOT),
                "CLAUDE_BIN": str(home / "claude"), "LOG": str(home / "log"), "CALLS": str(home / "calls"),
                "PRESENT": present, "FAKE_RC": str(rc),
            }
            result = subprocess.run(["bash", str(ROOT / "setup/plugins.sh")], env=env, timeout=60, check=False)
            self.assertEqual(result.returncode, 0, "plugins.sh must never block the session")
            return (home / "calls").read_text().splitlines(), (home / "log").read_text()

    def test_absent_plugins_are_added_and_installed(self):
        calls, _ = self.run_plugins()
        for plugin, repo in PLUGINS.items():
            with self.subTest(plugin=plugin):
                self.assertIn(f"plugin marketplace add {repo}", calls)
                self.assertIn(f"plugin install {plugin} --scope user", calls)

    def test_present_plugins_are_not_reinstalled_and_humanizer_is_updated(self):
        calls, _ = self.run_plugins(present="\n".join([*PLUGINS, *PLUGINS.values()]))
        for plugin, repo in PLUGINS.items():
            with self.subTest(plugin=plugin):
                self.assertNotIn(f"plugin marketplace add {repo}", calls)
                self.assertNotIn(f"plugin install {plugin} --scope user", calls)
        self.assertIn("plugin update humanizer-kr@humanizer-kr-marketplace", calls)

    def test_failures_are_logged(self):
        _, log = self.run_plugins(rc=1)
        for plugin in PLUGINS:
            with self.subTest(plugin=plugin):
                self.assertIn(f"[plugins] {plugin} install failed", log)


if __name__ == "__main__":
    unittest.main()
