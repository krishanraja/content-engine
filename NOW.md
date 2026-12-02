---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-02
head: ed70c63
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

## Where it is right now (as of 2026-12-02)

<!-- north-star-state {"week_of":"2026-11-23","week_target":20,"current":0,"current_as_of":"2026-11-27","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"under 40% of the week's target two weeks running (0% now)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 20 this week, on the way to 30 by 30 November 2026. Everything else pauses unless it moves the number.

- Brain Food is format 2 from Saturday 5 Dec (content-engine-edition/2): one question a week runs through the week's live pieces with the week's news as its evidence, then the pieces with their figures, the week in numbers (checked figures plus the week's story counts by industry from gather), and the rest of the news in clusters under questions, 800 to 1,100 words, every claim checked against its primary source. His signed opener goes in when he gives his words (opener.signed), else an unsigned "we" opener and the edition still waits for his press. The board lists every checked claim. The writing rules are .agents/skills/weekly-edition/references/format-2.md. (2026-12-02)
- each daily edition carries a question to sit with for each of the publication's twelve newest Substack pieces (piece_questions, keyed by the piece's address), written once by the hub's judge model, checked by the kill list and the sermon check, and carried forward, so makeyourmindup.ai can put a piece in today's three that ends on a question like the news stories do. (2026-12-02)
- the Edition's image chooser uses a company photo only when the file's description names that company, only for a company the headline or summary names, only for a real organisation on Wikidata (industry, headquarters, listing, owner, chief executive or founder), and a stadium only on a sport story; otherwise the story takes its industry photograph on the site. A Busan film festival story had been shown with a baseball stadium, and a dubbing start-up with its investor's office. (2026-12-02)
- The Sunday ideas run now re-gathers a short hero day by itself: when the gate says Monday, Wednesday or Friday carries too few passing options, one more Claude turn gathers those days again and the gate runs a second time (scripts/post-pack/regather.py, scripts/post-pack/ideas_gate.sh). The week of 14 Dec is still empty on its hero days and Saturday: the fourth run (46858139084) hit Control Center's daily humour cap and found one passing option per hero day. (2026-12-02)
- The Sunday ideas run now installs the humour engine before it starts, so the humour reads run instead of all coming back unread. Run 46849774543 (week of 14 Dec) failed at the gate on 234 unread reads and on Monday and Wednesday holding one hero option each. (2026-12-02)
- the Sunday ideas run's prompt now says ending its turn ends the run, so every command, read and subagent runs in the foreground; the 2 Dec run ended on "Waiting for the humour reads and the two re-probes to finish." (run-report.md), which is why every humour read came back unread and the gate kept weeks off the board. (2026-12-02)
- golden frames judge craft only, never the look (Ruling, Krish, 2026-12-02): the Critic, the plate brief and config/ve/golden-frames.json say the current brand and the piece's template decide the look, and no golden frame's device, layout or caption build is copied into a cut; Learning `golden-frames-craft-only`. (2026-12-02)
- the Sunday ideas run keeps its Claude step's last message beside the week (docs/plans/<Monday>-week/run-report.md on the run's branch), because four runs since 28 Nov, and the run of 2 Dec for the week of 14 Dec, ended "success" early with no ideas.json and nothing said why. (2026-12-02)
- docs/CADENCE.md no longer says Control Center's "Make it in Claude Code" fires a routine; it sends the same make-piece dispatch, and the routine branch is retired (Ruling, Krish, 2026-12-01). (2026-12-02)
- The Edition's curation is one acceptance score: idea, angle, question and beyond-news scored at once beside the fact gate and averaged, accepted at 6, with the fact gate, any kill and an incomplete panel as the only floors (Ruling, Krish, 2026-12-02). Relevance ranks instead of dropping, the net is 24 a sector and 48 events, six stories are written at once inside a 390 second window, and each run records its stage counts and one decision line per story. The 06:00 run on 2 Dec failed with 23 written, 7 past the fact gate and fewer than 3 past the old serial curation rule. (2026-12-02)
- taste_evidence_source_check now lists engine_amend (supabase/migrations/20261229090000_taste_evidence_engine_amend.sql, applied live), so the taste engine files Krish's rewording of a growth engine's draft as krish_action evidence (Ruling, Krish, 2026-12-02). (2026-12-02)
- The standards check-in of 2026-12-02 grouped the new floor standards; config/floor-groups.json holds 98 groups, each new one seeded as a proposal for Krish on the pinned check-in page. (2026-12-02)
- why-ladder-v5 is approved (Ruling, Krish, 2026-12-01: "approve why-ladder-v5, go"), so `ve match` gives it to every voiceover and no-face video (all 54 such cells of the edge-case matrix); STATUS, RUNBOOK and the ve skill's matching reference say so, Learning `why-ladder-v5-approved`. (2026-12-01)
- The board view carries the whole week's Claude production prompt (`weekPrompt` in `apps/control-plane/api/board/_weekModel.ts`, view contract 1.37.0, `model.week_prompt`): every item's own Claude production prompt, word for word and in the order it is due, with each PromptAction listed beside it and what is not a session's (his presses, Growth's posting) named apart. Held by `tests/control-plane/board-week-prompt.test.ts`. The UX-feedback email prompt is unchanged. (2026-12-01)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", last moved 2026-11-18). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-11-19)

## What changed recently

- 2026-12-01 The daily Edition was unblocked: no edition had been stored since 27 Nov because every 06:00 run failed with insufficient_verified_stories, the fact gate dropping most items on their interpretive why line. The why line may now interpret, an edition publishes with three stories, a curation judge replaced the draft panel on sector stories, and the Saturday email is Brain Food (Ruling, Krish, 2026-12-01; `ee45502c`).
Older lines: `docs/history/2026-12-02-NOW-moved-3.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-02): Friday's 15:17 New York run drafts the first format 2 edition; read its preview on the Saturday card before Approve for send.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-11-30): 21 incident(s), 0 on modes already guarded (repeat rate 0%); 0 proposal(s) on his list; docs/learning/2026-11-30.md.
- North Star check (2026-12-02): holds.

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
