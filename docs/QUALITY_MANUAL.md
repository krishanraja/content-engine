# Quality manual

**What this repository makes.** Make Your Mind Up's hero articles, videos, carousels, covers, memes, channel words, daily edition and weekly email. It hands finished files to Growth, which posts them.

**What 11 out of 10 means.** A finished piece goes blind beside a reference Krish kept, scores at least 8 and ties or beats it. He then goes through it once and finds no fault. It counts only when the checks are proven too: they block everything he rejected in a frozen set of about 20 pieces, and pass everything he accepted. That set starts with the five cuts in `config/gate-calibration.json` and the F19 frames in `fixtures/ve/design-lock/rejected`, and every fault he finds adds a piece. The 8 and the five cuts are the repository's own; the tie and the size of the set are proposals.

**Where it stands, 24 December 2026.** Far from that. Nothing has been published since 13 November. The weekly count was 0 on 22 December ([North Star](NORTH_STAR.md): 4 in the week of 4 January, 30 a week by 1 March 2027). None of the five cuts can be proved from this repository, because the videos are not in it.

## How to use this

1. Pick one part below and read its entry, then the owner it links to. The owner holds the rule; this page only points.
2. Follow [The loop](#the-loop). Change one thing.
3. Prove it with the named check and the named judge, on a real piece.
4. Write the reading back into **Last result** with its date and evidence. If something got through, add a row to the misses table.

`npm run verify:quick` is the main check on a pull request. It runs every guard, the tests a change touches and a few tests every time. "When touched" below means the test runs before the merge only if the change touches it. The full `npm run verify` and its Python run take every other test after the merge.

Automatic merging waits for this and the pull request's other checks. A merge by hand is stopped by none of them: Krish declined required checks on 25 October ([NOW.md](../NOW.md)).

## The parts

### Long and short videos

- **Bar.** The eight nevers, the aims and the reference cuts in [The bar](production/THE_BAR.md). The blind judge must give at least 8 (`scripts/velib/judge.py`). A cut that moves less than every reference in `config/ve/pace-references.json` (2.87 to 4.6 events a second) is held (`scripts/velib/floor.py`). The video engine replaces the fallback after three cuts in a row meet the five tests Krish approved on 14 November ([ENGINE.md](ve/ENGINE.md), Phase 3).
- **Good.** The five cuts in `config/reference-cuts.json`: Friday 23 October tall, Monday 26 October wide and tall, Monday 2 November wide and tall.
- **Bad.** 19 November: "Visually, motion, post-production, and everything is a zero out of ten" (commit 98eda392). It measured 2.21 events a second, with 5% of the frame moving.
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/ve_quality_floor_test.py`, `tests/ve_composition_test.py` and `tests/ve_show_gate_test.py` when touched. Run by hand: `python3 scripts/ve.py qc` and `python3 scripts/ve.py show-check` on each cut. No gate holds "one opening, one close"; a reviewer has to see it.
- **Judge.** The `ve-critic` reviewer, who did not make the cut and must watch and hear all of it, then the blind judge, who sees it beside references under letters. Krish's Approve is last.
- **Last result.** Phase 3 count 0 of 3 on 24 December ([STATUS.md](ve/STATUS.md)).
- **Raise it.** Build the next cut on one of the recipes Krish approved in `config/ve/recipes`, with one named experiment. Leave out `ladder` and `living-screen`: `ve lint` refuses both until he passes a test render. Then answer every row of `config/ve/pre-show-checklist.json` from a full-size watch with sound before he sees it.
- **Stop when.** He approves the cut within two full rounds. After a rejection, rebuild once on an approved recipe; do not patch it again.

### Hero articles and figures

- **Bar.** Six fresh readers' questions (enjoyable, big picture, investigative, easy to follow, learn from, visual cues), each at 9 or more: house rule READER_TEST in `apps/control-plane/api/_houseRules.ts`, 1 November. At least three figures. No blocking claim in the fact gate.
- **Good.** `docs/plans/2026-11-13-friday/article.md`, the last piece published.
- **Bad.** 19 November, the Friday 20 November figures: "these dont look visually good enough and they have the wrong brand mark" (`config/failures.json`, `article-figure-typed-mark-and-word-cards`).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/article_figure_test.py` and `tests/publish_figures_test.py` every time, and `tests/control-plane/fact-gate.test.ts` when touched. They prove the checks work on examples. They do not read a new article; the reader test does.
- **Judge.** A fresh reader each round, given only the article and its figures.
- **Last result.** 11 November, round 6: 9, 9, 8, 8, 9, 8. Three of six stayed below the bar and it was published (`docs/plans/2026-11-13-friday/reader-test.md`).
- **Raise it.** Find the missing sources before writing: the readers' last open notes were facts nobody had a source for. Then draw the three figures before the first reader round, so visual cues are judged from the start.
- **Stop when.** All six reach 9, or two rounds change no score. Then cut the claim that holds it back.

### Scripts

- **Bar.** At or above Krish's AI Music take on all nine qualities in `config/script-floor.json` (17 November). A 90-second cut tells one story. A 12-year-old hearing it once can follow it (12 October).
- **Good.** What he said on film: `config/script-floor/ai-music-long.said.txt` and `config/script-floor/ai-music-short.said.txt`.
- **Bad.** 17 November, the Wednesday 18 November scripts passed the script check and five fresh readers: "these scripts are awful - they make zero sense and have regressed a huge amount."
- **Check.** Run by hand: `python3 scripts/post-pack/story_check.py` on each script. It catches a missing opening question, a wrong close, spoken headings and too many figures or names. It cannot tell whether the story is any good, as 17 November showed.
- **Judge.** Two fresh listeners who hear it once, and a separate reader who compares it with the AI Music take. None of them wrote it. Krish edits last.
- **Last result.** 17 November, Friday 20 November scripts, round 3: the long cut met 8 of 9 qualities, the short one missed several, and the fixes after it were not read again (`docs/plans/2026-11-16-week/fri-script-readers.md`).
- **Raise it.** Choose one case and cut every other case to the article before the first read: Tuesday 17 November's scripts took 25 draft commits in one day. Then name the people and firms in that case; the rejected scripts hid them.
- **Stop when.** Both listeners retell the point and the tone reader finds nothing below the floor.

### The weekly ideas board

- **Bar.** Each option passes the floors in `config/story-score.json`, and Krish picks the option the board put first.
- **Good.** The week of 26 October: 3 picks, all 3 the first option of their day (`docs/plans/2026-10-26-week/scorecard.json`).
- **Bad.** 19 November, Saturday's good-news ideas were "all just one idea, mostly, and they're not good news carousels" (`config/failures.json`, `saturday-good-news-not-good-news`).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/idea_checks_test.py`, `tests/story_floor_test.py` and `tests/story_score_test.py` when touched. The Sunday job runs `scripts/post-pack/ideas_gate.sh` on the real board and holds a week that fails. Neither knows what Krish will like.
- **Judge.** A blind judge who sees no floor reasons and did not write the ideas. Krish's picks are the real reading.
- **Last result.** Week of 28 December: 43 options, gate passed on 23 December after Sunday runs failed on 13, 19 and 20 December. Krish has not picked first options in the last three scored weeks: 0 of 5 picks (weeks of 2, 9 and 16 November).
- **Raise it.** File the Monday scorecard again (`scripts/post-pack/board_feed.py`, the `scorecard` step): the newest is the week of 16 November, and none of the five records where each judge ranked his pick. After four that do, change the one weight in `config/story-score.json` that most often put the wrong option first.
- **Stop when.** He picks the first option on most days for four weeks.

### Carousels and news cards

- **Bar.** [The carousel standard](CAROUSEL-STANDARD.md) and `config/carousel-format.json`: 4 to 7 slides, a cover headline of 10 words or fewer, one line of 8 words or fewer to read on each inside slide. A layperson follows the story within 10 seconds (Krish, 13 November).
- **Good.** The approved sets in [the Library guide](ve/cards/library/LIBRARY-GUIDE.md).
- **Bad.** 13 November: "Git carousel cards look terrible apart from the cover card and they also are not very easy to follow" (`config/failures.json`, `carousel-fails-the-ten-second-swipe`).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/carousel_check_test.py` and `tests/carousel_format_test.py` when touched. Run by hand: `python3 scripts/carousel_check.py --cards` on the finished slides. Neither measures whether a stranger can retell it.
- **Judge.** The seven draft judges, each scoring 7 or more with no veto (`scripts/post-pack/judge_assets.py`), then two readers who see only the headlines.
- **Last result.** Held. Both signed closing frames came out different on the tested Linux host, a five-slide preview drew 19 layout refusals, and the site line measured 27 px against a 35 px floor ([STATE.md](STATE.md)).
- **Raise it.** On the host that signed them, run `python3 docs/ve/cards/library/render.py --check-locks`. Then bring Krish one redrawn closing frame whose site line measures 35 px. Only his approval changes a signed frame, and the floor stays.
- **Stop when.** A stranger retells the story after 10 seconds and every judge passes.

### Covers and thumbnails

- **Bar.** [The cover standard](production/COVER-STANDARD.md) and [the covers playbook](ve/cards/library/COVERS-PLAYBOOK.md), which Krish approved on 26 November. Four words at most on a YouTube thumbnail, where the title shows beside it. Seven where no title shows. Readable at 160 px wide.
- **Good.** The Substack covers he approved on 3 December (`docs/plans/2026-12-03-substack-covers/manifest.json`).
- **Bad.** 9 November, Monday's first set: "these look terrible. There are so many components here."
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/image_led_covers_test.py` and `tests/channel_safe_test.py` when touched. Run by hand: `docs/ve/cards/library/thumb_gate.py` on each picture at 160 px and `scripts/channel_safe.py` for the parts a channel covers with its buttons. Neither judges the idea in the picture.
- **Judge.** `.claude/agents/thumbnail-critic.md`, which did not draw it. Krish picks titles; his 205 verdicts are in `config/title-verdicts.json`.
- **Last result.** 3 December: the Substack set approved, with one piece keeping its live cover.
- **Raise it.** Check the title against the rejected ones in `config/title-verdicts.json` before drawing ("They Faked AI Use" was refused as too vague). Then remove one element and look again at 160 px.
- **Stop when.** The subject and the claim are both clear at 160 px.

### The daily edition

- **Bar.** Three to twelve stories a day, every claim in a headline checked against its source, and a news mix of 60% United States, 25% United Kingdom and 15% Australia (Krish, 11 December; [HUB-PIPELINE.md](HUB-PIPELINE.md)).
- **Good.** None is kept in this repository. Editions live in the database; the owner page describes a whole one.
- **Bad.** 11 December: "There's so much Chinese and Vietnamese and Korean news. Why?"
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/control-plane/hub-pipeline.test.ts` and `tests/control-plane/hub-regions.test.ts` when touched. They use invented stories, so they cannot say whether today's edition is worth reading.
- **Judge.** A fact check and curation judges, separate from the call that writes the story. No person reviews an edition before it goes out.
- **Last result.** Eight days to 21 December: 7 runs passed and 4 failed. One failure was false and was fixed on 22 December. Why an edition is sometimes invalid is not known ([STATE.md](STATE.md)).
- **Raise it.** Read the field named in the next `invalid_snapshot` failure and fix that field at its source. Then save one good edition as a test fixture, so this entry has an example.
- **Stop when.** Fourteen days pass without a failed morning run.

### Memes

- **Bar.** [The meme standard](MEME-STANDARD.md): the whole original clip, Krish's caption on a clean band, a credit. The joke lands without explaining.
- **Good.** The translator meme he liked, recorded in `.agents/skills/plan-week/references/meme-roaster.md`.
- **Bad.** 2 November: "the sides of the original video have been cut off, which makes the video less funny."
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/meme_templates_test.py` and `tests/humour_check_test.py` when touched. The full frame, caption band and credit are receipt checks in `scripts/quick-edit/quality.py`. Nothing proves that people laugh.
- **Judge.** The humour check, which did not write the line, then Krish.
- **Last result.** 23 December: on ten test lines the repaired check passed the three that work and flagged five of the seven that need explaining ([NOW.md](../NOW.md)). On the 28 December board it then passed all 41 facts and lines it read, so whether it still stops a bad line on a real board is unknown.
- **Raise it.** Give the repaired check more lines known to need explaining, and count how many it flags. Then make the first single meme image and the first Notes image through their command (`python scripts/library/make_piece.py <piece> --card social-meme` or `--card social-note-image`) on a machine where the Library's lock check passes, and look at each. Both commands exist since 26 December and `config/asset-routes.json` marks both `not_yet_made`: no real one has come out of the route. Until one has, a Note goes out as words only. The tall meme with its clip is still a `gap` there.
- **Stop when.** A line needs a second sentence to be funny. Cut it.

### Words for each channel

- **Bar.** The approved claim appears word for word, inside each channel's length in `config/channel-captions.json`, with no invented fact, hashtag or link.
- **Good.** None filed yet.
- **Bad.** None recorded since the captions step was added on 26 November (commit 026ea38b).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/copy_lint_test.py` every time and `tests/channel_captions_test.py` when touched. Run by hand: `python3 scripts/post-pack/channel_captions.py check` on each piece. It cannot say whether the first line makes anyone stop.
- **Judge.** A reviewer who has seen only the post, never the brief.
- **Last result.** Never measured on a live post.
- **Raise it.** Run the step on the next piece and file the answer and the review with its plan. Then compare the channel that did best with the one that did worst.
- **Stop when.** The reviewer can say what the piece is about from the first line.

### The weekly email

- **Bar.** Saturday 08:00 New York, 800 to 1,100 words, built from the week's published pieces (`config/weekly-edition.json`).
- **Good.** None. No edition has ever been filed.
- **Bad.** 12, 18 and 19 December: runs finished green with nothing filed, because no Friday piece was live. Since 19 December a late run that files nothing fails (commits 73dd3db5 and 00bea42d).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/edition_test.py` when touched. Run by hand: `python3 scripts/edition/edition.py check` on a draft. Neither has met a real edition.
- **Judge.** Krish, on the first one.
- **Last result.** Never measured.
- **Raise it.** Publish one Friday piece; the job is waiting for it. Then read the first draft on a phone against `.agents/skills/weekly-edition/references/format-2.md`.
- **Stop when.** There is no published piece that week. Send nothing.

### The publish board and release

- **Bar.** Only Krish's Approve, tied to the exact files, publishes anything. An edit after his press cancels it ([PUBLISH_BOARDS.md](PUBLISH_BOARDS.md), [CHECKED_PACKS.md](CHECKED_PACKS.md)).
- **Good.** The correction drill refused an edited article, a source-only change and an old press, then restored a corrected pack ([STATE.md](STATE.md)).
- **Bad.** 24 October: the published Wednesday video had chopped words although its receipts had passed (`config/failures.json`, `chopped-words-published`, still open).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/control-plane/board-view-contract.test.ts` every time and `tests/post_pack_recovery_test.py` when touched. The first holds the shape of the board's data. The second proves that an edited pack is refused and a good one restores. Neither listens to a file.
- **Judge.** Krish.
- **Last result.** The drill, on invented sources and invented presses. It used no live press and no live upload.
- **Raise it.** Take one real piece from Approve to live and record each step. Then close `chopped-words-published` by checking the sound at every join of the final file.
- **Stop when.** One real piece has gone out and its posted files match the approved ones.

### The cut gates

- **Bar.** Four gates (words, joins, caption timing, caption drawing) block the three rejected cuts and pass the two accepted ones named in `config/gates.json`.
- **Good.** The first join of the rejected Friday 23 October reel is held, from measurements kept here (`tests/cutgates_test.py`).
- **Bad.** The words gate wrongly holds the short Krish accepted on 19 October ("Looks good"), for three words one listener misheard. The same test records this fault.
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/cutgates_test.py` when touched, mostly on made-up cuts. Run by hand: `python3 scripts/cutgates/calibrate.py` on the five real cuts. Without the videos it says "not proven: media not on this machine" and fails. The two accepted cuts have evidence for the words gate only (`accepted_missing` in `config/gate-calibration.json`), so even a full run cannot show that the joins and caption gates pass a good cut.
- **Judge.** Krish's own decision on each of the five cuts.
- **Last result.** 24 December, in this clone: 0 of 5 proven. A run at home on 30 October was reported as correct on all five, but its report was not filed and the gates changed on 19 November.
- **Raise it.** On the primary home computer, run `python3 scripts/cutgates/calibrate.py --record config/gate-calibrated.json` and commit the reading. Then file the join times and caption pages of one accepted cut and add it to the calibration, so all four gates are shown passing good work. Then hear the 19 October short with a second listener: a word lost by one and heard by the other does not block.
- **Stop when.** All five behave as listed and one accepted cut has passed all four gates. Run it again whenever `scripts/cutgates` changes.

### The Critic

- **Bar.** It blocks the eight rejected cases and passes the two accepted ones in `config/critic-calibration.json`.
- **Good.** 30 October: it judged all ten as required on the primary home computer (`docs/history/2026-10-31-NOW-moved-2.md`).
- **Bad.** 28 October: frames that passed all 11 mechanical checks reached Krish, who said "the visuals look like Microsoft Excel from 20 years ago" (`config/failures.json`, F19).
- **Check.** Blocks the merge: `npm run verify:quick` runs `tests/overnight_test.py` when touched. It proves the arithmetic on made-up verdicts. It says nothing about the Critic's eye.
- **Judge.** Krish's recorded decisions on the ten cases. The Critic never repairs what it judges.
- **Last result.** 30 October, ten of ten, verdicts not filed. It is shown the rejection floor, which has grown from 215 standards to 1,063 since, so that reading is out of date. The overnight run would still accept it, because the ten cases have not changed, and let the Critic's verdicts hold or pass a cut.
- **Raise it.** Run the command in `config/critic-calibration.json` again at home and file the verdicts. Then add the 19 November cut as a case it must block.
- **Stop when.** Ten of ten on the present floor, with the verdicts filed.

### The judges

- **Bar.** After four scored weeks, a judge ranks the options Krish picks better than chance would (`config/judges.json`), and its answers vary. The review only reports; retiring a judge is Krish's call.
- **Good.** The blind judges on the ideas boards give a spread of answers (`npm run check:one-answer`, 24 December).
- **Bad.** The humour check said "needs explaining" to 38 of 38 lines on the boards of 7, 14 and 28 December, so no meme could pass (changed in e06ce267, 23 December).
- **Check.** Blocks the merge: `npm run verify:quick` runs `npm run check:control-plane`, which holds the panel to its rules, and `npm run check:one-answer`, which reports any judge or rule whose last 20 answers match. The report never fails a merge, and it cannot see verdicts kept in the database.
- **Judge.** Krish's decisions. A judge never sees his notes or another judge's score.
- **Last result.** 24 December: 9 of 19 judges and rules gave one answer to their last 20 or more. Some may be right, because an option that fails is usually fixed or dropped before the board is saved. The humour check is on the list again, the other way round: 41 passes out of 41 since its repair. Agreement with Krish: never measured; the comparison returned no rows for two weeks ([NOW.md](../NOW.md)).
- **Raise it.** Save the options the story floor refuses beside the ones it passes. Every `floor.json` kept so far shows no refusal, so `floored` reads false 199 times out of 199 and nobody can tell if it works. Then run the query under [Open](#open).
- **Stop when.** A judge is no better than chance after four scored weeks. Propose retiring it.

### The rejection floor and failure register

- **Bar.** A fault Krish has raised once is never shown to him again. Each one has a guard, and the guard is a test that fails when the fault returns.
- **Good.** `carousel-fails-the-ten-second-swipe` in `config/failures.json`: his words, the cause, and a test that refuses it.
- **Bad.** Of 127 guarded faults on 20 December, 36 were held only by a line of text that must exist, which does not prove the guard works (`docs/learning/2026-12-20.md`).
- **Check.** Blocks the merge: `npm run verify:quick` runs `npm run check:named-files` and `npm run check:repeat-gate`. Runs after the merge: `python scripts/check_failures.py --run` starts every guard's own test. Two of ten repeated corrections still have no automatic check. On a carousel the repeat gate also names three faults of set type as flags that never stop an asset: type cut off at the edge, one word alone on a last line, and type outside the safe box (`scripts/carousel_layout.py`, `finish_flags`; it reads pixels and misses some, so an empty list is not proof). A maker's floor read and the repeat gate print Krish's in-force instructions from `GET /api/repeat-gate` when the engine answers.
- **Judge.** Krish: a fault he has to raise twice.
- **Last result.** 24 December: 149 faults, 129 guarded, 19 open, 1 declined. 1,063 standards on the floor.
- **Raise it.** Close `chopped-words-published` with a check on real sound. Then turn the oldest text-only guard into a test.
- **Stop when.** A guard would encode a matter of taste. The top of [The bar](production/THE_BAR.md) asks for fewer rules, so keep it as a dated example.

## The loop

Follow [The failure loop](learning/README.md): record the fault with his words, find the cause, strengthen the guard, prove the guard fails on the fault. For a video, follow [the runbook](ve/RUNBOOK.md).

## Focus on

- **Finish and publish one piece.** 34 pieces were drafting on 21 December and none has gone live since 13 November ([STATE.md](STATE.md)).
- **Prove the gates on real cuts before building more.** `config/gates.json` still says uncalibrated.
- **Watch the whole file, with sound, before Krish does.** "Krish was the quality check" (`config/ve/show-gate.json`, 19 November).
- **Build on a recipe he approved, with one named experiment.** Commit 98eda392, 19 November.
- **Tell one story in 90 seconds.** Commit 62f2ee7d, 17 November.
- **Make a carousel clear in 10 seconds.** Commit 84f36857, 13 November.

## Avoid

- **Calling a mechanical pass quality.** F19 passed all 11 checks.
- **Trusting a check that always says the same thing.** Commit e06ce267, 23 December.
- **Leaving a test outside every full run.** 124 Python tests were, until 23 December (commit 6d758032). Ten more test files were found on 24 December.
- **Patching a rejected cut.** Rebuild it once on an approved recipe (commit 98eda392, 19 November).
- **Putting anything before the hook.** Commit 606269b4, 13 November. The sting at the close went too (445085ee, 26 November).
- **Using an old look beside the v5 Library.** Commits d4d23e2d and f9e165a3, 25 and 26 November.

## Misses that became checks

| Date | What got through | The check now |
|---|---|---|
| 18 October | An article printed scores no reader could weigh | `PLAIN_SCORES` in `apps/control-plane/api/_publishChecks.ts` |
| 21 October | Two separate openings in one cut | no check yet |
| 24 October | A published video had chopped words | no check yet |
| 28 October | F19 frames passed every mechanical check | `tests/ve_composition_test.py`, on 4 rejected and 10 approved frames |
| 13 November | A carousel nobody could follow at swiping speed | `tests/carousel_check_test.py` |
| 19 November | A cut scored zero reached Krish | `tests/ve_quality_floor_test.py` and `tests/ve_show_gate_test.py` |
| 19 November | Article figures with a typed brand mark | `tests/article_figure_test.py` |
| 19 December | The weekly email job went green with nothing filed | the late run in `.github/workflows/weekly-edition.yml` fails |
| 23 December | The humour check gave one answer 38 times | `npm run check:one-answer`, a report |
| 23 December | 124 Python tests ran only when a change named them, so one broke on main unseen | `npm run check:tests-run`, from 24 December |
| 24 December | The Critic's file named a test that did not exist | `npm run check:named-files` |

## Open

- **The five cuts are unproven.** Whoever is at the primary home computer: run the command under The cut gates and commit the reading.
- **The Critic is unproven on the present floor.** Same computer: run the command in `config/critic-calibration.json` and file the verdicts.
- **The words gate holds a cut Krish accepted.** The video session: hear it with a second listener, then decide with the evidence.
- **The carousel close is held.** The host that signed the Library frames must check them.
- **The repaired humour check may now pass everything.** It passed 41 of 41 on the 28 December board, and the warning in `scripts/post-pack/story_score.py` speaks only when every line fails. Whoever makes the next ideas board, from the run on 26 December: try it on lines known to need explaining before trusting it.
- **The live panel's verdicts are only in the database.** A session with access runs this, read only, to find any judge whose last 20 verdicts match:

```sql
select judge, min(verdict) as answer
from (select judge, verdict, row_number() over (partition by judge order by sequence_id desc) as n
      from judge_verdicts where verdict <> 'abstain') as recent
where n <= 20 group by judge having count(*) = 20 and min(verdict) = max(verdict);
```
