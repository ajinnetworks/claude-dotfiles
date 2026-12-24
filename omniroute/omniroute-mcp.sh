#!/bin/bash
# Installed as /usr/local/bin/omniroute-mcp and registered as the "omniroute" MCP server (stdio).
# Start OmniRoute on loopback, provision admin password + manage key once, run MCP stdio (logs to $LOG, not stdout).
# Claude gives an MCP server 30s to connect. The first start takes about that long, so setup/omniroute.sh does it with
# --provision (stops before the MCP server). Later starts bring the gateway up in the background and answer at once:
# when a container resumes, all MCP servers start together and the gateway alone takes about 25s.
D="${DATA_DIR:-$HOME/.omniroute}"; P="${OMNI_PORT:-20128}"; B="http://127.0.0.1:$P"; LOG="$D/mcp-wrapper.log"
export DATA_DIR="$D" OMNIROUTE_SERVER_HOST=127.0.0.1 OMNIROUTE_EMERGENCY_FALLBACK=false
export ARENA_ELO_SYNC_ENABLED=false   # no leaderboard download from api.wulong.dev / Hugging Face at start
mkdir -p "$D"; umask 077
up() { curl -sf -m 3 "$B/api/monitoring/health" >/dev/null; }
start() { omniroute serve --daemon --no-open --port "$P" >>"$LOG" 2>&1; for _ in $(seq 90); do up && return 0; sleep 1; done; return 1; }
gateway() { up || start || { echo "omniroute gateway failed to start; see $LOG" >&2; return 1; }; }
seed() {   # re-seed when seed.json changes
  local SEED=/usr/local/share/omniroute/seed.json H; H=$(sha1sum "$SEED" 2>/dev/null | cut -c1-12)
  if [ -n "$H" ] && [ "$(cat "$D/.seeded" 2>/dev/null)" != "$H" ]; then
    node /usr/local/share/omniroute/seed.mjs "$B" "$D/mcp-key.json" "$SEED" >>"$LOG" 2>&1 && echo "$H" > "$D/.seeded"
  fi
}
if [ -s "$D/mcp-key.json" ] && [ "${1:-}" != --provision ]; then
  { gateway && seed; } </dev/null >>"$LOG" 2>&1 &
else
  gateway || exit 1
fi
if [ ! -s "$D/mcp-key.json" ]; then
  [ -s "$D/admin-password" ] || node -e 'process.stdout.write(require("crypto").randomBytes(18).toString("base64url"))' > "$D/admin-password"
  omniroute-reset-password --password-stdin < "$D/admin-password" >>"$LOG" 2>&1
  omniroute stop >>"$LOG" 2>&1; start || exit 1   # a password reset applies only after a restart
  J="$D/.cj"; PJ=$(node -e 'console.log(JSON.stringify({password:require("fs").readFileSync(process.argv[1],"utf8")}))' "$D/admin-password")
  curl -sf -m 60 -c "$J" -X POST "$B/api/auth/login" -H 'content-type: application/json' -d "$PJ" >>"$LOG" 2>&1 || echo "login failed" >>"$LOG"
  for i in 1 2 3 4 5; do curl -sf -m 60 -b "$J" -X POST "$B/api/keys" -H 'content-type: application/json' \
    -d '{"name":"claude-code-mcp"}' > "$D/mcp-key.json.tmp" && break; echo "key create retry $i" >>"$LOG"; sleep 3; done
  ID=$(node -p 'JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).id' "$D/mcp-key.json.tmp" 2>/dev/null)
  curl -sf -m 60 -b "$J" -X PATCH "$B/api/keys/$ID" -H 'content-type: application/json' -d '{"scopes":["manage"]}' >>"$LOG" 2>&1 \
    && mv "$D/mcp-key.json.tmp" "$D/mcp-key.json"; rm -f "$J" "$D/mcp-key.json.tmp"
  omniroute stop >>"$LOG" 2>&1; start || exit 1   # restart flushes the cached key scopes
fi
[ -s "$D/mcp-key.json" ] || { echo "omniroute key not provisioned; see $LOG" >&2; exit 1; }
[ "${1:-}" = --provision ] && { seed; exit 0; }
OMNIROUTE_API_KEY="$(node -p 'JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).key' "$D/mcp-key.json")"
export OMNIROUTE_BASE_URL="$B" OMNIROUTE_API_KEY
exec omniroute --mcp
