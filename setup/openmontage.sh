#!/bin/bash
# OpenMontage (video production): clone or update, make setup + dev deps + Piper voice; Remotion uses the
# preinstalled Chrome. Installed on demand (first install several to 15 minutes): install.sh does not run this at
# session start but writes install-openmontage. Run with LOG exported. Every step is non-blocking.
: "${LOG:?}"
log() { echo "[openmontage] $*" >>"$LOG"; }
export PATH="/opt/node22/bin:/root/.local/bin:$PATH"
O=/home/user/openmontage

if [ -d "$O/.git" ]; then
  timeout 120 git -C "$O" pull -q --ff-only >>"$LOG" 2>&1 || log "git pull failed"
else
  mkdir -p /home/user
  timeout 180 git clone -q --depth 1 https://github.com/openmontageinc/openmontage "$O" >>"$LOG" 2>&1 || log "git clone failed"
fi
[ -f "$O/Makefile" ] || { log "no Makefile; stopping"; exit 0; }

(cd "$O" && timeout 900 make setup) >>"$LOG" 2>&1 || log "make setup failed"
(cd "$O" && timeout 300 .venv/bin/python -m pip install -q -r requirements-dev.txt) >>"$LOG" 2>&1 || log "dev deps failed"
mkdir -p /root/.piper/models
(cd "$O" && timeout 180 .venv/bin/python -m piper.download_voices --download-dir /root/.piper/models en_US-lessac-medium) >>"$LOG" 2>&1 \
  || log "Piper voice download failed"
git -C "$O" checkout -q -- remotion-composer/package-lock.json 2>/dev/null

# Point Remotion at the preinstalled headless Chrome instead of downloading one
R="$O/remotion-composer/node_modules/.remotion/chrome-headless-shell"
M="$O/remotion-composer/node_modules/@remotion/renderer/dist/esm/index.mjs"
H="$(find /opt/pw-browsers -maxdepth 2 -type d -path '*/chromium_headless_shell-*/chrome-headless-shell-linux64' 2>/dev/null | sort | tail -1)"
V="$(grep -o 'TESTED_VERSION = "[0-9.]*"' "$M" 2>/dev/null | grep -o '[0-9][0-9.]*[0-9]')"
if [ -n "$H" ] && [ -n "$V" ]; then
  mkdir -p "$R/linux64" && ln -sfn "$H" "$R/linux64/chrome-headless-shell-linux64" && printf %s "$V" >"$R/VERSION"
else
  log "headless Chrome link skipped (chrome='$H' version='$V')"
fi

log "done"
exit 0
