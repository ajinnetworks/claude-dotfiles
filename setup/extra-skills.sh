#!/bin/bash
# Prompt-only third-party skills (SKILL.md files, no scripts). Run by install.sh with LOG exported.
# Pinned to a reviewed commit; every step is non-blocking.
: "${LOG:?}"
log() { echo "[extra-skills] $*" >>"$LOG"; }
SKILLS_DIR="$HOME/.claude/skills"

# Jakeschincariol/claude-illegal-codes (MIT). Reviewed: 5 SKILL.md files, no executable code.
ICODES_REPO="https://github.com/Jakeschincariol/claude-illegal-codes.git"
ICODES_COMMIT="ae136db77f3271c2490dbd267be0efe00596d2ec"
ICODES_SKILLS="china-maxing aura-farming 67 crash-out larp"

mkdir -p "$SKILLS_DIR"
src="$(mktemp -d)"
if (cd "$src" && git init -q && git fetch -q --depth 1 "$ICODES_REPO" "$ICODES_COMMIT" && git checkout -q FETCH_HEAD) >>"$LOG" 2>&1; then
  for s in $ICODES_SKILLS; do
    if [ -f "$src/$s/SKILL.md" ]; then
      rm -rf "${SKILLS_DIR:?}/$s" && cp -r "$src/$s" "$SKILLS_DIR/"
    else
      log "illegal-codes: $s missing at pinned commit"
    fi
  done
  log "illegal-codes skills installed"
else
  log "illegal-codes fetch failed"
fi
rm -rf "$src"

# MagnusTautra/agent-debate-skill (MIT). Reviewed: SKILL.md at repo root, no executable code.
# Installs SKILL.md + LICENSE only (README is not used by the skill).
ADEBATE_REPO="https://github.com/MagnusTautra/agent-debate-skill.git"
ADEBATE_COMMIT="c5580364666d3f97a418bab5a667c1121e2de7ba"
ADEBATE_NAME="agent-debate"

src="$(mktemp -d)"
if (cd "$src" && git init -q && git fetch -q --depth 1 "$ADEBATE_REPO" "$ADEBATE_COMMIT" && git checkout -q FETCH_HEAD) >>"$LOG" 2>&1 \
   && [ -f "$src/SKILL.md" ]; then
  rm -rf "${SKILLS_DIR:?}/$ADEBATE_NAME" && mkdir -p "$SKILLS_DIR/$ADEBATE_NAME" \
    && cp "$src/SKILL.md" "$src/LICENSE" "$SKILLS_DIR/$ADEBATE_NAME/" \
    && log "$ADEBATE_NAME installed"
else
  log "$ADEBATE_NAME fetch failed"
fi
rm -rf "$src"

log "done"
exit 0
