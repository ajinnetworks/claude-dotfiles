#!/bin/bash
# Craft Anything (software/website analysis CLI + MCP server, github.com/storytold/craft-anything): built from source
# at a pinned commit, then registered with Claude Code. The build takes about 6 minutes on 4 cores.
# Installed on demand: install.sh does not run this at session start but writes install-craft-anything. Run with LOG exported.
# Exits non-zero when it is not installed. Leaves Craft Anything's own default in place: Clean room (deep_mode = false).
: "${LOG:?}"
log() { echo "[craft-anything] $*" >>"$LOG"; }
die() { log "$*"; echo "craft-anything: $* (log: $LOG)" >&2; exit 1; }

# To update: review the new commit first, then change this one line. The craft-anything cloud environment pins the same commit.
CRAFT_COMMIT="214a5491f50eb2a5af3cb026bff88ed71fb0d979"
CRAFT_REPO="https://github.com/storytold/craft-anything"

export PATH="$HOME/.cargo/bin:$PATH"
SRC="${CRAFT_SRC:-/opt/craft-anything}"   # overridden by the tests only
BIN="$HOME/.cargo/bin/craft-anything-cli"
STAMP="$HOME/.cargo/.craft-anything-commit"   # commit the binary was built from

if [ -x "$BIN" ] && [ "$(cat "$STAMP" 2>/dev/null)" = "$CRAFT_COMMIT" ]; then
  log "$CRAFT_COMMIT already built"
else
  command -v cargo >/dev/null || die "cargo not found"
  if [ -e "$SRC" ] && [ ! -d "$SRC/.git" ]; then die "$SRC exists and is not a git checkout"; fi
  mkdir -p "$SRC" || die "cannot create $SRC"
  git -C "$SRC" init -q >>"$LOG" 2>&1 || die "git init failed in $SRC"
  timeout 300 git -C "$SRC" fetch -q --depth 1 "$CRAFT_REPO" "$CRAFT_COMMIT" >>"$LOG" 2>&1 || die "download failed"
  git -C "$SRC" checkout -q --detach FETCH_HEAD >>"$LOG" 2>&1 || die "checkout failed"
  # LTO off + 16 codegen units: 9m26s -> 7m04s on 4 cores, binary 26% larger (measured 2026-12-08)
  CARGO_PROFILE_RELEASE_LTO=false CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 \
    timeout 1800 cargo install --locked --force --path "$SRC/apps/craft-anything-cli" >>"$LOG" 2>&1 || die "build failed"
  [ -x "$BIN" ] || die "the build left no $BIN"
  echo "$CRAFT_COMMIT" >"$STAMP" || die "cannot write $STAMP"
  rm -rf "$SRC/target"   # build leftovers, over 1 GB
fi

# Registers the MCP server in ~/.claude.json and writes the craft-anything skill
"$BIN" setup --client claude_code --yes >>"$LOG" 2>&1 || die "Claude Code setup failed"
if ! "$BIN" ai list 2>>"$LOG" | grep -q '"Claude Code"'; then
  "$BIN" ai add --kind agent_cli --model claude-code "Claude Code" >>"$LOG" 2>&1 || die "adding the Claude Code backend failed"
fi

log "$CRAFT_COMMIT installed"
exit 0
