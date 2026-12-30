# Hide agents from the ECC pack (setup/skill-packs.sh) that this user's work does not need: Claude Code lists every
# agent's description in the start-up context. The files stay in ~/.claude/agents; permissions.deny hides them.
# To use an agent again, delete its line here and start a new session.
# Agents that /review-pr calls (code-simplifier, comment-analyzer, pr-test-analyzer, silent-failure-hunter,
# type-design-analyzer) must stay visible.
import json, pathlib

HIDDEN = (
    "a11y-architect",
    "agent-evaluator",
    "chief-of-staff",
    "conversation-analyzer",
    "dart-build-resolver",
    "django-build-resolver",
    "django-reviewer",
    "flutter-reviewer",
    "fsharp-reviewer",
    "gan-evaluator",
    "gan-generator",
    "gan-planner",
    "go-build-resolver",
    "go-reviewer",
    "harmonyos-app-resolver",
    "harness-optimizer",
    "healthcare-reviewer",
    "homelab-architect",
    "java-build-resolver",
    "java-reviewer",
    "kotlin-build-resolver",
    "kotlin-reviewer",
    "loop-operator",
    "marketing-agent",
    "network-architect",
    "network-config-reviewer",
    "network-troubleshooter",
    "opensource-forker",
    "opensource-packager",
    "opensource-sanitizer",
    "php-reviewer",
    "rust-build-resolver",
    "rust-reviewer",
    "seo-specialist",
    "spec-miner",
    "swift-build-resolver",
    "swift-reviewer",
    "vue-reviewer",
)

path = pathlib.Path.home() / ".claude" / "settings.json"
settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
permissions = settings.get("permissions", {})
current = permissions.get("deny", [])
added = [rule for rule in (f"Agent({name})" for name in HIDDEN) if rule not in current]
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(
    json.dumps({**settings, "permissions": {**permissions, "deny": [*current, *added]}}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(f"hidden agents: {len(HIDDEN)} listed, {len(added)} added")
