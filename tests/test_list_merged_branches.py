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
OWNER = "acme"

# The fake gh ignores --jq and prints the lines the real gh would print after it.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
path = next(a for a in sys.argv[1:] if a.startswith("repos/"))
if data.get("fail"):
    sys.stderr.write("gh: boom\n"); sys.exit(1)
if path.startswith("repos/%s/branches" % data["repo"]):
    print("\n".join(data["branches"])); sys.exit(0)
answers = data["answers"]
if path in answers:
    print(answers[path]); sys.exit(0)
sys.stderr.write("fake gh: no answer for " + path + "\n"); sys.exit(1)
'''

DEFAULT_BRANCHES = [
    "main m0", "feature/other f0", "claude/merged aaa", "claude/squashed bbb",
    "claude/moved-on new", "claude/open-pr ddd", "claude/no-pr eee",
    "claude/to-develop ggg", "claude/stale-merge jjj", "claude/via-develop kkk",
    "claude/no-merge-sha mmm", "claude/$(id>pwned) hhh",
]


def pr_path(branch):
    return f"repos/{REPO}/pulls?state=all&head={OWNER}:{branch}&per_page=100"


def cmp_path(base, ref):
    return f"repos/{REPO}/compare/{base}...{ref}"


def answers(base="main"):
    return {
        # Normal merge: no commits beyond the base.
        pr_path("claude/merged"): "closed 1 2026-12-01T00:00:00Z aaa mc1",
        cmp_path(base, "claude/merged"): "0",
        # Squash merge into the base: PR head is the tip, merge commit is on the base.
        pr_path("claude/squashed"): "closed 2 2026-12-02T00:00:00Z bbb mc2",
        cmp_path(base, "claude/squashed"): "3",
        cmp_path(base, "mc2"): "0",
        # Commits added after the merged PR.
        pr_path("claude/moved-on"): "closed 3 2026-12-03T00:00:00Z old mc3",
        cmp_path(base, "claude/moved-on"): "1",
        # Open PR.
        pr_path("claude/open-pr"): "open 4 - ddd -",
        # P1: squash-merged PR whose merge commit is only on develop, not on the base.
        pr_path("claude/to-develop"): "closed 5 2026-12-04T00:00:00Z ggg mc5",
        cmp_path(base, "claude/to-develop"): "4",
        cmp_path(base, "mc5"): "2",
        # Merged into the base, but the base no longer contains the merge commit (e.g. force-push).
        pr_path("claude/stale-merge"): "closed 6 2026-12-04T00:00:00Z jjj mc6",
        cmp_path(base, "claude/stale-merge"): "2",
        cmp_path(base, "mc6"): "1",
        # Merged into develop first, and develop has since reached the base.
        pr_path("claude/via-develop"): "closed 7 2026-12-04T00:00:00Z kkk mc7",
        cmp_path(base, "claude/via-develop"): "2",
        cmp_path(base, "mc7"): "0",
        # Merged PR without a merge commit SHA: cannot prove reachability, so keep.
        pr_path("claude/no-merge-sha"): "closed 8 2026-12-04T00:00:00Z mmm -",
        cmp_path(base, "claude/no-merge-sha"): "2",
        # Branch name with shell metacharacters.
        pr_path("claude/$(id>pwned)"): "",
        cmp_path(base, "claude/$(id>pwned)"): "0",
        # No PR.
        pr_path("claude/no-pr"): "",
        cmp_path(base, "claude/no-pr"): "2",
    }


class ListMergedBranchesTest(unittest.TestCase):
    def run_script(self, *args, fail=False, branches=None, extra_answers=None):
        with tempfile.TemporaryDirectory() as tmp:
            gh = pathlib.Path(tmp) / "gh"
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            data = pathlib.Path(tmp) / "data.json"
            all_answers = answers()
            all_answers.update(extra_answers or {})
            data.write_text(json.dumps({
                "repo": REPO,
                "fail": fail,
                "branches": DEFAULT_BRANCHES if branches is None else branches,
                "answers": all_answers,
            }))
            env = dict(os.environ, GH=str(gh), FAKE_GH_DATA=str(data))
            return subprocess.run(["bash", str(SCRIPT), "--repo", REPO, *args],
                                  capture_output=True, text=True, env=env, timeout=30)

    def report(self, *args, **kwargs):
        result = self.run_script(*args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return {line.split("\t")[1]: line.split("\t")[0] for line in result.stdout.splitlines()}

    def test_script_is_executable(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK))

    def test_it_should_delete_branch_with_no_commits_beyond_base(self):
        self.assertEqual(self.report()["claude/merged"], "DELETE")

    def test_it_should_delete_squash_merged_branch_whose_tip_is_the_pr_head(self):
        self.assertEqual(self.report()["claude/squashed"], "DELETE")

    def test_it_should_delete_squash_merged_branch_whose_merge_commit_reached_base_via_another_branch(self):
        self.assertEqual(self.report()["claude/via-develop"], "DELETE")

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

    def test_it_should_keep_branch_whose_pr_merged_into_another_base(self):
        self.assertEqual(self.report()["claude/to-develop"], "KEEP")

    def test_it_should_keep_branch_when_merge_commit_is_not_reachable_from_base(self):
        self.assertEqual(self.report()["claude/stale-merge"], "KEEP")

    def test_it_should_keep_merged_pr_when_merge_commit_is_unknown(self):
        self.assertEqual(self.report()["claude/no-merge-sha"], "KEEP")

    def test_reachability_is_checked_against_the_selected_base(self):
        extra = {
            pr_path("claude/to-release"): "closed 9 2026-12-05T00:00:00Z ttt rm1",
            cmp_path("release", "claude/to-release"): "3",
            cmp_path("release", "rm1"): "0",
            # If reachability were checked against main instead, the PR would look unmerged.
            cmp_path("main", "rm1"): "4",
        }
        report = self.report("--base", "release",
                             branches=["main m0", "release r0", "claude/to-release ttt"],
                             extra_answers=extra)
        self.assertEqual(report, {"claude/to-release": "DELETE"})

    def test_help_prints_only_the_comment_header(self):
        result = self.run_script("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Usage:", result.stdout)
        self.assertNotIn("set -euo", result.stdout)

    def test_git_format_targets_inspected_repo_not_origin(self):
        result = self.run_script("--format", "git")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(),
            "git push https://github.com/acme/dotfiles.git --delete "
            "claude/merged claude/squashed claude/via-develop claude/\\$\\(id\\>pwned\\)",
        )

    def run_generated(self, fmt):
        """Run the generated commands with git and gh stubbed out; return whether the name ran as code."""
        result = self.run_script("--format", fmt)
        self.assertEqual(result.returncode, 0, result.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            preamble = "git() { :; }; gh() { :; }\n"
            subprocess.run(["bash", "-c", preamble + result.stdout], cwd=tmp, check=True, timeout=30)
            return (pathlib.Path(tmp) / "pwned").exists()

    def test_generated_git_command_does_not_run_code_in_branch_names(self):
        self.assertFalse(self.run_generated("git"))

    def test_generated_gh_commands_do_not_run_code_in_branch_names(self):
        self.assertFalse(self.run_generated("gh"))

    def test_it_should_fail_when_gh_fails(self):
        result = self.run_script(fail=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_it_should_reject_unknown_format(self):
        self.assertEqual(self.run_script("--format", "rm").returncode, 2)


if __name__ == "__main__":
    unittest.main()
