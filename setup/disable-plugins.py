# Disable claude.ai-synced plugins that duplicate a personal skill, so the wrong copy is not called.
# Account settings are untouched. To use a plugin again, delete its line here and start a new session.
# A plugin already listed in enabledPlugins keeps its value.
# Do not list a plugin whose replacement is another synced plugin: those are synced after install.sh has run, so this
# script cannot tell whether the replacement is there. Turn such a duplicate off in the claude.ai account instead.
import json, pathlib

# plugin -> personal skill that replaces it; the plugin stays on when that skill is not installed
REPLACED_BY_SKILL = {
    "agent-introspection-debugging": "agent-introspection-debugging",
    "agent-sort": "agent-sort",
    "ai-regression-testing": "ai-regression-testing",
    "carrier-relationship-management": "carrier-relationship-management",
    "code-tour": "code-tour",
    "configure-ecc": "configure-ecc",
    "continuous-learning": "continuous-learning",
    "continuous-learning-v2": "continuous-learning-v2",
    "council": "council",
    "customs-trade-compliance": "customs-trade-compliance",
    "design-taste-frontend": "design-taste-frontend",
    "design-taste-frontend-v1": "design-taste-frontend",
    "e2e-testing": "e2e-testing",
    "energy-procurement": "energy-procurement",
    "eval-harness": "eval-harness",
    "hookify-rules": "hookify-rules",
    "inventory-demand-planning": "inventory-demand-planning",
    "iterative-retrieval": "iterative-retrieval",
}

claude_dir = pathlib.Path.home() / ".claude"
path = claude_dir / "settings.json"
settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
kept = [plugin for plugin, skill in REPLACED_BY_SKILL.items() if not (claude_dir / "skills" / skill / "SKILL.md").is_file()]
targets = [plugin for plugin in REPLACED_BY_SKILL if plugin not in kept]
current = settings.get("enabledPlugins", {})
added = {f"{plugin}@synced": False for plugin in targets if f"{plugin}@synced" not in current}
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(
    json.dumps({**settings, "enabledPlugins": {**current, **added}}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(f"disabled plugins: {len(added)} added, kept (personal skill missing): {', '.join(kept) or 'none'}")
