---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-01
head: 98dff7c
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

## Where it is right now (as of 2026-12-01)

<!-- north-star-state {"week_of":"2026-11-23","week_target":20,"current":0,"current_as_of":"2026-11-27","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"under 40% of the week's target two weeks running (0% now)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 20 this week, on the way to 30 by 30 November 2026. Everything else pauses unless it moves the number.

- The UX feedback recording email now uses the fleet's one email format: the subject says what is ready ("Ready: <venture> feedback recording, <name> (<n> stills)"), the first line says what was read and the one thing to do with it (paste the prompt into Claude Code), the links sit one to a line with plain labels, and the prompt between the copy markers is unchanged. The test holds the subject and first line free of internal words. The alert email in `_alert.ts` still sends from Krish to himself and so lands in Sent: this repository has no inbox-insert helper, and adding one needs a new Gmail scope, so it was left. (2026-12-01)
- The four faults the close-up lab frames showed are worked: a depth caption's lines are a second keep-out for the devices (moved within the region, or the beat refused naming the line), the behind line follows its ground (ink with a mint offset on his wall, cream over the ink band or a canvas), the close anchor is lowered 430 px so his chin clears the platforms' bottom band (y 1320), and depth-chip's cream chip is traced to v5's series channel colour (cream by the v5 rule; a coloured chip waits on Krish). (2026-11-29)
- The final slate of 5-second look mocks is rendered on his takes: his wider 29 Nov take is a lab piece (`docs/ve/lab/pieces/looks-wide-2026-11-29/ve`, pinned as `wide-1129`, window on "Number two, forwarding AI work that you haven't read because your name's on it now."), the lab gained `devices: false`, `world` and per-item `takes` plus a take's `ground_word`, and the close take's proof beat carries one device at a time. A depth caption's behind line on a dark ground no longer takes a cream offset under cream type (v5's channel is cream), which had notched every letter; it is mint there. close_face_share stays 0.2 (close median 0.279, wide median 0.116). His walk-and-talk landed at 20:28 and is a lab piece too (`walk-1129`), but both its looks are refused: his face fills the selfie frame, so no house caption band and no depth front line clears it. (2026-11-29)
- the North Star now names what it serves above it (the Serves line Krish approved on 2026-11-29), so the auditor's vision check can trace its number to the Ikigai or the priority ladder. (2026-11-29)
- ve frames a close-up take close: on a 9:16 canvas, stage or anchor cut whose face is over 0.2 of the take's height (measured from his face track, or style.layout.framing), his cut-out is smaller and lower with its edges feathered by a mask (no blur, no rim), the anchor is lowered with its wall fading into the ink and him drawn whole over it, the devices sit above his head and a band caption moves to the upper band. The face keep-out now covers SPLIT and WINDOW beats, so the legacy SPLIT's caption across his eyes is refused instead of drawn. config/ve/lab.json looks.takes lists his takes and ve lab looks renders every look on each, with one joined manifest and reel. On his 28 Nov close-up 9 of 15 looks render; band, tray, the finish on band, both legacy layouts and depth-dek (a page too long for its line) are refused with their reasons. (2026-11-29)
- ve has a bank of new looks, built but not rated: the canvas staging (his take cut out with an RVM subject matte, run as a separate local tool, over a type wall or an echo grid of his own frames), three depth caption styles that cross his head (depth-split, depth-dek, depth-chip: Anton, Fraunces italic and Archivo only, the chip in the channel colour or mint, the behind line under his matted head and never over his face), and a classy finish (a lift on his take only, a soft vignette, a cream glow on the serif hero; no blur, no rim). Each comes only from a recipe Krish rates (canvas-type-wall, canvas-echo, depth-captions-v2 with finish-classy) or a piece's one named experiment; ve lint refuses canvas and the finish on any other recipe. The lab renders a 5-second mock of each look from his newest take (python3 scripts/ve.py lab looks): on the 28 Nov take, a tight close-up, 4 of 15 render (pillar, canvas type wall 16:9, legacy split and window) and 11 are refused by the face keep-out; legacy SPLIT draws the house caption over his eyes because the keep-out skips SPLIT and WINDOW beats. (2026-11-29)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", last moved 2026-11-18). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-11-19)

## What changed recently

- 2026-11-30 The rejection floor (`config/rejection-floor.json`, read with `python3 scripts/floor.py --format <maker>`) is now written only by the Rejections engine in krishanraja/taste-engine, not inspirationhouse, as the file's own `_about` says (PR #1047, `bfe606a9`); `docs/SYSTEM_MAP.md` and `docs/production/COVER-STANDARD.md` follow it.
- 2026-11-29 ve's new looks met his real takes in the lab and the lab frames showed four faults, now worked: devices landed on a depth caption's lines, the behind line kept one colour on every ground (a cream offset under cream type notched every letter on a dark ground; it is mint there), and his chin sat in the platforms' bottom band until the close anchor moved 430 px. His walk-and-talk take still refuses both its looks, because his face fills the selfie frame (PR #1045, `b42397c3`).
Older lines: `docs/history/2026-11-29-NOW-moved-3.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-01): Krish reads the next feedback recording email in his inbox and says whether the first line is enough to act on.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-11-30): 21 incident(s), 0 on modes already guarded (repeat rate 0%); 0 proposal(s) on his list; docs/learning/2026-11-30.md.
- North Star check (2026-12-01): holds.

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
