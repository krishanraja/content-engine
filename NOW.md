---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-08
head: 7a6d43d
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

## Where it is right now (as of 2026-12-08)

<!-- north-star-state {"week_of":"2026-11-23","week_target":20,"current":0,"current_as_of":"2026-11-27","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"under 40% of the week's target two weeks running (0% now)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 20 this week, on the way to 30 by 30 November 2026. Everything else pauses unless it moves the number.

- the week model carries a week_schedule card (contract 1.40.0, apps/control-plane/api/board/_weekSchedule.ts), built and tested, switched off by default (config/week-schedule.json enabled false): every made, approved post line for Growth's kept and trial channels with its channel, New York time and offset, caption sha256, files and Growth's link field, the Saturday Note built from Brain Food's format 2 question, the payload_sha256 his one press (picks/week-schedule, kind schedule_week) binds through the board press route, the supply count per kept channel and the edition-sent gate. Nothing posts from it. (2026-12-08)
- the Publish prompt no longer contradicts Growth's route (Buffer plan of 8 Dec 2026, B1, B2 and M1), built and tested. A channel the week's schedule card carries the post on is Growth's release's and the prompt says not to call Buffer for it (none while that card is off, its default); the rest is a fallback run only from a growth-makeyourmindup checkout; "no links" is now "no link in the caption", with Growth adding the one counted link in its field; and when Growth marks a post cta: keyword, its Instagram or Facebook caption ends on Growth's armed line, word for word. (2026-12-08)
- the week's schedule card (contract 1.40.0, apps/control-plane/api/board/_weekSchedule.ts) is built, reviewed, fixed and committed on claude/trusting-meitner-uhddk1, still switched off (config/week-schedule.json enabled false). After an independent review it takes only lines whose manifest passed QA, says one waiting post in the singular, names only channels quiet for a day or more, and the press route refuses every write to picks/week-schedule while off, Not this week included (409 schedule_off). Its lines are the week's day pieces with a manifest; off-day board items are not in the set yet. Nothing posts from it. Not pushed, not merged, not deployed. (2026-12-08)
- one repeat gate (scripts/repeat_gate.py) now runs before every hand-off of a carousel, cover set, thumbnail set, Video Engine cut, meme and weekly edition; it stops an asset only when a deterministic check fails for a correction traced to Krish's own words, and flags everything else. (2026-12-07)
- scripts/engine.py prints the HTTP status to stderr and the answer alone to stdout, so a Sunday ideas run that saves the idea queue writes valid JSON and its pull request can pass the copy lint. (2026-12-07)
- C:\Users\krish\dev was flattened to dev\<repo> (mirrors GitHub; worktrees in <repo>\.wt, non-repo material in dev\_workspace, tools in dev\_vendor); this repo's live paths, config roots and the tests that pin them now point there. (2026-12-06)
- The standards check-in of 2026-12-05 grouped the new floor standards; config/floor-groups.json holds 119 groups, each new one seeded as a proposal for Krish on the pinned check-in page. (2026-12-05)
- The mandate migration 20270101090200_mandate_beat_reader is applied (Krish's yes, 4 Dec): the THE BEAT clause of follow_the_money, under_the_hood and mind_the_gap names business leaders broadly and no longer bans governance, regulation, security or data breaches; each row still holds one THE BEAT clause and nothing else in the mandates changed. Every migration of the curation mix is now live. docs/NORTH_STAR.md now states the business-leaders reader on his word ("Do both", 4 Dec), with the 26 Nov line kept as history. config/beat.json reader.lines_note still says the North Star quotes the old line; it is left for the next change to an engine file, so the blind proof's freeze does not move for a note. (2026-12-04)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-05). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-05)

## What changed recently

- 2026-12-08 _weekSchedule.ts and its config row, the per-channel post hashes on a draft manifest (_manifest.ts), the edition's question (_edition.ts), the kept and trial channels and the counted link field (_growthPlacement.ts), the press shape (_contracts.ts) and its bind (_handler.ts, 409 schedule_off, schedule_held, schedule_changed), view.schema.json 1.40.0, tests/control-plane/week-schedule.test.ts.
Older lines: `docs/history/2026-12-08-NOW-moved-1.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-08): once Krish rules the weekly press is the go-live for Instagram, YouTube and Substack Notes (Buffer plan of 8 Dec, decision 3) and signs decision 20, flip enabled in config/week-schedule.json in its own pull request, after Growth reports edition_sent_at to the board (until then a switched-on card holds, as missing evidence never passes).
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-07): 8 incident(s), 0 on modes already guarded (repeat rate 0%); 0 proposal(s) on his list; docs/learning/2026-12-07.md.
- North Star check (2026-12-08): holds.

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
