---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-31
head: d7a5f2c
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

## Where it is right now (as of 2026-12-31)

<!-- north-star-state {"week_of":"2027-01-04","week_target":4,"current":0,"current_as_of":"2026-12-28","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"no movement in 14 days (0% of this week's target)"} --> **North Star number: U5, needs a new plan.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 4 this week, 4 to go, on the way to 30 by 1 March 2027. This number needs a new plan. The next step that moves it goes first, every time, and other building carries on.

- The fact check now accepts a true figure in a few other whole forms, so "5 billion euros" carries €5bn, "forty people" carries 40 people, "5-8%" carries 5% to 8% and 1,500 million carries 1.5 billion. Anything unclear is still refused, an amount written only as "pounds" included, because it may be a weight. A reviewer attacked two earlier versions and found 196 wrong figures that got through; two of those still do, both unclear wording. In a set of 19 invented right stories, 17 are accepted, up from 10. How many real stories this returns is not known yet. (2026-12-31)
- The standards check-in of 2026-12-31 grouped the new floor standards; config/floor-groups.json holds 66 groups. A new group is filed as a proposal for Krish only when no proposal for the same group still waits on his answer; otherwise its standards are recorded on that group's draft. (2026-12-31)
- Every recording the engine places on its piece from now on also gets its words and an Edit by words page (`recording_match.py --editor`), and the board view carries it as `word_edits` (contract 1.43.0). Control Centre draws the button. What Krish saves there rides in the piece's production prompt as final. Not yet tried on a real recording. (2026-12-31)
- Two tools are added after recording. The transcript editor is a page Krish opens in his browser to strike words from a recording; the existing cutter then makes the cut, only in clean gaps. The Shorts finder shortlists the stretches of a long cut that could stand alone, and the picked one feeds the video engine or the snackable cutter. Tested on a made recording and on real word timings from November; no real recording has been cut and no Short published with either yet. (2026-12-30)
- The planner and drafting brief preserve the original Future date on a delayed transfer. The idea date still controls admission to the weekly pool. Existing records without a separate timestamp keep their original behaviour. (2026-12-30)
- the view of Krish's instructions in force showed what each instruction was about with nothing to say where that subject came from. The taste engine's judge can now name a subject from context recovered later, and files it as a guess, so a maker could have read the engine's guess as his. The view gains one column, `about_origin` (migration `20270102090200_in_force_subject_origin.sql`, the last column, so older readers read what they read before). `GET /api/repeat-gate` serves it with `about_is_guess`, which is true for every subject that did not come from the reporting session, the source or the conversation he said it in, and `python3 scripts/floor.py --format <maker>` prints such a subject as "probably about ... (the engine's guess, not his words)". A view from before the migration is still read, without the column, and every subject is then shown as a guess. Checked on invented data: the route's tests and the floor's tests pass. His exact words are unchanged by this. (2026-12-30)
- Five changes for the taste engine upgrade are on the branch claude/gallant-rubin-yylssd, and none of them is live in the database yet. Two migration files are added and not applied: taste_judgements with the views taste_in_force and taste_judgement_health, and a second one that lets a proposal be marked superseded with no name on it. The standards check-in now files a group question once: while a proposal for the same group waits on Krish's answer, later standards are recorded on that group's draft in config/floor-groups.json and nothing new is filed. scripts/fold_duplicate_proposals.py keeps the newest of the open taste proposals that ask the same question and marks the older ones superseded, never as his decision; it has only been tested on invented rows, and the same rule run read-only in SQL on 30 December counted 251 open, 45 distinct questions and 206 older copies. The floor and the repeat gate print his in-force instructions for a maker from GET /api/repeat-gate, and say plainly when they could not be read. The repeat gate reads the finish of every carousel picture (type cut off, one word alone on a last line, type outside the safe box) and records it as flags that never stop an asset. This moves no published asset by itself; it serves the part of the North Star that has Krish spend under an hour a week deciding, by asking each question once. (2026-12-30)
- Routed conditional reporting questions through weekly planning and private draft context. (2026-12-30)
- The planner source comments document the primary counts read, the limited proxy fallback and separate evidence checks. (2026-12-30)
- The weekly planning guide now connects Observatory counts, questions, revisions and treatments to the existing source checks for all twelve formats. (2026-12-30)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-20). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-20)

## What changed recently

- 2026-12-31 apps/control-plane/api/_figures.ts, tests/control-plane/figure-forms.test.ts
- 2026-12-31 Edit by words reaches the board: Krish asked to "add the Edit by words button to Control Centre". Only an edit saved from the board under his sign-in counts, since a session can write any name (PR #1308).
Older lines: `docs/history/2026-12-31-NOW-moved-2.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-31): After the next daily edition, compare the share of stories refused as fact_failed with the days before, and read the largest cause that is left.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-27): 0 incident(s), 0 on modes already guarded (repeat rate n/a); 0 proposal(s) on his list; docs/learning/2026-12-27.md.
- North Star check (2026-12-31): holds.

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
