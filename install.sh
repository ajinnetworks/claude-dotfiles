#!/bin/bash
# Entry point. Run by the cloud environment setup script at every fresh session start (as root).
# Each part is non-blocking: a failure is logged and the next part still runs; this script always exits 0.
# Log: /tmp/dotfiles-install.log
DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_BIN="$(command -v claude || echo /opt/node22/bin/claude)"
LOG=/tmp/dotfiles-install.log
export DOTFILES_DIR CLAUDE_BIN LOG

log() { echo "[dotfiles] $*" >>"$LOG"; }
log "start $(date -u +%FT%TZ) rev=$(git -C "$DOTFILES_DIR" rev-parse --short HEAD 2>/dev/null || echo unknown)"

# 1) User-level CLAUDE.md (skill routing rules)
mkdir -p "$HOME/.claude"
if cp "$DOTFILES_DIR/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"; then log "CLAUDE.md installed"; else log "CLAUDE.md copy failed"; fi

# 2) Parts, in the same order the inline setup script used
for part in plugins omniroute design-tools; do
  if bash "$DOTFILES_DIR/setup/$part.sh"; then log "$part ok"; else log "$part exited non-zero"; fi
done

log "end $(date -u +%FT%TZ)"
exit 0
