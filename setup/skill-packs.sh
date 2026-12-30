#!/bin/bash
# Third-party skill packs that come with their own installer or extra files: taste-skill, ECC, motionsites.
# Run at every session start by install.sh with LOG exported, after own-skills. Every step is non-blocking.
: "${LOG:?}"
log() { echo "[skill-packs] $*" >>"$LOG"; }
CLAUDE_DIR="$HOME/.claude"
REPOS_DIR="$CLAUDE_DIR/skill-repos"
CLONE_TIMEOUT=120
ECC_TIMEOUT=300
mkdir -p "$REPOS_DIR" "$CLAUDE_DIR/skills"

# fetch_pinned <dir> <repo> <commit>: put exactly that commit in <dir>; does nothing when it is already there
fetch_pinned() {
  [ "$(git -C "$1" rev-parse HEAD 2>/dev/null)" = "$3" ] && return 0
  rm -rf "$1"
  { git init -q "$1" \
      && timeout "$CLONE_TIMEOUT" git -C "$1" fetch -q --depth 1 "$2" "$3" \
      && git -C "$1" checkout -q FETCH_HEAD; } >>"$LOG" 2>&1
}

# 1) taste-skill 2.6 (design-taste-frontend), pinned: claude/CLAUDE.md has rules for this version, so change both
# together. Its installer links it into ~/.claude/skills
TASTE_REPO="https://github.com/leonxlnx/taste-skill"
TASTE_COMMIT="bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb"
taste="$REPOS_DIR/taste-skill"
fetch_pinned "$taste" "$TASTE_REPO" "$TASTE_COMMIT" || log "taste-skill fetch failed"
if [ -x "$taste/install.sh" ] && bash "$taste/install.sh" >>"$LOG" 2>&1; then
  log "taste-skill installed"
else
  log "taste-skill install failed"
fi

# 2) ECC selective install (pinned): workflow-quality + supply-chain + 3 ML skills, no hooks
ECC_VERSION="2.2.3"
ECC_MODULES="rules-core,agents-core,commands-core,platform-configs,workflow-quality,supply-chain-domain"
ECC_SKILLS="ml-adoption-playbook,pytorch-patterns,recsys-pipeline-architect"
ecc() { timeout "$ECC_TIMEOUT" npx -y "ecc-universal@$ECC_VERSION" install --target claude "$@" >>"$LOG" 2>&1; }
if ecc --modules "$ECC_MODULES" --no-hooks; then log "ECC modules installed"; else log "ECC modules failed"; fi
if ecc --skills "$ECC_SKILLS"; then log "ECC skills installed"; else log "ECC skills failed"; fi
# Undo the installer's includeCoAuthoredBy=false so commit attribution stays as before
node -e '
  const fs = require("fs"), file = process.argv[1];
  const { includeCoAuthoredBy, ...rest } = JSON.parse(fs.readFileSync(file, "utf8"));
  fs.writeFileSync(file, JSON.stringify(rest, null, 2) + "\n");
' "$CLAUDE_DIR/settings.json" >>"$LOG" 2>&1 || log "ECC attribution reset failed"

# 3) motionsites-web-builder skill (pinned commit) + Python Playwright matching the preinstalled Node one
MOTION_REPO="https://github.com/Motionsites-AI/claude-skill"
MOTION_COMMIT="a57e6d245ec4982fd804db5ac38711569bdfd094"
motion="$REPOS_DIR/motionsites"
motion_skill="$motion/plugins/motionsites-web-builder/skills/motionsites-web-builder"
motion_link="$CLAUDE_DIR/skills/motionsites-web-builder"
fetch_pinned "$motion" "$MOTION_REPO" "$MOTION_COMMIT" || log "motionsites fetch failed"
if [ -f "$motion_skill/SKILL.md" ]; then
  [ -L "$motion_link" ] || rm -rf "$motion_link"
  ln -sfn "$motion_skill" "$motion_link" && log "motionsites-web-builder installed"
fi
playwright_version="$(node -p 'require("playwright/package.json").version' 2>>"$LOG")"
if [ -n "$playwright_version" ]; then
  pip install -q --break-system-packages "playwright==$playwright_version" >>"$LOG" 2>&1 || log "Python Playwright failed"
else
  log "Python Playwright skipped: Node Playwright not found"
fi

log "done"
exit 0
