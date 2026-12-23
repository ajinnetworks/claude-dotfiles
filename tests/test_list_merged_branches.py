"""scripts/list-merged-branches.sh classifies branches correctly. Uses a fake gh; no network.
Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "list-merged-branches.sh"
REPO = "acme/dotfiles"

# The fake gh ignores --jq and prints the lines the real gh would print after it.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
path = next(a for a in sys.argv[1:] if a.startswith("repos/"))
if data.get("fail"):
    sys.stderr.write("gh: boom\n"); sys.exit(1)
if path.startswith("repos/%s/branches" % data["repo"]):
    print("\n".join(data["branches"])); sys.exit(0)
for key, out in data["answers"].items():
    if path == key:
        print(out); sys.exit(0)
sys.stderr.write("fake gh: no answer for " + path + "\n"); sys.exit(1)
'''


def answers():
    def pr(branch):
        return f"repos/{REPO}/pulls?state=all&head=acme:{branch}&per_page=100"

    def cmp(branch):
        return f"repos/{REPO}/compare/main...{branch}"

    return {
        pr("claude/merged"): "closed 1 2026-12-01T00:00:00Z aaa",
        cmp("claude/merged"): "0",
        pr("claude/squashed"): "closed 2 2026-12-02T00:00:00Z bbb",
        cmp("claude/squashed"): "3",
        pr("claude/moved-on"): "closed 3 2026-12-03T00:00:00Z old",
        cmp("claude/moved-on"): "1",
        pr("claude/open-pr"): "open 4 - ddd",
        pr("claude/no-pr"): "",
        cmp("claude/no-pr"): "2",
    }


class ListMergedBranchesTest(unittest.TestCase):
    def run_script(self, *args, fail=False):
        with tempfile.TemporaryDirectory() as tmp:
            gh = pathlib.Path(tmp) / "gh"
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            data = pathlib.Path(tmp) / "data.json"
            data.write_text(json.dumps({
                "repo": REPO,
                "fail": fail,
                "branches": [
                    "main m0", "feature/other f0", "claude/merged aaa", "claude/squashed bbb",
                    "claude/moved-on new", "claude/open-pr ddd", "claude/no-pr eee",
                ],
                "answers": answers(),
            }))
            env = dict(os.environ, GH=str(gh), FAKE_GH_DATA=str(data))
            return subprocess.run(["bash", str(SCRIPT), "--repo", REPO, *args],
                                  capture_output=True, text=True, env=env, timeout=30)

    def report(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        return {line.split("\t")[1]: line.split("\t")[0] for line in result.stdout.splitlines()}

    def test_script_is_executable(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK))

    def test_it_should_delete_branch_with_no_commits_beyond_base(self):
        self.assertEqual(self.report()["claude/merged"], "DELETE")

    def test_it_should_delete_squash_merged_branch_whose_tip_is_the_pr_head(self):
        self.assertEqual(self.report()["claude/squashed"], "DELETE")

    def test_it_should_keep_branch_with_commits_after_its_merged_pr(self):
        self.assertEqual(self.report()["claude/moved-on"], "KEEP")

    def test_it_should_keep_branch_with_open_pr(self):
        self.assertEqual(self.report()["claude/open-pr"], "KEEP")

    def test_it_should_keep_unmerged_branch_without_pr(self):
        self.assertEqual(self.report()["claude/no-pr"], "KEEP")

    def test_it_should_skip_base_and_other_prefixes(self):
        report = self.report()
        self.assertNotIn("main", report)
        self.assertNotIn("feature/other", report)

    def test_git_format_lists_only_deletable_branches(self):
        result = self.run_script("--format", "git")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "git push origin --delete claude/merged claude/squashed")

    def test_it_should_fail_when_gh_fails(self):
        result = self.run_script(fail=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_it_should_reject_unknown_format(self):
        self.assertEqual(self.run_script("--format", "rm").returncode, 2)


if __name__ == "__main__":
    unittest.main()
