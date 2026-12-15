---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-15
head: 7f588e3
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

## Where it is right now (as of 2026-12-15)

<!-- north-star-state {"week_of":"2026-11-23","week_target":20,"current":0,"current_as_of":"2026-11-27","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"under 40% of the week's target two weeks running (0% now)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 20 this week, on the way to 30 by 30 November 2026. Everything else pauses unless it moves the number.

- The AEO context now serves each venture's AI crawler counts from the last 28 days as search_signals.ai_crawlers, read from Control Center's crawler visits table on the shared database and left out when unknown. It also lists off_site_routes, and the packet schema copy matches AEO-Engine's, so kits whose off-site places carry url, route and why are accepted. (2026-12-15)
- CTRL (krishanraja/ctrl) is on the Codex lane: home computers build cards queued in its codex/queue and push each as a codex/<id> branch. CTRL is private, so the home computers' git login must reach it. (2026-12-10)
- The Edition on makeyourmindup.ai now draws its news 60% from the United States, 25% from the United Kingdom and 15% from Australia, and nothing from anywhere else (Ruling, Krish, 2026-12-11). Each industry's and trend lane's Google News search runs in each market's own edition (it was one British search, which let in any English-language outlet anywhere), each trade carries its home market, five Australian trades joined (The Music Network, IF Magazine, Mumbrella, Mediaweek, ArtsHub), and one pure rule, `placeOf` in `apps/control-plane/lib/hub/regions.ts`, places every story by the places it names and its outlet. A story placed elsewhere is turned away at the feed gate, after writing, in carrying forward and in the week's cards; the shortlist and the writer's order follow the shares. Measured on the live feeds on 11 Dec 2026: 144 shortlisted events, 86 American, 37 British, 21 Australian; today's live edition re-placed turns away exactly the Chinese animated feature, the Italian voice clone, and the hellokpop and Vietnam.vn cards. (2026-12-11)
- The Codex lane no longer reads a failed WSL run as an empty queue: when the clone inside WSL cannot fast-forward or list the ventures' cards, the pass names the cause with the realign and keeps one board item, codex-lane-blocked, open, marked cleared once the queues read again; the session that realigns the clone closes it. On LORIMER that clone (~/dev/content-engine) has not fast-forwarded since main's history was rewritten on 20 Nov, so no venture card has built since. (2026-12-10)
- his own TikTok captions are checked on Control Center's tiktok channel (voice_gate.py, the engine's /api/voice/check route and its VoiceChannel), no longer as Instagram; the captions writer's brief now tells the session to read krish-voice and his approved taste live before writing words for his own accounts, and to stop if either read fails. (2026-12-10)
- Brain Food has never been drafted: both Friday runs on 28 Nov and 5 Dec stopped in seconds because claude-code-action refuses a schedule started by github-actions[bot]. weekly-edition.yml now allows that one bot, as engine-learning-weekly.yml does. A read-only gather for the week of 7 Dec found no piece picked or live on Monday, Wednesday or Friday, so the edition holds by its own rule (send_holds) unless Krish rules otherwise. makeyourmindup's publication.json read "unknown" because Substack's archive refuses limit=50; fixed there on its own branch. (2026-12-09)
- the Brain Food Save link is built and tested behind a switch that is off (makeyourmindup Build 4 of the plan approved on 8 Dec 2026), merged to main in PR #1128 and not live. config/weekly-edition.json save_links holds it off with approved_by null; while off, edition.py check refuses any draft carrying a save_url, so the edition is exactly as it was. Once Krish approves the format change and on is set with his words, gather gives each live piece (piece:<piece_id>) and each news candidate (story:<the first daily edition that ran it>/<its hub id>) a save_url, check requires one on every piece and news item and holds it to https://www.makeyourmindup.ai/?save=<id>&from=bf&src=edition-<Saturday>, and the preview shows a "Save" link beside each. (2026-12-09)
- the bio route to the week's question card is built and tested behind a switch that is off (makeyourmindup Build 5 of the plan approved on 8 Dec 2026), merged to main in PR #1128 and not live. config/subscribe-links.json bio_route holds each bio link, https://www.makeyourmindup.ai/q?from=<ig|yt|fb|tt|li>, and X's with no from, with on false and approved_by null; Threads gets none. While off nothing reads it and every bio stays as it is. tests/subscribe_links_test.py holds the links to the cover's social from set and to counted_route's from where both name a channel. (2026-12-09)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-05). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-05)

## What changed recently

- 2026-12-10 CTRL joined the Codex lane so Codex builds the reader's Brain screen and Claude checks each result (Ruling, Krish, 2026-12-10).
- 2026-12-10 codex_lane.py raises LaneBlocked instead of returning no card, names a failed fast-forward, and posts codex-lane-blocked, marked cleared (never closed by the lane) once the queues read again; a recurrence and its guard on home-copies-stale-after-history-rewrite; one line in docs/ve/RUNBOOK.md.
Older lines: `docs/history/2026-12-11-NOW-moved-1.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-15): Once Control Center's crawler visits migration is applied and the sites post visits, read one context response and confirm ai_crawlers appears for a venture with counted fetches.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-14): 7 incident(s), 0 on modes already guarded (repeat rate 0%); 0 proposal(s) on his list; docs/learning/2026-12-14.md.
- North Star check (2026-12-15): holds.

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
