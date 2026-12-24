#!/bin/bash
# OmniRoute gateway + "omniroute" MCP server. Run by install.sh with CLAUDE_BIN, DOTFILES_DIR, LOG exported.
# Every step is non-blocking.
: "${CLAUDE_BIN:?}" "${DOTFILES_DIR:?}" "${LOG:?}"
log() { echo "[omniroute] $*" >>"$LOG"; }

OMNIROUTE_VERSION="3.8.54"

npm install -g "omniroute@$OMNIROUTE_VERSION" >>"$LOG" 2>&1 || log "npm install failed"
mkdir -p /usr/local/share/omniroute
install -m 644 "$DOTFILES_DIR/omniroute/seed.json" /usr/local/share/omniroute/seed.json
install -m 644 "$DOTFILES_DIR/omniroute/seed.mjs"  /usr/local/share/omniroute/seed.mjs
install -m 755 "$DOTFILES_DIR/omniroute/omniroute-mcp.sh" /usr/local/bin/omniroute-mcp

if command -v omniroute >/dev/null; then
  # First start (password, key, restarts) here, not in the MCP connect
  timeout 240 /usr/local/bin/omniroute-mcp --provision >>"$LOG" 2>&1 </dev/null || log "provisioning failed"
  "$CLAUDE_BIN" mcp remove omniroute --scope user >/dev/null 2>&1
  "$CLAUDE_BIN" mcp add omniroute --scope user -- /usr/local/bin/omniroute-mcp >>"$LOG" 2>&1 || log "MCP add failed"
else
  log "omniroute not on PATH; MCP not registered"
fi

log "done"
exit 0
