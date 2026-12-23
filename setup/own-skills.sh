#!/bin/bash
# Skills kept in this repo (skills/<name>/SKILL.md). Run by install.sh with LOG and DOTFILES_DIR exported.
# Every step is non-blocking. The yt-* skills are also installed for Codex (~/.agents/skills).
: "${LOG:?}" "${DOTFILES_DIR:?}"
log() { echo "[own-skills] $*" >>"$LOG"; }
SKILLS_DIR="$HOME/.claude/skills"
CODEX_SKILLS_DIR="$HOME/.agents/skills"
APT_TIMEOUT=120

mkdir -p "$SKILLS_DIR" "$CODEX_SKILLS_DIR"
for d in "$DOTFILES_DIR"/skills/*/; do
  s="$(basename "$d")"
  if [ -f "$d/SKILL.md" ]; then
    rm -rf "${SKILLS_DIR:?}/$s" && cp -r "$d" "$SKILLS_DIR/$s" && log "$s installed"
    case "$s" in
      yt-*) rm -rf "${CODEX_SKILLS_DIR:?}/$s" && cp -r "$d" "$CODEX_SKILLS_DIR/$s" && log "$s installed for Codex" ;;
    esac
  else
    log "$s skipped: no SKILL.md"
  fi
done

# music-shorts-factory: Korean font for ffmpeg drawtext captions (scripts/assemble.sh)
if ! fc-list 2>/dev/null | grep -qi nanum; then
  if timeout "$APT_TIMEOUT" apt-get install -y -q --no-install-recommends fonts-nanum >>"$LOG" 2>&1 \
    || { timeout "$APT_TIMEOUT" apt-get update -q >>"$LOG" 2>&1 \
         && timeout "$APT_TIMEOUT" apt-get install -y -q --no-install-recommends fonts-nanum >>"$LOG" 2>&1; }; then
    log "fonts-nanum installed"
  else
    log "fonts-nanum install failed"
  fi
fi

log "done"
exit 0
