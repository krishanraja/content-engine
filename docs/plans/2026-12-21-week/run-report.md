# Sunday ideas run, week of 21 December 2026: gate still refuses

`board_feed.py gate 2026-12-21` refuses after I fixed everything it named that could be fixed honestly. The refusals left have two causes:

1. **Hero whys floor.** Each day's wildcard is the only hero option that passes: the a16z one on Monday and Andon Labs on Friday. Wednesday's wildcard, Dan Shapiro's search test, fails with 2 documented whys. The other nine options hold 2 to 4 documented whys and none reaches the 5 (documented plus inferred) the floor needs.
   - I re-probed all ten with blind probers and the counts barely moved: the sources run out.
   - Chronos-3's ladder also lands on the word "forecast", which the landing rule vetoes.
   - Coca-Cola fails the fit floor: the sentence that carries its fact sits in no mix bucket, and by rule adding words can't fix that.
   - The floors are never relaxed. This is the case `regather.py` handles; it can read the hero days from the gate output.
2. **Humour reads.** The six meme templates and the two static memes (sesameseed, launchprice) fail only because nothing read their humour. The first humour run hit the 30-minute limit and was stopped before it saved. Its reads used up Control Centre's daily humour cap, so only 4 reads landed (Monday) and the rest were refused. I didn't try to get around the cap.

## What reached the board
- **Engine:** four options each for Monday, Wednesday and Friday, written through `/api/week/options` in story-score order. It recommends the wildcard on Monday and Friday and Chronos-3 on Wednesday. Older engine options were cleared: Monday 2 and Friday 2.
- **Off days, in `ideas.json`:**
  - Tuesday: 5 options plus 3 templates.
  - Thursday: 5 options plus 3 templates.
  - Saturday: 5 good-news carousels with 19 stories, each checked against its source. The fifth carousel has three stories, marked `stories_to_find` so the board's Find press can add the fourth.
- **Board item:** `week-publish-board-2026-12-21` was upserted with https://controlcenter.krishraja.com/#/content?week=2026-12-21 and the "Researched with web search only" line. I didn't edit `WORKBENCH.md`, because this run may only write under `docs/plans`.
- **Reports:** each day got start and done on the board, and 16 research documents were filed (the probes, meme candidates and good-news input).

## Fixes after the second review (7 options killed)
- **Cut:** duetopen, a repeat of last week's aiinbox. It was replaced by **qbooks**: Intuit QuickBooks in Claude, from Claude's 8 Dec post, checked against Intuit's help page.
- **Rewritten:**
  - aitracks: now sourced to YouTube's own 4 Dec post, ending on its voice-detection tool.
  - hoursback: every vendor claim is credited, and it's reframed away from last week's timeback.
  - fri-2 and fri-4: as the reviewer asked.
  - tplmoney: now names Rogo.
  - foundit, builtbetter, tplcrying, tpltheatre, textdinner, synthidcheck: smaller fixes.
- **Gate fixes:**
  - Three hooks cut to 140 characters or fewer.
  - Six cards cut to the word limits.
  - Saturday's card flows corrected.
  - Friday's Andon option set to aim `utility`.
  - The hero curation mix balanced by rewording six questions or headlines (results below).
- **Read-backs and repeat review:** 9 changed options were read back by fresh readers, and `repeat_review` was updated.
- **Mix result:** investors 3, leaders 3, economics 2, practical 2, capabilities 2.

## Step 6d, in order
Floor, whys probe, angles ($2.70), humour, blind judge, record, score, `order --fresh --write`, `divergent.py distance` (passed), then touch stage 2.

The judge added scores for qbooks later; the same blind judge scored it under the same brief.

## Touches
- **Stage 0:** `s0-growth-reviews` done. Skipped: `s0-cc-instruction`, `s0-cc-ack`, `s0-cc-brief`, `s0-strategist-memo` (404) and `s0-auditor-open`.
- **Stage 1 (12 topics):** `s1-divergent-record`, `s1-killlist-drift` (no drift) and `s1-taste-floor` done. `s1-research-find` skipped: Control Center has no `find_research`.
- **Stage 2:**
  - Done: angles, wildcard, humour reads, story score.
  - Skipped: `s2-killlist-lines` (done in the story floor) and `s2-strategist-closecalls` (no council file).

## Sources and spend
- **Gathered:**
  - his 0 ("nothing from Krish since 2026-12-06")
  - inspo 32, engine 81, hub 0
  - audience: 0 of 6 measured
  - must_cover 27, asks 11
  - lookalike: 130 of 4,005 posts
  - memes: sheet 7, TikTok 30
- **Inspiration cards:** 2 routed, both already accounted for.
- **Unreadable:**
  - Reddit (403)
  - Know Your Meme (403)
  - ZDNet (blocked for the fetch tool)
  - The Drum and Marketing Week (403)
  - Implan's own report (redirects to a blog index)
  - Content-corpus, which holds the house humour register, could not be reached.
- **Spend:** the shared ledger is at $2.83 of $3: $2.70 for angles, the rest for humour reads.

The week's folder `docs/plans/2026-12-21-week/` is on disk. Nothing was committed or pushed, and nothing was picked, scheduled or published.
