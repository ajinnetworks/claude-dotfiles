#!/usr/bin/env bash
# debate adapter: send one prompt file to one external model and print its answer on stdout.
# Usage: ask.sh codex|gemini <prompt-file>
#   - The prompt is read from the file, never put on a command line, so topic text is not shell-expanded.
#   - Codex runs in a read-only sandbox (no --full-auto, no approval bypass).
#   - Gemini goes through the OpenAI-compatible endpoint: in the cloud environment the proxy injects the
#     key as "Authorization: Bearer", which only that endpoint accepts. "dummy" is the placeholder it replaces.
#   - Gemini models are tried in order; only busy/quota errors (429, 503) move on to the next one.
#     The model that answered is printed on stderr as "[gemini model: <name>]".
# Exit codes: 0 answer printed, 1 provider error, 2 usage or setup error.
set -euo pipefail
readonly GEMINI_URL="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
readonly GEMINI_MODELS="${DEBATE_GEMINI_MODELS:-gemini-3.5-flash gemini-flash-latest gemini-3.5-flash-lite}"
readonly TIMEOUT_S="${DEBATE_TIMEOUT_S:-180}"
readonly EXIT_BUSY=3

die() { echo "ask.sh: $*" >&2; exit 2; }

[ $# -eq 2 ] || die "usage: ask.sh codex|gemini <prompt-file>"
provider=$1
prompt=$2
if [ ! -s "$prompt" ]; then die "prompt file missing or empty: $prompt"; fi

ask_codex() {
  command -v codex >/dev/null || die "codex not installed"
  local out
  out=$(mktemp)
  if ! timeout "$TIMEOUT_S" codex exec --skip-git-repo-check --sandbox read-only --ephemeral \
      --output-last-message "$out" - <"$prompt" >/dev/null 2>&1; then
    rm -f "$out"; echo "ask.sh: codex call failed" >&2; exit 1
  fi
  if [ ! -s "$out" ]; then rm -f "$out"; echo "ask.sh: codex returned nothing" >&2; exit 1; fi
  cat "$out"; rm -f "$out"
}

# Prints the answer and returns 0, or prints the error on stderr and returns EXIT_BUSY or 1.
gemini_once() {
  local model=$1 body resp
  body=$(python3 -I -c 'import json,sys
print(json.dumps({"model": sys.argv[1],
  "messages": [{"role": "user", "content": open(sys.argv[2], encoding="utf-8").read()}]}))' "$model" "$prompt")
  if ! resp=$(curl -sS --max-time "$TIMEOUT_S" "$GEMINI_URL" -H "Authorization: Bearer dummy" \
      -H "Content-Type: application/json" --data-binary @- <<<"$body"); then
    echo "ask.sh: $model request failed" >&2; return "$EXIT_BUSY"
  fi
  python3 -I -c 'import json,sys
busy = int(sys.argv[2])
try:
    d = json.loads(sys.stdin.read())
except ValueError:
    print("ask.sh: " + sys.argv[1] + " returned non-JSON", file=sys.stderr); sys.exit(1)
if isinstance(d, list): d = d[0] if d else {}
if d.get("choices"):
    print(d["choices"][0]["message"]["content"]); sys.exit(0)
e = d.get("error") or {}
print("ask.sh: %s error %s: %s" % (sys.argv[1], e.get("code"), str(e.get("message"))[:200]), file=sys.stderr)
sys.exit(busy if e.get("code") in (429, 503) else 1)' "$model" "$EXIT_BUSY" <<<"$resp"
}

ask_gemini() {
  local model rc
  for model in $GEMINI_MODELS; do
    rc=0
    gemini_once "$model" || rc=$?
    if [ "$rc" -eq 0 ]; then echo "[gemini model: $model]" >&2; return 0; fi
    if [ "$rc" -ne "$EXIT_BUSY" ]; then exit 1; fi
  done
  echo "ask.sh: all gemini models busy or over quota: $GEMINI_MODELS" >&2
  exit 1
}

case "$provider" in
  codex) ask_codex ;;
  gemini) ask_gemini ;;
  *) die "unknown provider: $provider" ;;
esac
