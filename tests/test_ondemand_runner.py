"""setup/ondemand.sh reports success only when the part is usable. Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import subprocess
import tempfile
import unittest

from test_ondemand_parts import ROOT, ondemand_parts

RUNNER = ROOT / "setup" / "ondemand.sh"
SKILL = "$HOME/.claude/skills/youtube-shorts-factory"


class OndemandRunnerTest(unittest.TestCase):
    def run_part(self, part: str, script: str, python_ok: bool = True, old_log: str = "") -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / "setup").mkdir()
            (home / "setup" / f"{part}.sh").write_text(script, encoding="utf-8")
            (home / "log").write_text(old_log, encoding="utf-8")
            fake_bin = home / ".local" / "bin"  # the runner puts this ahead of the inherited PATH
            fake_bin.mkdir(parents=True)
            (fake_bin / "python3").write_text(f"#!/bin/sh\nexit {0 if python_ok else 1}\n", encoding="utf-8")
            (fake_bin / "python3").chmod(0o755)
            env = {"HOME": tmp, "PATH": os.environ["PATH"], "LOG": f"{tmp}/log", "DOTFILES_DIR": tmp, "CLAUDE_BIN": "/bin/false"}
            return subprocess.run(["bash", str(RUNNER), part], env=env, capture_output=True, text=True, timeout=30)

    def test_fails_when_every_step_failed_but_the_script_exits_0(self):
        result = self.run_part("ytshorts", 'echo "[ytshorts] git clone failed" >>"$LOG"; exit 0', python_ok=False)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("ytshorts installed", result.stdout)
        self.assertIn("SKILL.md", result.stderr)
        self.assertIn("youtube-transcript-api", result.stderr)
        self.assertIn("git clone failed", result.stderr)

    def test_succeeds_when_the_part_is_usable(self):
        result = self.run_part("ytshorts", f'mkdir -p "{SKILL}"; echo x >"{SKILL}/SKILL.md"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ytshorts installed", result.stdout)
        self.assertNotIn("MCP", result.stdout)

    def test_fails_when_the_script_exits_non_zero(self):
        result = self.run_part("ytshorts", f'mkdir -p "{SKILL}"; echo x >"{SKILL}/SKILL.md"; exit 3')
        self.assertEqual(result.returncode, 1)

    def test_ignores_failures_of_an_earlier_run(self):
        result = self.run_part("ytshorts", f'mkdir -p "{SKILL}"; echo x >"{SKILL}/SKILL.md"', old_log="[ytshorts] pip install failed\n")
        self.assertEqual(result.returncode, 0)
        self.assertNotIn("failed", result.stderr)

    def test_reports_a_missing_mcp_registration(self):
        result = self.run_part("omniroute", "exit 0")
        self.assertEqual(result.returncode, 1)
        self.assertIn("MCP server omniroute", result.stderr)

    def test_every_part_has_a_check(self):
        for part in ondemand_parts():
            with self.subTest(part=part):
                self.assertNotIn("no check defined", self.run_part(part, "exit 0").stderr)

    def test_refuses_a_part_without_a_check(self):
        result = self.run_part("unknown", "exit 0")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no check defined", result.stderr)


if __name__ == "__main__":
    unittest.main()
