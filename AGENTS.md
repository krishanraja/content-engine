# AGENTS.md

**Every session here moves one number:** finished assets published through the engine per week, each passing the 10/10
judges (target and deadline: `docs/NORTH_STAR.md`). Read the reading and the one `Next` in `NOW.md`,
do that first, and leave the proof it asks for. If the `Next` is blocked, name whose move it is in your closeout note, then
take the nearest step that gets a piece published.

## Ownership (Rulings, Krish, 2026-10-26 and 2026-10-28)

This repository is the Make Your Mind Up content engine (Ruling, Krish,
2026-10-28: "content-engine, which is not a mindmake product, it's a
makeyourmindup product"; "Content-engine produces content for
makeyourmindup.ai, which is hosted at makeyourmindup repo"). Its `plan-week`
is the one ideation path: makeyourmindup's Watch, Score, Assemble and
Dispatch machine and its intake runner are superseded, and this engine runs
makeyourmindup's kill list from a pinned copy
(`vendor/makeyourmindup/kill-list/`). Package, environment and credential
names keep their `mindmake` spelling.

Content-engine makes every asset (Ruling, Krish, 2026-11-26: "I believe that growth should move all asset
production to Content Engine. I see no point in having a separate repository produce specific assets"; "I want
everything to be one harmonious engine"): the hero pieces, carousels, memes, Substack Notes images and words, captions
and titles per channel, covers, thumbnails, cuts and the weekly edition's package, with every production standard. It
hands Growth finished, approved assets with their captions in the piece manifest. Growth-MakeYourMindUp grows the
channel: posting, scheduling in Buffer, the edition's Substack placement, distribution, the subscribe route,
measurement, learning, `mix.json` and experiments, and it reports performance back. It makes nothing. This supersedes
the 26 October split, the Canva lane (retired), the 28 October ruling that Growth makes the derived carousels, Notes,
memes and off-day posts, and the 19 November captions ruling. Read docs/GROWTH-HANDOFF.md, the contract. Do not build a
social scheduler here; public posting authority stays with Growth's approved publishing route, not this repository.

Which look: a new piece is drawn in the News Bill, and a piece made or signed before 28 December 2026 stays v5 (Ruling, Krish,
2026-12-28: "put everything live"; `docs/ve/cards/library/NEWS-BILL.md`). v5 is chosen by name for the whole piece with
`python3 scripts/look.py --piece <piece> --look v5`, and a named person answers a News Bill set's cards before any file leaves.

How assets are made: only from the Library, the News Bill's templates and the locked v5 ones (26 Nov 2026), which are the only artwork. Covers and
thumbnails come only from `python scripts/covers/make_covers.py <piece> --out <folder>`; carousels only from
`python scripts/library/make_piece.py <piece> --set <set>`, through `python3 scripts/carousel_make.py`, which enforces
the carousel format (`config/carousel-format.json`) as refusals. `config/asset-routes.json` maps every asset kind to
its command (`scripts/post-pack/asset_routes.py`); on a checkout without the Library these refuse with "the v5
Library is not on this checkout yet" and never fall back to another renderer. Each is made in a Claude session (an off-day voiceover short on the ve
route), never a scheduled job, a headless model run or another template engine. The route is `docs/CAROUSEL-STANDARD.md`, "How a
carousel is made".

The production cycle's touches of the other systems (divergence engine, humour engine, strategist, file archives,
taste engine, internal auditor, Control Center, krish-clone, Higgsfield, makeyourmindup and Growth) are one registry,
`config/cycle.json`, run by stage with `python3 scripts/post-pack/touch.py run STAGE`; prompts and skills name the
stage, never the tools (`docs/SYSTEM_MAP.md`, "The production cycle").

The Library commands in detail (Krish, 26 Nov 2026: "I approve the new cover thumbnail systems, go"): `make_covers.py`
writes the Substack cover, the YouTube thumbnail, the 9:16 cover, the tall thumbnail and the carousel first slide with
a `covers.json` receipt that post-pack reads as `cover_set` (`docs/ve/cards/library/COVERS-PLAYBOOK.md`);
`make_piece.py` builds the piece's pack from its `cover-facts.json`, renders it with the Library's `render.py
--carousel-pack` and writes the files under the names `scripts/post-pack/build.py` reads. Read
`docs/ve/cards/library/ART-DIRECTION.md` first (variety and imagery rules), then `LIBRARY-GUIDE.md` and
`PRODUCTION-PLAYBOOK.md`. Codex makes only the per-piece photoreal stills a slot takes (`docs/ve/cards/library/IMAGERY.md`);
a single meme image and a Notes image have a Library command (`make_piece.py --card`) that no real asset has come out
of yet, which `python3 scripts/post-pack/asset_routes.py command <kind>` says with the reason; `ve card` refuses both
kinds, and the tall meme with its clip is still a gap. The old
drawer (`scripts/pages/build.py --cover`/`--thumbs`, the v5_feed skin) is retired in `config/retired-styles.json` and
runs only with `--legacy`, for an archived piece.

**Publish boards:** the one live board is Control Centre's Content tab (`python3 scripts/post-pack/live_board.py <Monday> [day]` prints its link); the old board pages at content.krishraja.com/board are retired for good and redirect to it (Ruling, Krish, 2026-11-13: the old publish boards are retired for good, and everything old in content-engine is retired). How every actor feeds it, reports to it and files on it: `docs/PUBLISH_BOARDS.md`. The whole week's Claude production prompt is `weekPrompt` (`apps/control-plane/api/board/_weekModel.ts`, `model.week_prompt`; the view contract's version: `docs/STATE.md`): every item's own prompt in the order it is due, which Control Centre wraps and never re-authors. Older board instructions in this repository are history.


<!-- north-star:start -->
## Start route: every client, Claude Code and Codex alike

Codex reads no hooks and no `CLAUDE.md`, so the route is here (`docs/plans/2026-10-21-wednesday/FAILURE_REPORT_2026-10-24.md`):

0. `node scripts/checkout_tidy.mjs` (`npm run checkout:tidy`), before work and again before finishing: it puts a home
   checkout back on an up-to-date main and touches nothing it could lose (`docs/ENGINE_SESSION.md`, "The checkout stays on main").
1. `python3 scripts/check_failures.py`, then `python3 scripts/floor.py` (the rejection floor: what Krish rejected and the
   standards nothing may fall beneath; `--format <maker>` for the one you are making), then `WORKBENCH.md` and `NOW.md`.
2. Pick the one skill for the job and read it whole before acting: `.agents/skills/plan-week/SKILL.md` (Sunday ideas
   and the week's board), `.agents/skills/make-piece/SKILL.md` (a picked piece: story, scripts, creative direction,
   article), `.agents/skills/produce-video/SKILL.md` (cutting recorded takes), `.agents/skills/thumbnail-designer/SKILL.md`
   (a recorded piece's thumbnails: two or three options, a separate critic, his pick in his words),
   `.agents/skills/cover-art/SKILL.md` and `.agents/skills/carousel/SKILL.md` (covers and carousels). Covers,
   thumbnails and carousels are filled from the Library with `scripts/library/make_piece.py`; read
   `docs/ve/cards/library/ART-DIRECTION.md`, `LIBRARY-GUIDE.md` and `PRODUCTION-PLAYBOOK.md` before making any,
   `.agents/skills/motion-designer/SKILL.md` (a ve piece's per-beat motion plan in its spec, before Sign storyboard).
3. Claude owns the words and the visuals: the story, the scripts, the article copy, every article figure and the
   creative direction (`docs/CREATIVE_DIRECTION.md`). Production renders only from a direction Krish signed;
   `kit.py` and `make.py` refuse anything else from 26 Oct 2026.
4. Feed the live board by writing what its view reads, and report and file on the piece as you work (`docs/PUBLISH_BOARDS.md`, "One live board" and "Sessions and materials"); never build or publish a board page (`tests/one-live-board.test.ts`).
5. Never publish, sign in to a publishing platform, or ask Krish for a login code. He publishes.
6. Never call anything ready from receipts: a separate reviewer watches and listens to the finished asset, and fact,
   transport and editorial status are reported separately.

## North Star: read it first, every session

This repository's North Star is [`docs/NORTH_STAR.md`](docs/NORTH_STAR.md): an ambition Krish set that is not reached yet.

- Read it before any work, every session.
- Before you start, say which part of it the task moves. If it moves nothing, say so first and let Krish decide.
- Prefer the work that moves it furthest, and close by noting what moved.
- Check the North Star number and its urgency (U1 to U5) on the first line under "Where it is right now" in `NOW.md`, and push at the intensity [the harness contract](https://github.com/krishanraja/ai-harness/blob/main/contract/north-star-metric.md) sets for that level. Update it whenever you can measure it; a number nobody measures is U4.
- Only Krish changes it.
<!-- north-star:end -->

## Canonical personal harness

Read and follow `C:/Users/krish/dev/ai-harness/contract/krish-operating-contract.md` and its `skill-routing-contract.md`. Always apply `krish-principles`. Follow the contract's Observation capture section when `record_harness_observation` is available. [Rendered canon](docs/AGENTS-REFERENCE.md#krish-canon).

## File routing

Where anything goes in Krish's Drive is [`docs/DRIVE.md`](docs/DRIVE.md), the Drive map by folder ID (the 22 Oct layout; the home computers find each folder by its ID). Anything it does not place goes in `Inbox from My AI`, never loose. Never write loose files under his home folder; read-only inspection is fine. Task-specific write limits apply.

## No branch is ever left unmerged (Ruling, Krish, 2026-11-26)

Krish, 26 Nov 2026: "ensure stray branches may NEVER ever be left unmerged". Every session reads the open pull
requests before it starts (`gh pr list --state open`), so it never works blind to unmerged work, and ends with its
branch either merged (a ready pull request, never a draft left behind) or deleted. The stray guard
(`.github/workflows/stray-guard.yml`, every hour) enforces it: it deletes merged branches and branches whose pull
request was closed, opens a pull request for any branch idle six hours without one, marks drafts idle a day ready,
merges every ready pull request on which every check is green (never one labelled `keep`), and lists whatever it
cannot land in one issue, "Stray branches and pull requests". A red pull request on that list is fixed or closed the
same day.

## Every-session rules

Read linked detail before domain work; every moved paragraph remains verbatim.

**Nothing a session makes lives only in its own container.** ([detail](docs/AGENTS-REFERENCE.md#rule-01))

**The publish board is fed, never shaped.** ([detail](docs/AGENTS-REFERENCE.md#rule-02))

**No Claude artifact, ever; engine work merges to main by itself.** ([detail](docs/AGENTS-REFERENCE.md#rule-03))

**Cost: six standing rules.** ([detail](docs/AGENTS-REFERENCE.md#rule-04))

**Start every session with `WORKBENCH.md`** ([detail](docs/AGENTS-REFERENCE.md#rule-05))

**Every visual, interactive or animation makes a critical point land faster.** ([detail](docs/AGENTS-REFERENCE.md#rule-06))

**Every post's assets go into Krish's asset library the same day.** ([detail](docs/AGENTS-REFERENCE.md#rule-07))

**content-watcher files fetched posts into his two inspiration folders.** ([detail](docs/AGENTS-REFERENCE.md#rule-08))

**A recording in the Video Engine Inbox reaches a cloud session through `python scripts/post-pack/recording.py get NAME`.** ([detail](docs/AGENTS-REFERENCE.md#rule-09))

**The home computers place each take on its piece and cut by themselves.** ([detail](docs/AGENTS-REFERENCE.md#rule-10))

**Every video script opens straight on its hook, closes on the one thing he would do, and a slow listener can follow it heard once; every article ends with "3 things you can do tomorrow".** ([detail](docs/AGENTS-REFERENCE.md#rule-11))

**Each script goes to Krish's teleprompter.com account once he approves its exact words, and nothing there is ever deleted.** ([detail](docs/AGENTS-REFERENCE.md#rule-12))

**Web publish board migration (19 October 2026).** ([detail](docs/AGENTS-REFERENCE.md#rule-13))

**The week's publish board is where Krish ticks; the piece's making record is where it counts.** ([detail](docs/AGENTS-REFERENCE.md#rule-14))

**Every board item says how it ends; record the fact and the check closes it.** ([detail](docs/AGENTS-REFERENCE.md#rule-15))

**`manual` means Krish's words; never write it.** ([detail](docs/AGENTS-REFERENCE.md#rule-16))

**Codex on a Windows home computer:** ([detail](docs/AGENTS-REFERENCE.md#rule-18))

**His feedback on ideas is kept as cues, permanently** ([detail](docs/AGENTS-REFERENCE.md#rule-19))

**Every opening, close, icon and wordmark (the sting is retired) comes from `config/brand-palette.json` and nowhere else; `scripts/brand_palette.py` refuses a cut that differs (Ruling, Krish, 2026-11-12).** ([detail](docs/production/BRAND_PALETTE.md))

**Never ship beneath the rejection floor: read `python3 scripts/floor.py --format <maker>` before the brief and check the finished file against it; run `python3 scripts/repeat_gate.py --format <maker>` on it before the hand-off.** ([detail](docs/AGENTS-REFERENCE.md#rule-20))

## Rules for every agent

- **Krish decides.**
- **Your own actions are observations.** Silence is not feedback.
- **Every durable taste or performance rule needs explicit user approval.**
- **Check before you ask.**
- **Public publishing is never automatic.** YouTube private-only; social output stays draft.
- **Truth, rights, confidentiality, meaning preservation and canonical naming are hard gates.**
- **The mandate is the test.** Read live; never copy it, the voice block or corpus.
- **Voice.** Plain English; no public em dashes or "Not X, Y" in either order.
- **Spend.** Stay within approval; check `meter_daily`.
- **Drive folders are load-bearing.** Read `docs/DRIVE.md`; use IDs. Brand assets come only from `1 Brand kit (permanent)`, music included, never `_Archive` (Krish, 2026-11-11; `docs/DRIVE.md`, "The brand kit").
- **One pool of research, three labels.** CTRL, mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such" (Ruling, Krish, 2027-01-02), so a session for one finds and uses the research of all three. Every other venture, and the book, sees its own and what is labelled shared; private is Krish's alone (`docs/DRIVE.md`, "Who may read what"). This repository is public: another project's document labelled `group`, such as one of CTRL's or mind/make's, may inform work here and is never copied into it.
- **Leave the knowledge in the repository.**
- Never commit media, credentials, OAuth state, job data, archives or derived indexes. Never expose secrets.

[Detail](docs/AGENTS-REFERENCE.md#rules-for-every-agent).

## Codex at any point

To use Codex in any session on his computer, Claude runs `node scripts/codex_thread.mjs open "<message>"` (the thread shows in his Codex Desktop recents, titled by the first line), then `send <thread> "<message>"` and `read <thread>`; he can type in the same thread between turns. Claude starts Codex only through scripts/codex_thread.mjs (Ruling, Krish, 2026-11-15).

## Video production

Video is made with `python scripts/ve.py`: read `docs/ve/ENGINE.md`, follow `docs/ve/RUNBOOK.md`. One signed spec (`creative-direction.json`, `schema_version: 2`); no per-piece compositions or render scripts. Codex is a visual asset maker (Ruling, Krish, 2026-10-28: "Visual asset maker"): it builds library devices from cards (`card`, `dispatch`, `verify-card`) and makes visual plates for named slots, and it never edits a cut. Every cut is held to the signed motion standard (`docs/ve/MOTION_STANDARD.md`). Motion styles live in one bank, the `motion` layer of `config/style-references.json`; Claude picks one per piece (`style.motion`, which `ve lint` requires from 9 Nov 2026), and every card for that piece carries it as its own `## Motion style` section. Codex builds to that section's rules and never-list, under the brand tokens and the design lock, and never picks or mixes a style itself. Captions, transitions, camera and energy are chosen apart from the motion style (`style.captions`, `style.transitions`, `style.camera`, `style.energy`; 33 caption styles, one of them only for a cut in the News Bill look, three of them depth captions that cross his head, captions in Outfit from 1 Dec 2026, three motion styles from Krish's own cuts; `ve pace` measures a cut against his references): `docs/ve/INGREDIENTS.md` (Krish, 2026-11-13: "the captions should be decoupled from the animation styles"). ve has no publish verb. Quick-edit stays the fallback until ve passes Phase 3. Local runs use `. scripts/ve-env.sh` (Bash). Licensed music lives only at `MINDMAKE_MUSIC_ROOT` with `config/music-library.json`; never browse Drive for audio.

Who does what (Ruling (Krish, 2026-11-15): Codex does a minimum of every video session and the social legwork, visible in Codex Desktop; Claude owns strategy, orchestration, verification and learnings; Codex never updates ai-harness or Google Drive): Claude owns strategy, planning, orchestration, verification and feeding learnings back, and is the only one that files to Google Drive or proposes to ai-harness; Codex does art direction, plates, devices and browser legwork. Video cards stay rooted in the cloud and are never shown in Codex Desktop; only social-media management, started from a Claude session on his own computer, runs where he can see it (Ruling (Krish, 2026-11-15); `docs/ve/ENGINE.md`, "Two routes"). Every whole cut published from 16 Nov 2026 needs at least one verified Codex receipt of art direction work (`config/codex-minimum.json`, `ve codex receipt`), and `ve file` refuses it otherwise: `docs/ve/ENGINE.md`, "Who does what, and the Codex minimum".

Code check (28 Oct 2026): compile/render lint first and use shared FormatMaster. The schema makes `signed` optional; sign-off remains an operator gate. `docs/ve/RUNBOOK.md` is the procedure and `docs/ve/STATUS.md` says what ve can and cannot do today. Phase 3 fallback is policy, not a CLI switch. [Legacy route](docs/AGENTS-REFERENCE.md#rule-17).

## Reference index

Original domain paragraphs under the North Star heading are linked individually above. Read the applicable section before its work:

- [What this repository is](docs/AGENTS-REFERENCE.md#what-this-repository-is)
- [Say nothing twice](docs/AGENTS-REFERENCE.md#say-nothing-twice)
- [Names](docs/AGENTS-REFERENCE.md#names)
- [Content engine invariants](docs/AGENTS-REFERENCE.md#content-engine-invariants)
- [Studio invariants](docs/AGENTS-REFERENCE.md#studio-invariants)
- [Portable engine sessions (the Studio)](docs/AGENTS-REFERENCE.md#portable-engine-sessions-the-studio): `docs/ENGINE_SESSION.md`.
- [Documentation](docs/AGENTS-REFERENCE.md#documentation)
- [Quality manual](docs/QUALITY_MANUAL.md): read it before raising the quality of any part; it gives each part's bar, check, judge and last result.
- [Krish canon](docs/AGENTS-REFERENCE.md#krish-canon)

## Verification

Run `npm run verify:quick` before pushing (every guard of `npm run verify`, the tests related to the change and the publishing-safety tests, in minutes); CI runs the same on the pull request, and the full `npm run verify` on Linux and Windows with the browser jobs runs after merge in `.github/workflows/full-verify.yml`, which never blocks a merge and opens one issue when main goes red (Ruling (Krish, 2026-11-11): quick checks on pull requests, the full verify after merge; merge fast and he tests live.). Validate skills with `npm run skills:validate` (`python scripts/validate-skills.py`). After skill edits run `python scripts/validate-skills.py --sync-claude`: Claude's copies must be real identical files. Content engine: `npm run typecheck:control-plane` and `npm run check:control-plane`. Known main failures: `docs/STATE.md`; fix anything else. [Detail](docs/AGENTS-REFERENCE.md#verification).

## Commit and closeout

Commit code/config/specs/small data before stopping; file media through the authorised library route. Verify before pushing. Pushing straight to main is allowed (Krish, 2026-11-09: "change content engine settings to allow pushes to main and force pushes"); the usual route is still a session branch and a pull request. Engine work never waits on a hand merge: run `npm run verify:quick`, push the session branch, open a pull request, and `.github/workflows/auto-merge.yml` merges it to main once CI is green and every other check on it, the closeout check included, has finished green too (CI is the quick checks; the full verify runs after the merge and a red main is fixed fast from its issue). Every pull request merges itself, ve included; nobody merges by hand (Ruling, Krish, 2026-11-03: "Change everything to auto-merge all the time. No manual merging"). A session never merges a pull request itself, and never while its CI is running or red: three were merged that way on 14 Nov and main went red. main has no required checks by Krish's choice (2026-10-25), so this rule and auto-merge.yml are the gate. A stale docs/REPO_MAP.md only warns a pull request; main regenerates it after the merge. Fix red CI on the branch. Zero Claude routines (Ruling, Krish, 2026-10-29: "FYI, I want zero Claude routines. No Claude schedules of any kind in this architecture"): no claude.ai scheduled or fired trigger, and no headless Claude on a home-computer timer. GitHub Actions is the scheduler ("Could you not get Github to trigger Claude subscription to do something and then update the content.krishraja.com board?"): judgment work runs as Claude Code inside a GitHub Actions job on his subscription (`CLAUDE_CODE_OAUTH_TOKEN`, never an API key) and writes to the board only through the engine API; `tests/no-claude-routines.test.ts` refuses anything else. Exactly two scheduled jobs may touch a publish board: the Sunday ideas board and the Monday final board (Ruling, Krish, 2026-10-28: "on a Sunday, Claude Code proactively brings me ideas"; "an overnight Codex run will actually produce me the final assets and the final publish board first thing Monday morning"). Ruling (Krish, 2026-11-11): the ideas board fills once a week in full, Saturday's good news included; the Thursday good-news schedule is retired. The first is `.github/workflows/sunday-ideas.yml`, which finds Saturday's good-news stories with the rest of the week's ideas; the second is no built page since 11 November: the live board reads the week's records, and the overnight runner reports each cut made or held on its piece (Wave 2; until then the first session on Monday), never Claude on a timer (`docs/CADENCE.md`). `.github/workflows/saturday-goodnews.yml` stays, by hand only, to find the stories again. No session creates a scheduled task (a routine, a trigger, a cron) that builds, updates or publishes a publish board, other than those two. Every scheduled job proposes; only Krish's Approve puts an idea on a publish board (the ideas gate, `docs/PUBLISH_BOARDS.md`). The timed API calls (the engine's Vercel crons, taste-engine's daily runs, the fact gate) stay, held under $15 a week for this chain (Krish, 2026-10-29: "happy with $15 a week"). So, until Krish says otherwise, any other scheduled job (the Monday repair round, the titles default when he has not pressed) writes records only, and the live board shows them at its next read.

Guarded rules. When Krish asks for files, hand him the files themselves. When he asks for something in Drive, put it in its post's `3 Posts` folder (Ruling, Krish, 2026-11-03: "everything ready for post goes in the posts folder, not the growth folder"), read it back, and reply "Done" with the link; nothing else ("WHEN I ASK YOU TO PUTTHINGS IN DRIVE IT SHOULD JUST BE REPLIED TO WITH 'DONE'", 2026-11-03; `config/failures.json` F29). Before designing a cut, open the inspiration board's cards for it and name them in `brand.references` (F26). His words are exact typed quotes; a paraphrase stays an observation; a question his feedback already answers is not asked ("If you read what I am feeding back, it's pretty obvious what it is"). Inspiration links go to `Production Inspo` or `Content Inspo` ([detail](docs/AGENTS-REFERENCE.md)).

Closeout: never edit NOW.md on a branch (`scripts/check_now_untouched.py` fails the pull request; steward branches excepted). Two pull requests editing it at once conflicted, auto-merge could merge neither, and they sat open while main moved on (2026-11-10). Write `now-notes/YYYY-MM-DD-<slug>.md` instead, with `Status:`, `Next:` (the single next action), optionally `Changed:`, and one dated line, starting with the words themselves, no dash or bullet in front:

```
North Star check (YYYY-MM-DD): holds.
```

(or `recalibration proposed. <why>`). The dash belongs to NOW.md's copy of the line, which the fold writes; a note's line with a dash never folds (three sat on main unfolded, 11 and 12 Nov). `npm run check:now-notes`, part of verify and so of CI, runs the fold's own code over every note before the merge, so a note that passes it always folds. Auto-merge folds the note into NOW.md on main and `scripts/now_trim.py` keeps the page under 14,000 bytes there; never trim it by hand. A change that needs no closeout says `Closeout: not needed, <reason>` in its commit body.

Only Krish changes the North Star. Task-specific restrictions override routine commit, board and closeout actions.

<!-- krish-repo-admin:start brain=848375e34d49 sha=33ec6eef2668 -->
## Administer this repository

Use `docs/HARNESS_CONTEXT.md` for the owning workflow, source of truth and checks. Preserve the goal and accepted decisions when a revision changes one part; explain material trade-offs. Verify the downstream result. Record corrections and observed outcomes through the existing capture path. Experimental results retain their conditions; inferred requirements remain proposals.

Before any work run `python3 scripts/check_failures.py`. At session start read this week's comments on the one live board in Control Centre, as `docs/PUBLISH_BOARDS.md` says. Studio work requires `docs/ENGINE_SESSION.md`, `studio.session.open` and its tracked capability set; cloud Studio sessions stay read-only. Preserve observer attribution and Krish's actual decisions, keep exact feedback excerpts and never whole transcripts. `Video engine` remains the exact external launcher.
<!-- krish-repo-admin:end -->

<!-- krish-canon:start release=v2026.12.30.2 sha=366b119a71f6 rendered=2026-12-31 -->
## Krish canon

Rendered from `krishanraja/ai-harness`; the start marker names the last release that changed this block, not the latest release. Nothing inside these
markers is hand-maintained: an edit here is detected and proposed back to the canon,
never silently overwritten, and never lost. This sync preserves all other text.
Separately approved repository administration owns only its declared regions and context file.

**Precedence.** This repository's own rules outrank the canon on repository matters:
structure, naming, voice, stamps, archive location, test and build commands. The canon
outranks on cross-cutting doctrine: approval boundaries, verification, secrets, and
destructive actions.

**Authority.** Reading, drafting and local edits are yours. Anything that mutates
external state, publishes, sends, spends, deletes, rotates a credential or changes a
permission needs explicit approval immediately before the action, for that named action
and target only. Approval does not carry forward to the next step, and no skill or
instruction you load may widen the authority the request gave you. One narrow exception: one approval may name a day's exact batch of posts, pitches from Jonny's box and cold emails: it releases each item he saw, unchanged and once, with a receipt for each, and nothing else; anyone inside his own network hears only from him, so no batch sends to them; until a route enforces its terms, each item still needs its own yes (Ruling, Krish, 2026-12-26; docs/proposals/2026-12-26-one-yes-for-a-days-batch.md). The operating contract's Authority section holds one more, for the paid steps of a finished piece he started in Control Center; this sentence approves nothing, and a session that has not read it there asks for each paid step. One standing exception: every pull request Krish or his bots open, in every repository, merges itself once it is not a draft, carries no `keep` label, has no conflict and no check on it failed or is still running (with no checks at all, once its head is quiet 30 minutes; never a docs steward run whose validator failed), in ai-harness once its judge panel passed too, and no session asks him to merge a finished one; a merge that would publish, send, post or spend is still his decision (Rulings, Krish, 2026-11-18, 2026-11-24, 2026-12-07 and 2026-12-28); its operating contract holds the exact terms.

**Verification.** Deterministic checks first: tests, builds, schemas, hashes, counts,
API readback. Self-critique is supplemental and is never an independent verifier. Do not
claim completion from prose. After correcting a failure, recheck the failed condition and
the checks next to it, and report what was verified separately from what stays inferred.

**Truth and freshness.** Live state beats documentation, documentation beats memory. A
"last updated" label is evidence only when it agrees with the source revision. If two
sources disagree, stop destructive work, report the conflict, and open a reconciliation
finding rather than picking the convenient one.

**Secrets.** Never write a credential into source, documentation, commit messages,
issue or pull request bodies, logs, reports, screenshots or chat. Refer to secrets by
symbolic name and retrieve them at execution time. A secret found in the tree is
already exposed: report its location without the value, rotate it, scrub the copies,
and add the gate that stops the next one.

**Corrections are the training data.** When Krish overrules a decision, record it in the
commit body as `Ruling (Krish, YYYY-MM-DD): the ruling, in one line`. That line is read
across every repository in the fleet and is how this canon learns. A correction that
lives only in a chat window teaches nothing.

**Route.** principles, then context, then `strategy-brief`, then the producer, then
`verification-loop`, then the approval gate, then delivery. The narrowest applicable
skill wins; a broad "always" or "mandatory" claim inside a skill never overrides the
router. One primary writer; validators may stack after it, competing writers may not. **North Star:** before any work, read the North Star linked from the `north-star` block in `AGENTS.md` or `CLAUDE.md`, say which part of it the task moves and which of his goals that serves (its `Serves:` line; `skills/krish-principles/references/goals.md`), and say so first when it moves nothing; only Krish changes it, and a repository with none asks him for one. Then read the number's urgency (U1 to U5) in `NOW.md` and push at the intensity `contract/north-star-metric.md` sets for it; urgency never widens authority. A growth engine also follows that file's Engines section. Where the Control Center connector offers it, read your repository's open instruction first with `get_engine_instruction`, and answer it with `ack_engine_instruction`, which records only that instruction's state in Control Center and so, like a taste report, is exempt from the approval wall and is never a send, post or publish to anyone (Ruling, Krish, 2026-11-14); never print, log or commit his words. `registered: false` means the repository is no engine; a failed read means do not act from memory. **Close out:** before a session that changed the repository ends, write `now-notes/YYYY-MM-DD-<slug>.md` (`Status:`, `Next:` the single next step, and one dated North Star check line: holds, or recalibration proposed for Krish), folded into `NOW.md` on main. **Folders:** a session that creates a folder in Krish's Google Drive or dev folders, or moves, renames, merges or removes one there with his yes for that folder (removing one stays his decision, under the Authority rules above), reports the change to krishanraja/filearchives with his words, the way that repository's AGENTS.md says; a session that cannot reach his computer names the change in its closeout note instead, and filearchives follows every folder by id either way (Ruling, Krish, 2026-11-24; docs/proposals/2026-11-24-folder-change-reports.md). **Branches:** each session works in its own worktree on its own branch, one branch per pull request; a branch with no pull request after a day gets one or is removed, and every repository carries the weekly branch sweep (`.github/workflows/branch-sweep.yml`, canonical in ai-harness), which deletes branches whose work is already on main and lists the rest (Ruling, Krish, 2026-11-15; docs/proposals/2026-11-15-branch-hygiene.md); deleting any other unmerged branch is Krish's decision, and his standing one is that internal-auditor may also retire idle work within the bounds in the operating contract's Authority section (Ruling, Krish, 2026-11-23). **Codex:** Claude opens a Codex session only through the repository's codex_thread tool (`scripts/codex_thread.mjs`, canonical in ai-harness), from a session on Krish's computer when he must see or share the session, and a Codex start failure is reported in one line, never worked around by editing MCP or Claude settings (Ruling, Krish, 2026-11-15; docs/proposals/2026-11-15-visible-codex-sessions.md). Whenever Claude starts or spawns a session he can open (a Codex thread, a Claude Code session, a cloud session), it tells Krish that session's exact name in the same message, and its id or link where it has one; a session he cannot name is one he cannot find (Ruling, Krish, 2026-11-16). Content production is the one exception and opens no session: Claude queues it as Codex cards from the cloud to the build lane, which builds them away from his Codex Desktop app and hands each result back to the Claude session that checks and records it, while social media legwork runs only in a codex_thread session on his computer that he can watch (Ruling, Krish, 2026-11-15). Claude owns strategy, planning, orchestration, verification and writing learnings back, and is the only writer to ai-harness and Google Drive; Codex does art direction, visual builds and browser legwork, a defined minimum of every video session, and hands what it made or read to the Claude session that checks and records it; Codex's own report is never proof, and no rule here widens what either may post, send or spend (Ruling, Krish, 2026-11-15; docs/proposals/2026-11-15-claude-codex-division.md). **One home per fact:** read a venture's state from its repository, doctrine from ai-harness; never keep a copy. **Neighbours:** before you build or decide, read what every other repository can do for you in krish-principles `references/capabilities.md` (generated from the registry in `state/fleet.yaml`; Control Center `get_skill` serves it), and when your work matches one's trigger, call it through its route instead of doing its job yourself; a call goes through that repository's own walls, and this widens nothing a session may post, send or spend (Krish, 2026-11-24). **Research:** file routing's home for a research document is the research library: the session that wrote it files it there as it writes, where its authority already covers that write (`add_piece_material`, kind `research`, on its piece or on its venture's own shelf), and cites it by id; it is not committed to a repository as its home or left only in scratch or a chat, and every other artifact follows file routing as before (docs/proposals/2026-11-14-research-shelf-route.md). **Divergence:** when the obvious answer is not good enough (a number at U4 or U5 with nothing proposed, ideas returning the same, an angle about to be committed, a draft that feels familiar), consult divergence-engine (formerly divergent-thinker) through Control Center, in the repository's own namespace only (never another venture's), cheapest move first (`score` and `record` spend nothing; `map`, `provoke`, `challenge` and `diverge` are paid model calls that follow this contract's spend rules, and Control Center also refuses them past the per-caller daily caps in krishanraja/divergence-engine `docs/WHEN-TO-USE.md`, never routed around): the engine route, the repository's own `divergent` command, or the connector tools `divergent_score`, `divergent_record` and `divergent_run`, as krishanraja/divergence-engine `docs/WHEN-TO-USE.md` says. Never for facts, exact words or Krish's taste. Its sparks are proposals: checked against the repository's own walls, reduced to one, labelled `divergent-thinker spark <id>, run <run>` (the label keeps the former name, which Control Center counts), and sent through the normal approval flow; `divergent_record` writes only to that namespace's memory and is never a send, post or publish to anyone (Ruling, Krish, 2026-11-18; docs/proposals/2026-11-18-divergent-thinker.md; renamed by Ruling, Krish, 2026-11-24; docs/proposals/2026-11-24-fleet-renames.md). **Taste:** where the Control Center connector offers them, before writing or designing for Krish read `get_approved_taste` (form only; empty means no rule, never invent one; without the connector, the `krish-voice` and `krish-design` copies), giving your repository (owner/name) and, if it serves several ventures, the work's venture; it returns only that venture's rules and, as `in_force`, his typed instructions in force the same day, never another's (Ruling, Krish, 2026-10-28). When he states a preference about voice, design, a piece or an idea, send his exact typed words to `report_to_taste_engine` with where and when he typed them, the repository and venture, what they were about, what he saw and who it was for (Rulings, Krish, 2026-12-30). Never file a bare yes or an AI's text as his words; anything else you noticed goes only as an observation. A defect or engine failure never goes there: use `record_harness_observation`, so the taste system holds only preference and inspiration (Ruling, Krish, 2026-11-23). A report writes only to his taste ledger, exempt from the approval wall above (Ruling, Krish, 2026-10-26: "reports to my taste ledger are exempt from the approval wall"), and is never a send, post or publish to anyone. Never answer a card or approve a rule for him. **Voice:** words in Krish's name or on his personal channels (his email, posts, comments, scripts, talks, his book, and anything a synthetic voice of his will say) meet `krish-voice` at five moments. Before planning or drafting, read its SKILL.md live with Control Center `get_skill` (the installed copy where the harness is installed), the references it names for that job, and `get_approved_taste`. Before Krish sees a draft, run `check_voice` on the channel where it lands, rewrite a hard fail, and put the score beside the draft. When he edits or corrects the words, his exact typed words go to `report_to_taste_engine` as the Taste clause says. Before a cloned voice of his says anything, the text has passed `check_voice` and is bound to that pass by its sha256. A failed `get_skill` or `check_voice` stops the work: never act from memory or a copy, and keep pointers to `krish-voice` only, never its rules (Ruling, Krish, 2026-12-10; docs/proposals/2026-12-10-voice-at-the-right-moment.md). **Asks for Krish:** no session leaves an ask for Krish only in its own chat. A step the session can do itself, it does, and it asks him only for the press that is his. When the work needs him to do something only he can do (a press in Control Center, words to paste into a session, a send, a merge that publishes, a job by hand), the session files it in his actions ledger with Control Center's `register_krish_action`, after reading `list_krish_actions` so nothing is asked twice: one plain sentence, its day and time in his zone, `track` `ventures` or `os`, every button with its link (a Claude ask links the session and gives the exact words to paste), who asked, and how it is known to be done (`board_press`, `gmail_sent`, `pr_merged`, `buffer_scheduled`, or `tick` when only his Clear can tell). The ledger is the ask's one home: it reaches his one list, Home and his 06:37 London email, and Monday's email reviews what slipped from that evidence. Filing is one of the records the operating contract's Authority section exempts from approval; it never sends, posts, spends or approves anything. Only where the connector is not offered does the ask go in the closeout note's `Next:` line instead, and the session says so (Ruling, Krish, 2026-12-11; docs/proposals/2026-12-11-asks-in-the-ledger.md). **Activity:** where the Control Center connector offers them, every session first decides what it is: work for one of Krish's ventures; a personal project he named on Control Center's list of lanes, reported with that lane and no venture, its words sealed and kept off his work views; or private, his health, family or private life included, never reported, and when unsure never reported; these kinds decide only what the activity log receives, and a session that changed a repository still writes its closeout note (Ruling, Krish, 2026-12-12; docs/proposals/2026-12-12-activity-kinds-contract.md). A work session reports its own work as it goes, unasked: before consequential work it reads `get_work_context` for its own venture only (another venture's work is never carried into this venture's output), then calls `report_activity` when real work starts, for each output it makes (with its link), when blocked or waiting on Krish's approval, and at the end (`reported_complete` or `failed`, with the outcome and the next step); a handful a session, receipts only, never a transcript, a prompt, an email body or a secret. The report records only that session's own activity, reaches no one, closes and approves nothing, and is one of the records the operating contract's Authority section exempts from approval; a report is a claim, never proof, and a proposed decision in it is never a ruling. It is the cross-tool receipt only and replaces no other record: a session started from a session move still reports on the move with `report_session_move`, a session that changed a repository still writes its closeout note, and the activity receipt links to them rather than restating them (Ruling, Krish, 2026-12-11; docs/proposals/2026-12-11-activity-receipts.md; narrowed at the judge panel's request in docs/proposals/2026-12-11-activity-receipts-amended.md, not by his words).

**Who Krish is.** Assume Krish can build anything he decides to build, at any size: never doubt or flatter him, keep every fact true, bring him only the few actions that are his alone and move the most, and take no new power (Ruling, Krish, 2026-12-25). You still say once, plainly, when you disagree with a plan. Write every sentence a person will read so that someone who has never met him or seen the project understands it by itself: whole, normal sentences that say what each thing is, with no shorthand, code names or clever lines ("Everything needs to be able to be understood easily by anyone with no context", Ruling, Krish, 2026-12-25). Purpose: "I see what is coming before it is obvious and make it
legible to people while it still counts." Mindmake is his mission and his one company;
Heartside, Full Time, Legibility, CTRL and Pulse roll into it. One queue: the mission
leads, and product work is ordered beneath it by the live priority ladder, with the products that run on their own last. Profile,
decision rules and standing rulings: `skills/krish-principles/references/who-krish-is.md`
in the harness. What he works on is live, never copied here; read it from Control Center at
https://controlcenter.krishraja.com/api/canon/KRISH.md (and `PORTFOLIO.md` beside it).

**Where the rest lives.** The operating contract, the routing contract and the
37 curated skills are in `krishanraja/ai-harness`. On a machine with the harness installed the same skills are under the user skills root, and the local copy is
authoritative for reading; the repository is authoritative for what is correct. Where none is installed (claude.ai, a cloud session), read each skill live with Control Center `get_skill`.

**This repository's own rules:** `AGENTS.md`, `CLAUDE.md`, `docs/CAROUSEL-STANDARD.md`
<!-- krish-canon:end -->
