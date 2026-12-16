#!/bin/bash
# youtube-shorts-factory skill + its Python dependency. Installed on demand: install.sh does not run this at
# session start but writes install-ytshorts. Run with LOG exported. Every step is non-blocking.
: "${LOG:?}"
log() { echo "[ytshorts] $*" >>"$LOG"; }
export PATH="/opt/node22/bin:/root/.local/bin:$PATH"
Y=/root/.claude/skills/youtube-shorts-factory

if [ -d "$Y/.git" ]; then
  timeout 120 git -C "$Y" pull -q --ff-only >>"$LOG" 2>&1 || log "git pull failed"
else
  mkdir -p "${Y%/*}"
  timeout 120 git clone -q --depth 1 https://github.com/ninestonelee/youtube-shorts-factory "$Y" >>"$LOG" 2>&1 || log "git clone failed"
fi
pip install -q youtube-transcript-api >>"$LOG" 2>&1 || log "pip install failed"

log "done"
exit 0
