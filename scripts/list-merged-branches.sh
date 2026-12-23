#!/usr/bin/env bash
# List remote branches that are safe to delete because their work is already on the base branch.
# It never deletes anything: it prints a report, or the delete command for you to run yourself.
#
# A branch is DELETE when either
#   - it has no commits that the base lacks (normal merge), or
#   - a merged PR's head is exactly the branch tip (squash or rebase merge).
# It is KEEP when it has an open PR, or commits that no merged PR covers.
#
# Usage: scripts/list-merged-branches.sh [--repo OWNER/NAME] [--prefix claude/] [--base main] [--format report|git|gh]
# Needs: gh (authenticated). Set GH to use another gh binary.
set -euo pipefail

GH="${GH:-gh}"
REPO=""
PREFIX="claude/"
BASE="main"
FORMAT="report"

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; }
die() { echo "error: $*" >&2; exit 2; }

while [ $# -gt 0 ]; do
  case "$1" in
    --repo) REPO="${2:?--repo needs OWNER/NAME}"; shift 2 ;;
    --prefix) PREFIX="${2?--prefix needs a value}"; shift 2 ;;
    --base) BASE="${2:?--base needs a branch}"; shift 2 ;;
    --format) FORMAT="${2:?--format needs report, git or gh}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

case "$FORMAT" in report|git|gh) ;; *) die "--format must be report, git or gh" ;; esac

if [ -z "$REPO" ]; then
  url="$(git remote get-url origin 2>/dev/null || true)"
  url="${url%/}"; url="${url%.git}"
  REPO="$(printf '%s\n' "$url" | sed -nE 's#^(https://github\.com/|git@github\.com:)([^/]+/[^/]+)$#\2#p')"
  [ -n "$REPO" ] || die "cannot tell the repository; pass --repo OWNER/NAME"
fi
[[ "$REPO" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || die "bad --repo: $REPO"
OWNER="${REPO%%/*}"

# classify BRANCH TIP_SHA -> prints "DELETE|KEEP<TAB>branch<TAB>reason"
classify() {
  local branch="$1" tip="$2" ahead prs state num merged head
  prs="$("$GH" api "repos/$REPO/pulls?state=all&head=$OWNER:$branch&per_page=100" \
    --jq '.[] | "\(.state) \(.number) \(.merged_at // "-") \(.head.sha)"')" || die "could not list PRs for $branch"
  while read -r state num merged head; do
    [ -n "${state:-}" ] || continue
    if [ "$state" = "open" ]; then printf 'KEEP\t%s\topen PR #%s\n' "$branch" "$num"; return; fi
  done <<<"$prs"

  ahead="$("$GH" api "repos/$REPO/compare/$BASE...$branch" --jq '.ahead_by')" || die "could not compare $branch with $BASE"
  [[ "$ahead" =~ ^[0-9]+$ ]] || die "unexpected compare result for $branch: $ahead"
  if [ "$ahead" -eq 0 ]; then printf 'DELETE\t%s\tno commits beyond %s\n' "$branch" "$BASE"; return; fi

  while read -r state num merged head; do
    [ -n "${state:-}" ] || continue
    if [ "$merged" != "-" ] && [ "$head" = "$tip" ]; then
      printf 'DELETE\t%s\tsquash/rebase merged in PR #%s (%s commits not on %s by hash)\n' "$branch" "$num" "$ahead" "$BASE"; return
    fi
  done <<<"$prs"
  printf 'KEEP\t%s\t%s commits not on %s, no merged PR at this tip\n' "$branch" "$ahead" "$BASE"
}

# Read the list first so a failed gh call stops the script instead of reporting zero branches.
branches="$("$GH" api --paginate "repos/$REPO/branches?per_page=100" --jq '.[] | "\(.name) \(.commit.sha)"')" \
  || die "could not list branches of $REPO"

results=()
while read -r name sha; do
  [ -n "${name:-}" ] || continue
  [ "$name" = "$BASE" ] && continue
  case "$name" in "$PREFIX"*) ;; *) continue ;; esac
  line="$(classify "$name" "$sha")" || exit 2
  results+=("$line")
done <<<"$branches"

deletable=()
for line in "${results[@]+"${results[@]}"}"; do
  [ "${line%%$'\t'*}" = "DELETE" ] && { rest="${line#*$'\t'}"; deletable+=("${rest%%$'\t'*}"); }
done

case "$FORMAT" in
  report)
    for line in "${results[@]+"${results[@]}"}"; do printf '%s\n' "$line"; done
    echo "# $REPO: ${#deletable[@]} to delete, $(( ${#results[@]} - ${#deletable[@]} )) to keep (prefix '$PREFIX', base '$BASE'). Nothing was deleted." >&2 ;;
  git)
    [ ${#deletable[@]} -gt 0 ] && printf 'git push origin --delete %s\n' "${deletable[*]}" ;;
  gh)
    for b in "${deletable[@]+"${deletable[@]}"}"; do printf 'gh api -X DELETE "repos/%s/git/refs/heads/%s"\n' "$REPO" "$b"; done ;;
esac
exit 0
