"""Tests for the pinned downloads of setup/skill-packs.sh. Run: python3 -m unittest discover -s tests"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = (ROOT / "setup" / "skill-packs.sh").read_text(encoding="utf-8")
FUNCTION = re.search(r"^fetch_pinned\(\) \{.*?^\}", SCRIPT, re.M | re.S)[0]


def git(folder: pathlib.Path, *args: str) -> str:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    return subprocess.run(["git", "-C", str(folder), *identity, *args], check=True, capture_output=True, text=True).stdout.strip()


class SkillPacksTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)
        self.repo, self.target = self.tmp / "repo", self.tmp / "target"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "uploadpack.allowAnySHA1InWant", "true")
        self.old, self.new = self.commit("old"), self.commit("new")

    def commit(self, text: str) -> str:
        (self.repo / "file").write_text(text, encoding="utf-8")
        git(self.repo, "add", "file")
        git(self.repo, "commit", "-q", "-m", text)
        return git(self.repo, "rev-parse", "HEAD")

    def fetch(self, commit: str) -> int:
        code = f'{FUNCTION}\nCLONE_TIMEOUT=20 LOG="$1/log"\nfetch_pinned "$1/target" "$1/repo" "$2"'
        return subprocess.run(["bash", "-c", code, "_", str(self.tmp), commit], check=False).returncode

    def test_it_should_fetch_the_pinned_commit_and_not_the_newest(self):
        self.assertEqual(self.fetch(self.old), 0)
        self.assertEqual((self.target / "file").read_text(encoding="utf-8"), "old")

    def test_it_should_replace_a_checkout_of_another_commit(self):
        self.fetch(self.new)
        self.assertEqual(self.fetch(self.old), 0)
        self.assertEqual(git(self.target, "rev-parse", "HEAD"), self.old)

    def test_it_should_keep_a_checkout_that_is_already_right(self):
        self.fetch(self.old)
        (self.target / "marker").touch()
        self.assertEqual(self.fetch(self.old), 0)
        self.assertTrue((self.target / "marker").exists())

    def test_it_should_fail_when_the_commit_does_not_exist(self):
        self.assertNotEqual(self.fetch("0" * 40), 0)

    def test_the_rules_should_name_the_pinned_taste_skill_commit(self):
        commit = re.search(r'^TASTE_COMMIT="([0-9a-f]{40})"$', SCRIPT, re.M)[1]
        rules = (ROOT / "claude" / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn(f"커밋 {commit[:7]})", rules)


if __name__ == "__main__":
    unittest.main()
