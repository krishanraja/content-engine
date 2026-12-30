# Make Your Mind Up content engine

The [North Star](docs/NORTH_STAR.md) is **30 qualifying published assets a week by 1 March 2027**.
The checkpoint is 15 by 1 February. Each essay, Short or carousel must pass the required 10/10 judges.
Krish should spend under an hour a week deciding. Count actual delivery receipts. See [NOW.md](NOW.md)
for the latest reading and [the dated evidence](docs/STATE.md) for its context.

**The only live board is Control Center's Content tab.** Run
`python3 scripts/post-pack/live_board.py <Monday> [day]` to find it.
[The board contract](docs/PUBLISH_BOARDS.md) explains the records the board reads. The former
content.krishraja.com/board pages redirect there. Earlier board instructions are historical.

**Correcting an article or recovering files?** Start with [Review a correction and recover a pack](docs/CHECKED_PACKS.md).
It includes a private rehearsal with no account, a comparison of the edited words and the commands
to recover the previous verified version. Keep the current files until the replacement verifies.
For longer edits, [jump to a changed amount or date](docs/CHECKED_PACKS.md#read-a-long-correction)
and check its sentence in each version.

**Checking the artwork?** [Inspect the artwork](docs/CHECKED_PACKS.md#inspect-the-artwork) to
see what a feed crops, where captions can hide the image and who can clear a held carousel.

The engine behind Krish Raja's media business: makeyourmindup, his
publication (hosted on Substack, with its cover page at makeyourmindup.ai), and
every asset made from it (the article, both cuts, thumbnails, covers, carousels, memes, Notes and
off-day posts, with their captions; growth-makeyourmindup posts them, Ruling, Krish, 2026-11-26). It finds what is worth saying, judges
it, routes it to the right subchannel, drafts it in Krish's voice to that
subchannel's mandate, cuts it for each channel and produces the media, and it
learns from every decision Krish makes along the way. Krish makes every
decision that matters; nothing publishes itself.

In Krish's AI second brain this repository is an engine, working under the brain that is ai-harness. It
researches four or more options a day for the week, blind-judges them, interviews him one question at a time for
the deeper story, then makes every asset, so his instinct becomes finished work without him being the production
crew. Of the brain's three jobs it serves sparking him into life (the Sunday ideas and the directed shoots).

It is a makeyourmindup product, not a Mindmake one (Ruling, Krish, 2026-10-28:
"content-engine, which is not a mindmake product, it's a makeyourmindup
product"; "Content-engine produces content for makeyourmindup.ai, which is
hosted at makeyourmindup repo"). Package, environment and credential names keep
their `mindmake` spelling, because renaming them would break the machines that
read them.

The weekly ideas board records what Krish chooses. Content Engine makes the assets.
[Growth](docs/GROWTH-HANDOFF.md) handles distribution and reports each delivery.
A manual post can be recorded separately on the live board.

## Read this first

| You are about to... | Read |
|---|---|
| do anything at all in this repository | `docs/NORTH_STAR.md`, then `AGENTS.md` |
| pick up the work where the last session left it, in any tool (Claude Code, Codex) | `WORKBENCH.md` |
| compare an edit, check the package or restore a previous version | [Checked packs](docs/CHECKED_PACKS.md), then [post-pack](scripts/post-pack/README.md) |
| work on ideas, judging, drafting, rewriting, channel copy or the ledger | `docs/CONTENT_ENGINE.md` |
| find the full wording of a rule that `AGENTS.md` gives in short | `docs/AGENTS-REFERENCE.md` |
| work on the daily news hub | `docs/HUB-PIPELINE.md` |
| use AI Observatory evidence to plan any content format | [From news to a weekly choice](docs/HUB-PIPELINE.md#from-news-to-a-weekly-choice) |
| work on video | `docs/ve/ENGINE.md`, then `docs/ve/RUNBOOK.md` (quick-edit is the fallback until ve passes Phase 3); `docs/ve/STATUS.md` says what ve can and cannot do today, `docs/ve/WORLD_CLASS.md` how to bring a short up to its references |
| review a piece's production plan, or change how one is made | `docs/production/PRODUCTION_PLAN.md` |
| check a video or carousel against the production contract, or a picture that has to be understood in three seconds | `docs/MEDIA_STANDARD.md`, `docs/VISUAL_CLARITY.md` |
| record so he looks at the viewer, or correct his eye line | `docs/ve/EYE_CONTACT.md` |
| choose which graphic a video beat should use, or time one to a spoken word | `docs/ve/DEVICES.md` |
| add an effect by rule, or run the weekly device sprint | `docs/ve/TREATMENTS.md`, `docs/ve/SPRINT.md` |
| work on the Studio runner or renderer | `docs/STUDIO.md`, then `docs/ENGINE_SESSION.md` |
| understand how the pieces fit, or who owns what | `docs/SYSTEM_MAP.md` |
| design how a piece looks, sounds or moves, on any surface | `docs/production/THE_BAR.md`, the brand tokens (`config/ve/brand-tokens.json`), the signed motion standard (`docs/ve/MOTION_STANDARD.md`) and the style bank (the `motion` layer of `config/style-references.json`); each piece renders from the direction Krish signs (`docs/CREATIVE_DIRECTION.md`) |
| make a piece's web page, the copy that pastes into Substack and its cover image, or check that its artwork can be read on a phone | `scripts/pages/README.md` |
| find the YouTube banner, the profile pictures, the Facebook cover, the X header, the Substack art or each profile's bio and description | Drive, `1 Brand kit (permanent) > Channel art` (built by krishanraja/makeyourmindup `scripts/brand-kit-v5/build.py`; `scripts/channel-kit/` is retired and refuses to run) |
| see what each social profile carries (YouTube, Instagram, Facebook, Krish's TikTok and X) and what is left on them | `docs/AMPLIFICATION.md`, "The profiles every link lands on" |
| put a post's assets, the brand kit or the channel art into Krish's asset library on Drive | `scripts/post-pack/README.md` |
| use or change any name (a subchannel, a series, a state) | `docs/GLOSSARY.md` |
| put anything in Google Drive, or move, rename or tidy a Drive folder | `docs/DRIVE.md` |
| write a one-off script for the main channel, outside the three subchannels | `docs/one-offs/README.md` |
| use an outside tool on a post, or record what one added | `docs/TOOL_BANK.md` |
| reach a service (which are live, their secret names, what to rotate) | `docs/INTEGRATIONS.md` |
| see every plausible way a tool could make the content far better | `docs/ENGINE_100X.md` |
| run the week: record the whole week on Sunday and go live the Monday after; the Sunday ideas board, the interview, the Monday final board; the standing answers (two cuts, the channels) | `docs/CADENCE.md` |
| see what a finished post needs on each channel (Growth-MakeYourMindUp posts it; read `docs/GROWTH-HANDOFF.md` first) | `docs/AMPLIFICATION.md` |
| read a free public signal: news velocity, Hacker News, SEC filings | `scripts/signals/README.md` |
| build a piece as a why-ladder, the signature format (no calls, odds or scores since 24 Nov 2026) | `docs/FIVE-WHYS.md` |
| treat Spotify as a channel: the show, the audio editions, the sizes | `docs/SPOTIFY.md` |
| learn from the videos Krish likes, or apply a style recipe to a piece | `docs/STYLE_REFERENCES.md`; the study of one voiceover he sent is `docs/REFERENCE_VOICEOVER_JESSERURKA.md` |
| read the material Krish supplied or had tested | `docs/production/one-shot-episode-corpus.md` (long episodes), `docs/production/SOCIAL-BEST-PRACTICES-2026.md` (platform sizes and safe areas, checked 12 November 2026), `docs/production/HYPERFRAMES.md` (an optional film backend, off by default) |
| design or prove a new video look, use a lab style (The Ladder, The Living Screen and three more) or a move | `lab/styles/README.md`, `lab/moves/README.md`; how a look reaches ve: `lab/styles/README.md`, "From the lab to ve" |
| pick a piece's caption style, transitions, camera or energy, or check what the tall frame may hold (safe zones, no wordmark over content) | `docs/ve/INGREDIENTS.md` (all 32 caption styles, the canvas staging and the depth captions); `docs/ve/MOTION_STANDARD.md`, Channels |
| feed, report to or file on the week's publish board (the one live board, in Control Centre's Content tab) | `docs/PUBLISH_BOARDS.md` |
| make or check any intro, outro, icon, wordmark, sting or end card | `docs/production/BRAND_PALETTE.md` (the rules are `config/brand-palette.json` only) |
| make or check a cover or thumbnail | `docs/production/COVER-STANDARD.md`; a recorded piece's thumbnails: `.agents/skills/thumbnail-designer/SKILL.md` |
| read the carousel standard, or make a carousel, meme or Notes image (content-engine makes them in a Claude session from the v5 Library, `config/asset-routes.json`; Growth posts them) | `docs/CAROUSEL-STANDARD.md`, "How a carousel is made"; for a meme, `docs/MEME-STANDARD.md` |
| run anything that costs tokens or money | `docs/COST_GUARDS.md` |
| consult divergence-engine at will (a piece's angle, an off-day idea, a shoot's wildest version, a familiar title, what published) | `docs/DIVERGENT.md` |
| refresh the weekly standards check-in | `docs/STANDARDS-CHECKIN.md` |
| raise the quality of one part, or see its bar, check, judge and last result | `docs/QUALITY_MANUAL.md` |
| see how failures are recorded and how the weekly loop strengthens the guard on a repeat | `docs/learning/README.md` |
| see what every capability is for and whether it works | `docs/CAPABILITIES.md` (rendered from `config/capabilities.json`) |
| see every failure Krish has raised and the guard that now stops it | `python3 scripts/check_failures.py` (`config/failures.json`) |
| know what works, what is broken and what waits on Krish | `docs/STATE.md` |
| find a file, an exported function or type, a route or a Studio station without opening files | `docs/REPO_MAP.md` (generated by `npm run repo-map`; search it, never read it whole) |

The asset library is Krish's instruction of 2026-10-06 ("I want every single
asset in there, permanent and for individual posts, categorized properly,
clear what to use them for, and every new post gets its own new folder with
all assets including the article HTML I can copy paste, video scripts, etc
etc"). It overrides the architecture doc's rule 0a.5, that agents never write
into his Drive, for that one folder only, and his own always-on machine does
the writing.

## The objective

Krish, 2026-09-24: "train each part of the content ideation, curation,
iteration, channel selection & copywriting > postproduction so the engine can
know how to assist me 10/10 at every step, and also learn from every live run
too... act like a world class creator production team for me and build the
engine that will build the media business with me". The full statement, what
it means for every stage and the rules that keep the learning honest are in
`docs/NORTH_STAR.md`.

## One repository, two halves

| Half | Where | What it does |
|---|---|---|
| **The content engine** | `apps/control-plane/`, deployed as the Vercel project `content-engine` | collects and researches ideas, judges them with a blind panel, routes them to a subchannel, drafts and rewrites to the mandate, runs the final checks, cuts channel copy, builds production briefs, and keeps the ledger the engine learns from |
| **Production** | `scripts/ve.py` (ve, the video engine), `scripts/quick-edit/` (the fallback), `apps/renderer/`; the Studio in `packages/` and `apps/runner/` | makes both cuts of each piece from Krish's takes, with their thumbnails and covers, and every other asset (carousels, memes, Notes and each channel's captions, stills only from the v5 Library, `config/asset-routes.json`), and hands them to Growth to post in the piece manifest (Ruling, Krish, 2026-11-26; `docs/GROWTH-HANDOFF.md`); the Studio's hash-gated stations on his Windows machine are a separate route that is not how videos are made today |

Control Center (`krishanraja/control-center`) is where Krish works; it reaches
the engine through rewrites and reads the shared Supabase database directly.
This repository's one user interface is the weekly publish board's view
(`GET /api/board/<Monday>/view`), which Control Centre's Content tab draws as the
live board, where Krish presses; the old pages at content.krishraja.com/board are
retired and redirect to it (Ruling, Krish, 2026-11-13; `docs/PUBLISH_BOARDS.md`).

## The publication

Three subchannels, each with a mandate stored in the database
(`venture_formats.mandate`) and read live by every writer and checker:

- **follow.the.money**: where the money moves, and who ends up better or worse off.
- **mind.the.gap**: the pattern across several threads, and what it means is coming.
- **under.the.hood**: what actually goes together in a shipped thing, and why it worked.

The Money of AI and Built with AI are retired as subchannels (2026-09-17) and
survive as aliases, and as two retired Studio series ids that stay valid only
for records made under them (`packages/contracts/src/series.ts`). Read
`docs/GLOSSARY.md` before renaming anything.

## Rules that are never negotiable

1. Nothing publishes itself.
2. Only Krish's decisions are taste. An agent's own actions are recorded as
   observations; it relays his decisions only when he made them in words.
3. Every durable taste rule needs his explicit approval.
4. Secrets never enter Git, documents, logs or chat.
5. The mandate is read live from the database and never copied.

The full rules for agents are in `AGENTS.md`.

## Checks

```bash
npm ci
npm run verify:quick            # before a push and in CI: every guard, the related tests, the publishing-safety tests
npm run verify                  # after merge (full-verify.yml): everything below, plus the skill, station, renderer, copy, secret, board, music-bed and repo-map checks
npm run typecheck               # the packages
npm run typecheck:control-plane # the content engine
npm test                        # vitest across tests/, including tests/control-plane/
npm run check:control-plane     # 28 structural guards for the content engine (skipped on Windows)
```

Run `python3 tests/post_pack_recovery_test.py` for the local correction path.
Use [the archive checks](editions/README.md) for the reader. Browser tests run separately
in the existing full verification workflow. The CI media jobs verify the pinned FFmpeg and
FFprobe binaries. [Dated local limitations](docs/STATE.md) include the Library's signed frames.

Studio setup on Windows starts in `docs/STUDIO.md`, "Quick start".

## Documents, in order of authority

Live state (the production deployment and the database) outranks every
document; code outranks prose about what the code does.

1. `AGENTS.md`: the rules for any agent working here.
2. `docs/NORTH_STAR.md`: what the whole system is for.
3. `docs/STATE.md` and `NOW.md`: where it is right now.
4. `docs/SYSTEM_MAP.md`: how the parts fit and who owns what.
5. `docs/CONTENT_ENGINE.md`: the content engine, route by route.
6. `docs/production/THE_BAR.md`, `docs/production/BRAND_PALETTE.md` and
   `docs/ve/MOTION_STANDARD.md`: how every piece looks, sounds and moves.
7. `docs/ve/ENGINE.md`: the video engine, and `docs/STUDIO.md`: the Studio
   and the index of its detailed documents (`docs/ENGINE_SESSION.md`,
   `docs/ARCHITECTURE.md`, `docs/OPERATIONS.md`, `docs/DEPLOYMENT.md` and
   the calibration records).
8. `docs/GLOSSARY.md`: every term and every retired name.
9. `docs/walks/`: live engineering records. They explain why things are as
   they are; they are not instructions.
10. `docs/history/`: superseded documents and the dated log. Never current.
