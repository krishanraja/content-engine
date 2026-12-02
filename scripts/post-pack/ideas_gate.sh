#!/usr/bin/env bash
# The ideas gate of .github/workflows/sunday-ideas.yml, run once after the ideas stage and again after the re-gather
# of a short hero day (Ruling, Krish, 2026-12-02). Reads MONDAY, DAYS, RUNNER_TEMP and GITHUB_OUTPUT from the step.
set -uo pipefail
DAYS="${DAYS:-}"
# A re-run of some days changed only the open options on them (board_feed.py keep), against the copy and the
# status taken before Claude ran, which it could not write. From sources.json and ideas.json only: no engine key.
if [ -n "$DAYS" ]; then
  if ! python3 scripts/post-pack/board_feed.py keep "$MONDAY" --days "$DAYS" --before "$RUNNER_TEMP/ideas-before.json" \
      --status "$RUNNER_TEMP/status.json" --status "$RUNNER_TEMP/status-after.json" > "$RUNNER_TEMP/keep.txt" 2>&1; then
    echo "passed=false" >> "$GITHUB_OUTPUT"
    echo "::error::The re-run of $DAYS changed options it may not: $(grep -c '^  ' "$RUNNER_TEMP/keep.txt" || true) line(s)."
    cp "$RUNNER_TEMP/keep.txt" "docs/plans/$MONDAY-week/keep.txt" 2>/dev/null || true
    exit 0
  fi
fi
# The ideas quality plan, item 1 (Krish, 2026-11-09: "I just said that Infosys is boring so why did you make the
# piece about Infosys?"): a subject he refused offered again, a warned option placed first or shown without
# his words, or a return no deeper fails the run, and the week does not go on the live board. Only counts go to
# this log; the findings are kept beside the week's ideas for the Sunday room.
folder="docs/plans/$MONDAY-week"
if [ ! -f "$folder/ideas.json" ]; then echo "passed=false" >> "$GITHUB_OUTPUT"; exit 0; fi
# A re-run of some days answers for those days only: a problem the board had on another day is reported, never
# this run's to fail on (the week of 16 Nov carried answered repeats on Mon and Tue).
base=()
if [ -n "$DAYS" ]; then base=(--base "$RUNNER_TEMP/ideas-before.json" --days "$DAYS" --status "$RUNNER_TEMP/status.json" --status "$RUNNER_TEMP/status-after.json"); fi
if python3 scripts/post-pack/board_feed.py gate "$MONDAY" "${base[@]}" > "$folder/gate.txt" 2>&1; then
  echo "passed=true" >> "$GITHUB_OUTPUT"
  echo "The gate passed: nothing he refused is offered again."
else
  echo "passed=false" >> "$GITHUB_OUTPUT"
  echo "::error::The gate refused $(grep -c '^  ' "$folder/gate.txt" || true) option(s): see $folder/gate.txt on the run's branch."
fi
