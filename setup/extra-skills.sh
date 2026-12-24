#!/bin/bash
# Third-party skills that are SKILL.md prompts, with at most reviewed helper files. Run by install.sh with LOG exported.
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

# addyosmani/agent-skills (MIT). Reviewed: 4 of its skills that do not overlap with installed ones.
# Only executable file: constraint-driven-development/scripts/quality-gate.mjs (reads a JSON report, no network or writes).
# Left out: doubt-driven-development (spawns subagents, offers external models), plugin commands and agents (name clashes).
ASKILLS_REPO="https://github.com/addyosmani/agent-skills.git"
ASKILLS_COMMIT="702dac3bb2282d8c88c003acb15070e21331cd08"
ASKILLS_SKILLS="constraint-driven-development source-driven-development observability-and-instrumentation deprecation-and-migration"

src="$(mktemp -d)"
if (cd "$src" && git init -q && git fetch -q --depth 1 "$ASKILLS_REPO" "$ASKILLS_COMMIT" && git checkout -q FETCH_HEAD) >>"$LOG" 2>&1; then
  for s in $ASKILLS_SKILLS; do
    if [ -f "$src/skills/$s/SKILL.md" ]; then
      rm -rf "${SKILLS_DIR:?}/$s" && cp -rL "$src/skills/$s" "$SKILLS_DIR/" \
        && cp "$src/LICENSE" "$SKILLS_DIR/$s/" && log "agent-skills: $s installed"
    else
      log "agent-skills: $s missing at pinned commit"
    fi
  done
else
  log "agent-skills fetch failed"
fi
rm -rf "$src"

log "done"
exit 0
