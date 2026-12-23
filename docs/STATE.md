# Current state

Status: Current
Owner: Krish Raja
Last verified: 2026-11-12 against `main` at `02184d34` (the code, `apps/control-plane/vercel.json` and
`.github/workflows/`), GitHub Actions' own run records, and a read-only readback of the shared Mindmaker OS database
between 11:00 and 12:00 UTC the same day; the board's contract, the full verify, the engine's runs and what waits on
Krish rechecked against `main` at `3064e769`, the live view and the database between 13:30 and 14:30 UTC; the
workflows, the board's contract, the full verify and the week of 9 Nov's ideas rechecked on 16 Nov against `main` at
`4fcf48fb` (the code), GitHub's run and issue records and the live view between 08:30 and 09:30 UTC; the crons, the
workflow list, the view contract's version, the house rule count, `content_ideas`, the run ledger's failures, the story
engine's landing and what waits on Krish rechecked on 21 Dec 2026 against `main` at `6e5975cc` and the database. Lines
that carry an older date were not rechecked on 21 Dec

The number all of this serves is finished assets published through the engine per week (`docs/NORTH_STAR.md`).
`NOW.md` is the short version: it holds the reading and says what is next. This page holds only what was checked on the
days above, and each line names where.

The page it replaced (its 4 November list, the 19 October board cutover and a body last
verified on 25 September) is kept whole in `docs/history/2026-11-12-STATE-before-recheck.md`; read it as history.
When this page and the code disagree, the code wins: fix this page.

## Longer corrections · 23 December 2026

The [offline drill](CHECKED_PACKS.md#try-the-entire-local-drill) now includes an estimate based
on the two register exports. At £2.50 per distinct ID, the edit changes £105.00 to £60.00.
The report links figures to the sentence and line in each version. A saved fact check can also
identify the claim and receipt positions behind the original text.

In the [rewritten caption check](CHECKED_PACKS.md#check-a-rewritten-caption), a synthetic pack
changed every file but still said “42 distinct entries” in five places. Inspection now returns 2
and identifies the subtitle, slide copy, channel text, title and alt text. The corrected pack keeps
“42 rows” and returns 0. Spoken claims, rendered text and deliberate quotations need human review.

In a separate synthetic comparison of 554 words at a 390 px viewport width, the old report
placed the revised amount 3,911 px below the passage heading in Chromium and 3,862 px in Firefox.
The link to it appeared 329 px below the heading in both. This measures page distance. Reading
time and comprehension still need a human test.

## Artwork handoff · 23 December 2026

Local checks based on `582f8642` used the synthetic register. A [private pack review](CHECKED_PACKS.md#inspect-the-artwork)
shows the Substack crop, both tall images and the versioned channel guides. In the example,
the chart of 24 IDs and 18 repeats cleared nine possible text overlaps on the tall thumbnail.
The Reels caption still covered the bottom chart. A further study placed its labelled copy in
the existing evidence panel. The data and credit cleared all five guides. The panel border
and the lower image still touched controls. An independent critic preferred
“42 rows. 24 IDs.” with the title hidden. The question
“42 or 24?” lacked the units. Nobody chose a production title. The repeat list was unavailable.

The [carousel inspection](CAROUSEL-STANDARD.md#review-a-held-layout) found 19 layout issues on
five candidate slides. A temporary layout change cleared those findings but failed Library alignment
on the four slides after the cover. Both locked video endings still differed before encoding on
Linux. [Compare the original signing host](ve/cards/library/LOCKING.md#compare-two-machines) before
the next production run. The templates, thresholds and approvals remain unchanged.

## Checked packages and previews · 22 December 2026

Local verification against the implementation based on `af7f6b4` used temporary stores,
synthetic sources and simulated decisions. The [correction drill](CHECKED_PACKS.md)
blocked an edited article, a source-only change and an obsolete press. A corrected
pack survived replay and restore with one current manifest. No live decision, upload
or publication is evidenced by the drill. A prior checked package without the new
binding must be rebuilt before approval.

The [September archive](../editions/README.md) retains the original checked body,
historical figures and unpublished status. Local Chromium and Firefox tests cover
small screens, keyboard use and blocked storage.

**Production artwork is held on the tested Linux host.** Both approved Library outro
hashes differed, including with the original signing revision. A separate five-slide
explainer preview triggered 19 layout refusals. The fixed closing site line measured
27 px of ink against a 35 px floor. Keep the signed frames and thresholds intact.
Recheck `python3 docs/ve/cards/library/render.py --check-locks` on the signing host
and [check the actual slides](CAROUSEL-STANDARD.md) before any promotion.
The 36 known static shrink-limit findings did not increase.

## What runs

- **The content engine** (`apps/control-plane`) runs on the Vercel project `content-engine` with 27 crons
  (`apps/control-plane/vercel.json`), each recording its runs in `content_engine_runs`. In the eight days to
  12 Nov every cron job wrote run rows. Their last results are under "Broken or risky".
- **GitHub Actions** (`.github/workflows/`, 26 workflows) holds this repository's scheduled jobs outside Vercel; no
  Claude routine or claude.ai schedule runs any of them (Ruling, Krish, 2026-10-29). On a schedule: `docs-steward.yml` (20:30 UTC nightly), `full-verify.yml`
  (03:23 UTC nightly, on a push to `main`, and started by `auto-merge.yml` after every merge), `engine-learning-weekly.yml` (Sundays 19:37 UTC), `sunday-ideas.yml`
  (Saturdays 12:17 and 20:47 UTC), `watch-cloud.yml` (every 15 minutes, of which GitHub
  runs about three a day; the engine starts it when a link waits), `weekly-edition.yml` (Fridays 20:17 and 23:47 UTC),
  `inspo-weekly.yml` (Saturdays 09:43 UTC), `stray-guard.yml` (hourly at :41), `branch-sweep.yml` (Sundays 03:17 UTC: deletes
  branches whose work is on main and lists the rest) and `standards-checkin.yml` (Sundays 07:00 UTC, code only: the
  weekly standards check-in's data, `docs/STANDARDS-CHECKIN.md`). On events: `ci.yml`,
  `auto-merge.yml` (merges a pull request once every check on it is green, then folds the closeout notes into `NOW.md`),
  `harness-repository-context.yml` and `now-trim.yml`. By hand or by dispatch only: `make-piece.yml`,
  `inspiration-piece.yml`, `produce-day.yml`, `place-takes.yml`, `repair-round.yml`, `offday-revise.yml`,
  `saturday-goodnews.yml`, `maxine-trial.yml`, `matte-trial.yml`, `production-plan.yml`, `apply-migration.yml` and `signoff-apply.yml` (started by his Approve or Not this on a video
  sign-off card; it writes the configs his presses name). `board-rebuild.yml` was removed with the old boards on 13 Nov.
- **The publish board.** The one live board is Control Centre's Content tab (`config/boards.json`,
  `live_board.url`; `python3 scripts/post-pack/live_board.py <Monday> [day]`), drawn from this engine's view
  (`GET /api/board/<Monday>/view`, `apps/control-plane/api/board/_view.ts`). The view's contract is 1.41.0
  (`VIEW_CONTRACT_VERSION`, `_viewContract.ts`, read 23 Dec 2026; 1.41.0 adds each idea's `read.research_docs`; which version Control Centre pins was not rechecked that
  day). As it stood at 1.17.0 (pull request #745, 16 Nov 2026: a prompt's notes and an open in Claude
  Code, a press's `after`, stills on style options and `model.repeats`; the live view answered 1.17.0 on 16 Nov 2026).
  Control Centre pinned 1.17.0 from its pull request #926 (merged 16 Nov; its `tests/fixtures/board-view/PIN.json`, the
  schema and fixture byte for byte this engine's; 1.16.0 from its board's change of 15 Nov before it). The engine's own old pages at content.krishraja.com/board/<Monday>
  are retired for good (Ruling, Krish, 2026-11-13): every old address answers a permanent redirect (308) to the live
  board at the same week (`apps/control-plane/api/board/_handler.ts`, `OLD_PAGES`). How to use the board:
  `docs/PUBLISH_BOARDS.md`.
- **Video.** `scripts/ve.py` (ve) is the video engine and `scripts/quick-edit/` the fallback until ve passes
  Phase 3 (`docs/ve/STATUS.md` says what ve can do today). ve's design lock (`config/ve/design-lock.json`) is
  frozen for face-with-proof at 9:16; its 16:9 draft is "awaiting Gate 2".
- **The Studio's job route** (`packages/`, `apps/runner`, `/api/video-studio/*`) is not how videos are made today.
  Its database holds two `video_studio_jobs`, both retired on 7 September as a synthetic validation, and twelve
  `video_studio_commands`, the newest from 5 September. The runner's latest heartbeat (12 Nov, 11:51 UTC) reports
  commit `cc0657e`, status `degraded` and its Drive `unavailable`, with no receipts pending.
- **Ideas and pieces** (`content_ideas`, 21 Dec): 145 seeded, 92 researching, 34 drafting, 1 approved,
  13 published and 297 dropped. The last was published on 13 Nov; none in the seven days to 21 Dec. The judge panel has
  3,172 `panel_runs`. Choosing is not the bottleneck: 34 pieces are drafting and none has gone live since 13 Nov.
- **Subchannels** (`venture_formats`): follow_the_money, mind_the_gap and under_the_hood are the active
  `subchannel` rows, beside `general` (a holding row) and `either`. `money_of_ai` and `built_with_ai` are retired
  and inactive; `format_aliases` maps them, `paid`, `built` and the two names retired on 2026-09-25 (`docs/GLOSSARY.md`, "Names") to the live
  subchannels, and `mindmaker_live`, `techonomic` and `builder_economy` to `general`.
- **Krish's rulings in code.** `apps/control-plane/api/_houseRules.ts` holds the house rules, 2 of them on trial (`HOUSE_RULES`; count
  them there, a number here goes stale).
- **The failure loop.** `engine_incidents` holds 409 rows (21 Dec); the weekly job (`engine-learning-weekly.yml`) reads it with
  the failure and learning registers (`docs/learning/README.md`).

## The story engine and the production cycle (on `main` since 26 Nov 2026)

Landed in pull request #1005. Each line names the commit or file it was checked in, on 26 Nov unless it carries another date.

- **The reader.** `config/beat.json` carries sports as a focus sector (25 Nov) and the `reader` row with the North Star
  line Krish approved on 26 Nov ("I approve the lines"; `docs/NORTH_STAR.md`). `_relevance.ts`, the reader and buyer
  judges (`panel-v3`) and `humour_check.py` read it (`5ca87d1b`).
- **The reader and the curation mix (4 Dec; on `main`).** Ruling (Krish, 2026-12-04):
  sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him
  and versioned, steers every stage. The creative industries reader above and the focus sectors are retired;
  `config/beat.json` `reader` is business leaders in any sector, and the mix (`config/curation-mix.json`,
  `curation_mix_versions`) fills the board from 7 Dec (`docs/CONTENT_ENGINE.md`, "The curation mix"). The
  ledger is applied: `curation_mix_versions` exists in the live database (21 Dec), and the 20 Dec ideas run read version 0,
  the engine's defaults, so Krish has not set a mix yet. Whether the tag migration is applied was not checked. The reader's
  wording is `config/beat.json`; the North Star's is `docs/NORTH_STAR.md`, which only Krish changes.
- **The story engine.** The floor (`1c89d076`), the blind score's rubric and core (`b5646db0`, `ac1c1411`, `a8089bd9`),
  the pre-pick whys probe check (`f0c6ee1d`), the Sunday gate's `story` and `story_floor` codes from the rubric's `from`
  date, 2026-12-07 (`18602a2a`), close calls on the option card (`76d1a43a`), the off days on the reader's beat
  (`4a027b9d`, `7976f8ab`) and a checked wildcard on every Monday, Wednesday and Friday (`5a36cb70`). The procedure is
  `.agents/skills/plan-week/references/story-score.md`, wired into `sunday-ideas.yml`.
- **The blind proof.** Harness and protocol committed before any paid call (`e42ab3cd`;
  `docs/plans/proofs/2026-11-26-story-engine-v5/PROTOCOL.md`, frozen SHA `5a36cb70`). As of 26 Nov no paid run had been
  made, and on 21 Dec the folder still held no `results.json`. The proof's cache holds the two weeks' pools and old picks only, and no sheet has gone to Krish. Since the freeze,
  `46bb11bc` changed three engine files (`idea_checks.py`, `story_score.py`, `config/story-score.json`), so a real run
  refuses until the frozen SHA is moved again or that change is taken out.
- **The production cycle.** `config/cycle.json` and `scripts/post-pack/touch.py` (`e8c56bdc`, `84c6a18e`); the
  two workflows pass `CC_HARNESS_KEY` through. The 20 Dec ideas run queued nothing, so the key is reaching it, but Control
  Center does not expose `get_engine_instruction`, `get_engine_brief` or `find_research` to that key, so those three
  touches are skipped (`docs/plans/2026-12-28-week/touches.jsonl`).
- **The kill list on Windows.** `idea_checks.kill_list_vetoes` passes `encoding='utf-8'` to node (`1c89d076`), so an
  em dash is vetoed on Windows too (`test_the_real_kill_list_runs`; `config/failures.json`
  `kill-list-windows-encoding`).
- **Every asset made here.** `config/asset-routes.json` and `asset_routes.py`, the captions step, the make flow's own
  judges, the Saturday Note, manifest schema 1.1 and the cycle's Growth rows (`b8721b05` to `a8db096f`), and the
  carousel format enforced as refusals (`46bb11bc`). The Library is on `main` (#984).

## Broken or risky

- **The ideas board does not reach Krish.** `sunday-ideas.yml` failed on 13, 19 and 20 Dec. The gate for the week of
  28 Dec refuses on eight off-day memes and shorts whose humour was never read, because Control Center's daily humour cap
  refused the retry (`docs/plans/2026-12-28-week/run-report.md`). The commands that clear it: `WORKBENCH.md`, first section.
  Fixed for later weeks on 22 Dec, unproven until the next run: the reads the floor needs go first, a refused re-run keeps
  what was read, and a week still held is finished by the run itself when midnight UTC is within 150 minutes, else by the
  next firing for that week (`humour_resume.py --find`), which runs no Claude step. When his inspo sheet cannot
  be read in that firing (three tries), nothing is read and the week stays held for the one after. The cap was not the only
  cause: the humour engine also threw away about three sound readings in eight for how the reply cited the format every
  read supplies (fixed in its pin of 22 Dec), and the resume now says which of the two stopped a line. A third cause sat
  under both: every line that was read came back as needing explaining, which refuses any meme, because the engine never
  said what its `missing_context` list was for (fixed in its pin of 23 Dec; failure `humour-check-flagged-every-line`).
- **No weekly edition has ever been filed.** `weekly-edition.yml` holds because Friday's piece is not live (`NOW.md`).
- **`hub_edition`** failed 4 runs in the eight days to 21 Dec ("invalid_snapshot" three times, "snapshot_write_failed"
  once) and passed 7. The write failures were false: the edition was live and the check that reads it back took minus
  zero and an empty field for a difference (fixed 22 Dec). Why an edition is sometimes invalid is not known: from 22 Dec
  the failure names the field in `content_engine_runs`, and the 08:30 retry has published on three of those four days.
  **`research_library_mirror`** failed 4 (Google Sheets answered 503 three times, one refused token); no owner is named
  for it. Changed on 22 Dec, each unproven until it
  next runs: **`recordings_drive_inbox`** failed 375 and passed 777, mostly for one home computer's failed Saturday
  preflight, which `runner_watch` now says every three hours instead; **`briefs_assemble`** failed on 18 Dec (the model's
  answer was not JSON) and now tries again on Saturday when the week has no brief; **`editorial_radar`** ran out of its 300
  seconds and saved nothing on nine days from 6 to 21 Dec, and now saves each batch and stops in time.
- **`signoff-apply`** has not run since its test was fixed on 19 Dec, so the fix is unproven until Krish next presses
  Approve or Not this on a sign-off card.
- **Cleared since the last check:** the full verify is green on `main` (21 Dec; issue #746 closed 16 Nov), the failure loop's
  pull request #743 merged on 16 Nov, the standards check-in passed on 20 Dec, and the rejection floor merges again (#1124 on
  20 Dec, #1179 on 21 Dec).
- **`claims_resolve` failed every day** (5 to 12 Nov, every run): "there is no unique or exclusion constraint
  matching the ON CONFLICT specification". Its upsert named `onConflict: 'claim_id'`, and the only unique index on
  `claim_resolutions.claim_id` is partial (`claim_resolutions_one_due`, `WHERE event = 'came_due'`), which an
  `ON CONFLICT (claim_id)` cannot use, so no claim that came due was noticed. Fixed in code on 12 Nov with a plain
  insert. Since then the claims route and its cron are gone from `main` with the calls themselves (no calls, odds or
  scores since 24 Nov 2026, `docs/FIVE-WHYS.md`; checked 29 Nov: no `claims` route or cron in `apps/control-plane`).
- **`learning_compile`** skipped its last weekly run (20 Dec): "only 0 edit events in 28 days: too thin to propose
  anything". It learns again once Krish edits drafts, which needs pieces reaching him.
- **`editorial_radar`** (`/api/content-opportunities/refresh`, scheduled daily) wrote three run rows in the eight
  days to 12 Nov, the last at 12:00 UTC on 12 Nov (ok).
- **The Studio runner** is silent (`runner_watch`, 21 Dec: "runner silent, nothing waiting for it").

The `taste_*` rows in the same run ledger are taste-engine's runs (`krishanraja/taste-engine`, formerly inspirationhouse;
`src/runs.ts`), not this engine's.

The 21 December [North Star update](NORTH_STAR.md) replaced the missed November deadline.
The current target is 30 qualifying published assets a week by 1 March 2027, with 15 by
1 February. The date decision is closed.

## Waiting on Krish

Each is checked in the record that holds it; only his own words or presses close them.

- **A sound-effect set.** `config/sfx-approved.json` approves none yet.
- **Golden frames.** All 10 slots in `config/ve/golden-frames.json` are empty; at least 5 are wanted, and only his
  words naming a moment fill one.
- **Gate 2 on face-with-proof at 16:9** (`config/ve/design-lock.json`, `drafts`).
- **The blind proof:** his yes to the paid run (at most $10) once its frozen SHA is moved to the current engine files,
  then his answers on the sheet (`A++`, `A+`, `=`, `B+` or `B++` per pair) before the reveal.
- **The buyer judge** (`config/beat.json` `reader.judges.buyer.flag`): keep its rewrite, or retire it.
- **Not waiting any more:** the `CC_HARNESS_KEY` secret (above) and merging the story engine (#1005). The open answers on
  the week of 9 Nov's board and 13 Nov's unsigned creative sheet belong to weeks that have passed; nothing starts from them.

## Where the history is

`docs/history/LOG.md` is the dated record; superseded documents sit beside it under `docs/history/`, each with a
banner naming its replacement. `docs/walks/2026-09-three-piece-walk.md` is the full engineering record of the first
live walk.
