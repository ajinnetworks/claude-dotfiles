# Correct the ECC rules that setup/skill-packs.sh installs; every session loads them.
# - agents.md names the agents "ecc:planner" as in the ECC plugin, but here they are in ~/.claude/agents as "planner".
# - rows for agents that hide-agents.py hides would send sessions to agents they cannot call.
# - README.md only explains how to install the rules.
# Run after hide-agents.py. The ECC installer rewrites the rules, so an agent that is shown again gets its row back.
import json, pathlib, re, sys

CLAUDE_DIR = pathlib.Path.home() / ".claude"
RULES = CLAUDE_DIR / "rules" / "ecc"
REPLACEMENTS = (
    ("ECC agents ship with the `ecc@ecc` plugin, not in `~/.claude/agents/`.", "ECC agents are in `~/.claude/agents/`."),
    ("with a plugin-scoped `subagent_type`:", "with their plain name as `subagent_type`:"),
    ("ecc:", ""),
)


def hidden_agents() -> set[str]:
    path = CLAUDE_DIR / "settings.json"
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    matches = (re.fullmatch(r"Agent\((.+)\)", rule) for rule in settings.get("permissions", {}).get("deny", []))
    return {match[1] for match in matches if match}


def without_rows(text: str, hidden: set[str]) -> str:
    def is_hidden(line: str) -> bool:
        row = re.match(r"\| \**([\w-]+)\** \|", line)
        return row is not None and row[1] in hidden

    return "".join(line for line in text.splitlines(keepends=True) if not is_hidden(line))


agents_file = RULES / "common" / "agents.md"
if not agents_file.exists():
    sys.exit("ECC rules not found")

agents_text = agents_file.read_text(encoding="utf-8")
for old, new in REPLACEMENTS:
    agents_text = agents_text.replace(old, new)
agents_file.write_text(agents_text, encoding="utf-8")

hidden = hidden_agents()
for path in sorted((RULES / "common").glob("*.md")):
    text = path.read_text(encoding="utf-8")
    fixed = without_rows(text, hidden)
    if fixed != text:
        path.write_text(fixed, encoding="utf-8")
(RULES / "README.md").unlink(missing_ok=True)

# A new ECC version may word this differently: fail so that the log shows it
if "ecc@ecc" in agents_text or "plugin-scoped" in agents_text:
    sys.exit("agents.md still describes the ECC plugin: update REPLACEMENTS")
print("ECC rules corrected")
