# Disable claude.ai-synced plugins that duplicate a personal skill (so the wrong copy is not called) or are not used.
# Account settings are untouched. To use a plugin again, delete its line here and start a new session.
# A plugin already listed in enabledPlugins keeps its value.
# Do not list a plugin here because another synced plugin replaces it: those are synced after install.sh has run, so
# this script cannot tell whether the replacement is there. Turn such a duplicate off in the claude.ai account instead.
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

# Plugins the owner does not use, off without a replacement to shorten the start-up context
UNUSED = (
    # US finance and investing
    "bigdata-com",
    "carta-cap-table",
    "carta-crm",
    "carta-investors",
    "claude-for-financial-advisors",
    "daloopa",
    "earnings-reviewer",
    "equity-research",
    "finance",
    "financial-analysis",
    "fund-admin",
    "gl-reconciler",
    "investment-banking",
    "kyc-screener",
    "lseg",
    "market-researcher",
    "meeting-prep-agent",
    "model-builder",
    "month-end-closer",
    "operations",
    "pitch-agent",
    "private-equity",
    "sp-global",
    "statement-auditor",
    "valuation-reviewer",
    # US legal
    "ai-governance-legal",
    "cocounsel-legal",
    "commercial-legal",
    "corporate-legal",
    "employment-legal",
    "ip-legal",
    "law-student",
    "legal",
    "legal-builder-hub",
    "legal-clinic",
    "litigation-legal",
    "privacy-legal",
    "product-legal",
    "regulatory-legal",
    # sales, CRM and HR
    "apollo",
    "atlan",
    "common-room",
    "customer-support",
    "enterprise-search",
    "human-resources",
    "intercom",
    "nimble",
    "sales",
    "vpai",
    "zoominfo",
    # vendor developer platforms
    "base44",
    "brightdata-plugin",
    "claude-for-msft-365-install",
    "cloudinary",
    "cockroachdb",
    "databricks",
    "datadog",
    "datarobot-agent-skills",
    "fastly-agent-toolkit",
    "planetscale",
    "product-tracking-skills",
    "sanity",
    "servicenow-sdk",
    "twilio-developer-kit",
    "vanta",
    # its start hooks add about 15,000 characters to every session; the Vercel connector stays on
    "vercel",
    "zoom-plugin",
    # services whose connector is denied in deny-connectors.py
    "atlassian",
    "miro",
    "wix",
    # bio, medical and blockchain
    "bio-research",
    "clinical-trial-protocol",
    "defi-amm-security",
    "evm-token-decimals",
    "healthcare-phi-compliance",
    "hipaa-compliance",
    "llm-trading-agent-security",
    "scientific-problem-selection",
    # long agent descriptions; the ECC agents that hide-agents.py keeps cover reviews and feature work
    "adspirer-ads-agent",
    "code-modernization",
    "feature-dev",
    "makeDoc",
    "plugin-dev",
    "pr-review-toolkit",
    "searchfit-seo",
)

claude_dir = pathlib.Path.home() / ".claude"
path = claude_dir / "settings.json"
settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
kept = [plugin for plugin, skill in REPLACED_BY_SKILL.items() if not (claude_dir / "skills" / skill / "SKILL.md").is_file()]
targets = [*(plugin for plugin in REPLACED_BY_SKILL if plugin not in kept), *UNUSED]
current = settings.get("enabledPlugins", {})
added = {f"{plugin}@synced": False for plugin in targets if f"{plugin}@synced" not in current}
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(
    json.dumps({**settings, "enabledPlugins": {**current, **added}}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(f"disabled plugins: {len(added)} added, kept (personal skill missing): {', '.join(kept) or 'none'}")
