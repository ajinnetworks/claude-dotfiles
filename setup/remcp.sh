#!/bin/bash
# RE MCP (binary/malware analysis): radare2 6.2.6 + r2mcp 1.9.0 + YaraFlux (fork, pinned 1c4769d) under /opt/mcp,
# registered as the "radare2" and "yaraflux" MCP servers. Each piece is skipped if present. Installed on demand
# (first install builds radare2, several minutes): install.sh does not run this at session start but writes
# install-remcp. Run with CLAUDE_BIN and LOG exported. Every step is non-blocking.
: "${CLAUDE_BIN:?}" "${LOG:?}"
log() { echo "[remcp] $*" >>"$LOG"; }
export PATH="/opt/node22/bin:/root/.local/bin:$PATH"
G=https://github.com
M=/opt/mcp
S="$M/src"
Y="$M/YaraFlux"
mkdir -p "$S" "$M/bin" "$M/samples"

# 1) radare2 + r2mcp, built from pinned tags
if ! command -v r2mcp >/dev/null; then
  rm -rf "$S/radare2" "$S/radare2-mcp"
  timeout 300 git clone -q --depth 1 -b 6.2.6 "$G/radareorg/radare2" "$S/radare2" >>"$LOG" 2>&1 || log "radare2 clone failed"
  timeout 300 git clone -q --depth 1 -b 1.9.0 "$G/radareorg/radare2-mcp" "$S/radare2-mcp" >>"$LOG" 2>&1 || log "r2mcp clone failed"
  (cd "$S/radare2" && ./configure --prefix=/usr/local && make -j"$(nproc)" && make install && ldconfig) >>"$LOG" 2>&1 || log "radare2 build failed"
  (cd "$S/radare2-mcp" && ./configure --prefix=/usr/local && make -j"$(nproc)" && make install) >>"$LOG" 2>&1 || log "r2mcp build failed"
fi

# 2) YaraFlux at a pinned commit, in its own venv (pyproject patched so setuptools finds the src/ package)
if [ ! -x "$Y/.venv/bin/python" ]; then
  rm -rf "$Y"
  if timeout 300 git clone -q "$G/lwsinclair/YaraFlux" "$Y" >>"$LOG" 2>&1 && git -C "$Y" checkout -q 1c4769d >>"$LOG" 2>&1 \
     && [ -f "$Y/uv.lock" ]; then
    (
      cd "$Y" || exit 1
      sed -i 's|^packages = \["yaraflux_mcp_server", "yaraflux_mcp_server.routers"\]$||' pyproject.toml
      sed -i '0,/^\[tool.black\]/s//[tool.setuptools.packages.find]\nwhere = ["src"]\n\n[tool.black]/' pyproject.toml
      uv venv -q -p 3.13 .venv && uv export --frozen --no-dev --no-hashes --no-emit-project -q >.req.txt \
        && uv pip install -q -p .venv/bin/python -r .req.txt && uv pip install -q -p .venv/bin/python --no-deps .
    ) >>"$LOG" 2>&1 || { log "YaraFlux install failed"; rm -rf "$Y/.venv"; }  # so that a re-run tries again
  else
    log "YaraFlux clone or checkout failed"
  fi
fi

# 3) Replace the sample .env secrets with locally generated ones, once
if [ -f "$Y/.env" ] && grep -q "^ADMIN_PASSWORD=" "$Y/.env" && ! grep -q "^# regenerated" "$Y/.env"; then
  python3 -I - "$Y/.env" "$Y/data" <<'PY' >>"$LOG" 2>&1 || log ".env regeneration failed"
import re, secrets, sys
p, d = sys.argv[1], sys.argv[2]; s = open(p).read()
v = {"JWT_SECRET_KEY": secrets.token_hex(32), "ADMIN_PASSWORD": secrets.token_urlsafe(24), "DEBUG": "false", "HOST": "127.0.0.1",
     "STORAGE_DIR": d, "YARA_RULES_DIR": d + "/rules", "YARA_SAMPLES_DIR": d + "/samples", "YARA_RESULTS_DIR": d + "/results"}
for k, x in v.items(): s = re.sub(rf"^{k}=.*$", f"{k}={x}", s, flags=re.M)
open(p, "w").write("# regenerated locally\n" + s)
PY
  chmod 600 "$Y/.env"; mkdir -p "$Y/data"
fi

# 4) MCP launcher and registration
printf '#!/bin/sh\ncd %s || exit 1\nexec %s/.venv/bin/python -m yaraflux_mcp_server.mcp_server --transport stdio "$@"\n' "$Y" "$Y" >"$M/bin/yaraflux-mcp"
chmod +x "$M/bin/yaraflux-mcp"
"$CLAUDE_BIN" mcp get radare2 >/dev/null 2>&1 || "$CLAUDE_BIN" mcp add -s user radare2 -- /usr/local/bin/r2mcp -s "$M/samples" >>"$LOG" 2>&1 || log "radare2 MCP add failed"
"$CLAUDE_BIN" mcp get yaraflux >/dev/null 2>&1 || "$CLAUDE_BIN" mcp add -s user yaraflux -- "$M/bin/yaraflux-mcp" >>"$LOG" 2>&1 || log "yaraflux MCP add failed"

log "done"
exit 0
