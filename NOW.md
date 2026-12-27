---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-27
head: bfe5f8f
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

## Where it is right now (as of 2026-12-27)

<!-- north-star-state {"week_of":"2027-01-04","week_target":4,"current":0,"current_as_of":"2026-12-22","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"no movement in 14 days (0% of this week's target)"} --> **North Star number: U5, needs a new route.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 4 this week, on the way to 30 by 1 March 2027. Everything else pauses unless it moves the number.

- Three of eight new video graphics are built and in the engine: the chart, the racing bars, and a light that travels across a screenshot. Krish has not yet said yes to their looks, and the catalogue says no video may use them until he does. (2026-12-27)
- The first of eight new video graphics, a chart of sourced figures drawn as columns, sideways bars or a line, is built and in the engine. Krish has not yet said yes to its look, and its catalogue entry says no video may use it until he does. (2026-12-27)
- The before-and-after wipe, the flow of boxes and the marked quotation were built once and their pictures checked; each build card now gives an exact layout for the second build. Eight new video graphics are being built and none is in a video yet. (2026-12-27)
- Each story and piece in Brain Food now carries a Save link. It opens makeyourmindup.ai with that story already saved and an Undo. A good-news story has no link, because it stands in no daily edition and there is nothing to save. The check refused such a story before this change, which would have stopped any week with good news in it. (2026-12-27)
- The map and the one-to-many graphic were built once by Codex. Both work, and neither picture was good enough, so their cards now give exact layouts. The device contract gained three rules: dimmed marks stay readable, words break only at spaces, and lines end on what they join. (2026-12-27)
- The bar race graphic was built and passes its tests, but its picture was not good enough, so its card now gives the exact layout. The device contract now says that every new graphic has the chart's look: its type, sizes, grey marks and one mint answer. (2026-12-27)
- The chart graphic's fourth build fixed the title, the labels and the callout. Its last corrections are four small ones, now in its card. The other seven graphics are queued for Codex. (2026-12-27)
- Krish asked for all eight new moving graphics to be finished ("Finish it all.", 27 December). The chart's look works after three builds; its spacing is corrected in the card. What went wrong is now a list of picture rules in the device contract, and all eight cards ask for them. (2026-12-27)
- The second build of the chart graphic fixed the stretched words but its type left the bars almost flat, and three tall charts were refused for size. The build card now gives an exact layout and a least height for the chart, both tested. (2026-12-27)
- Krish chose the chart from real figures as the first of the eight new moving graphics. Its first build passed its tests and failed on its stills: stretched titles, a callout line across the label, figures on the bars, and a tall chart under the captions. The build card now names those faults and tests for them. (2026-12-27)
- `GET /api/hub/headlines` now always holds two headlines from each name's busiest day and two from each industry, so the site can say what a busy day was about and an industry's page has its own headlines. (2026-12-27)
- Two public reads now feed the charts on makeyourmindup.ai: who the AI headlines are about (GET /api/hub/headlines) and what AI tools cost a month (GET /api/hub/tools). Both only read records the engine already keeps. (2026-12-27)
- Krish asked for two things on 27 December 2026 ("yes, take them off and stop refused weeks merging"). The three Thursday memes that failed the humour check are off the week of 4 January 2027, and a week of ideas that its own quality gate refused can no longer merge itself onto the live board. (2026-12-27)
- Krish ruled "Count explainers" on 27 December 2026. An explainer post that gives the reader one thing to do now counts as practical advice in the weekly package the growth repository plans from, once its own record or the filing of its finished files says so. How-to and quiz posts still have no place in that plan, because he was not asked about them. (2026-12-27)
- The hub now also serves measured numbers for makeyourmindup.ai, at GET /api/hub/numbers. They are fifteen series the AI observatory already reads from their publishers, such as how many US businesses use AI and how many media jobs are advertised in the UK. Only the series named in config/hub-numbers.json can be served. Private meters and the observatory's calls cannot. Krish asked for it on 27 December 2026. (2026-12-27)
- Krish said "yes, turn on both" on 27 December 2026. The growth repository's scheduled job may now read the week's approved off-day posts from the board, and the board now offers Krish an Approve for publish button on each approved off-day post once its finished files are filed. Neither publishes anything by itself. (2026-12-27)
- The standards check-in of 2026-12-27 grouped the new floor standards; config/floor-groups.json holds 150 groups, each new one seeded as a proposal for Krish on the pinned check-in page. (2026-12-27)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-20). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-20)

## What changed recently

- 2026-12-27 Baselines that prove an old drawing is unchanged round their numbers, because two Node versions differ in the last digit.
- 2026-12-27 `apps/renderer/src/engine/devices/CONTRACT.md`, `docs/ve/cards/data-devices/`.
Older lines: `docs/history/2026-12-27-NOW-moved-5.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-27): Finish the other five, then show Krish pictures and a clip of all eight for his yes.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-20): 0 incident(s), 0 on modes already guarded (repeat rate n/a); 0 proposal(s) on his list; docs/learning/2026-12-20.md.
- North Star check (2026-12-27): holds.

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
