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

- Krish picked the envelope cutaway ("envelope, dip through dark, remove the band, go"). A cutaway now dips through dark: his face goes to ink, the plate rises out of it, and back the same way (`kit/cutaway.tsx` cutawayEase). A close anchor draws his take from the top of the frame with no ink band; its captions go under his chin and it holds no devices over him (`kit/staging.ts` CLOSE_ANCHOR_TOP 0, `velib/keepout.py` close_caption_placement). Learning `dip-through-dark-and-no-band`. The whistler look left the lab. Both renders were checked frame by frame and sent to him. (2026-12-01)
- a cutaway now holds its whole phrase for 2 to 3.5 s (lock-up up to 8 words: the lead light, the key words heavy, the words after them light and smaller) and eases in over 8 frames and back to his face over 10, a dissolve with a slight push (`config/ve/shot-grammar.json` cutaway, `kit/cutaway.tsx` cutawayEase, `velib/compile.py` cutaway_props; Learning `cutaway-holds-and-eases`). The two metaphor cutaways on the wide take were re-rendered on "forwarding AI work that you haven't read" and sent to Krish. (2026-12-01)
- POST /api/alert-check (engine key) sends Krish one fixed test email through the alert path and returns how it went (inbox, send or draft), so the inbox fix can be proved without a real feedback recording. (2026-12-01)
- depth-split now sets a caption page as one lock-up, its halves `max_line_gap_px` apart above his hair, or the whole page in front under his chin (`velib/depth_captions.py` lockup_above, `config/ve/depth-captions.json`; Learning `sentence-stays-together`). A cutaway may stand on a full-frame generated `scene_plate` with its lock-up on the plate's dark top third (`kit/cutaway.tsx`); lab cutaways carry their generated asset record and may name a plate look (`velib/lab.py`). Two tactile-metaphor cutaways rendered on the wide take ("forwarding AI work": the envelope passed along, the whistler), from Higgsfield seedance_2_5 image to video of the approved stills, and sent to Krish with depth-split on the close and wide takes. (2026-12-01)
- content-engine's alerts to Krish (the UX feedback recording email) are filed straight into his Inbox with gmail.insert, as Control Center's are; send and then a draft stay as the fallback. An inbox delivery is recorded as send, the value ux_feedback_recordings.emailed_via allows. (2026-12-01)
- Step 1 of the 1 Dec roadmap is built and the retry slate is rendered in `.cache/ve/lab/looks` (reel `lab-reel.mp4`). Outfit (OFL) is the caption face in the brand kit (`assets/fonts/makeyourmindup/Outfit-Variable.ttf`, `config/ve/fonts.json`, `config/ve/brand-tokens.json` type_roles.caption, `house/fonts.css` as MYMU Outfit; Ruling, Krish, 2026-12-01: captions in Outfit). New: the `outfit-quiet` caption theme (two or three lower-case words under his chin, key word Outfit Black slanted 10 degrees, no box); colour by the ground (`velib/caption_tone.py`, `config/ve/caption-tone.json`: ink on pale, cream on dark or busy, measured from his take's pixels and the staging's ink); one family a frame (`style.layout.one_typeface`, `props.oneFace`, `config/caption-themes.json _families`; depth-dek and depth-chip refused under it); depth-split rebuilt in Outfit with the clear-space-first placement, the 20% per-word rule and the key word and numbers never behind him (`config/ve/depth-captions.json`); the `cutaway` shot (contracts, compile, `kit/cutaway.tsx`, shot grammar 1 to 3 s); lab `motion` and `cutaway` blocks with one device each. The walk take refuses outfit-quiet by the face keep-out (his face box over each beat covers every caption band), not loosened. Then, on Krish's notes of the same day: a bank of plate looks (`config/ve/plate-looks.json`, `style.plates.look`, stamped into every plate brief by `velib/brief.py`; `tactile-metaphor` beside the default `hand-and-phone`, and the order a beat's tool is tried in), and class and minimalism rules in `ve lint` (`config/ve/harmony.json`, `velib/harmony.py`: no loud caption style on heavy pictures, one heavy picture a beat; binds from 2 Dec 2026). Every slate caption measures at least 4.5:1 against the pixels round its letters on frames 0, 75 and 149 (lowest 5.3:1, close take, "for" over his raised hand). (2026-12-01)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", last moved 2026-11-18). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-11-19)

## What changed recently

- 2026-12-01 apps/renderer (house/geometry.ts, house/fonts.css, house/metrics.ts, house/components.tsx, engine/FormatMaster.tsx, BrandFrame.tsx, props.ts, captions/names.ts, captions/kit.ts, captions/styles/outfit-quiet.tsx, captions/depth/draw.tsx and split.tsx, kit/cutaway.tsx, stills/plan.ts, depth/DepthLayer.tsx, kit/canvasGround.tsx, devices/typing_bubble), packages/contracts production-spec.ts, scripts/velib (compile.py, caption_tone.py, depth_captions.py, keepout.py, grammar.py, lab.py, proof.py, fonts.py), config (caption-themes.json, ve/lab.json, ve/depth-captions.json, ve/caption-tone.json, ve/shot-grammar.json, ve/fonts.json, ve/brand-tokens.json, ve/style-samples.json, ve/caption-steady.json), docs (ve/INGREDIENTS.md, GLOSSARY.md, CAPABILITIES.md, PUBLISH_BOARDS.md, AGENTS.md count), tests.
Older lines: `docs/history/2026-12-01-NOW-moved-2.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-01): roadmap Steps 2 to 4 (one video-type key, recipe fits, ve match reading harmony.json and the plate looks' beat_tools order).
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
