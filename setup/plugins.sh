#!/bin/bash
# Claude Code plugins + Codex CLI. Run by install.sh with CLAUDE_BIN, DOTFILES_DIR, LOG exported.
# Every step is non-blocking.
: "${CLAUDE_BIN:?}" "${DOTFILES_DIR:?}" "${LOG:?}"
log() { echo "[plugins] $*" >>"$LOG"; }

# 0) Codex CLI npm install (the slowest step, ~9s with a cold npm cache) runs in the background while the
# plugin installs below run; it touches only the npm global dir, not Claude's settings. Waited for in step 3.
npm install -g @openai/codex >>"$LOG" 2>&1 &
codex_npm_pid=$!

# 1) Selected plugins from anthropics/skills
"$CLAUDE_BIN" plugin marketplace add anthropics/skills >>"$LOG" 2>&1 || log "anthropics/skills marketplace failed"
for p in claude-api academy-guide discernment-nudge; do
  "$CLAUDE_BIN" plugin install "$p@anthropic-agent-skills" --scope user >>"$LOG" 2>&1 || log "$p install failed"
done

# 2) legalize-kr: Korean laws/precedents skill; its bundled MCP server is denied, the skill stays enabled
"$CLAUDE_BIN" plugin marketplace add legalize-kr/agent-skills >>"$LOG" 2>&1 || log "legalize-kr marketplace failed"
"$CLAUDE_BIN" plugin install legalize-kr@legalize-kr-marketplace --scope user >>"$LOG" 2>&1 || log "legalize-kr install failed"
python3 "$DOTFILES_DIR/setup/deny-legalize-mcp.py" >>"$LOG" 2>&1 || log "legalize-kr MCP deny failed"

# 3) Codex plugin + CLI (the real OpenAI key is injected by the network proxy)
"$CLAUDE_BIN" plugin marketplace add openai/codex-plugin-cc >>"$LOG" 2>&1 || log "codex marketplace failed"
"$CLAUDE_BIN" plugin install codex@openai-codex --scope user >>"$LOG" 2>&1 || log "codex plugin failed"
wait "$codex_npm_pid" || log "codex CLI install failed"
echo sk-proxy-injected-placeholder | codex login --with-api-key >/dev/null 2>&1 || log "codex login failed"
# Default model at the TOML root (a plain append could land inside an existing [table])
python3 "$DOTFILES_DIR/setup/codex-default-model.py" gpt-5.4-mini >>"$LOG" 2>&1 || log "codex default model not set"

# 4) Plugins from their own marketplaces. All follow the default branch of their repo (not pinned).
PLUGIN_TIMEOUT=180
has_marketplace() { "$CLAUDE_BIN" plugin marketplace list 2>/dev/null | grep -qF "$1"; }
has_plugin()      { "$CLAUDE_BIN" plugin list 2>/dev/null | grep -qF "$1"; }
claude_plugin()   { timeout "$PLUGIN_TIMEOUT" "$CLAUDE_BIN" plugin "$@" >>"$LOG" 2>&1; }
# ensure_plugin <owner/repo> <plugin@marketplace>: add and install what is absent
ensure_plugin() {
  has_marketplace "$1" || claude_plugin marketplace add "$1" || log "$1 marketplace failed"
  has_plugin "$2" || claude_plugin install "$2" --scope user || log "$2 install failed"
}
# 21st: MCP server + UI skills (the real key is injected by the network proxy)
ensure_plugin 21st-dev/magic-mcp 21st@21st-dev
# egm: design-document drafting + review skills, no hooks or MCP
ensure_plugin google/elephant-goldfish-model egm@egm
# humanizer-kr: Korean rewrite skill; also updated when already installed
if has_plugin humanizer-kr@humanizer-kr-marketplace; then
  claude_plugin marketplace update humanizer-kr-marketplace || log "humanizer-kr marketplace update failed"
  claude_plugin update humanizer-kr@humanizer-kr-marketplace || log "humanizer-kr update failed"
else
  ensure_plugin hjongc/humanizer-kr humanizer-kr@humanizer-kr-marketplace
fi

log "done"
exit 0
