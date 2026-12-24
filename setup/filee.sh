#!/bin/bash
# Filee (offline file converter, github.com/KnifeLemon/Filee): official linux-x64 release, pinned version + SHA256.
# Installed on demand: install.sh does not run this at session start but writes install-filee. Run with LOG exported.
# Exits non-zero when Filee was not installed, so install-filee does not report success.
: "${LOG:?}"
log() { echo "[filee] $*" >>"$LOG"; }
die() { log "$*"; echo "filee: $* (log: $LOG)" >&2; exit 1; }

# To update: take both values from the release's Filee-<version>-linux-x64-SHA256SUMS.txt
FILEE_VERSION="2.8.0"
FILEE_SHA256="9dd25a7445410beafb3291fba0f78d6dbe6a2928bb8ad8e5896aef557c83861c"

BIN="$HOME/.local/bin/filee"
APP="${XDG_DATA_HOME:-$HOME/.local/share}/filee/application"
installed_version() { "$BIN" version 2>/dev/null | awk '{print $2; exit}'; }

[ "$(uname -m)" = x86_64 ] || die "only x86_64 is supported, this is $(uname -m)"
if [ "$(installed_version)" = "$FILEE_VERSION" ]; then log "$FILEE_VERSION already installed"; exit 0; fi

work="$(mktemp -d)" || die "mktemp failed"
trap 'rm -rf "$work"' EXIT
name="Filee-$FILEE_VERSION-linux-x64.tar.gz"
curl -fsSL --retry 3 --max-time 300 -o "$work/$name" \
  "https://github.com/KnifeLemon/Filee/releases/download/v$FILEE_VERSION/$name" >>"$LOG" 2>&1 || die "download failed"
echo "$FILEE_SHA256  $work/$name" | sha256sum -c - >>"$LOG" 2>&1 || die "checksum mismatch"
mkdir "$work/x" || die "mkdir failed"
tar -xzf "$work/$name" -C "$work/x" >>"$LOG" 2>&1 || die "extract failed"
installer="$(find "$work/x" -maxdepth 2 -name install.sh -print -quit)"
[ -n "$installer" ] || die "install.sh not found in the package"

# Another version is present: Filee's installer swaps it in place and keeps settings and engines.
# Run it from the temp folder: without ~/.config, Filee writes its log to the current folder.
args=()
[ -f "$APP/.filee-package" ] && args=(--upgrade)
(cd "$work" && sh "$installer" "${args[@]}") >>"$LOG" 2>&1 || die "Filee's installer failed"
[ "$(installed_version)" = "$FILEE_VERSION" ] || die "filee does not run after the install"

log "$FILEE_VERSION installed"
exit 0
