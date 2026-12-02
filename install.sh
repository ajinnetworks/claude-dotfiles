#!/bin/bash
# Entry point. Run by the cloud environment setup script at every fresh session start (as root).
# Each part is non-blocking: a failure is logged and the next part still runs; this script always exits 0.
# Log: /tmp/dotfiles-install.log
DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_BIN="$(command -v claude || echo /opt/node22/bin/claude)"
LOG=/tmp/dotfiles-install.log
export DOTFILES_DIR CLAUDE_BIN LOG

log() { echo "[dotfiles] $*" >>"$LOG"; }

# Boot time vs start time tells a setup-script run (starts within a few minutes of boot)
# apart from a manual re-run later in the session. btime = boot time, epoch seconds (UTC).
now_epoch="$(date -u +%s)"
boot_epoch="$(awk '/^btime/ {print $2}' /proc/stat 2>/dev/null)"
if [ -n "$boot_epoch" ]; then
  boot_iso="$(date -u -d "@$boot_epoch" +%FT%TZ)"; since_boot="$((now_epoch - boot_epoch))s"
else
  boot_iso="unknown"; since_boot="unknown"
fi
log "start $(date -u -d "@$now_epoch" +%FT%TZ) boot=$boot_iso since_boot=$since_boot pid=$$ ppid=$PPID rev=$(git -C "$DOTFILES_DIR" rev-parse --short HEAD 2>/dev/null || echo unknown)"

# 1) User-level CLAUDE.md (skill routing rules)
mkdir -p "$HOME/.claude"
if cp "$DOTFILES_DIR/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"; then log "CLAUDE.md installed"; else log "CLAUDE.md copy failed"; fi

# 2) Parts, in the same order the inline setup script used
for part in plugins omniroute design-tools extra-skills; do
  if bash "$DOTFILES_DIR/setup/$part.sh"; then log "$part ok"; else log "$part exited non-zero"; fi
done

log "end $(date -u +%FT%TZ) took=$(( $(date -u +%s) - now_epoch ))s"
exit 0
