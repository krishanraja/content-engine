---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-22
head: 41d9db9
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

## Where it is right now (as of 2026-12-22)

<!-- north-star-state {"week_of":"2027-01-04","week_target":4,"current":0,"current_as_of":"2026-12-22","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"no movement in 14 days (0% of this week's target)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 4 this week, on the way to 30 by 1 March 2027. Everything else pauses unless it moves the number.

- GitHub sometimes leaves a finished check saying it is still in progress. Auto-merge and the hourly stray guard now treat a check run that has a result and an end time as finished, and judge it by that result, so a fully green pull request is no longer held for ever. A failed one still holds the merge, and one with no result yet is still running. (2026-12-22)
- A pull request here now merges itself only when every check on its exact last commit has finished and none failed, whatever the check is called, and both CI and the closeout check have run on it. Before, auto-merge and the hourly stray guard counted only the runs named CI, so a pull request could merge past a red closeout check. The guard now also merges only the commit it checked, and both leave a pull request labelled keep for Krish. Pull requests opened by GitHub's own token still wait, as they did before: GitHub holds their checks until a person presses Approve and run. (2026-12-22) (2026-12-22)
- When the Instagram inspo sheet cannot be read, a week held for humour reads now stays held: the run tries the sheet three times, then reads nothing and leaves gate.txt as it was, so the next firing finishes that week instead of building it again. Finishing the week of 28 Dec takes about 50 reads, not the "last eight" an earlier line gave: eight is how many options the gate refuses. That is about $0.25 at the configured $0.005 a read, inside the $3 limit and the 200 a day cap. The resumed route has still not run live. A test that failed at random on the size of a saved workbook is steady. (2026-12-22)
- A week held only for humour reads the daily cap refused is now finished by that week's next firing, with no Claude step, because one run can wait for midnight UTC only when it ends after about 21:30 UTC and most do not. The inspiration scan no longer fails for the Instagram inspo sheet the engine reads by id, and it counts as content-watcher's only the file types content-watcher reads. A week read again also keeps the sheet posts its options name, without which the gate would have refused it. Growth's subscribe route is copied again, and the cycle's first stage now says when it or the channel plan moves on. The week of 28 Dec is still held; the resumed route has not run live. (2026-12-22)
- The fleet sweep's content-engine faults are fixed in one pull request. The Sunday ideas run reads what the floor needs first, keeps every humour reading, and finishes the reads the daily cap refused in the same run; the editorial radar saves batch by batch inside its time; a home computer's fault is said by `runner_watch`, not by the Inbox job every ten minutes; the engine starts the cloud backup when a pasted link waits; the weekly brief tries twice; Growth's subscribe route, channel plan and the kill list are the current copies; tests that timed out on a loaded runner have their own limits. The week of 28 Dec is still held: its last eight humour reads are paid and were not run. Migration 20270101090700 (the taste ledger accepts spoken_rules) is on file and not applied. (2026-12-22)
- The weekly edition run's bot fix (PR #1129) now has a test and a failures entry (edition-run-refused-as-bot), so it cannot be lost. The runs of 12 and 18 to 19 Dec held correctly because no piece went live; Brain Food has still never sent (publication.json last_brain_food_sent null, state stale). Growth's Substack step is still off-until-krish, its v5 branding line is unrecorded, and Save links stay off with approved_by null. (2026-12-21)
- The North Star deadline is now 1 March 2027, replacing the missed 30 November 2026. The target stays 30 finished assets a week; the new ladder starts at 4 in the week of 4 January 2027. (2026-12-21)
- 0 finished assets were published in the seven days to 2026-12-21 against 30 a week, and the 30 November deadline passed at 0; the last piece went live on 13 November. The week of 28 Dec's board is held by one cause: eight off-day memes and shorts whose humour was never read because Control Center's daily cap refused. The standards check-in passed on 20 Dec and the rejection floor merges again (#1124, #1179), so neither is red any more. The reader is business leaders broadly since 4 Dec (config/beat.json). (2026-12-21)
- Optional receipt input to plan-week supplies private research questions. Live gathering and editorial approvals remain separate. (2026-12-20)
- The standards check-in of 2026-12-20 grouped the new floor standards; config/floor-groups.json holds 130 groups, each new one seeded as a proposal for Krish on the pinned check-in page. (2026-12-20)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-20). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-20)

## What changed recently

- 2026-12-22 Seen on #1065, where now-md-untouched ended in success on 1 December and still says in_progress. Both rules read that commit as still running before this change and as green after it.
- 2026-12-22 Auto-merge and the stray guard wait for every check on a pull request, not only CI.
Older lines: `docs/history/2026-12-22-NOW-moved-2.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-22): Krish or a session runs "Sunday ideas" in Actions with week 2026-12-28 (about 50 humour reads, about $0.25 and never more than $3, no Claude step). Proof: `gate.txt` passes and his board shows that week's options.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-20): 0 incident(s), 0 on modes already guarded (repeat rate n/a); 0 proposal(s) on his list; docs/learning/2026-12-20.md.
- North Star check (2026-12-22): holds.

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
