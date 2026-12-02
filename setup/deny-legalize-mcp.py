# legalize-kr: deny its bundled MCP server by the command in the installed plugin's .mcp.json; the skill stays enabled.
import json, pathlib
h = pathlib.Path.home() / ".claude"; cmds = []
try:
    recs = json.loads((h / "plugins/installed_plugins.json").read_text())["plugins"]["legalize-kr@legalize-kr-marketplace"]
    for r in recs:
        for v in json.loads((pathlib.Path(r["installPath"]) / ".mcp.json").read_text())["mcpServers"].values():
            raw = [v["command"], *v.get("args", [])]
            cmds += [raw, [a.replace("${CLAUDE_PLUGIN_ROOT}", r["installPath"]) for a in raw]]
except Exception:
    pass
p = h / "settings.json"; s = json.loads(p.read_text()) if p.exists() else {}
d = s.setdefault("deniedMcpServers", [])
for c in cmds or [["uvx", "--from", "legalize-cli[mcp]==0.5.3", "legalize-mcp"]]:
    if {"serverCommand": c} not in d: d.append({"serverCommand": c})
p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n")
