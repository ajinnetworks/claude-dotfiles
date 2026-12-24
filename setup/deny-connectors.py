# Deny unused claude.ai connectors by server name, to shorten the start-up context of cloud sessions.
# Account settings are untouched. To use a connector again, delete its line here and start a new session.
# Names are as Claude Code reports them ("monday.com" -> "monday_com"). Sessions started by another session
# name connectors by id instead, so this list does not cover them.
import json, pathlib

CONNECTORS = (
    "Anthropic_Economic_Index",
    "Asana",
    "Atlassian",
    "Claude_Academy",
    "Clay",
    "Close",
    "HubSpot",
    "Jam",
    "Linear",
    "Miro",
    "Netlify",
    "PDF_Viewer",
    "PubMed",
    "Shopify",
    "Wix",
    "airbridge",
    "monday_com",
    "protocols_io",
)

path = pathlib.Path.home() / ".claude" / "settings.json"
settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
current = settings.get("deniedMcpServers", [])
added = [{"serverName": name} for name in CONNECTORS if {"serverName": name} not in current]
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(
    json.dumps({**settings, "deniedMcpServers": [*current, *added]}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(f"denied connectors: {len(CONNECTORS)} listed, {len(added)} added")
