---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-24
head: 03849b9
lifecycle: building
production_url: https://content-engine-flame-nu.vercel.app
state_doc: docs/STATE.md
history_log: docs/history/LOG.md
truth_files: []
authority_order: [production readback (the Vercel project content-engine and the Supabase database), AGENTS.md, docs/NORTH_STAR.md, docs/STATE.md, docs/SYSTEM_MAP.md, docs/CONTENT_ENGINE.md, docs/STUDIO.md, docs/ENGINE_SESSION.md, docs/GLOSSARY.md, README.md]
steward: https://github.com/krishanraja/ai-harness/blob/main/docs/steward/RUNBOOK.md
never_publish: [the Epidemic Sound licence ids and the Teleprompter and Descript account details, Drive folder ids, the Claude routine and trigger ids, the Supabase project id, any credential or secret name including the operator token, the cron secret, Drive paths, Windows runner host names and local paths, runner bearer and signing key target names, any Remotion licence status detail, any client or guest name in config, the text of any subchannel mandate or of the voice block]
---
# Make Your Mind Up content engine: where it is right now

## What it is

The content engine is the production team behind makeyourmindup, the publication at makeyourmindup.ai: it finds what is worth saying, judges it with a blind panel, drafts it to the right subchannel's mandate, and turns it into the hero assets (the article, both cuts, thumbnails and covers), while Krish makes every decision that matters and nothing publishes itself. It is a Make Your Mind Up product, not a Mindmake one (Ruling, Krish, 2026-10-28); its `plan-week` is the one ideation path, and it runs makeyourmindup's kill list from a pinned copy (`vendor/makeyourmindup/kill-list/`).

Two halves share one Supabase database: the content engine (`apps/control-plane`, its own Vercel project: the judges, drafting, the fact gate, the publish board, the ledger) and production (`scripts/ve.py`, the video engine; `scripts/quick-edit`, the fallback; `apps/renderer`; the Studio in `packages/` and `apps/runner`). Control Center is the desk Krish works at, and its Content tab holds the one live Publish Board, the one surface he presses on (Ruling, Krish, 2026-11-11; the old board pages redirect to it since 2026-11-13). The publication has three subchannels, follow.the.money, mind.the.gap and under.the.hood, each held to a mandate in the database (`docs/NORTH_STAR.md`). This repository makes every asset, only from the locked v5 Library (the hero pieces, carousels, memes, Notes, per-channel words, covers, thumbnails and the weekly edition's package; `config/asset-routes.json`), and hands Growth-MakeYourMindUp finished, approved assets; Growth posts, schedules, distributes and measures them and reports performance back (Ruling, Krish, 2026-11-26; `docs/GROWTH-HANDOFF.md`, which supersedes the 26 and 28 October split).

## Who it is for and why it matters for Mindmake

The engine is internal: it is how the publication reaches its reader, business leaders broadly, in every sector (Ruling, Krish, 2026-12-04, held in `config/beat.json` and `docs/NORTH_STAR.md`; it widened the creative-industries reader of 26 Nov, now one bucket of the curation mix). The face in `apps/control-plane/api/_mission.ts` (leaders of PE and VC backed media, adtech and data businesses) is Mindmake's reader, not the publication's. What it proves to that reader is that one person can run a publication with an AI production team and stay the editor: the machine proposes and shows its working, the person decides, and the machine learns only from what the person decided.

Stories a writer can carry without asking Krish:

- **Nobody was grading the judges.** The view comparing each judge with Krish's decision returned zero rows for two weeks, because no screen sent the panel's run id with his decision (`docs/STATE.md`).
- **Every mechanical check passed and the video was still rejected.** Eleven QC checks passed on the first ve proofs; Krish: "the visuals look like Microsoft Excel from 20 years ago". Design became a gate of its own (`config/failures.json`, F19).
- **Fewer rules, not more.** After weeks of one-piece rules, Krish asked for the engine to "know what kind of thing doesn't fly with me": the hard blocks shrank to eight nevers he confirmed, and everything else guides or is tested on engagement (`docs/production/THE_BAR.md`).

Objection it answers: "AI content is slop." Here is an engine that grades its judges against the editor, refuses to ship beneath his recorded rejections, and never counts its own actions as taste.

## Where it is right now (as of 2026-12-24)

<!-- north-star-state {"week_of":"2027-01-04","week_target":4,"current":0,"current_as_of":"2026-12-22","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"no movement in 14 days (0% of this week's target)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 4 this week, on the way to 30 by 1 March 2027. Everything else pauses unless it moves the number.

- The nightly docs steward is pinned to ai-harness #424, so its work lands even when main moves while it writes. Before, such a night went to a fallback branch. (2026-12-23)
- The standards check-in of 2026-12-23 grouped the new floor standards; config/floor-groups.json holds 135 groups, each new one seeded as a proposal for Krish on the pinned check-in page. (2026-12-23)
- Every Python test now runs after each merge, and before one when the pinned Python changes. Until 23 December a pull request that changed the pinned Python ran no Python test at all, and the full verify after merge left out the 124 that no vitest test starts, so #1209 broke `tests/story_wall_test.py` on main while both stayed green. All of them pass now. (2026-12-23)
- The ideas board for the week of 28 December passes its gate and is on the live board: 43 open ideas (20 main, 23 for the off days), each held to its own checked research, which its card opens. Nothing on it is approved, placed or scheduled. (2026-12-23)
- The week of 4 January is on the live board as a head start: 35 researched ideas (15 main, 20 for the off days), with Saturday left empty for that week's own good news. Its paid humour and angle readings wait for its own run on Saturday 26 December, the first run that will begin from a head start. (2026-12-23)
- A meme can pass its humour check again. Every line the check had read on the boards of 7, 14 and 28 December came back as needing explaining, 38 of 38, which refuses any meme or spoken short however it is rewritten. The humour engine never told the model what its `missing_context` list was for; its pin of 23 December does, and on ten test lines it passed the three that work and still flagged five of seven that need explaining. The floor is as strict as before. When eight or more readings of a board all say a line needs explaining, `story_score.py humour` now says to suspect the checker before the lines. Not proven yet: a whole Sunday run. (2026-12-23)
- Both signed endings still differ before encoding on Linux. Keep the production carousel on hold. (2026-12-23)
- Private inspection can find an earlier quantity in a rewritten caption, slide copy, channel text, title or alt text. It leaves decisions unchanged. (2026-12-23)
- The board ownership test uses its own empty ideas list. An operator's refused pick cannot fetch the week's ideas. (2026-12-23)
- The weekly ideas run now reads the research already filed on its week before it looks for anything new. The gather lists every filed document no idea on the board shows yet (`sources.json` `filed_research`: its id, day, short name, size and where to read it), and the run reads each one whole. Until now work filed ahead of a week sat unread, because the run never looked. (2026-12-23)
- Private comparisons link changed figures to their sentences and saved excerpts to the original fact-check record. Production decisions remain separate. (2026-12-23)
- A week researched before its own Sunday ideas run is now finished by that run and never started again. Its `ideas.json` carries a `head_start` mark. The run keeps every option with its day and its words, makes the paid readings, finds Saturday's good news and writes the day it finished. (2026-12-23)
- Private artwork reviews show the channel crops and held slides. Both signed video endings still differ before encoding on Linux. The production carousel remains held. (2026-12-23)
- His Approve now works on a publishing day's idea the engine holds no record of. The press makes the record from the idea's own words, on an empty day, a taken day and from Ideas for Later. (2026-12-23)
- A piece Krish recorded that has not gone out now counts as recent however old it is, so the ideas run can see that its story is taken. The four recordings of 17 November had dropped out after 21 days, and an idea made for 4 January told one of their stories again; it was kept off that board. (2026-12-23)
- The local pack checks now distinguish Windows short names from redirected directories. A redirected inspection keeps saved versions private. (2026-12-22)
- The local register drill verified 24 distinct IDs in 42 rows, held changed evidence and stale approvals, and restored one current package. Production artwork remains held on the tested Linux host. No publication was recorded. (2026-12-22)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-20). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-20)

## What changed recently

- 2026-12-23 A pull request that adds a font Krish banned now fails CI, through a check whose list and exceptions live in ai-harness (`font-rule.json`, #1216). A banned font already in use stays until its replacement is approved, so no look changes here. Ruling (Krish, 2026-12-23): the commonplace AI fonts are banned in every repository, unless one is used in a way that does not look cliched; each venture keeps its own look.
- 2026-12-23 Every Python test runs after each merge, and before one when the pinned Python moves (`scripts/verify-quick.mjs --python`, `.github/workflows/full-verify.yml`, #1212), because #1209 broke `tests/story_wall_test.py` on main while both checks stayed green.
Older lines: `docs/history/2026-12-23-NOW-moved-6.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-23): Krish answers the new items on the standards check-in page.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-20): 0 incident(s), 0 on modes already guarded (repeat rate n/a); 0 proposal(s) on his list; docs/learning/2026-12-20.md.
- North Star check (2026-12-23): holds.

## Read next

1. `AGENTS.md`: the rules for any agent here, and the start route. Read first.
2. `WORKBENCH.md`: where the last session stopped.
3. `docs/NORTH_STAR.md`: what the whole system is for, in Krish's words.
4. `docs/production/THE_BAR.md` and `scripts/floor.py`: the eight nevers, the aims, what is under test, and his rejections.
5. `docs/plans/2026-11-07-wave-2.md` and `docs/plans/2026-11-14-wave-3.md`: the work after the first Sunday loop.
6. `docs/STATE.md`, `docs/SYSTEM_MAP.md` and `docs/CONTENT_ENGINE.md`: what is live, who owns what, and the engine route by route.
7. `docs/ve/ENGINE.md`, `docs/ve/RUNBOOK.md` and `docs/ve/STATUS.md`: the video engine and what it can do today.
8. `docs/CREATIVE_DIRECTION.md`, `docs/CAROUSEL-STANDARD.md`, `docs/PUBLISH_BOARDS.md` and `docs/CADENCE.md`: the signed direction, carousels, the board and the week.
9. `docs/GROWTH-HANDOFF.md`, `docs/DRIVE.md`, `docs/INTEGRATIONS.md` and `docs/COST_GUARDS.md`: Growth's side, Drive, outside services and spend.
10. `docs/GLOSSARY.md` and `config/failures.json` (`python3 scripts/check_failures.py`): every name, and every failure with its guard.

## Do not trust

- `docs/DEPLOYMENT.md` in the passages `docs/STUDIO.md` ("The detailed Studio documents") lists as stale. (`docs/CAROUSEL_ENGINE_STATE.md` is a retired stub since 2026-11-13; its record is in `docs/history/`.)
- `.agents/skills/mindmake-video` where it routes work into The Money of AI or Built With AI: correct for the Studio's series, wrong as a description of the publication.
- Any document that names Descript as the script reader (teleprompter.com since 2026-10-12), a 3-minute long cut (5 minutes since 2026-10-19), a series line or a weekly deep cut (retired 2026-10-21), or a publish board built as a Claude artifact, or the web board at content.krishraja.com as the live one (it was the board from 2026-10-19, a read-only archive from 2026-11-11, and is retired since 2026-11-13, every address redirecting to the live board in Control Centre's Content tab).
- Any document that calls the publication or this engine Mindmake's (superseded 2026-10-28), gives it two channels (2026-09-25), or names a Claude routine as a scheduler (2026-10-29).
- Everything in `docs/history/`.
