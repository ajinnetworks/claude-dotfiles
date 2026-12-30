"""setup/legalize.sh installs law_lookup, and install-legalize reports success only when it runs.
Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class LegalizePartTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = pathlib.Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.dotfiles = pathlib.Path(self.tmp.name) / "dotfiles"
        shutil.copytree(ROOT / "setup", self.dotfiles / "setup")
        shutil.copytree(ROOT / "tools", self.dotfiles / "tools")
        self.log = pathlib.Path(self.tmp.name) / "log"
        self.log.write_text("", encoding="utf-8")

    def run_cmd(self, *args: str) -> subprocess.CompletedProcess:
        # Leave out PATH entries that already hold a law_lookup, so only this test's install can satisfy the check
        path = os.pathsep.join(d for d in os.environ["PATH"].split(os.pathsep)
                               if not (pathlib.Path(d) / "law_lookup").exists())
        env = {"HOME": str(self.home), "PATH": path, "LOG": str(self.log),
               "DOTFILES_DIR": str(self.dotfiles), "CLAUDE_BIN": "/bin/false"}
        return subprocess.run(["bash", *args], env=env, capture_output=True, text=True, timeout=60)

    def test_it_should_install_a_working_law_lookup(self):
        result = self.run_cmd(str(self.dotfiles / "setup" / "legalize.sh"))
        self.assertEqual(result.returncode, 0, result.stderr)
        binary = self.home / ".local" / "bin" / "law_lookup"
        self.assertTrue(os.access(binary, os.X_OK))
        self.assertEqual(binary.read_bytes(), (ROOT / "tools" / "legalize" / "law_lookup.py").read_bytes())
        self.assertIn("[legalize] installed", self.log.read_text(encoding="utf-8"))

    def test_it_should_change_nothing_on_a_second_run(self):
        self.run_cmd(str(self.dotfiles / "setup" / "legalize.sh"))
        self.assertEqual(self.run_cmd(str(self.dotfiles / "setup" / "legalize.sh")).returncode, 0)

    def test_it_should_fail_when_the_source_is_missing(self):
        (self.dotfiles / "tools" / "legalize" / "law_lookup.py").unlink()
        result = self.run_cmd(str(self.dotfiles / "setup" / "legalize.sh"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source not found", result.stderr)
        self.assertFalse((self.home / ".local" / "bin" / "law_lookup").exists())

    def test_it_should_fail_when_the_installed_tool_does_not_run(self):
        (self.dotfiles / "tools" / "legalize" / "law_lookup.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        result = self.run_cmd(str(self.dotfiles / "setup" / "legalize.sh"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not run", result.stderr)

    def test_install_legalize_reports_success_through_the_runner(self):
        result = self.run_cmd(str(self.dotfiles / "setup" / "ondemand.sh"), "legalize")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("legalize installed", result.stdout)
        self.assertNotIn("MCP", result.stdout)

    def test_install_legalize_fails_through_the_runner_without_the_source(self):
        (self.dotfiles / "tools" / "legalize" / "law_lookup.py").unlink()
        result = self.run_cmd(str(self.dotfiles / "setup" / "ondemand.sh"), "legalize")
        self.assertEqual(result.returncode, 1)
        self.assertIn("legalize NOT installed", result.stderr)
        self.assertIn("command law_lookup", result.stderr)


if __name__ == "__main__":
    unittest.main()
