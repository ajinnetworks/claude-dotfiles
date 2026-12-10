#!/bin/bash
# Design CLIs: agent-browser, DESIGN.md, Astryx, Figma Context MCP (npm, ~20s). Installed on demand: install.sh does not
# run this at session start but writes install-design-tools. Run with CLAUDE_BIN, DOTFILES_DIR, LOG exported.
# The ui-ux-pro-max skills are in setup/design-skills.sh (run at start). Every step is non-blocking.
: "${CLAUDE_BIN:?}" "${LOG:?}"
log() { echo "[design-tools] $*" >>"$LOG"; }
SKILLS_DIR="$HOME/.claude/skills"

# Pinned versions (bump only after reviewing the new release).
# Exception: @astryxdesign/cli follows @latest on purpose, so each install gets the newest Astryx.
NPM_TOOLS="agent-browser@0.45.0 @google/design.md@0.4.0 @astryxdesign/cli@latest figma-developer-mcp@0.13.2"

mkdir -p "$SKILLS_DIR"

# 1) Design CLIs: agent-browser, DESIGN.md linter, Astryx, Figma Context MCP server
# shellcheck disable=SC2086  # NPM_TOOLS is a space-separated package list
if npm install -g $NPM_TOOLS >>"$LOG" 2>&1; then log "npm design tools installed"; else log "npm design tools failed"; fi

# 2) Agent skills shipped by those CLIs
(cd /tmp && astryx init --user) >>"$LOG" 2>&1 || log "astryx skill failed"
cp -r "$(npm root -g)/agent-browser/skills/agent-browser" "$SKILLS_DIR/" 2>>"$LOG" || log "agent-browser skill failed"

# 3) Figma Context MCP (telemetry off; the real Figma token, if any, is injected by the network proxy)
"$CLAUDE_BIN" mcp remove figma-context --scope user >/dev/null 2>&1  # idempotent re-run
"$CLAUDE_BIN" mcp add figma-context --scope user -e FRAMELINK_TELEMETRY=off -e FIGMA_API_KEY=proxy-injected \
  -- figma-developer-mcp --stdio >>"$LOG" 2>&1 || log "figma-context MCP add failed"

log "done"
exit 0
