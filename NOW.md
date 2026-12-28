---
repo: krishanraja/content-engine
product: Make Your Mind Up content engine
as_of: 2026-12-28
head: ba502d5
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

## Where it is right now (as of 2026-12-28)

<!-- north-star-state {"week_of":"2027-01-04","week_target":4,"current":0,"current_as_of":"2026-12-28","current_source":"Control Center content_ideas in the publication's series and content-engine's asset_judgements (0 published, and 0 derived carousels and Shorts content-engine made and Growth posted that passed the 10/10 judges and went live, in the last 7 days)","urgency":5,"urgency_reason":"no movement in 14 days (0% of this week's target)"} --> **North Star number: U5, needs a new plan.** Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges: 0, against 4 this week, 4 to go, on the way to 30 by 1 March 2027. This number needs a new plan. The next step that moves it goes first, every time, and other building carries on.

- A new piece's Substack cover is drawn as the 51 covers that went live on home.makeyourmindup.ai on 28 December 2026 are: 1800 by 1200, two flat sheets with the headline on one and the person of the story, a framed piece of the source or the companies' marks on the other. A piece with no picture now has a YouTube, a tall and a first-slide cover from its companies' marks. Nothing is posted, filed or approved by this change, no limit moved, and a v5 piece draws as before. (2026-12-28)
- The News Bill is the look of every new Make Your Mind Up piece since 28 December 2026 (Ruling, Krish, 2026-12-28: "put everything live"). A piece made or signed before that day stays v5, and v5 is still there by name for a whole piece with `python3 scripts/look.py --piece <piece> --look v5`. Nothing is sent, posted, filed or approved by this change, and no card was answered. (2026-12-28)
- The News Bill look Krish approved from pictures on 25 December is built beside v5, and since 28 December it is the default for new pieces (now-notes/2026-12-28-news-bill-default.md): covers and thumbnails, the piece, good-news and how-to carousels, the quiet caption, the landing card, the Saturday edition's preview, article figures and the private review pages. Until 28 December a piece took it only by name. The covers and slides were redrawn on 26 December because the first builds passed the gates by giving up what the pictures had; the approved compositions are back, every cover of the finished sample passes the 160 px gate, the vertical safe area and Substack's 3:2 crop, and its six-slide carousel passes the layout check with no finding, on limits nobody changed. No News Bill carousel can ship while the carousel hold of 23 December stands: `carousel_make.py` stops at the signed frames in this look too. (2026-12-25)
- One of Krish's two home computers draws both approved video endings exactly, so carousel slides can be drawn there. The lock check answered `match` for both, and the probe said it paints on the graphics path (Windows 11 on an ARM64 processor, Chromium 156.0.8078.4). The slide command still crashed there, because it opened a second browser session while the lock check's own was open; that is fixed, and the normal command then drew five standard slides with sample words. No full carousel from a real story has been made there yet, and the cloud still cannot draw them. (2026-12-28)
- Carousels still cannot be drawn in the cloud, because the two approved video endings come out different there. Git's records point to one of Krish's home computers as the place they were signed. The likeliest cause, not yet proven, is that its graphics card paints the faint grain differently: a graphics path moves the opening picture here by at most 2 levels of 255. The words Krish was given for the check on his computer could not run, because both commands refuse a report saved inside the project folder. The steps in `docs/ve/cards/library/LOCK-MISMATCH-LINUX.md`, "Check a home computer", replace them. (2026-12-28)
- Krish said yes on 28 December to the racing bars with the year moved off the title, so all eight new video graphics may be used in videos. (2026-12-28)
- **ve is the video engine on main; quick-edit stays the fallback until ve passes Phase 3**, at 0 of 3 counted cuts (`docs/ve/STATUS.md`, "Phase 3 count", dated 14 Nov 2026 and still 0 when read back on 2026-12-20). Procedure: `docs/ve/ENGINE.md` and `docs/ve/RUNBOOK.md`; `ve render` refuses a whole cut until he presses Approve proof. (2026-12-20)

## What changed recently

- 2026-12-28 `scripts/covers/bill_sheets.py` and the `sheets-*.html` templates draw it; the News Bill's Substack file is `cover-1800x1200.png`. Every sentence that said no carousel can be made anywhere now says which machine can: one of Krish's home computers draws the two signed endings exactly, and cloud machines still do not. GitHub's browser rounded each letter's width at the size it was drawn, so a headline stopped up to 4 px short of its reported box and main went red; the page and its measuring now turn that rounding off, and no limit moved. `config/ve/harmony.json` weighs the News Bill caption as quiet. `docs/DRIVE.md` names the News Bill brand kit, and rule 03 records Krish's ruling of 26 December on each brand's design system.
- 2026-12-28 `config/look.json` names the default and `scripts/look.py` keeps one look for a whole piece in its `cover-facts.json`, written by the first asset drawn. Every refusal that only v5 can answer (a quiz, meme, simple-advice or explainer carousel, a single card) prints that command with the piece's path, and the hand-off to Growth refuses a piece that holds both looks, but for one pair: a cover with his face, which his plan of 17 November puts on his own accounts and on one arm of the YouTube cover test, is drawn in v5 by the same `make_covers.py` run (`image_led.his_face`) and may stand beside a News Bill piece's own covers. Its template is new and he has not seen it. The Saturday edition's preview is drawn in the look for an edition dated from 28 December, with Monday butter, Wednesday lilac and Friday coral; the unattended Friday job draws the plain preview by name, because a named person must answer the card of the page's headings and nobody is there. The publish board offers and recommends the look's own caption on a new piece and never on a v5 one, and `ve lint` asks a new spec to name its look. The cover, wordmark and typeface rulings on the rejection floor and the three carousel typeface standards name both looks and keep their old words for v5 pieces. The content calendar, the channel kit and the quick-edit fallback stay v5. `docs/ve/cards/library/NEWS-BILL.md` says what is still Krish's: locking the templates, the two signed endings that hold every carousel, covers with his face, the centred inside slides and the mark on ink.
Older lines: `docs/history/2026-12-28-NOW-moved-3.md` (it names every earlier move) and `LOG.md`.


## What is next and what is waiting on Krish

- Next (2026-12-28): The first real piece of the new year is drawn with it, and Krish looks at its Substack cover beside the live ones before it is posted.
- House close (2026-11-26): every whole cut dated from 26 Nov closes on the Library's outro (`docs/production/BRAND_PALETTE.md`, "The series close"); `docs/production/CLOSING.md` describes the 10 Nov statement card that cuts dated before 26 Nov keep. He hears the first cut with the outro at full size.
- Krish declined required status checks on `main` (2026-10-25: "No merge checks."): `auto-merge.yml` merges every PR on green CI; no hand merges (2026-11-03).
- Failure loop (2026-12-27): 0 incident(s), 0 on modes already guarded (repeat rate n/a); 0 proposal(s) on his list; docs/learning/2026-12-27.md.
- North Star check (2026-12-28): holds.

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
