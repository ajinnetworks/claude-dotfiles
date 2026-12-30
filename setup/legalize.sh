#!/bin/bash
# law_lookup: Korean laws, precedents, administrative rules and ordinances from the legalize-kr git mirrors
# (tools/legalize/law_lookup.py). Reads the data through blobless git clones, so it works where the GitHub REST API
# is blocked and the legalize-kr plugin's MCP server and legalize-cli fail.
# Installed on demand: install.sh does not run this at session start but writes install-legalize. Run with LOG exported.
# Exits non-zero when law_lookup was not installed, so install-legalize does not report success.
: "${LOG:?}"
log() { echo "[legalize] $*" >>"$LOG"; }
die() { log "$*"; echo "legalize: $* (log: $LOG)" >&2; exit 1; }

DOTFILES_DIR="${DOTFILES_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
SRC="$DOTFILES_DIR/tools/legalize/law_lookup.py"
BIN="$HOME/.local/bin/law_lookup"
MIN_PYTHON="3.10"   # required minimum; law_lookup has been tested only on 3.13

[ -s "$SRC" ] || die "source not found: $SRC"
command -v git >/dev/null || die "git is not installed"
python3 -c "import sys; sys.exit(sys.version_info < tuple(map(int, '$MIN_PYTHON'.split('.'))))" 2>/dev/null \
  || die "python3 $MIN_PYTHON or later is required"

mkdir -p "$(dirname "$BIN")" || die "mkdir failed"
install -m 755 "$SRC" "$BIN" || die "copy failed"
"$BIN" --help >/dev/null 2>>"$LOG" || die "law_lookup does not run after the install"

log "installed $BIN (datasets are cloned into ~/.cache/legalize-kr on first use)"
exit 0
