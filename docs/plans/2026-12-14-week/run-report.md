## The board for 14 December still fails the gate on two refusals

Step 7 is done. The gate's last run still names two things I could not fix inside this run's limits:

1. **Monday and Wednesday have one hero option each, and the gate wants at least two** (code `story`). `thin_week` was already set after a re-gather. No second story met the floors:
   - Apple and Siri: 3 documented and 1 inferred whys, one short of the 5 the floor needs. It also has no sourced money figure for Monday.
   - Google Search Console: 2 documented and 2 inferred.
   - Higgsfield: 2 documented and 1 inferred.
   - The Sandbox: 2 documented and 1 inferred.
   - DREAM//MADE: none documented, 3 inferred.
2. **Eight memes and shorts fail their floor because no humour read ran** (`story_floor`): the two static memes and six template memes on Tuesday and Thursday. `humour_check.py doctor` says the humour engine package is not installed on the runner, so all 234 reads came back unread (exit 2). This run may use only its listed commands, so I did not install it. The workflow needs `requirements-humour.txt` and `requirements-humour-engine.txt` installed.

Fixed along the way: the good-news cover and the siripay cover were cut to 10 words. aiclicks now names publishers and creators, which gives Tuesday's explainers a business side and a creator side. Before the last gate run, I re-scored and re-ordered after every wording change.

## What reached the board
- **Live board:** https://controlcenter.krishraja.com/#/content?week=2026-12-14
- **Workbench:** `week-publish-board-2026-12-14` and `week-2026-12-14` are written, each ending with the without-connectors line. `WORKBENCH.md` is not updated, because this run writes only under docs/plans.
- **Hero options sent to `/api/week/options`:**
  - Monday: KOMCA and the Suno song (wildcard).
  - Wednesday: Press Gazette's human-made stamp (wildcard).
  - Friday: GTA VI "handcrafted" (recommended) and the 1808 sketchbook (wildcard).
  - All three wildcards passed the distance check.
- **Off days:** 8 options each on Tuesday and Thursday, and 5 good-news carousels on Saturday. Two fresh readers read every off-day option back. I rewrote seven hooks that a reader could not follow, and fresh readers then read every rewrite. A repeat reader called all five Saturday carousels new.
- **Scores (of 100), in board order:**

  | Day | Options |
  |---|---|
  | Monday | KOMCA and the Suno song 65.8 |
  | Wednesday | Press Gazette 63.4 |
  | Friday | GTA VI 72.0, sketchbook 65.8 |
  | Tuesday | aiclicks 66.7, sandboxsplit 64.7, royaltymap 60.7, siripay 52.7, tplisiteasy 50.8, handmadememe 50.7, tplspeedupset 46.2, tplhailmary 38.5 |
  | Thursday | fourworlds 62.7, archivefind 55.3, handcrafted 52.0, humanstamp 46.7, realnumberone 58.0, tplhamster 41.5, tplthisgood 41.5, tplpowers 35.4 |
  | Saturday | goodnews 65.3, backcatalogue 71.2, courtside 62.4, ridesong 59.4, refvocal 51.8 |

  The order also puts aiclicks above sandboxsplit on Tuesday, though sandboxsplit scored 2 points higher; they were within 5 points of each other, so the card says "close call, your pick". The council did not run because it is not cleared.
- **Saturday:** four of the five carousels still have stories to find (`stories_to_find`; backcatalogue has 2 of 4, the other three 1 of 4).
- **Checks:** the copy lint passes on channel copy and carousel text. The kill list passes with 0 vetoes and 18 warnings about figures with no named source nearby; every one of those figures is sourced on its option.
- **Research:** 10 files are filed in the research library through `board_session.py add`. Every day is reported through start and done.
- **Spend:** $2.40, all from the angles step (provoke and judge). Humour cost nothing because it could not run.

## Sources and touches
- **Gather counts:**
  - his 0 (empty), inspo 2, engine 21, queue 13 (could combine 0 groups), routed 2, study_style 1, liked 1, fresh 0, corpora 24, creators 9, claims 52, asks 22, positive 1, feed 0, corrections 94, hindsight 3.
  - outcomes: filed 12, rejected 7, trend 10, improved 4.
  - cues: future 23, wider 13, themes 4, tracked 3, briefs 11, not for us 3.
  - hub 0 (no stories from 26 Nov to 3 Dec), audience 0 of 9 measured, recent posts 8 on 3 boards with 92 options.
- **Lookalike:** 130 of 4005 posts and 61 themes. The warning in `_about`, word for word: "Stale sheet: the Instagram inspo sheet's newest row is 2026-11-16, more than 3 days before 2026-12-02; the patterns lean on older posts."
- **Meme templates:**
  - Sources: the inspo sheet 7, cards 0, TikTok 30 (via Apify, read earlier this run).
  - Unreadable: r/MemeTemplatesOfficial and r/memes, both 0 (HTTP 403 Blocked).
  - Result: 33 candidates, 2 left out as already offered, 6 templates offered.
- **Touch 0:**
  - Done: s0-growth-reviews.
  - Skipped: s0-cc-instruction and s0-cc-brief (not exposed), s0-cc-ack, s0-strategist-memo (404), s0-auditor-open.
- **Touch 1:**
  - Done: s1-taste-floor, s1-killlist-drift (no drift), s1-divergent-record.
  - Skipped: s1-research-find (not exposed to this key).
- **Touch 2:**
  - Done: s2-divergent-angles, s2-divergent-wildcard, s2-humour-reads (logged done although every read was unread), s2-story-score.
  - Skipped: s2-killlist-lines (done elsewhere), s2-strategist-closecalls (no council file).

Everything is left on disk in `docs/plans/2026-12-14-week/`. Nothing is committed or pushed.
