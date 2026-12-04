---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-04
head: 8f55ee3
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

The engine is internal: it is how the publication reaches its reader, the people who make the calls or make the work in the creative, arts, music, entertainment, media and sports industries (the reader Krish approved on 26 Nov, `config/beat.json` and `docs/NORTH_STAR.md`). The face in `apps/control-plane/api/_mission.ts` (leaders of PE and VC backed media, adtech and data businesses) is Mindmake's reader, not the publication's. What it proves to that reader is that one person can run a publication with an AI production team and stay the editor: the machine proposes and shows its working, the person decides, and the machine learns only from what the person decided.

Stories a writer can carry without asking Krish:

- **Nobody was grading the judges.** The view comparing each judge with Krish's decision returned zero rows for two weeks, because no screen sent the panel's run id with his decision (`docs/STATE.md`).
- **Every mechanical check passed and the video was still rejected.** Eleven QC checks passed on the first ve proofs; Krish: "the visuals look like Microsoft Excel from 20 years ago". Design became a gate of its own (`config/failures.json`, F19).
- **Fewer rules, not more.** After weeks of one-piece rules, Krish asked for the engine to "know what kind of thing doesn't fly with me": the hard blocks shrank to eight nevers he confirmed, and everything else guides or is tested on engagement (`docs/production/THE_BAR.md`).

Objection it answers: "AI content is slop." Here is an engine that grades its judges against the editor, refuses to ship beneath his recorded rejections, and never counts its own actions as taste.

## Where it is right now (as of 2026-12-04)

<!-- north-star-state {"week_of":"2026-11-23","week_target":20,"current":0,"current_as_of":"2026-11-27","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"under 40% of the week's target two weeks running (0% now)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 20 this week, on the way to 30 by 30 November 2026. Everything else pauses unless it moves the number.

- The mandate migration 20270101090200_mandate_beat_reader is applied (Krish's yes, 4 Dec): the THE BEAT clause of follow_the_money, under_the_hood and mind_the_gap names business leaders broadly and no longer bans governance, regulation, security or data breaches; each row still holds one THE BEAT clause and nothing else in the mandates changed. Every migration of the curation mix is now live. docs/NORTH_STAR.md now states the business-leaders reader on his word ("Do both", 4 Dec), with the 26 Nov line kept as history. config/beat.json reader.lines_note still says the North Star quotes the old line; it is left for the next change to an engine file, so the blind proof's freeze does not move for a note. (2026-12-04)
- the clone gate consumer reads krish-clone's own `gate-report.json` (format `krish-clone.gate-report/1`, its `gated` list of file, sha256 and verdict) as well as `krish-clone-gate/1`, so the two repositories' gate now joins up. (2026-12-04)
- scripts/post-pack/touch.py now writes one not_run line for every config/cycle.json row of a stage the week passed with no touch (running stage N sweeps stages before it; running stage 10, Learn, sweeps every stage; `touch.py sweep --week MONDAY [--through N]` does it by hand), so touches.jsonl shows ran or not_run for every row each week; a not_run line never completes a required row. Plan-week's gather writes `ai_trends` into sources.json through `trend_tie.read_ai_trends`: momentum and counts only, never a call, claim, probability or score (Ruling, Krish, 2026-12-03). config/trend-tie.json is unchanged. Control Center serves ai_trends only inside a growth engine's directive, whose GET is not read-only (it marks the directive picked up), and content-engine never borrows a growth engine's bearer, so the reader calls nothing and the gather records ai_trends as not_read with that reason. (2026-12-04)
- Voice-fleet V03 and the V02 consumer are on the branch (Ruling, Krish, 2026-12-04). `ve coach` replays a take through a streaming recogniser (sherpa-onnx streaming Zipformer, optional; faster-whisper fallback; the take record's clock as the reference), follows him line by line through the script, flags skipped, fumbled and drifting lines and writes an advisory take log with recall, false alarms a minute and real-time factor against the V03 pass bar. `scripts/velib/clone_gate.py` reads krish-clone's clone gate report (`<ve dir>/clone-gate.json`) and refuses a failed clone take at `ve ingest` and `ve file`; off with no report. Tested with a stand-in recogniser and stand-in reports only; nothing has heard a real take. (2026-12-04)
- The curation mix replaces the topic bans (Ruling, Krish, 2026-12-04). Every idea is tagged once with one of eight buckets and its sectors; the shares Krish sets in Control Centre, Content, Settings decide how many of each reach the Sunday board, the off days and Brain Food's news, and every save is a dated version the board stamps. Live on 4 Dec and read back: the mix versions table, the tag function, the sweep's bucket hint, the pillars without the 14 banned terms, and the n8n Inspiration Sweep's bucket prompt (active version 02fde4d7). Not applied: the mandate migration (his, in person). The blind proof's freeze moved to 070f0320 before any paid call. (2026-12-04)
- The first live "What people are saying" quotes (4 Dec, 15:00 UTC run) were four Korean comments under the Inkigayo story, and one piece quoted the same person twice. Comments must now be in English from a commenter with a Latin-script name, one quote a person, and the YouTube search asks for English videos; quotes already live are rechecked at every run, so the Korean ones clear at the next run. (2026-12-04)
- The 4 Dec 06:00 edition was lost to one invalid_snapshot and the 08:30 retry printed nothing because only two stories passed, so the site kept 3 Dec's four stories with three industries empty and a source named in Korean. From now on one broken extra (a comment, question, card or fact) is taken out instead of sinking the edition, and the failing field is logged; a thin day refreshes with the week's stories carried forward, filling each industry up to two; candidates must be in English; and every industry has at least two trade feeds (26 in all). (2026-12-04)
- At Krish's word ("redo c011, c063 and c064") the three weakest Creago board stills were rebuilt on Lorimer and recorded in `config/ve/style-samples.json` from "Style still - motion - creago-cNNN v2.jpg" in Inbox from My AI, each read back at its byte size; the first versions stay in the inbox (a Drive overwrite was refused). creago-c011 is now a dense cut-open studio with one violet voice ribbon; creago-c063 fills the frame with a mastering console; creago-c064 no longer states a verdict: matching tanks, unitless counters, ending on a question mark. (2026-12-03)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", last moved 2026-11-18). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-11-19)

## What changed recently

- 2026-12-03 scripts/covers/proof.py pdf_text_page() calls browser.request, which a Playwright Browser does not have, so PDF evidence proofs fail; use browser.new_context().request. Not fixed here.
Older lines: `docs/history/2026-12-04-NOW-moved-2.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-04): Krish saves his first mix in Control Centre, Content, Settings before the Sunday run of 6 Dec (the save is his session only).
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-11-30): 21 incident(s), 0 on modes already guarded (repeat rate 0%); 0 proposal(s) on his list; docs/learning/2026-11-30.md.
- North Star check (2026-12-04): holds.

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
