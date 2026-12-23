#!/bin/bash
# Skills kept in this repo (skills/<name>/SKILL.md). Run by install.sh with LOG and DOTFILES_DIR exported.
# Every step is non-blocking. The yt-* skills are also installed for Codex (~/.agents/skills).
: "${LOG:?}" "${DOTFILES_DIR:?}"
log() { echo "[own-skills] $*" >>"$LOG"; }
SKILLS_DIR="$HOME/.claude/skills"
CODEX_SKILLS_DIR="$HOME/.agents/skills"
APT_TIMEOUT=120
MARKER=".managed-by-dotfiles"

mkdir -p "$SKILLS_DIR" "$CODEX_SKILLS_DIR"

# Copy the skill into a staging folder in the destination directory, check it, then swap it in with
# mv. A failed copy never removes the skill that is already installed. An existing folder without
# our marker belongs to the user and is left alone.
install_skill() {
  local src="$1" dest_dir="$2" name="$3" label="${4:-}"
  local dest="$dest_dir/$name" staging old
  if [ -e "$dest" ] && [ ! -f "$dest/$MARKER" ]; then
    log "$name skipped: unmanaged existing skill"
    return 0
  fi
  staging="$(mktemp -d "${dest_dir:?}/.$name.staging.XXXXXX")" || { log "$name skipped: staging failed"; return 1; }
  if ! cp -R "$src/." "$staging/"; then
    rm -rf "$staging"
    log "$name skipped: copy failed"
    return 1
  fi
  if [ ! -f "$staging/SKILL.md" ]; then
    rm -rf "$staging"
    log "$name skipped: copy incomplete"
    return 1
  fi
  : >"$staging/$MARKER"
  old=""
  if [ -e "$dest" ]; then
    old="$dest_dir/.$name.previous.$$"
    if ! mv "$dest" "$old"; then
      rm -rf "$staging"
      log "$name skipped: could not move existing skill"
      return 1
    fi
  fi
  if mv "$staging" "$dest"; then
    if [ -n "$old" ]; then rm -rf "$old"; fi
    log "$name installed$label"
  else
    if [ -n "$old" ]; then mv "$old" "$dest"; fi
    rm -rf "$staging"
    log "$name skipped: replace failed"
    return 1
  fi
  return 0
}

for d in "$DOTFILES_DIR"/skills/*/; do
  s="$(basename "$d")"
  if [ -f "$d/SKILL.md" ]; then
    install_skill "$d" "$SKILLS_DIR" "$s"
    case "$s" in
      yt-*) install_skill "$d" "$CODEX_SKILLS_DIR" "$s" " for Codex" ;;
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
