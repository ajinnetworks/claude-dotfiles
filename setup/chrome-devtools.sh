#!/bin/bash
# chrome-devtools MCP server (pinned): preinstalled Chromium, headless; telemetry, CrUX and update checks off.
# Run at every session start by install.sh with CLAUDE_BIN, LOG exported. Every step is non-blocking.
: "${CLAUDE_BIN:?}" "${LOG:?}"
log() { echo "[chrome-devtools] $*" >>"$LOG"; }
CDT_VERSION="1.17.0"
CDT_NAME="chrome-devtools"
CHROMIUM=/opt/pw-browsers/chromium
NPM_TIMEOUT=180

if [ "$(chrome-devtools-mcp --version 2>/dev/null)" != "$CDT_VERSION" ]; then
  timeout "$NPM_TIMEOUT" npm install -g --no-fund --no-audit "chrome-devtools-mcp@$CDT_VERSION" >>"$LOG" 2>&1 \
    || log "chrome-devtools-mcp install failed"
fi
if ! "$CLAUDE_BIN" mcp get "$CDT_NAME" >/dev/null 2>&1; then
  "$CLAUDE_BIN" mcp add "$CDT_NAME" --scope user -e CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS=1 -- \
    chrome-devtools-mcp --headless --isolated --executablePath="$CHROMIUM" --chromeArg=--no-sandbox \
    --no-usage-statistics --no-performance-crux >>"$LOG" 2>&1 || log "MCP registration failed"
fi

log "done"
exit 0
