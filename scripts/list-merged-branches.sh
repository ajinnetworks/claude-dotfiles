#!/usr/bin/env bash
# List remote branches that are safe to delete because their work is already on the base branch.
# It never deletes anything: it prints a report, or the delete command for you to run yourself.
#
# A branch is DELETE when either
#   - it has no commits that the base lacks (normal merge), or
#   - a PR has the branch tip as its head and the PR's merge commit is reachable from the base
#     (squash or rebase merge; a PR merged into another branch that has not reached the base keeps it).
# It is KEEP when it has an open PR, or commits that no merged PR on the base covers.
#
# Usage: scripts/list-merged-branches.sh [--repo OWNER/NAME] [--prefix claude/] [--base main] [--format report|git|gh]
# Needs: gh (authenticated). Set GH to use another gh binary.
set -euo pipefail

GH="${GH:-gh}"
REPO=""
PREFIX="claude/"
BASE="main"
FORMAT="report"

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; }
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
  local branch="$1" tip="$2" ahead prs state num merged head mc reached
  prs="$("$GH" api "repos/$REPO/pulls?state=all&head=$OWNER:$branch&per_page=100" \
    --jq '.[] | "\(.state) \(.number) \(.merged_at // "-") \(.head.sha) \(.merge_commit_sha // "-")"')" || die "could not list PRs for $branch"
  while read -r state num merged head mc; do
    [ -n "${state:-}" ] || continue
    if [ "$state" = "open" ]; then printf 'KEEP\t%s\topen PR #%s\n' "$branch" "$num"; return; fi
  done <<<"$prs"

  ahead="$("$GH" api "repos/$REPO/compare/$BASE...$branch" --jq '.ahead_by')" || die "could not compare $branch with $BASE"
  [[ "$ahead" =~ ^[0-9]+$ ]] || die "unexpected compare result for $branch: $ahead"
  if [ "$ahead" -eq 0 ]; then printf 'DELETE\t%s\tno commits beyond %s\n' "$branch" "$BASE"; return; fi

  while read -r state num merged head mc; do
    [ -n "${state:-}" ] || continue
    # Only a PR whose head is the branch tip covers every commit on the branch.
    if [ "$merged" = "-" ] || [ "$head" != "$tip" ]; then continue; fi
    # Without a merge commit there is no way to show the PR's changes reached the base; keep the branch.
    if [ -z "$mc" ] || [ "$mc" = "-" ]; then continue; fi
    # compare BASE...MC has 0 commits ahead only when MC is an ancestor of BASE.
    # A PR merged into another branch (e.g. develop, not yet merged into BASE) has a merge
    # commit that is ahead of BASE, so the branch is kept even though a matching PR exists.
    reached="$("$GH" api "repos/$REPO/compare/$BASE...$mc" --jq '.ahead_by')" \
      || die "could not compare merge commit $mc of PR #$num with $BASE"
    [[ "$reached" =~ ^[0-9]+$ ]] || die "unexpected compare result for $mc: $reached"
    if [ "$reached" -eq 0 ]; then
      printf 'DELETE\t%s\tsquash/rebase merged in PR #%s, merge commit %.12s is on %s (%s commits not on %s by hash)\n' \
        "$branch" "$num" "$mc" "$BASE" "$ahead" "$BASE"; return
    fi
  done <<<"$prs"
  printf 'KEEP\t%s\t%s commits not on %s, no merged PR at this tip reached %s\n' "$branch" "$ahead" "$BASE" "$BASE"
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
  # Commands name the inspected repository (not "origin") and shell-quote every branch name,
  # so pasting them can neither hit another remote nor run anything hidden in a name.
  git)
    if [ ${#deletable[@]} -gt 0 ]; then
      printf 'git push %q --delete' "https://github.com/$REPO.git"
      printf ' %q' "${deletable[@]}"
      printf '\n'
    fi ;;
  gh)
    for b in "${deletable[@]+"${deletable[@]}"}"; do printf 'gh api -X DELETE %q\n' "repos/$REPO/git/refs/heads/$b"; done ;;
esac
exit 0
