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
    def run_part(self, part: str, script: str, python_ok: bool = True, old_log: str = "", data_dir: str = "", claude_bin: str = "/bin/false") -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp)
            (home / "setup").mkdir()
            (home / "setup" / f"{part}.sh").write_text(script, encoding="utf-8")
            (home / "log").write_text(old_log, encoding="utf-8")
            fake_bin = home / ".local" / "bin"  # the runner puts this ahead of the inherited PATH
            fake_bin.mkdir(parents=True)
            (fake_bin / "python3").write_text(f"#!/bin/sh\nexit {0 if python_ok else 1}\n", encoding="utf-8")
            (fake_bin / "python3").chmod(0o755)
            env = {"HOME": tmp, "PATH": os.environ["PATH"], "LOG": f"{tmp}/log", "DOTFILES_DIR": tmp, "CLAUDE_BIN": claude_bin}
            if data_dir:
                env["DATA_DIR"] = f"{tmp}/{data_dir}"
            return subprocess.run(["bash", str(RUNNER), part], env=env, capture_output=True, text=True, timeout=30)

    def test_fails_when_every_step_failed_but_the_script_exits_0(self):
        result = self.run_part("ytshorts", 'echo "[ytshorts] git clone failed" >>"$LOG"; exit 0', python_ok=False)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("ytshorts installed", result.stdout)
        self.assertIn("SKILL.md", result.stderr)
        self.assertIn("youtube_transcript_api", result.stderr)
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

    def test_mcp_part_points_to_this_session_not_a_new_one(self):
        script = 'cp /bin/true "$HOME/.local/bin/omniroute"; mkdir -p "$HOME/.omniroute"; echo x >"$HOME/.omniroute/mcp-key.json"'
        result = self.run_part("omniroute", script, claude_bin="/bin/true")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("when this session resumes", result.stdout)
        self.assertNotIn("Start a new session", result.stdout)

    def test_looks_for_the_omniroute_key_in_data_dir(self):
        script = 'mkdir -p "$DATA_DIR"; echo x >"$DATA_DIR/mcp-key.json"'
        self.assertNotIn("mcp-key.json", self.run_part("omniroute", script, data_dir="custom").stderr)
        self.assertIn("mcp-key.json", self.run_part("omniroute", "exit 0", data_dir="custom").stderr)

    def test_failed_yaraflux_install_leaves_no_venv_behind(self):
        """The venv is created before its packages; a leftover one would make a re-run skip the install."""
        with tempfile.TemporaryDirectory() as tmp:
            mcp, fake_bin = pathlib.Path(tmp) / "mcp", pathlib.Path(tmp) / "bin"
            fake_bin.mkdir()
            tools = {
                "r2mcp": "exit 0",
                "git": 'if [ "$1" = clone ]; then mkdir -p "$4"; touch "$4/uv.lock" "$4/pyproject.toml"; fi',
                "uv": 'if [ "$1" = venv ]; then mkdir -p .venv/bin; cp /bin/true .venv/bin/python; else exit 1; fi',
            }
            for name, body in tools.items():
                (fake_bin / name).write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
                (fake_bin / name).chmod(0o755)
            text = (ROOT / "setup" / "remcp.sh").read_text(encoding="utf-8")
            text = text.replace("M=/opt/mcp", f"M={mcp}").replace('export PATH="', f'export PATH="{fake_bin}:')
            env = {"HOME": tmp, "PATH": os.environ["PATH"], "LOG": f"{tmp}/log", "CLAUDE_BIN": "/bin/true"}
            subprocess.run(["bash", "-c", text], env=env, check=True, capture_output=True, timeout=30)
            self.assertIn("YaraFlux install failed", (pathlib.Path(tmp) / "log").read_text(encoding="utf-8"))
            self.assertTrue((mcp / "YaraFlux").is_dir())
            self.assertFalse((mcp / "YaraFlux" / ".venv").exists())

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
