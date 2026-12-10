#!/bin/bash
# Design skills: ui-ux-pro-max skill set (7 prompt skills, pinned commit). Run at every session start by install.sh
# with LOG exported: ~1s, and the CLAUDE.md skill routing uses these as defaults. The slow npm design CLIs are in
# setup/design-tools.sh, installed on demand (install-design-tools). Every step is non-blocking.
: "${LOG:?}"
log() { echo "[design-skills] $*" >>"$LOG"; }
SKILLS_DIR="$HOME/.claude/skills"

# Pinned commit (bump only after reviewing the new release).
UUPM_REPO="https://github.com/nextlevelbuilder/ui-ux-pro-max-skill.git"
UUPM_COMMIT="b9f48bb1bfda323a5fc64a9f0fdcb9870183be88"
UUPM_SKILLS="ui-ux-pro-max design-system design ui-styling brand banner-design slides"

mkdir -p "$SKILLS_DIR"

# 1) ui-ux-pro-max skill set, from the reviewed commit only
uupm_src="$(mktemp -d)"
if (cd "$uupm_src" && git init -q && git fetch -q --depth 1 "$UUPM_REPO" "$UUPM_COMMIT" && git checkout -q FETCH_HEAD) >>"$LOG" 2>&1; then
  for s in $UUPM_SKILLS; do
    [ -d "$uupm_src/.claude/skills/$s" ] && rm -rf "${SKILLS_DIR:?}/$s" && cp -r "$uupm_src/.claude/skills/$s" "$SKILLS_DIR/"
  done
  log "ui-ux-pro-max skills installed"
else
  log "ui-ux-pro-max fetch failed"
fi
rm -rf "$uupm_src"

log "done"
exit 0
