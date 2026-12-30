"""Tests for setup/fix-ecc-rules.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup" / "fix-ecc-rules.py"
# Wording of ecc-universal 2.2.3
AGENTS = """# Agent Orchestration

ECC agents ship with the `ecc@ecc` plugin, not in `~/.claude/agents/`.
They are invoked through the Agent tool with a plugin-scoped `subagent_type`:

Agent(subagent_type: "ecc:planner", prompt: "...")

| Agent | Purpose | When to Use |
|-------|---------|-------------|
| ecc:planner | Implementation planning | Complex features |
| ecc:rust-reviewer | Rust code review | Rust projects |

For the full roster of 68 agents, see `/ecc:ecc-guide`.
1. Complex feature requests - Use **ecc:planner** agent
"""
REVIEW = "| **go-reviewer** | Go specific issues |\n| **python-reviewer** | Python specific issues |\nText about go-reviewer\n"


class FixEccRulesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name)
        self.rules = self.home / ".claude" / "rules" / "ecc"

    def install(self, agents: str = AGENTS, hidden: tuple[str, ...] = ("rust-reviewer", "go-reviewer")):
        (self.rules / "common").mkdir(parents=True)
        (self.rules / "README.md").write_text("# Rules\n", encoding="utf-8")
        (self.rules / "common" / "agents.md").write_text(agents, encoding="utf-8")
        (self.rules / "common" / "code-review.md").write_text(REVIEW, encoding="utf-8")
        deny = ["Bash(rm:*)", *(f"Agent({name})" for name in hidden)]
        (self.home / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": deny}}), encoding="utf-8")

    def run_script(self) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT)], env={**os.environ, "HOME": str(self.home)},
                              capture_output=True, text=True, check=False)

    def read(self, name: str) -> str:
        return (self.rules / "common" / name).read_text(encoding="utf-8")

    def test_it_should_use_the_plain_agent_names(self):
        self.install()
        self.assertEqual(self.run_script().returncode, 0)
        text = self.read("agents.md")
        self.assertNotIn("ecc:", text)
        self.assertNotIn("ecc@ecc", text)
        self.assertIn('Agent(subagent_type: "planner"', text)
        self.assertIn("`/ecc-guide`", text)

    def test_it_should_drop_only_the_rows_of_hidden_agents(self):
        self.install()
        self.run_script()
        self.assertNotIn("rust-reviewer", self.read("agents.md"))
        self.assertIn("| planner |", self.read("agents.md"))
        self.assertEqual(self.read("code-review.md"), "".join(REVIEW.splitlines(keepends=True)[1:]))

    def test_it_should_keep_every_row_when_no_agent_is_hidden(self):
        self.install(hidden=())
        self.assertEqual(self.run_script().returncode, 0)
        self.assertIn("| rust-reviewer |", self.read("agents.md"))
        self.assertEqual(self.read("code-review.md"), REVIEW)

    def test_it_should_remove_the_install_readme_and_be_repeatable(self):
        self.install()
        self.run_script()
        first = self.read("agents.md")
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.read("agents.md"), first)
        self.assertFalse((self.rules / "README.md").exists())

    def test_it_should_fail_when_the_wording_changed_or_the_rules_are_missing(self):
        self.assertNotEqual(self.run_script().returncode, 0)
        self.install(agents="Agents come with the new `ecc@ecc` plugin.\n")
        self.assertNotEqual(self.run_script().returncode, 0)

    def test_install_should_run_it_after_hide_agents(self):
        text = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertGreater(text.index("setup/fix-ecc-rules.py"), text.index("setup/hide-agents.py"))


if __name__ == "__main__":
    unittest.main()
