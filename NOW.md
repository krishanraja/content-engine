---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-20
head: 9d0d69e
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

## Where it is right now (as of 2026-12-20)

<!-- north-star-state {"week_of":"2026-11-23","week_target":20,"current":0,"current_as_of":"2026-11-27","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"under 40% of the week's target two weeks running (0% now)"} --> **North Star number: U5, stalled.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 20 this week, on the way to 30 by 30 November 2026. Everything else pauses unless it moves the number.

- Optional receipt input to plan-week supplies private research questions. Live gathering and editorial approvals remain separate. (2026-12-20)
- The standards check-in of 2026-12-20 grouped the new floor standards; config/floor-groups.json holds 130 groups, each new one seeded as a proposal for Krish on the pinned check-in page. (2026-12-20)
- Swept the scheduled jobs for red runs and false greens. Fixed two: signoff-apply's test now starts from empty configs, so his sign-off presses can reach main (stuck since 2 Dec), and weekly-edition's 23:47 UTC and hand runs now fail when the week holds instead of going green with nothing filed (no edition has ever been filed); the earlier 20:17 firing still holds green by design while Friday's piece is not live. Whether a week with no live piece should go red is Krish's design call. Still red, diagnosed only: sunday-ideas (the humour engine rejects most reads, so every meme and short fails its floor), standards-checkin (HTTP 413 on the check-in insert since 8 Dec, suspected payload size), and so the floor/rejections pull request (1124) stays red on ungrouped standards. Bot-opened pull requests (docs steward) get CI runs with no jobs or awaiting approval, so they never merge. (2026-12-19)
- content-engine can make one image from the Library: python scripts/library/make_piece.py <piece> --card social-quote (or social-receipt), filled by the carousel's own rules, with asset kinds sourced-news-card and sourced-news-card-wide (Ruling, Krish, 2026-12-17). The first card, Google Research's Green Light (over 100 cities; up to 30% fewer stops and 10% lower emissions at optimised intersections, 17 Dec 2026), has its facts and live proof crop in docs/plans/2026-12-21-week/sourced-card-green-light/. It was not drawn in the cloud session: the Library's lock check refuses a host whose renderer paints the locked templates differently, and this container's does. Page proofs can now scroll a lazily drawn page first ("scroll": true). (2026-12-17)
- CTRL and Mindmake have their own research shelves ('ctrl' and 'mindmake' in research_shelves), on Krish's yes of 17 Dec 2026. Migration 20270101090600_research_shelves_ctrl_mindmake.sql is applied to production through the Supabase MCP and read back: find_research shelf=ctrl answers, and each shelf holds its first research note from the 17 Dec Instagram inspo review. (2026-12-17)
- The weekly Instagram inspo job is on main and switched on by config/inspo-weekly.json ("enabled": true), on Krish's yes of 17 Dec 2026, after Control Center's pointer-collector migration was applied to production and read back. lookalike.py weekly (.github/workflows/inspo-weekly.yml, Saturdays 09:43 UTC, Python only) builds pointer records of new rows for Control Center and a Signals reading filed as research on the Monday. With it: why-ladder evidence may name its producer and checkWhyLadder counts one producer on two domains as one source, the carousel misread is in config/failures.json with its guard, and the plan-week lookalike reference teaches the gated sheet. GitHub refused a repository-variable write from the session, so the switch is a committed file; the variable INSPO_WEEKLY_ENABLED still works as a second switch. Set "enabled" to false to stop it. (2026-12-17)
- The lookalike step reads the Instagram inspo workbook by its evidence rules: Capture status sets a reliance level and partial rows are held apart, ranking and freshness use Published only, a shortcode date is a separate estimate, the Insights tab joins under analysis, posts about one event share a story id, a real carousel with captured slides is the only card-flow source, Themes URLs are kept whole, Sources are checked for overdue verification, instagram.com is never a primary source, meme candidates skip unreviewed audio, and the sheet route cap is 8 MB. (2026-12-17)
- Weekly planning and Control Centre recognise both post tag formats, publication receipts, counter clicks and accepted forms. Sufficient mature return evidence leads the comparison, with other evidence kept separate. Audience evidence describes the first week in plain language so the morning email accepts the same line as Home and the widget. The weekly gather and Control Centre read first-week GA4 sessions from exact published article URLs, separately from tagged sign-ups. Comparable series results can adjust close choices. Forecasts require a measurable outcome, deadline, independent source and disproof. (2026-12-17)
- Re-read Brain Food's news route live after #1156: no status page and no unjudged move reach the fill (137 moves, 13 top), but an English Oracle page whose feed gave it a French title still passed the hub's English check, which wants three foreign words. A move is now English only when its title carries no foreign word without an English one (lib/radar.ts moveInEnglish); over the week's 137 live moves it drops that one title and no other. (2026-12-17)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-20). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-20)

## What changed recently

- 2026-12-17 The hold was read as waiting on Krish's Approve press; it is upstream: the edition depends on a live piece, and pieces have not been going live.
Older lines: `docs/history/2026-12-17-NOW-moved-5.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-20): Compare a question with an independent primary source before pitching.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-20): 0 incident(s), 0 on modes already guarded (repeat rate n/a); 0 proposal(s) on his list; docs/learning/2026-12-20.md.
- North Star check (2026-12-20): holds.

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
