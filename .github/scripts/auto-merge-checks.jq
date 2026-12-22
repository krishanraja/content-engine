# Says why the pull request at this commit may not merge yet, one line a reason. Nothing printed means every check on
# the commit is finished and none failed (AGENTS.md, "Authority": a pull request merges itself only when no check on it
# failed or is still running; Rulings, Krish, 2026-11-18, 2026-11-24 and 2026-12-07). The rule is growth-mindmake's
# (#202), and it also reads the checks that are not workflow runs, because Vercel reports here as a commit status.
#
# Input, slurped (jq -s), the three pages in this order, for one commit:
#   repos/<repo>/actions/runs?head_sha=<sha>&per_page=100
#   repos/<repo>/commits/<sha>/check-runs?per_page=100
#   repos/<repo>/commits/<sha>/status?per_page=100
# Every one of them counts, whatever its name:
#   - one still queued or running holds the merge;
#   - one that ended in anything but success, skipped or neutral holds it;
#   - a required workflow holds it unless it ran on the pull request itself and every one of its runs succeeded;
#   - more of them than a page holds, or a page that could not be read, holds it: an unread one may be red.
# GitHub sometimes leaves a finished check run saying in_progress for good (#1065, December 2026), so a check run with a
# conclusion and a completed_at is finished, whatever its status says, and is judged by its conclusion.
# A line starts with "waiting: " only when a check run or a commit status is still running. No workflow run starts
# auto-merge again when one of those finishes, so auto-merge.yml waits for them itself.
# Argument: --argjson required '["<workflow name>", ...]'. Tested by tests/auto-merge-pick.test.ts.
def bad($allowed): . as $state | ($allowed | index($state)) == null;
def finished: .status == "completed" or ((.conclusion // "") != "" and (.completed_at // "") != "");
["success", "skipped", "neutral"] as $fine
| if (length != 3) or (.[0].workflow_runs | type) != "array" or (.[1].check_runs | type) != "array"
    or (.[2].statuses | type) != "array"
  then "the checks on this commit could not all be read"
  else
    .[0].workflow_runs as $runs | .[1].check_runs as $checks | .[2].statuses as $statuses
    | ( [[.[0].total_count, $runs, "workflow runs"], [.[1].total_count, $checks, "check runs"],
         [.[2].total_count, $statuses, "commit statuses"]][]
        | select((.[0] // 0) > (.[1] | length)) | "\(.[0]) \(.[2]), more than this check reads" ),
      ( $runs[]
        | .name as $name
        | if .status != "completed" then "\($name) (\(.event)): \(.status // "unknown")"
          else (.conclusion // "no conclusion")
            | select(bad(if ($required | index($name)) then ["success"] else $fine end))
            | "\($name): \(.)" end ),
      ( $required[] as $name
        | select(any($runs[]; .name == $name and .event == "pull_request") | not)
        | "\($name): not started on the pull request" ),
      ( $checks[]
        | .name as $name
        | if finished | not then "waiting: \($name): \(.status // "unknown")"
          else (.conclusion // "no conclusion") | select(bad($fine)) | "\($name): \(.)" end ),
      ( $statuses[]
        | if .state == "pending" then "waiting: \(.context): pending"
          else select(.state != "success") | "\(.context): \(.state // "unknown")" end )
  end
