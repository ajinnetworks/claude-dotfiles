"""setup/craft-anything.sh must fail when a step fails, and must not rebuild a commit it already built.
Run: python3 -m unittest discover -s tests"""
import os
import pathlib
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "setup" / "craft-anything.sh"
GIT_OK = 'case "$*" in *" init "*) mkdir -p "$2/.git" ;; esac'
GIT_NO_FETCH = 'case "$*" in *" fetch "*) exit 1 ;; *" init "*) mkdir -p "$2/.git" ;; esac'
# Stands in for a build: counts itself and leaves a CLI that logs its calls and fails on $CLI_FAILS_ON
CARGO_OK = r'''echo build >>"$HOME/builds"
cat >"$HOME/.cargo/bin/craft-anything-cli" <<'CLI'
#!/bin/bash
echo "$*" >>"$HOME/cli-calls"
[ "$1" != "$CLI_FAILS_ON" ]
CLI
chmod 755 "$HOME/.cargo/bin/craft-anything-cli"'''


class CraftAnythingSetupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name)
        self.bin = self.home / ".cargo" / "bin"   # the script puts this folder first on PATH
        self.bin.mkdir(parents=True)

    def run_script(self, git: str = GIT_OK, cargo: str = CARGO_OK, cli_fails_on: str = "nothing"):
        for name, body in (("git", git), ("cargo", cargo)):
            fake = self.bin / name
            fake.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
            fake.chmod(0o755)
        env = {"HOME": str(self.home), "LOG": str(self.home / "log"), "CRAFT_SRC": str(self.home / "src"),
               "CLI_FAILS_ON": cli_fails_on, "PATH": os.environ["PATH"]}
        return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=30)

    def builds(self) -> int:
        counter = self.home / "builds"
        return len(counter.read_text().splitlines()) if counter.exists() else 0

    def test_fails_when_download_fails(self):
        result = self.run_script(git=GIT_NO_FETCH)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("download failed", result.stderr)
        self.assertEqual(self.builds(), 0)

    def test_fails_when_build_fails(self):
        result = self.run_script(cargo="exit 101")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("build failed", result.stderr)

    def test_fails_when_claude_code_setup_fails(self):
        result = self.run_script(cli_fails_on="setup")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Claude Code setup failed", result.stderr)

    def test_registers_with_claude_code_and_never_turns_on_deep_mode(self):
        self.assertEqual(self.run_script().returncode, 0)
        calls = (self.home / "cli-calls").read_text()
        self.assertIn("setup --client claude_code --yes", calls)
        self.assertNotIn("deep", calls)

    def test_second_run_does_not_rebuild(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.builds(), 1)

    def test_rebuilds_when_the_binary_came_from_another_commit(self):
        self.assertEqual(self.run_script().returncode, 0)
        (self.home / ".cargo" / ".craft-anything-commit").write_text("older\n")
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.builds(), 2)

    def test_leaves_a_foreign_folder_alone(self):
        (self.home / "src").mkdir()
        (self.home / "src" / "mine.txt").write_text("keep")
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.home / "src" / "mine.txt").exists())
        self.assertEqual(self.builds(), 0)


if __name__ == "__main__":
    unittest.main()
