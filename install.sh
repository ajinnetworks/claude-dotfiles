#!/bin/bash
# Run by the cloud environment setup script at every fresh session start (as root).
# Every step is non-blocking: a failure is logged and the next step still runs.
# Log: /tmp/dotfiles-install.log
DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_BIN="$(command -v claude || echo /opt/node22/bin/claude)"
SKILLS_DIR="$HOME/.claude/skills"
LOG=/tmp/dotfiles-install.log

# Pinned versions (bump only after reviewing the new release)
UUPM_REPO="https://github.com/nextlevelbuilder/ui-ux-pro-max-skill.git"
UUPM_COMMIT="b9f48bb1bfda323a5fc64a9f0fdcb9870183be88"
UUPM_SKILLS="ui-ux-pro-max design-system design ui-styling brand banner-design slides"
NPM_TOOLS="agent-browser@0.45.0 @google/design.md@0.4.0 @astryxdesign/cli@0.7.17 figma-developer-mcp@0.13.2"

log() { echo "[dotfiles] $*" >>"$LOG"; }
mkdir -p "$SKILLS_DIR"

# 1) User-level CLAUDE.md (skill routing rules)
if cp "$DOTFILES_DIR/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"; then log "CLAUDE.md installed"; else log "CLAUDE.md copy failed"; fi

# 2) ui-ux-pro-max skill set, from the reviewed commit only
uupm_src="$(mktemp -d)"
if (cd "$uupm_src" && git init -q && git fetch -q --depth 1 "$UUPM_REPO" "$UUPM_COMMIT" && git checkout -q FETCH_HEAD) >>"$LOG" 2>&1; then
  for s in $UUPM_SKILLS; do
    [ -d "$uupm_src/.claude/skills/$s" ] && rm -rf "${SKILLS_DIR:?}/$s" && cp -r "$uupm_src/.claude/skills/$s" "$SKILLS_DIR/"
  done
  log "ui-ux-pro-max skills installed"
else
  log "ui-ux-pro-max fetch failed"
fi
rm -rf "$uupm_src"

# 3) Design CLIs: agent-browser, DESIGN.md linter, Astryx, Figma Context MCP server
# shellcheck disable=SC2086  # NPM_TOOLS is a space-separated package list
if npm install -g $NPM_TOOLS >>"$LOG" 2>&1; then log "npm design tools installed"; else log "npm design tools failed"; fi

# 4) Agent skills shipped by those CLIs
(cd /tmp && astryx init --user) >>"$LOG" 2>&1 || log "astryx skill failed"
cp -r "$(npm root -g)/agent-browser/skills/agent-browser" "$SKILLS_DIR/" 2>>"$LOG" || log "agent-browser skill failed"

# 5) Figma Context MCP (telemetry off; the real Figma token, if any, is injected by the network proxy)
"$CLAUDE_BIN" mcp remove figma-context --scope user >/dev/null 2>&1  # idempotent re-run
"$CLAUDE_BIN" mcp add figma-context --scope user -e FRAMELINK_TELEMETRY=off -e FIGMA_API_KEY=proxy-injected \
  -- figma-developer-mcp --stdio >>"$LOG" 2>&1 || log "figma-context MCP add failed"

exit 0
