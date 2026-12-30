#!/bin/bash
# Runs one on-demand part, then checks that the tools it should provide are really there. The install-<part> commands
# that install.sh writes call this. The parts themselves are non-blocking and exit 0 even when every step failed, so
# their exit code alone says nothing. Exits 1 when the part failed or something is missing.
# Usage: ondemand.sh <part>   (CLAUDE_BIN, DOTFILES_DIR, LOG exported)
: "${CLAUDE_BIN:?}" "${DOTFILES_DIR:?}" "${LOG:?}"
part="${1:?usage: ondemand.sh <part>}"
export PATH="/opt/node22/bin:$HOME/.local/bin:$PATH"

missing=()
need_cmd()  { local c; for c in "$@"; do command -v "$c" >/dev/null || missing+=("command $c"); done; }
need_file() { local f; for f in "$@"; do [ -s "$f" ] || missing+=("file $f"); done; }
# need_py <python> <folder to run in> <module>...: an interpreter alone proves nothing, venvs exist before their packages
need_py()   { local py="$1" dir="$2" m; shift 2
              for m in "$@"; do (cd "$dir" && "$py" -c "import $m") >/dev/null 2>&1 || missing+=("Python module $m ($py)"); done; }
need_mcp()  { local m; for m in "$@"; do "$CLAUDE_BIN" mcp get "$m" >/dev/null 2>&1 || missing+=("MCP server $m"); done; }

# What each part must leave behind. A part without an entry here is refused, so a new part needs one.
has_mcp=0
check_part() {
  case "$part" in
    omniroute)    has_mcp=1; need_cmd omniroute; need_file "${DATA_DIR:-$HOME/.omniroute}/mcp-key.json"; need_mcp omniroute ;;
    design-tools) has_mcp=1; need_cmd agent-browser design.md astryx figma-developer-mcp; need_mcp figma-context ;;
    remcp)        has_mcp=1; need_cmd r2mcp; need_mcp radare2 yaraflux
                  need_py /opt/mcp/YaraFlux/.venv/bin/python /opt/mcp/YaraFlux yaraflux_mcp_server.mcp_server ;;
    openmontage)  need_file /home/user/openmontage/remotion-composer/node_modules/.package-lock.json
                  need_py /home/user/openmontage/.venv/bin/python /home/user/openmontage yaml pydantic openai fastapi pythainlp ;;
    ytshorts)     need_file "$HOME/.claude/skills/youtube-shorts-factory/SKILL.md"
                  need_py python3 / youtube_transcript_api ;;
    filee)        need_cmd filee ;;
    legalize)     need_cmd law_lookup ;;
    craft-anything) has_mcp=1; need_file "$HOME/.cargo/bin/craft-anything-cli" "$HOME/.claude/skills/craft-anything/SKILL.md"
                  need_mcp craft-anything ;;
    *) return 1 ;;
  esac
}
check_part || { echo "$part: no check defined in setup/ondemand.sh" >&2; exit 1; }
missing=()

log_start=$(( $(stat -c %s "$LOG" 2>/dev/null || echo 0) + 1 ))
bash "$DOTFILES_DIR/setup/$part.sh"; rc=$?
hash -r
check_part

# Steps that failed in this run only: the log is append-only
failed_steps="$(tail -c "+$log_start" "$LOG" 2>/dev/null | grep -E "^\[$part\] .*(failed|stopping|skipped)")"
if [ "$rc" -ne 0 ] || [ "${#missing[@]}" -gt 0 ]; then
  echo "$part NOT installed (exit code $rc); log: $LOG" >&2
  [ "${#missing[@]}" -gt 0 ] && printf '  missing: %s\n' "${missing[@]}" >&2
  [ -n "$failed_steps" ] && echo "$failed_steps" >&2
  exit 1
fi
echo "$part installed; log: $LOG."
if [ -n "$failed_steps" ]; then echo "Warning, some steps failed:" >&2; echo "$failed_steps" >&2; fi
# Claude loads MCP servers when it starts. A paused cloud session restarts it on the same disk; a new session gets a new
# container without this install.
if [ "$has_mcp" -eq 1 ]; then
  echo "Its MCP server loads when this session resumes after a pause, not right away."
  echo "Do not start a new session for it: a new container does not have this install."
fi
exit 0
