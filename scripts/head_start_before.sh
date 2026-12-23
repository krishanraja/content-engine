#!/usr/bin/env bash
# Before the Sunday ideas run finishes a week researched ahead of it (ideas.json head_start; plan-week
# references/head-start.md): the week as the live board has it, copied where the run cannot write, and what he has
# answered on it. board_feed.py head-start holds the run to both.
#
#   bash scripts/head_start_before.sh MONDAY HELD [BASIC_AUTH]
#
# HELD is "true" when an earlier run finished the week but for its last humour reads: humour_resume.py --find has put
# that run's version in the checkout, so only the copy and the answers are taken, from HEAD. Otherwise HEAD first takes in
# offday-revise/<Monday>, when there is one (an Improve, or Saturday's good news found by hand), as week_branch_keep.sh
# will at the end, so the run starts from what the live board shows and its commit lands on it cleanly. A conflict stops
# the run here, before anything is spent. GOODNEWS_REMOTE names the remote (origin by default), as it does there.
set -euo pipefail
monday="$1"; held="${2:-false}"; auth="${3:-}"
[[ "$monday" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "head_start_before: MONDAY is YYYY-MM-DD" >&2; exit 2; }
remote="${GOODNEWS_REMOTE:-origin}"
branch="offday-revise/$monday"
g() { if [ -n "$auth" ]; then git -c "http.extraheader=AUTHORIZATION: basic $auth" "$@"; else git "$@"; fi; }

if [ "$held" != "true" ] && g ls-remote --exit-code --heads "$remote" "$branch" >/dev/null 2>&1; then
  g fetch -q "$remote" "+refs/heads/$branch:refs/weekbranch/week"
  git config user.name 'github-actions[bot]'
  git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
  git merge -q --no-edit -m "The week of $monday as the live board has it, before the run finishes it" refs/weekbranch/week > /dev/null \
    || { git merge --abort || true; echo "::error::$branch does not merge onto main, so the week of $monday cannot be finished until a session merges it by hand."; exit 1; }
fi
git show "HEAD:docs/plans/$monday-week/ideas.json" > "$RUNNER_TEMP/ideas-before.json"
python3 scripts/post-pack/board_feed.py status "$monday" --out "$RUNNER_TEMP/status.json"
