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

# 2) Parts run at every session start
for part in plugins design-skills extra-skills own-skills; do
  if bash "$DOTFILES_DIR/setup/$part.sh"; then log "$part ok"; else log "$part exited non-zero"; fi
done

# Unused claude.ai connectors: after the parts, which also write settings.json
if python3 "$DOTFILES_DIR/setup/deny-connectors.py" >>"$LOG" 2>&1; then log "deny-connectors ok"; else log "deny-connectors failed"; fi

# 3) On-demand parts: not run at start (slow, and OmniRoute's first MCP start outlasts the 30s connect timeout).
# Keep a copy of this checkout (the setup script deletes it) and write one command per part: install-<part>
ONDEMAND_DIR=/usr/local/share/claude-dotfiles
ONDEMAND_PARTS="omniroute design-tools openmontage remcp ytshorts filee"   # space-separated; add a part here to move it out of session start
rm -rf "$ONDEMAND_DIR" && mkdir -p "$ONDEMAND_DIR" && cp -r "$DOTFILES_DIR/setup" "$DOTFILES_DIR/omniroute" "$ONDEMAND_DIR/"
for part in $ONDEMAND_PARTS; do
  cat >"/usr/local/bin/install-$part" <<EOF
#!/bin/bash
# On-demand install of the "$part" part of claude-dotfiles. Exits non-zero when the part is not usable afterwards.
export DOTFILES_DIR=$ONDEMAND_DIR CLAUDE_BIN=$CLAUDE_BIN LOG=/tmp/$part-install.log
exec bash "\$DOTFILES_DIR/setup/ondemand.sh" "$part"
EOF
  chmod 755 "/usr/local/bin/install-$part" && log "install-$part ready (on demand)"
done

log "end $(date -u +%FT%TZ) took=$(( $(date -u +%s) - now_epoch ))s"
exit 0
