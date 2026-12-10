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

log "done"
exit 0
