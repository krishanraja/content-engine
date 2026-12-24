# The weekly rhythm

**Publish boards:** the one live board is Control Centre's Content tab (`python3 scripts/post-pack/live_board.py <Monday> [day]` prints its link); the old board pages at content.krishraja.com/board are retired for good and redirect to it (Ruling, Krish, 2026-11-13: the old publish boards are retired for good, and everything old in content-engine is retired). How every actor feeds it, reports to it and files on it: `docs/PUBLISH_BOARDS.md`. Older board instructions in this document are history.


## The rhythm from 1 November 2026

Krish, 2026-10-28: "record the entire week on a Sunday, but it does not go live
until the Monday after (8 days later)". That replaces the same-day rhythm of
11 October further down this page: Monday made and recorded the Sunday it was
picked, Wednesday and Friday when he starts them, and the midday run of
`produce-day.yml` on each publishing day. Code that still follows the old
rhythm moves over in the plan's later waves; the board's layout for it (rule
`recording_sunday`) started with the week of 2 November (the old board pages that drew it are retired for good,
Ruling, Krish, 2026-11-13).

**The shape of a week.** Call the recording Sunday S.

- **Monday, Wednesday and Friday: the three hero pieces.** Each has an article
  and two cuts (the 5-minute and the 90-second). They go live on Monday S+8,
  Wednesday S+10 and Friday S+12.
- **Tuesday, Thursday and Saturday: off-day posts** on Instagram,
  TikTok and YouTube Shorts: memes, good news carousels, simple advice
  on levelling up with AI, and short clips from past weeks, all for the
  reader's world (business leaders in any sector, office life included,
  `config/beat.json` `offdays`; Ruling, Krish, 2026-12-04: sliders replace the
  bans, and a story in a curation bucket at 0 is the only one left out). Content-engine makes the posts and Growth posts them (Ruling,
  Krish, 2026-11-26: content-engine makes every asset; Growth made them from
  28 October to 26 November). He approves them in the same Sunday session
  (Krish, 2026-10-28: "I'm happy to plan the Tuesday, Thursday, Saturday, and
  Sunday content within the Sunday ideas session if you give me a few options
  to approve as you do the Mon/wed/fri"). Sunday is a rest day and nothing is
  published on it (Ruling, Krish, 2026-11-02: "Let's eliminate Sunday from
  Publishing anythign permanently. Sunday is rest and planning and ideation
  day."). The first off-day posts were made for the week of 2 November
  (Tuesday 3, Thursday 5 and Saturday 7 November).

**The clock.** Times are his, in New York.

| When | What happens | Who |
|---|---|---|
| Saturday, ready by Sunday 06:00 | The Sunday ideas board: at least four options for each of Monday, Wednesday and Friday, with last week's "next week" items first, and 4 to 6 off-day options for each of Tuesday, Thursday and Saturday, each read back by two fresh readers (Krish, 2026-10-28: "on a Sunday, Claude Code proactively brings me ideas") | the Sunday ideas run: Claude Code in GitHub Actions on his subscription (`.github/workflows/sunday-ideas.yml`), off days included. From the 7 Dec board the run also makes the cycle's stage 0 to 2 touches, floors every option, probes its whys, scores it blind and orders the open days, names close calls and carries one checked wildcard on each of Monday, Wednesday and Friday (`.agents/skills/plan-week/references/story-score.md`); the gate keeps the week off the board until all of it holds |
| Saturday, the same run | The Saturday good news for the week the run plans, which starts eight days after its Sunday: five real stories on one topic from the seven days before the run, each checked against its primary source, with its own photo or clip, put on that week's board (Krish, 2026-11-02: "find the actual good news on Sunday ... so that the news items are fresh") | the Sunday ideas run, its good-news step |
| Sunday, by 10:00 | One press on every idea, one of the five outcomes of the ideas gate (`docs/PUBLISH_BOARDS.md`, from 11 November): approve it for a day (with a note if he likes), file it for later, reject it, save it as a trend, or improve it for a future piece. The off-day options take the same five | Krish, about 15 minutes |
| Sunday, 10:00 to 11:45 | The interview, one question at a time, ending in one signed narrative lock per piece (Krish, 2026-10-28: "Claude interviews me on all three ideas to nail down the narrative arc") | the Sunday room session, with Krish |
| As each lock is signed | One fresh make run per piece (`.github/workflows/make-piece.yml`, Claude Code in GitHub Actions on his subscription). The two scripts come first (reading age, kill list, copy lint, two fresh readers, a fact check of what they claim); the article follows | Claude Code |
| About 12:30 | **Approve scripts**, one press per day. The engine's server sends both scripts to Teleprompter and reads them back (Krish, 2026-10-28: "Once I approve, the two scripts will go to teleprompter"; "Server sends directly"). Without the Teleprompter key (`docs/INTEGRATIONS.md`; whether it is set is read live in Vercel) the Sunday room sends them through the connector | Krish, then the engine |
| 13:00 to 15:00 | He records all six cuts and drops each take in the Video Engine Inbox; each take is placed on its piece and cut | Krish, then the recordings lane |
| About 15:30 | **Titles**: three options for each surface, chosen with one Sunday evening press (Krish, 2026-10-28: "Sunday evening press"). The plan, not Krish, set the time and the fallback: if he picks none by 21:30, the top-ranked ones are used (that fallback is not built yet) | Krish |
| Sunday night | Every final asset is made: both cuts of each piece, thumbnails and covers, each through the gates. The Titles press itself only records the titles (the long title becomes the piece's title). On 1 November a session made the assets on quick-edit. The home computers make them unattended when the overnight run is switched on there (read live on each computer): once every picked day of the week has its Titles press, each computer's recordings pass (every five minutes, Saturday to Monday noon) starts the overnight run (`scripts/overnight/overnight.py`) on a computer given its role (`MINDMAKE_OVERNIGHT_ROLE`) | the engine |
| Monday, 06:30 | The final publish board: the live board shows the records, with each held item and its reason (Krish, 2026-10-28: "an overnight Codex run will actually produce me the final assets and the final publish board first thing Monday morning") | the overnight run reports each cut made or held on its piece; where it is not switched on, the first session on Monday does |
| Monday, about 45 minutes | He watches each cut at full size, signs off the article's facts, then presses **Approve for publish** or **Reject asset** (with a reason) for each day | Krish |
| After his approval | Growth schedules each approved post and reads it back (Krish, 2026-10-28: "Approve each day Monday") | Growth |
| Friday, 15:17 and again 18:47 (20:17 and 23:47 UTC), after Friday's piece goes live | **The weekly edition is drafted** (Krish, 2026-11-25: one email a week, "makeyourmindup weekly", every Saturday at 08:00; subscribers have known it as Brain Food since 1 Dec 2026, `docs/GROWTH-HANDOFF.md`): in format 2 since 2 Dec 2026 (Ruling, Krish: "Go but switch over now"): one question that runs through the week's live Monday, Wednesday and Friday pieces with the week's AI news for business leaders (the seven days to Friday 12:00, chosen from the week's daily hub editions by the curation mix's shares since 4 Dec 2026) as its evidence, then the pieces with their figures, the week in numbers, the rest of the news in clusters under questions, a Pass it on line and one closing line, every claim checked against its primary source. It is checked, rendered and packaged (`content-engine-edition/2`), filed in the library like a post, and on the Saturday card with its preview at the board's next read. The second firing does nothing once the first has put it there; the first holds without drafting while a piece picked for the week is not live yet. A week with no live piece sends no edition: it holds and the card says why | the weekly edition run: Claude Code in GitHub Actions on his subscription (`.github/workflows/weekly-edition.yml`, `.agents/skills/weekly-edition/SKILL.md`) |
| Friday evening | Growth builds the Substack draft from that exact package and sends Substack's test email to Krish (draft only) | growth's Substack step (Codex on the worker, Substack's editor only) |
| By Saturday 07:30 | **Approve for send**, one press on the Saturday card, bound to the draft's sha256; a draft that changed after his press needs his press again (`docs/PUBLISH_BOARDS.md`, "The weekly edition on Saturday") | Krish, about five minutes |
| Saturday, 08:00 | **The edition sends.** Growth schedules it at 07:30 for 08:00 only when his press binds the package's sha256, and reads it back after the send. No press, or a changed edition: nothing is scheduled | growth, then Substack |

**Zero Claude routines** (Ruling, Krish, 2026-10-29: "FYI, I want zero Claude
routines. No Claude schedules of any kind in this architecture"). No claude.ai
scheduled or fired trigger and no headless Claude on a home-computer timer.
GitHub Actions is the scheduler ("Could you not get Github to trigger Claude
subscription to do something and then update the content.krishraja.com
board?"): the Sunday ideas run and each piece's make run Claude Code inside a
GitHub Actions job on his subscription (`CLAUDE_CODE_OAUTH_TOKEN`, never an
API key) and write to the board only through the engine API. GitHub's cron
fires hours late, so the Sunday ideas run fires twice on Saturday (12:17 and
20:47 UTC) and does nothing once the week's Ideas tab is live. The weekly edition run fires twice on Friday (20:17 and
23:47 UTC) the same way, and does nothing once the week's edition is on the Saturday card. The timed API calls (the
engine's Vercel crons, taste-engine's daily runs, the fact gate) stay, and
this chain's metered API spend stays under $15 a week (Krish, 2026-10-29:
"happy with $15 a week"; about $13.80 measured, 15 to 28 October). Nothing
reads that cap back yet: the engine has no route that serves `meter_daily`
over a week, so a weekly check against it is not built.

The Sunday ideas board and the Monday final board are the only two boards a
scheduled job may touch (`AGENTS.md`, "Commit and closeout"); since 11
November neither is a built page: the live board reads the week's records
(`docs/PUBLISH_BOARDS.md`), and the overnight runner reports each cut made or
held on its piece (or the first session on Monday, where that run is not
switched on), never Claude on a timer. Until Krish
says otherwise, the plan's other scheduled jobs (the repair round on held
cuts, which the overnight run starts after it builds the Monday board, and
the 21:30 titles fallback, not built yet) write records only, and the live
board shows what they did at its next read. The Friday weekly edition run is one of them: it files the edition's
package in the library, never builds or bumps a board, and the Saturday card shows it at its next read. Codex no
longer cuts video: it makes pictures for named slots and never edits a cut
(`docs/ve/ENGINE.md`, "Codex"). The engine assembles every cut.

**The change-over, 2 to 13 November.**

- The backlog goes live the week of 2 November: Monday 26 October's piece on
  Monday 2 November, Wednesday 28 October's on Wednesday 4 November, and
  Friday 30 October's on Friday 6 November. He records Wednesday 28 and
  Friday 30 before Sunday 1 November.
- Sunday 1 November records only the week of 9 November, which goes live on
  Monday 9, Wednesday 11 and Friday 13 November.
- From then on, every Sunday records the week that goes live 8 days later.

**What still holds from below.** The rest of this page is the rhythm Krish
set on 11 October. Its standing answers (two cuts, the channels), where
completion is recorded, which tool writes which step, and the rules for
Teleprompter and for takes still hold wherever this section does not change
them. Its week table and its same-day production are history.

## Before 1 November: the rhythm of 11 October

Krish, 2026-10-11, superseding the Sunday, Tuesday and Thursday slates of 10
October: "We're going to enable planning for the whole week on a Sunday.
Every Sunday we're going to decide which of the three pieces are going to go
out on Monday, Wednesday, and Friday. We're going to get Monday's piece all
the way to iteration and the publish board, whilst leaving Wednesday and
Friday as topic confirmed and waiting on me to do the iteration workflow."
And of the questions he is asked each week: "I don't think there are too many
questions you need to be asking me every Sunday, other than: What are we
writing about this week? Here are your ideas and options. Do you want to drop
in any other ideas that we can flesh out?"

## The standing answers (never asked again)

Video is made with the ve engine (`docs/ve/ENGINE.md`, `docs/ve/RUNBOOK.md`); the quick-edit path stays the fallback until ve passes Phase 3.

The render and filing steps below describe the fallback workflow. A schema 2 direction follows ve's protocol; it does not go through `kit.py` or `make.py`.

- **Two cuts, every piece** (house rule TWO_CUTS): a 5-minute video and a
  90-second version, each recorded from its own script with its own hook
  and outro. `story_check.py` holds the lengths.
- **Every piece goes to** Substack and YouTube, then YouTube Shorts, TikTok
  and Instagram (`docs/AMPLIFICATION.md`). LinkedIn and Spotify stay
  available as optional steps; WhatsApp and Substack Notes left the board
  on 14 October (Growth made Notes from 28 October; content-engine makes them,
  the Saturday Note to the weekly edition included, since 26 November).

## The week (before 1 November)

Times are Krish's, in New York (`system_config.operator_timezone`).

| When | Where | What happens | Who |
|---|---|---|---|
| Sunday, early morning | A Claude Code session ("Plan the week", `.agents/skills/plan-week`; from 1 November the Sunday ideas run in GitHub Actions, never a routine) | Copies the ending week's ticks onto the records; researches three or four options for Monday, Wednesday and Friday, fleshes out what he dropped in the Cold Ideas & Inspo folder, stress-tests them, and writes them onto the pieces (`/api/week/options`); then the live board shows the week from its `ideas.json` (no page is built since 11 November, `docs/PUBLISH_BOARDS.md`), its link (`live_board.py <Monday>`) on the week's own board item `week-publish-board-<Monday>` (on him, at the top) and in `WORKBENCH.md`; the ending week's board stays read until every day on it is at 100% | Claude Code |
| Sunday, 8am (7am in winter) | The work board | One item asks the Sunday question and links to the week page (`control-center api/content/slate.ts`, refreshed every morning, done when all three days have a piece) | Control Center |
| Sunday | Control Center, the week page (`#/week`) | He picks a piece for each day, or drops in an idea to flesh out. A pick holds its day (scheduled_for) | Krish |
| Sunday, on the Monday pick | Claude Code ("Make a piece", `.agents/skills/make-piece`; from 1 November one `make-piece.yml` run per piece, never a routine) | Monday's piece is made through to its publish board: workroom, fact-checked article, visual gate, both scripts (each opening straight on the hook and closing on "The full story is free at makeyourmindup.ai.", held to a reading age of 12 and read back by two fresh readers, then sent to his teleprompter.com account: one folder for the piece, one script per cut), publish page, pack. The week's publish board is rebuilt with the picks and Monday's page and republished to its link, so its ticks stay | Claude Code |
| Monday morning | teleprompter.com on his phone or laptop, and his camera | He records Monday's two cuts, each read from its own script in Teleprompter, then drops each take as its own file at the top of the Video Engine Inbox (any name), the one way a take comes back. Then he tells Codex or Claude Code "I've recorded" | Krish |
| Within about 15 minutes of an Inbox drop | Whichever home computer is on (the recordings upload, every five minutes) | Each take reaches the engine, and the same lane places it on its piece and cut by itself (`recording_match.py --record --board --by "Recordings lane"`), stamped with the script it was read from; a take it is unsure of becomes one board item held for a session, never on his list (the session asks him in its reply) | the home computers |
| By hand only: the noon schedule is retired (Ruling, Krish, 2026-10-28: "record the entire week on a Sunday, but it does not go live until the Monday after (8 days later)"); the overnight run on a home computer is its replacement | GitHub's machine, from its Run workflow button (`.github/workflows/produce-day.yml`, `scripts/produce_day.py`; Krish, 2026-10-12: "GitHub always renders"), or `produce_day.py` on a home computer. A cut the words gate holds, or one whose receipt does not pass the delivery gates, stops the run red and sends nothing; `--file-only` files cuts already made there once their receipts pass | Waits for both takes on the day's piece, fetches them, the licensed music and the pictures from the engine, renders the story outro for the piece (each cut opens on the hook, house rule HOOK_IS_THE_INTRO), makes both cuts and their thumbnails, sends them to the post's `3 Video` folder (Library Sync puts them in Drive) and records them on the piece; a stop is one board item saying exactly what stopped. In Wave 1 no machine records a cut's review evidence, so a fresh run stops there; the session that watches both cuts records it and files them with `--file-only` | GitHub or a home computer, then a session |
| Monday (before the midday run existed) | Codex on a home computer, or Claude Code there when he asks it (`.agents/skills/produce-video`) | Places any take still unplaced; both cuts produced, each opening on its hook with nothing before it (house rule HOOK_IS_THE_INTRO; Ruling, Krish, 2026-11-12: "Nothing before the hook, ever."; the sting and the story intro are retired), with the licensed music bed under the whole cut and a thumbnail for each size, and with the audio treatment and the one animated outro card once he approves their design (house rule STORY_INTRO_OUTRO: until then production stops before the final render, saying "story outro not designed yet"); filed in the archive and the post's library folder (`3 Video`) and onto the record | Codex |
| Monday | The week's publish board, Monday's tab | He posts in the standing order and ticks each step as he goes; each tick is saved at once on the board, and the next making session copies each channel tick onto the piece (`making.py <piece> posted <channel>`) | Krish, then the next session |
| When he is ready | The week page, Wednesday's and Friday's cards | Each one's making is one `make-piece.yml` run, dispatched by the Sunday room or a press (Control Center's "Make it in Claude Code" button sends that same `make-piece` dispatch; it fires no Claude routine, and the claude.ai routine branch is retired, Ruling, Krish, 2026-12-01); it then follows Monday's path, on its own tab of the same week's board | Krish starts, Claude Code makes |

A day with nothing worth picking is a day with nothing picked; the options
never force a piece.

## Where completion is recorded

Krish, 2026-10-12: "Give me a tick box next to each one so I can tick as I
go and you can durably record that completion where it needs to be
recorded." It is recorded in three places, in this order:

1. **The week's publish board, at once.** His tick is saved in the board's
   own store (`ticks/<day>-<step>`; the article and YouTube links he pastes
   in `links/<day>`). There is one live board a week, drawn from
   the store on every read, so a tick is never lost (`docs/PUBLISH_BOARDS.md`).
2. **The piece's making record, by the next session.** At its start and
   again before it stops, every making session in Claude Code (`make-piece`,
   `plan-week`, `produce-video`) copies each channel tick onto the piece the
   board itself names for that day (the view's `pieces`; a piece posted on
   Substack is published and is still its day's piece), with `making.py
   <piece> posted <channel> [url]` (`.agents/skills/make-piece/SKILL.md`,
   "The week's ticks"). It reads this week's board and last week's, until
   every day on last week's is at 100%. Codex cannot read the board, so the
   next Claude Code session copies for it. A Record tick is information
   only, because Record is done from the takes. An untick is told to Krish
   and never removed from the record.
3. **The board items and Control Center, from the record.** The Publish
   step is done once the standing five are on the record, which closes every
   board item tied to the piece; Control Center reads the record live.

A channel he ticks in Control Center goes straight onto the record, but the
week's board does not show it: the board shows only his ticks on the board.

## Who owns what, and where things live

Krish, 2026-10-11: "I'm going to transfer all video production iteration
through to Codex, whilst Claude will remain the overall place for initial
ideation, article creation and publish board building." Two tools, one
record, one rule: **a tool never writes a step it does not own.** The owner
of every step is in the record itself (`MAKING_OWNERS` in
`apps/control-plane/api/_making.ts`, mirrored in Control Center), so the
board, the strip and both skills read the same table.

| Step | Owner | Skill | Writes |
|---|---|---|---|
| Options for the week | Claude Code (the Sunday ideas run, GitHub Actions) | `.agents/skills/plan-week` | `meta.week_option` through `/api/week/options` |
| The Sunday question and the pick | Control Center (cron), Krish | `api/content/slate.ts`, the week page | the work board's week item; the pick and its day |
| Workroom, fact-checked draft, visual gate, scripts, publish page, pack | Claude Code | `.agents/skills/make-piece` | `meta.making.workroom`, `.publish_manager`, `.visual_gate`, `.script_check`, `.pack`; the body through the engine |
| The read-back | Claude Code, at the Scripts step: two fresh readers, each an ordinary 12-year-old hearing the script once | `make-piece` ("The Scripts step", step 4), `making.py <piece> read-back` | `meta.making.script_check.read_back`: who read each cut, when, "nothing lost", and the hash of the words they heard |
| Scripts into Teleprompter | Claude Code, at the Scripts step, or any session that `teleprompter_send.py pending` shows a cut still to send; from 1 November, only on his Approve scripts press (from 12 November, or his typed approval of the scripts filed on the board: `docs/PUBLISH_BOARDS.md`, "His typed approval") | `make-piece` ("The Scripts step", step 6), `scripts/post-pack/teleprompter_send.py` | one folder per piece and one script per cut in his teleprompter.com account, then `meta.making.teleprompter` (the folder, each cut's script and title, and the hash of the words sent) |
| Record | Krish records, then drops each take in the Inbox; the home computers' recordings lane writes it, and the production session one the lane has not placed | `scripts/post-pack/recording_match.py --record`, run by `scripts/recordings-upload.ps1` at the end of every pass on either machine (`--board --by "Recordings lane"`) and in `.agents/skills/produce-video` | `meta.making.recordings`, each take with the hash of the script it was read from (`script_sha256`) |
| Video assets | ve (`python scripts/ve.py`, `docs/ve/RUNBOOK.md`) on a home computer; quick-edit (`.agents/skills/produce-video`) only as the fallback until ve passes Phase 3. Codex makes plates and devices, never a cut | `scripts/ve.py`, `.agents/skills/ve` | `meta.making.video_assets`, each cut with its thumbnail and music track; the cuts and thumbnails in the archive and in the post's library folder (`3 Video`). Never the visual gate or the pack |
| Publish board with the cuts | Claude Code | `make-piece` (last step) | the piece's record, which the live board shows (`docs/PUBLISH_BOARDS.md`); and the pack again with the cuts (`build.py --replace`, which records Visual gate and Pack, then `send.py`) when the session holds the post's working folder and the cut files |
| The week's publish board, the weekly content calendar | nobody builds it: the live board in Control Centre's Content tab draws the week from the records on every read, and `plan-week` writes the week's `ideas.json` (Ruling, Krish, 2026-11-11: one live board, in Control Centre) | the view, `GET /api/board/<Monday>/view`; `board_web.py touch` after a file changes | `python3 scripts/post-pack/live_board.py <Monday> [day]` (`docs/PUBLISH_BOARDS.md`); the old content.krishraja.com/board pages are retired and redirect to it; the week's own board item `week-publish-board-<Monday>` and `WORKBENCH.md` carry the link |
| Posting and ticks | Krish ticks on the week's publish board (or in Control Center); a Claude Code session copies each channel tick onto the piece | the week's board; `make-piece`, "The week's ticks" | the board's own store at once, then `meta.making.channels` |

Where each thing lives, and nowhere else:

| Thing | Lives in | Reached by |
|---|---|---|
| The piece and its making record | the shared database, `content_ideas` | the engine's routes only (never SQL for a body, walk log F32); Control Center reads it live |
| The work board | the engine's `work_board_*` tables | `/api/workbench` on the engine key or Krish's cookie |
| The engine key | Claude Code cloud: a network secret bound to the engine's host. Codex cloud: the environment secret. Windows home machines: Credential Manager, read by `scripts/engine.py` | never a file, a chat or a commit |
| The runner's bearer | Credential Manager on each runner machine | the recordings and library lanes |
| Control Center's secrets (access code, cron secret) | Control Center's Vercel project | its own routes; the slate cron speaks to the board on the access-code cookie |
| Recordings | the engine's recordings lane (object store plus manifest), fed only from the top of the Video Engine Inbox | the home computers place each Inbox take on its piece and cut by themselves (`scripts/recordings-upload.ps1`, then `scripts/post-pack/recording_match.py`); `scripts/post-pack/recording.py get` fetches a take by its Inbox name or by the path its piece's record holds (`recordings/<sha256>.<ext>`); never the Drive connector (10 MB cap) |
| Scripts for Krish to read while he records | his teleprompter.com account: one folder per piece ("Mon 12 Oct follow.the.money - Who gets paid for AI songs"), one script per cut ("Mon 12 Oct - 5-minute - Who gets paid for AI songs"); and the publish page's Copy | each cut's script title on the piece's making record (`meta.making.teleprompter`), shown on Control Center's Record step ("Read from Teleprompter: <title>") and on the week's publish board. Sent at the Scripts step by `teleprompter_send.py` (from 1 November, only on his Approve scripts press; from 12 November, or his typed approval of the scripts filed on the board); words that change update the same script in place, and nothing there is ever deleted |
| The week's publish board and all decisions | the engine's board tables, drawn live in Control Centre's Content tab (the old content.krishraja.com/board pages are retired and redirect there) | each week's `week-publish-board-<Monday>` item and `WORKBENCH.md`; every tool reads all six collections with `board_web.py`, following `docs/PUBLISH_BOARDS.md` |
| Licensed music | Drive, `makeyourmindup > 1 Brand kit (permanent) > Music` (`MINDMAKE_MUSIC_ROOT`), each licence certificate beside its track; the ledger `config/music-library.json` in GitHub | `scripts/quick-edit/music.py` on a home computer; only approved ledger tracks, never browsed |
| The pack, the publish page, the finished cuts | Krish's Drive library, written by his own machine from the engine's library store | `build.py`, `send.py`; the Drive folder is the canonical copy for every tool and for Krish |
| Code, rules, skills | GitHub `main` of this repository, and of `control-center` | both tools commit small and pull first; the docs steward writes `NOW.md` and the log |

What could be misread, and what stops it:

1. **Both tools think a step is theirs.** The record carries the owner;
   each skill reads `making.py <id> show` first and stops at a step that
   is not its own: `produce-video` produces nothing for a piece whose
   Scripts step is not done, and `make-piece` never writes the video
   assets. `by` on every write says who wrote it (`making.py --by`, or
   `MAKING_BY`, which each skill's first step sets; `making.py` also tells
   Codex by itself).
2. **A Codex session is asked, in chat, to touch the article or the
   approval.** The produce-video skill names what it never writes. A
   decision Krish made in words is relayed with `decided_by: 'Krish'` by
   either tool, never invented.
3. **A link only one tool can open.** Artifact links opened only in
   claude.ai, and no board or pack is a Claude artifact any more (AGENTS.md,
   rule 3). The pack in Drive is canonical, so Codex and the runner
   work from the folder.
4. **A key in the wrong place.** The engine key is never in a repository,
   a file or a chat. Inside Codex's Windows sandbox it cannot be read: the
   skill says to run outside the sandbox with Krish's approval. In Claude
   Code's cloud the proxy adds it; the container never holds it.
5. **Two sessions start for one piece.** One `make-piece.yml` run per piece:
   its concurrency group is the piece, so a second dispatch waits instead of
   running beside the first, and no routine is fired (Krish, 2026-10-29). Codex has
   no trigger from Control Center: Krish telling it he has dropped the
   takes is its signal, `recording_match.py` works out which take is which
   piece and cut, and the record shows the session making it.
6. **The slate at the wrong time.** Krish is in New York
   (`system_config.operator_timezone`; the 10 October cron wrongly assumed
   Sydney). The slate cron runs every day at 12:00 UTC (8am New York in
   summer time, 7am in winter), puts the week's item on the board only when
   it is Sunday in his zone, and only refreshes it on other days. There is
   no planning routine (Krish, 2026-10-29: "I want zero Claude routines"):
   the Sunday ideas run fires on Saturday in UTC, early enough that GitHub's
   lateness and either New York offset still put the Ideas tab live before
   06:00 Sunday; the slate needs no change, because the Sunday test reads his
   zone.
7. **A pack rebuilt without the gate.** `build.py --replace` runs the
   visual gate again, so a cut added without its logos declared refuses
   the whole pack. Only Krish's own words in `visual_gate_override` pass
   one through.
8. **A recording that never arrives, or never reaches its piece.** The
   lane sends every finished recording from whichever runner machine is
   on, within about ten minutes, and then places it (Record) by itself;
   a session fetches with `recording.py get --wait`, and a take already on
   a piece by the path its record holds (`recording.py get
   "recordings/<sha256>.<ext>"`). A take over 2 GiB never reaches the
   engine: `recording_match.py --inbox` on a home computer reads it from
   H:. A runner with no engine key or no pinned Python fails
   `install-recordings-upload.ps1`'s check, naming which; the other runner
   still places the take. A missing file is reported by step, never
   worked around through Drive.
9. **The row changes under a write.** The making route merges onto the row
   it read and is guarded on `updated_at`: a lost race comes back 409
   (`stale_row`) with nothing written, and `making.py` sends it once more
   before it reports the failure. Most other routes that write a piece's
   meta (the chat, revise, challenge, dive-deeper, score, materials, the
   fact check and others) read the row, wait on a model, then write the
   whole of meta back with no such guard. A stale copy of the making record
   in such a write is never put back over a newer one: the database keeps
   the newer record (trigger `content_ideas_keep_newer_making`, migration
   `20261012120000_keep_newer_making.sql`, live once applied), and the
   making route and the publish watcher stamp every new record later than
   the last. Those routes' own keys have no such protection, so run them
   one at a time (`AGENTS.md`).
10. **Drift between the two mirrors.** `scripts/check-make-handoff.mts`
    in Control Center fails CI when its step rules or owners differ from
    the engine's lines.
11. **A take of an older script.** Each script's words are hashed when
    they pass (`making.py scripts`), each cut keeps the time its own words
    last changed, and checking the same words again keeps those times (a
    record from before the hashes counts as changed). Each take is stamped
    with the hash of the script it was read from. When a cut's words change
    after Krish has recorded it, that take stops counting: Record shows
    "long cut recorded from an older script", `making.py scripts` asks him
    on the board, `produce-video` refuses the take, and `making.py recorded`
    will not stamp it as current without his words (`--krish-words`). A
    take recorded after the piece's record began (fixed on its first write)
    but before its cut's words last changed is asked about, never silently
    left alone; a change to one cut never makes the other's take look old.
12. **Two tools rebuilding the pack.** Only Claude Code writes the Visual
    gate and Pack steps. `produce-video` files the finished cuts and
    their thumbnails into the post's `3 Video` folder from the archive,
    only once each shape has its thumbnail and the visual gate passes for
    the videos and thumbnails, and never rebuilds the pack; `make-piece`'s
    publish board step rebuilds it with the cuts when it can.
13. **Teleprompter holds an older script.** When a cut's words change
    after they were sent, `teleprompter_send.py plan` updates the same script
    in place, sending only its text and duration, so Krish's font, speed and
    alignment stay as he set them. Every `make-piece` and `plan-week`
    session starts with `teleprompter_send.py pending`, so a change no
    session sent is caught by the next one that has the Teleprompter
    connector; a session without it says so and sends nothing.
14. **A second folder or a second script.** `plan` reads the making record:
    a piece with a folder there gets no new one, and a cut with a script
    there is updated, never created again. Before a create, the session
    lists what is there (`list_folders`, `list_scripts_in_folder`) and uses
    a folder or script of exactly that name instead. The four sends of 12
    October were made by hand: while `WORKBENCH.md` keeps their `making.py
    <piece> teleprompter CUT ...` lines and the record does not hold them,
    `pending` and `plan` print those lines and nothing else. A send that
    fails after `create_folder` is recorded with that folder (`record
    --folder ... --error`), so the next plan never makes a second.
15. **Something deleted, moved or overwritten.** Teleprompter has no delete
    tool, and the allowed calls (`config/teleprompter.json`) never include
    `move_script` or `update_folder`; an update never sends his font size,
    speed, alignment or timed speed, which are his to set.
16. **A script a 12-year-old could not follow** (house rule R7, the hard
    gate; Krish, 2026-10-12: "I can't even understand what I'm reading off
    the teleprompter. I thought we had hard gates for this?").
    `story_check.py` refuses a script with a spoken sentence over 20 words,
    more than 12 words a sentence on average, a reading grade over 6, a
    quotation over four words, or a word on its list (licensing, settlement,
    revenue, model and the rest) that its sentence does not explain, and
    `build.py` will not pack one. A formula alone misses a script that loses
    a child on its ideas, so two fresh readers hear each script once, and
    `teleprompter_send.py plan` sends no cut whose current words they have
    not passed (`script_check.read_back`).
17. **A script that does not close the way Krish ruled (2026-10-21).**
    The series line and "I'm Krish" are retired: a script opens straight on
    the hook. `story_check.py` refuses a script of a minute or more (160
    words or more) whose close is not one short beat saying the one thing
    Krish would do, in his own first person and with no list of orders, or
    that does not end on exactly "The full story is free at
    makeyourmindup.ai." (house rule SCRIPT_CLOSE; the line of 2026-10-21
    failed the voice check, Ruling, Krish, 2026-11-14). The old lead-in "Here's
    what I'd do with this info if I were you" was retired on 31 October and
    is refused. `--series` is still taken, from `making.py scripts` and
    `build.py`, and no longer checked.
18. **A tick that never reaches the record.** A tick lives only on the
    week's board until a Claude Code session copies it, at the start and
    end of every making session; Codex cannot read the board. Growth's
    write-back (`POST /api/board/<Monday>/posted`, `docs/GROWTH-HANDOFF.md`)
    and his It's live press (`docs/PUBLISH_BOARDS.md`) write the channel
    onto the record at once. Each tick is
    copied onto the piece the board itself names for its day: the publish
    watcher marks a piece published once its Substack post is live, and
    that piece is still its day's piece (the week options' `scheduled`
    list keeps it too). A tick saved for another piece is not copied, an
    untick never removes a channel, and a Record tick never writes Record.
    Last week's board is read by every session until every day on it is at
    100% (its own item, `week-publish-board-<Monday>`, stays open till
    then), so a repost Krish ticks at the weekend still reaches the record.
19. **Two boards for one week, or a rebuild that loses the ticks or a
    day.** Nothing builds a board page since 11 November (retired for good
    on 13 November): the live board draws each week from the records on
    every read, so no rebuild can lose a tick or a day
    (`docs/PUBLISH_BOARDS.md`). What follows is how the built board was
    guarded until then. One board a week, its link on that week's item and in
    `WORKBENCH.md`. Every rebuild republishes to that link, which keeps
    every tick, because the store stays with the page and each tick's id
    depends only on its day and step. A rebuild given the board it replaces
    (`--previous`) refuses to turn a day it holds into not picked, and with
    `--live` refuses a made day without its publish page, so no tab loses
    its Copy cards while he is still posting. A new board is made only on
    Sunday, for the new week.
20. **A take recorded somewhere else.** Teleprompter records nothing, and
    Descript was retired on 12 October (Krish: "Descript is permanently
    gone"). A take reaches the engine only from the top of the Video Engine
    Inbox; a take he recorded in Descript before then comes in only when he
    exports it and drops the file there.
21. **A send that keeps failing.** A failed send is recorded with when it
    failed. `pending` holds back a cut whose last send failed less than six
    hours ago, unless its words changed or Krish says go (`--retry`), so no
    session sends on every start.
22. **A take recorded that is not in the store.** `making.py recorded`
    refuses a path the engine's recordings store does not hold; the take
    reaches the store when it is dropped in the Inbox and the lane sends it.
