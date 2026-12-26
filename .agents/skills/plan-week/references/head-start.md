# A week with a head start

A week may be researched before its own ideas run. Its `ideas.json` then carries:

    "head_start": {"made_on": "YYYY-MM-DD", "why": "<one sentence>", "left": ["humour", "angles", "good_news"], "finished_on": null}

`left` names what waits for the run, and nothing else may be on it: the paid readings (`humour`, `angles`) and Saturday's
good news (`good_news`), which must be fresh in the week it is found. Until `finished_on` is a date the week reads as not
built, so its own run finishes it. No run starts it again.

## Making one

- Every option is whole but for what `left` names, and its research is on file
  (`.agents/skills/plan-week/references/idea-research.md`). The readings that cost nothing are made: the whys probes, the
  blind judge, the trend, a wildcard's distance, the fresh readers. Then score, and order.
- Saturday waits as an empty list, `"sat": []`, so the gate holds the run to filling it.
- `board_feed.py head-start <Monday>` says what to put right now, which days are short and what waits for the run. Put the
  week's folder on main once it says the week is ready.

## Finishing one

1. **Keep what is there.** Every option keeps its id, its day and its words. Its research is already in the library:
   `board_session.py <piece or day:<Monday>/<day>> show`.
2. Gather, then `lookalike.py prepare`, as for any week. This gather holds posts the first readers never saw, so fresh
   readers read every option again (`repeat_review`, `read_back`).
3. **Check each option against the world since `made_on`.** Is the fact still true, has the story moved, is its trend date
   inside the week's window? Correct what changed, and only that, and list each option you corrected:
   `"changed": [{"id": "<its id>", "what": "<what you put right, in a few words>"}]`. Where the gate asks, point
   `lookalike.beats` at a post still in the feed.
4. Make what `left` names, inside the run's own budgets: the readings (`references/story-score.md`), then Saturday's good
   news (`references/offdays.md`).
5. Fill a day that is short, and add any idea of his that came in since (`must_cover`), beside what is there. Never an
   idea another week's board already carries (`docs/plans/*-week/ideas.json`). Post a publishing day again (step 4 of the
   skill) with every option on it that he has not rejected: the call takes off the ones it does not carry. Leave out an
   idea whose id has no row in the engine: one such id makes the engine refuse the whole day (`piece_not_found`). That
   holds nothing up, because the live board reads `ideas.json` and his Approve makes the row under that same id
   (`docs/PUBLISH_BOARDS.md`, "An idea the engine holds no record of"). Create no row for it.
6. Score. Read his answers again, then order with every status read, `--before` and `--head-start`. Then the touches.
7. Write `finished_on`, today's date. Write it even when Control Center's daily cap refused some humour reads: the
   workflow finishes those by itself. Then run `board_feed.py head-start`, the gate for this week, and fix what it names.

## What he has answered is his

He sees a head start on the live board, so he may answer before the run or during it. An option he has answered comes back
exactly as it was, in its words and its sources. On Monday, Wednesday and Friday it keeps its place too, even when he
rejected it: the board stores his press by the place, and the next idea there would wear it. A day whose idea he has
already approved keeps its options as well: the rule that a scheduled day offers none is for a day he was never shown, so
leave what `cover` says of it. If a story he answered has moved, say so in your reply and leave it.

## An option leaves for one of four reasons

He refused it, it repeats something, it is no longer true, or it fails its floor after one honest fix. List each one:

    "dropped": [{"id": "<its id>", "reason": "no longer true: <what changed, in a few words>"}]

Start the reason with `he refused it`, `repeats`, `no longer true` or `fails its floor`. The workflow holds the week to
this in code, and a version that lost or reworded an option without saying so never reaches the live board. A day over its
share of the mix is not a reason: add the bucket that is short instead.
