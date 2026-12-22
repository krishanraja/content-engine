# Workbench: where we are and what's next

## Start here: get the week of 28 Dec onto Krish's board (21 Dec 2026)

Nothing has been published since 13 Nov 2026, and an ideas board Krish cannot see is where the number stops. The gate for
the week of 28 Dec refuses on one cause: eight off-day memes and shorts never had their humour read, because Control
Center's daily humour cap refused the retry (`docs/plans/2026-12-28-week/run-report.md` and `gate.txt` beside it).

One press does it: Actions, "Sunday ideas", Run workflow, week `2026-12-28`, the other boxes empty. The run sees the week
is held only for those lines, runs no Claude step, reads what is unread, asks the gate again and puts the week on the
live board. That is about 50 reads, not eight: the gate names eight options, and the other options' unread lines are read
in the same pass (counted with a stubbed reader on 22 Dec; about $0.25 at $0.005 a read, and never more than $3). Or, in a session that holds the engine key, after the cap resets (midnight UTC):

```
python3 scripts/post-pack/lookalike.py prepare 2026-12-28
python3 scripts/post-pack/humour_resume.py 2026-12-28
python3 scripts/post-pack/board_feed.py gate 2026-12-28
```

The first reads his inspo sheet again (its file is never committed, and the gate needs it). When it says
`feed_fallback` the sheet could not be read: the second then reads nothing and leaves the week held, so run it again. The second reads what the
floor needs first, keeps every reading already made, stops when the cap refuses, then scores and orders the week again;
its reads cost at most $3. Then commit `docs/plans/2026-12-28-week/` through a pull request. It is done when the gate
passes and the live board shows that week's options for his Approve. If a read comes back unsupported, replace that
option; a meme is never waved through. The cap is Control Center's to change, never one to work around.

From 22 Dec a run whose reads the cap refused waits for midnight UTC when that is at most 150 minutes away, which most
runs are not near. Otherwise the next firing for that week (Saturday's second, or Control Center's on Sunday at 11:00
UTC) finishes the held week instead of building another. A person is still needed when the gate refuses something else, or
when every firing of a weekend falls on the UTC day whose cap is already spent. Neither route has run live yet.

## Story engine v5: on main, two decisions still open (26 Nov 2026)

It landed in pull request #1005 (merged 26 Nov 2026); there is no branch to pick up. What it holds: `docs/STATE.md`,
"The story engine and the production cycle". How it fits: `docs/SYSTEM_MAP.md`. The handoff as it stood before the merge:
`docs/history/2026-12-21-WORKBENCH-story-engine-v5.md`. Still open:

- **The blind proof has no result on file** (`docs/plans/proofs/2026-11-26-story-engine-v5/` holds only `PROTOCOL.md`).
  It needs its frozen SHA moved to the current engine files, then Krish's yes to the paid run (at most $10).
- **The buyer judge** (`config/beat.json` `reader.judges.buyer.flag`): Krish keeps its rewrite or retires it.
- **Some Library slots shrink below the format floor** (`config/carousel-format.json` `library_shrink_known`): raising
  their `min_size_px` is the Library's change and waits on Krish.

## Start here if you are picking up the video-production work (20 Nov 2026)

`docs/ve/handoff-2026-11-20/HANDOFF.md` is the full handoff: why this week failed, Krish's rulings, what is built, what is open, how the first piece (Mon 23 Nov) must run, what it has to prove, and how to stabilise and lock down after it. `PLAN.md` beside it is the approved plan.

## Next for a Control Center session: three cover styles must keep clear of logos under the headline (10 Nov)

The approved cover standard (`docs/production/COVER-STANDARD.md`, Krish 2026-11-09: "approve the cover standard as
written") puts the logos under the headline. `scripts/pages/receipt.py` does that only with `"headline_first": true` in a
cover's facts, because on wide shapes three skins draw their decoration over logos placed there:
`scripts/pages/skins/extruded.py` (cover, upload, share and wide, every series day: "deco on logos"),
`bauhaus.py` (wide: "deco bh on logos") and `brandbook.py` (wide, long titles: "deco slab on logos").
`neon.py` already handles it (the `logosUnder` band in its PLACE_JS) and is the pattern to copy. Done when
`c.get('headline_first')` defaults to true in `receipt.py` and `tests/series_skins_test.py` passes 10/10 with
Playwright for Python installed. Krish asked for this on 10 Nov and wants it left to that session.


[Story correction and Growth handoff, 26 Oct](docs/history/2026-10-26-story-closeout.md).

## 4 November: Wednesday 11 Nov (36886e0b, the Reiki master's No. 2) scripts on its tab (Claude Code, make-piece run)

From the signed lock, both scripts are written and recorded on the piece (Scripts: done; Workroom: done):
`docs/plans/2026-11-11-draft-script.md` and `-90s.md`. Checks, facts and two read-back rounds:
`docs/plans/2026-11-09-week/wed-scripts-check.md`. Every retelling matched; no round came back all
"nothing", so the words went to Krish. Wednesday's tab on the 9 Nov web board (build 9f6ce78a, Monday and
Friday kept) is in draft with both scripts as review boxes and one waiting line. The node kill list could not
run in the Actions run (only python3 allowed); its vetoes were checked by reading. **Next:** his Approve scripts
press (or edits); then `making.py read-back --krish-words` per cut, the creative direction, and the article.
Republishing this board: `docs/plans/2026-11-09-week/board-assets.json` maps Monday's six downloads to their
stored assets (a kept made day's Drive links need it).

## 3 November: Friday 13 Nov (f3fcd5e1, "counting rat tails") scripts on its tab (Claude Code, make-piece run)

From the signed lock, both scripts are written and recorded on the piece (`making.py scripts`; Scripts: done):
`docs/plans/2026-11-13-draft-script.md` and `-90s.md`. Checks, facts and the three read-back rounds:
`docs/plans/2026-11-09-week/fri-scripts-check.md`. Every retelling matched, but no round came back
all "nothing", so the words went to Krish. Friday's tab on the 9 Nov web board (build 9db178ac, Monday kept,
Wednesday unchanged) is in draft with both scripts as review boxes and one waiting line. **Next:** his
Approve scripts press (or edits, carried by `edit_sweep.py`); then `making.py read-back --krish-words`
per cut, the creative direction (Scripts step 7), and the article in the background. The article must not use
"tokenmaxxing is at odds with frugality": neither the CNBC nor the CIO source holds those words. Not recorded:
this run's own Actions link (the session line points at the workflow page).

## 29 October: the Sunday loop, no name, the bar, zero routines (Claude Code)

On session branch `claude/fervent-brown-d8e55b`, going to main by pull request (the ve part by hand after green CI; since 3 November every pull request merges itself, ve included, `AGENTS.md`). `NOW.md` has the detail; the plan for what follows is `docs/plans/2026-11-07-wave-2.md`, then `docs/plans/2026-11-14-wave-3.md`.

- **Rulings (Krish):** "Remember, no content refers to Krish, ever." (28 Oct); "I would much rather the engine know what kind of thing doesn't fly with me, rather than implement incredibly specific rules everywhere"; "Yes, that's the floor"; "The hook is the intro"; "FYI, I want zero Claude routines. No Claude schedules of any kind in this architecture"; "happy with $15 a week".
- **Built:** the board's five presses, script approval with the server Teleprompter send, titles and Reject with reason; the Sunday room in plan-week and the narrative lock in `making.py`; `no_name` in the copy lint, the kill list (`personal_name`), ve's lint and quick-edit's captions, with articles in "we"; `docs/production/THE_BAR.md` (eight nevers, aims, choices under test, `making.py <piece> choices`); every cut opens on its hook with the music bed under all of it; house rules `NO_NAME` and `HOOK_IS_THE_INTRO`, approved in person (`60b87ff`); `.github/workflows/sunday-ideas.yml` and `make-piece.yml` on `CLAUDE_CODE_OAUTH_TOKEN`, guarded by `tests/no-claude-routines.test.ts`; the Saturday preflight with no Claude turn.
- **Never run yet:** both workflows fail at their first step until the secret exists. (Since then: the secret was set by 30 October, and make-piece runs wrote Friday's and Wednesday's scripts on 3 and 4 November.)
- **Only Krish can:** add `CLAUDE_CODE_OAUTH_TOKEN` (`claude setup-token`) and run Actions > Sunday ideas once before Saturday 31 October; delete the two claude.ai routines; give Control Center's `GITHUB_TOKEN` Contents: write and Actions: read here; decide auto-merge for make runs and a reader for the $15 cap.
- **Dates:** the dry run, Saturday 31 October 18:00 New York; the first Sunday loop, 1 November.

## 28 October: Monday 26's cuts rebuilt on his review, on the board and in the archive (Claude Code)

- **Ruling (Krish, 28 Oct):** the first picture after the sting is a provocative motion statement, not a logo; every
  infographic must really move; the open-top box is "tacky"; one closing screen, "Ever". Memory notes:
  `video-pictures-must-move-and-open-hard`, `one-closing-screen-only`.
- **Made:** `docs/plans/2026-10-26-monday/video/motion.py` (a timeline-driven Chromium renderer: the opener, the bust and
  every drawn page as an mp4), a company card in `draw_panels.py`, his screen recording in `whatitis.py`, the house end
  card trimmed to its question screen. 5-minute 4:43.5, 90-second 1:25.7; measurements in `video/REVIEW.md`.
- **Filed:** both cuts, thumbnails and delivery receipts are in the post's `3 Video`, with the whole pack (article
  copy, web page, email preview, covers, scripts, publish kit and manager); Monday is a made day on the board
  (build 0c24f7ed, full-quality masters). Masters and share copies are also in the Drive archive. The duplicate and two
  `working` canary folders went to `_Archive/PREVIOUS VERSIONS - archive, not current, do not use/2026-10-28 moved out of 3 Posts`.
- **Accepted:** "yes, watched, I approve" and "Happy with the words on screen." (Krish, 28 Oct). His `ruling` in each
  receipt sets the words limits and names the pictures the blind model review judged unclear (long: l19-p1, l25, l27, l33,
  l36, l37; short: s07-p5); sync at 4:03 (-80 ms) is recorded, not hidden. Nothing is posted: he presses publish.

## 26 October: Monday to its one sign-off; Wednesday and Friday next (Claude)

- Monday signed ("Yes to all four, recommended title"; "All recommended"); takes placed; art drawn and filed; `docs/plans/2026-10-26-monday/CODEX_PROMPT.md` ready for Codex. Wednesday and Friday narratives interviewed and signed (`docs/plans/2026-10-26-week/narrative-wed.md`, `narrative-fri.md`). Monday's artwork sits in two library folders (canonical: "3 Posts/2026-10-26 Mon follow.the.money - Disney, Google and Character.AI/2 Covers and images/"); nothing deletes from the library, so Krish decides on the second.
- **Tools in a cloud session:** the full `requirements.lock.txt` does not install on Python 3.13 here (mediapipe 0.10.21 has no build); the transcriber works with its four pinned versions alone (`faster-whisper==1.2.0 av==18.1.0 ctranslate2==4.8.1 onnxruntime==1.29.0`). Filing sources needs `NODE_USE_ENV_PROXY=1 ENGINE_OPERATOR_TOKEN=injected-by-the-session-proxy`.

## 26 October: Friday motion v6

[Production handoff](docs/plans/2026-10-23-friday/revisions/motion-v6/BRIEF.md). [Quality gate and failed $3 calibration](docs/plans/2026-10-26-quality-evidence/README.md): eight calls, no qualification. Gates remain draft; four videos and final board incomplete.
## 26 October: production and social growth have separate owners

Superseded on 26 November 2026 (Ruling, Krish, 2026-11-26): content-engine makes every asset and Growth posts it;
`docs/GROWTH-HANDOFF.md` is the contract. Kept as the record.

Krish's ruling is recorded in docs/GROWTH-HANDOFF.md and AGENTS.md.
Content-engine alone owns production and its standards; Growth-MakeYourMindUp
owns social/posting strategy, amplification briefs, account management,
authorised automatic distribution and channel learning. The transferred
carousel rules live here in docs/CAROUSEL-STANDARD.md. Krish approved all
eight cards of Grok Bot vs Muse revision 03 on 26 October. Growth originates
amplification ideas, channel best practices and missed-placement opportunities;
content-engine supplies production execution and quality standards for all
formats. Krish now prioritises merging the engine changes, then continuing
Friday production with its existing production owner. Growth briefs receive
a checked creative package through the existing editorial/Studio path. This change updates repository guidance
only; it does not mutate a tracked Studio session, learning record or board.

The 24 October Friday-locked notes are in `docs/history/2026-10-28-workbench-24oct-friday-locked.md`.

## The idea queue: read it first

### Monday 19 October: earlier review hold resolved

The source-backed review and Krish's full-playback acceptance supersede the
older hold; see the current release entry above and its immutable receipts.
No further spend or public posting is authorised.

The week of 19 October's queue notes are in `docs/history/2026-10-27-workbench-19oct-queue.md`.

## How Krish wants to be worked with

- **Never ask Krish to open a log, Task Scheduler or a file on his computer** (Krish, 2026-10-28: "i should never really need to copy and paste log files to you like this, ever, this is ridiculous"; learning `never-paste-logs`). Read each home computer's health from the engine: `GET /api/library/recordings/lane` on the engine key gives every machine's last report, with its content watcher's last run, counts, stage and task state. If the engine cannot see something, build the report that lets it.
- **Every title earns the click, from the piece, never from nothing** (house
  rule TITLE_EARNS_THE_CLICK; `scripts/post-pack/title_check.py`). No straw
  man ("Muse isn't ChatGPT", "X vs Y isn't a fair fight"), no bare topic
  ("Three kinds of AI"), no stock phrase; name who did what or give the
  surprising number, from the checked piece. The card tool, publish page,
  cover drawer and story intro all refuse what it refuses. Krish,
  2026-10-14: "We need an anti-dumb filter ... this sort of crap cannot be
  allowed to pass in the future, ever". He liked "Muse's real rival: Siri."
  **Titles go to him as options first, and nothing is made from a title he
  has not picked** (make-piece, "Titles, headlines and headings"; config/title-verdicts.json
  holds every verdict and what it teaches; `title_check.py lessons`). Krish,
  2026-10-14: "Stop ... generating assets ... when I haven't actually
  approved your new approach ... iterate, and understand what I actually
  like, and then encode that into the system forever."
- **The publish board is the live board in Control Centre, and nothing builds it** (Ruling, Krish, 2026-11-11: one
  live board, in Control Centre; the old board is a read-only archive; Ruling, Krish, 2026-11-13: the old boards are retired for good and redirect to it). Write what its view reads and report and file
  on the piece as you work (`docs/PUBLISH_BOARDS.md`); never build, patch or publish a board page.
- Plain words. Nothing he reads may contain codes, labels, hashes, version
  numbers or project shorthand. Say what happened, what it means for him, and
  what you need from him. If a sentence would confuse someone outside the
  project, rewrite it.
- After everything you do, update the board (below), and end every reply to
  him with the link to what waits on him:
  https://controlcenter.krishraja.com/#/home?waiting=1. Update this file when
  how the work is done changes.
- Make the call and say what you assumed. Ask only when the answer changes the
  shape of the work, and offer your best guess with the question.
- Every visual, interactive or animation must make one critical point of the
  piece land faster than the words can, from its checked evidence. No
  gimmicks (`AGENTS.md`, house rule `VISUAL_EXPLAINS`).
- His decisions are his alone. Record one only when he made it in words, with
  `decided_by: 'Krish'` (`AGENTS.md`).
- Pick stories people find fascinating and aspirational, never dull. His
  words, 2026-10-06, turning down the Salesforce piece: "We need to permanently
  shift focus away from things as boring as this towards things that are more
  fasincating and aspirational, like AI content creation for example". That is
  a bar for how a story is told, not a list of topics to leave out: no topic is
  banned any more. Ruling (Krish, 2026-12-04): sliders replace the bans; the
  reader is business leaders broadly, and one curation mix of bucket shares,
  set by him and versioned, steers every stage. Which kinds of story reach the
  board is his mix (Control Centre, Content, Settings): a bucket at 0 is left
  out, and the Sunday ideas run fills the days from the shares in force
  (`plan-week`, step 3; `.agents/skills/plan-week/references/beat.md`).
- **Always the big picture, never the small headline.** His words,
  2026-10-09, on the Friday workroom: "We need to always focus on the bigger
  picture, never the one small picture temporary news headline - make sure you
  ALWAYS remember this". A week's headline is evidence inside the bigger
  story, never the story (house rule `BIG_PICTURE`). The session that broke
  it built a whole piece around one report about AI plan value when he had
  asked for "why there are so many models now, and what that actually means".
- Every piece, its video and its posts answer three questions: what it means
  for the consumer, what it means for someone starting or building a
  business, and how the old way is changing, creatively and in who gets paid
  (house rule `THREE_LENSES`). Every visual uses the real logos of the
  companies it names. Every cover and thumbnail is the Receipt: a real proof
  from a checked source, the wordmark and the logos, never his face (`THE_RECEIPT`, 2026-11-02;
  `scripts/pages` cover facts, `"proof"`).
- Every video script opens straight on its hook, with no series line and no
  "I'm Krish" anywhere (house rule `SERIES_OPENER`, as changed on 2026-10-21).
  And an ordinary 12-year-old must follow every script heard once. His words:
  "Every single script should be understandable by a 12-year-old. I can't
  even understand what I'm reading off the teleprompter. I thought we had
  hard gates for this?" (house rule `R7`, now a hard gate: `story_check.py`,
  then two fresh readers; `make-piece`, "The Scripts step").
- Every video, in every format, gets its audio treatment and an animated
  outro card made for its own story; the animated story intro was retired on
  2026-10-29 (house rule `HOOK_IS_THE_INTRO`). From 2026-11-05 to 2026-11-12
  the 16:9 long cut of a series piece opened on the house sting; it is retired
  for good (Ruling (Krish, 2026-11-12): "Nothing before the hook, ever. Remove the sting exception for good."; `config/intro-sting.json`): every cut opens on its
  hook, and nothing goes before it.
  His earlier words, 2026-10-12: "when the videos come back bear in mind that I want a proper
  animated branded intro to this specific story visually, the audio
  treatment, and then a proper animated outro card. Across all formats, and
  this should be part of the system moving forward." Design comes first and
  is his to approve; until then no cut is finished (house rule
  `STORY_INTRO_OUTRO`, `config/story-intro-outro.json`).
- He reads his scripts in teleprompter.com and drops each take at the top
  of the Video Engine Inbox. His words, 2026-10-12: "Also note that Descript
  is permanently gone, teleprompter.com is permanently in, connected via MCP
  here". A script goes there only once he approves its exact words (his
  words, 2026-10-28: "Once I approve, the two scripts will go to
  teleprompter"; `teleprompter_send.py plan` refuses until he has), one
  folder per piece and one script per cut, updated in place, and nothing
  there is ever deleted (`AGENTS.md`, `config/teleprompter.json`).

- Never hand him a blocker you have not checked is real, and never one a
  session can clear itself. His words, 2026-10-12, after a session relayed
  the runner's "Drive unavailable" light as his to fix: "I find it a bit
  ridiculous that you're bringing me this blocker. I think you've done this
  before and you just eventually realised you're making a mistake so you
  need to fix this." Both home computers had Drive working. The runner's
  `drive_state` light is not proof: check it on the machine before saying
  anything.
- **Any machine makes the videos; nobody is ever sent to a home computer.**
  His words, 2026-10-12: "the audio is literally in the drive connected here
  via MCP and also on Google drive, what the fuck is happening here? record
  this capability of yours so you do not whine about this ever again". What
  every session can do, in the cloud as anywhere:
  - his takes: `python3 scripts/post-pack/recording.py get recordings/<sha>.<ext>`
    (the path is on the piece's making record; the Inbox lane uploads every
    take to the engine within minutes);
  - the licensed music: `python3 scripts/quick-edit/music.py fetch`, then
    `MINDMAKE_MUSIC_ROOT=<the folder it prints>` (both home computers publish
    it to the engine's library every pass, `music.py publish`);
  - a post's pictures: `GET /api/library/file?path=3 Posts/<post>/2 Covers and
    images/<name>` (or the board's own copies);
  - the tools: `pip install faster-whisper==1.2.0 ctranslate2==4.8.1 av==18.1.0
    playwright`, `npm ci`, `MYMU_BROWSER=/opt/pw-browsers/chromium` (a link to the container's Chromium);
  - the piece's own outro (the story intro is retired): `scripts/quick-edit/story_io.py props --plan
    <plan>` then `render --only outro-16x9,outro-9x16`.
  Then kit.py, make.py, the thumbnails, send.py and making.py as
  `produce-video` says. The production run (`.github/workflows/produce-day.yml`,
  `scripts/produce_day.py`) does all of it on GitHub's machine (his choice:
  "GitHub always renders") from its Run workflow button, by hand only since
  the 28 Oct ruling ("record the entire week on a Sunday, but it does not go
  live until the Monday after (8 days later)"); it stops red when a gate
  holds a cut, and in Wave 1 always before filing, since no machine records
  the review evidence yet.
- Epidemic Sound gives no per-track licence number. His safelisted channels
  are the licence record (`config/music-licences/`, screenshot of 12
  October); never ask him for licence details again. LinkedIn and every
  other platform need no safelisting (Epidemic's own screen, second
  screenshot there).

## This week's publish board

The live Publish Board is Control Centre's Content tab (Ruling, Krish, 2026-11-11: "your version of the publish board
is 1000% where everything wires in to fresh and live and accurately"): https://controlcenter.krishraja.com/#/content?week=<Monday>&day=<mon..sat>
(`python3 scripts/post-pack/live_board.py <Monday> [day]` prints it). Every link a session gives Krish to the board is
that one. The old board pages at content.krishraja.com/board are retired for good and every old address redirects to
the live board at its week (Ruling, Krish, 2026-11-13). Update the board by writing what its view reads
(`GET /api/board/<Monday>/view`: the pieces' records, his presses, the week's `ideas.json` on main or
`offday-revise/<Monday>`), then `board_web.py touch <Monday>` when only a file changed (`docs/PUBLISH_BOARDS.md`, "One
live board"). Never build or publish a board page. The dated notes of 12 to 18 October that stood here are in
`docs/history/2026-11-13-WORKBENCH-old-board-notes.md`.

One live board a week, drawn from the records on every read (`docs/PUBLISH_BOARDS.md`). Krish ticks there as he goes; every making session in
any tool copies his channel ticks onto the pieces at its start and before
it stops (`make-piece`, "The week's ticks"). Each week's board has its own
board item, `week-publish-board-<its Monday>`, with the same link. Sunday's
run puts the new week's line here and moves this one under "Last week's
publish board", which every session's tick copy still reads until every
day on it is at 100% (Friday's reposts go out at the weekend).

- Week of 7 to 12 December (recorded from Saturday 28 November): https://controlcenter.krishraja.com/#/content?week=2026-12-07. Planned in a Claude Code session on 27 and 28 Nov (the Sunday ideas run had failed its gate five runs running): 7 hero options with a business lens each, 10 Tuesday and Thursday options, 9 meme templates and 5 Saturday good-news carousels. 11 memes and shorts carry "Humour not read" or "Humour not passed" on their cards (Ruling, Krish, 2026-11-28: land them marked). Board item `week-publish-board-2026-12-07`. The weeks of 23 and 30 Nov are on the live board at their own week.
- Week of 2 to 6 November: https://controlcenter.krishraja.com/#/content?week=2026-11-02.
- Week of 9 to 13 November (recorded from Sunday 1 November): https://controlcenter.krishraja.com/#/content?week=2026-11-09.
- Week of 16 to 21 November (recorded from Sunday 8 November): https://controlcenter.krishraja.com/#/content?week=2026-11-16. Ideas tab
  live from 7 Nov (Sunday ideas run 42392494486, dispatched on Krish's ask). Researched with web search only: Drive and
  Firecrawl were not connected, so the Cold Ideas & Inspo folder was not read. Saturday 21 Nov's good-news stories: the
  Thursday run is retired (Ruling, Krish, 2026-11-11: the ideas board fills once a week in full, Saturday's good news
  included), and this week was planned before that, so they are found by hand: the live board's "Find the stories now"
  press on Saturday 21 Nov (`saturday-goodnews.yml`), any day before then. From the week of 23 Nov the Sunday ideas run
  finds them.
- Earlier weeks (12 October to 30 October) are on the live board at their own week. The old board pages at
  content.krishraja.com/board are retired for good and every one of their addresses redirects to the live board at
  its week (Ruling, Krish, 2026-11-13); what they held is in the board's store, read below, and what was retired is in
  `docs/history/2026-11-13-old-boards-retired.md`. The week of 12 October kept 18 ticks, three saved edits and 24
  comments; the week of 19 October its three picks, eleven queue decisions and 28 comments.
- Read edits and full comment threads through `board_web.py read WEEK COLLECTION`
  along with ticks, links, picks and queue. Apply Krish's words to source drafts
  with the existing script-change and making-record attribution rules (no
  page is rebuilt since 11 November). Original Claude addresses remain in
  `config/boards.json.weeks` for provenance, not for ongoing synchronization.


## The board: what is waiting on Krish, in progress and done

The live list lives in the shared database, not in this file. What is
waiting on Krish is his one list on Control Center's Home
(https://controlcenter.krishraja.com/#/home?waiting=1), where he clears, bumps
or purges it; that is the link to give him. The whole board, in progress and
done too, is a log at https://controlcenter.krishraja.com/#/board. Every
session, in Claude Code or Codex, reads and writes it through the engine:

- Read it: `python3 scripts/engine.py GET /api/workbench --full` (`python` on
  Windows).
- Add or change items (up to 50 at once; an existing item changes only the
  fields you send):
  `python3 scripts/engine.py POST /api/workbench @items.json` with
  `{"action": "upsert_items", "client": "codex", "items": [{"id": "p3-record", "lane": "on_you", "rank": 2, "area": "Article 3", "title": "Record both cuts from the scripts", "detail": "...", "only_you": "face", "link": "https://...", "link_label": "Open the scripts", "idea_id": "<the piece's uuid>", "closes_on": "record"}]}`.
  Lanes: `on_you`, `in_progress`, `done`, `archived` (hidden). Ids are
  lowercase words joined by hyphens. Links must start with `https://`.
- Change the headline or the status lights: `{"action": "set_state",
  "headline": "...", "signals": [{"label": "Home computer", "state": "ok",
  "text": "On and ready"}]}` (state is `ok`, `warn`, `bad` or empty).
- **Replies are retired; his words about an item arrive as its `said`
  notes.** Control Center has no reply box any more. What he says about a
  board item comes in through Control Center's one door, and its filer keeps
  it as a note on that item. `GET /api/workbench` returns them on each open
  item as `said: [{ "part_id", "excerpt", "at" }]`, newest first, at most
  10 (a purged note is gone; `said_read: "failed"` means they could not be
  read, and the board still loads). Read an item's `said` notes before you
  work it, and act on them. Never answer them: they are his words to the
  system, not a question to you. Never leave an item waiting for his words:
  an item on him ends when it closes itself or when he clears, bumps or
  purges it on his list, and a question only his words answer is asked in
  your reply to him. The engine
  refuses the reply action (`410 replies_retired`) and an item with a
  `"prompt"` (`400 prompt_retired`; `"prompt": null` clears an old one).
  The replies he wrote before stay in `replies` (`unseen_replies` counts the ones no
  session has acted on; `{"action": "mark_seen", "ids": ["<reply id>"],
  "client": "codex"}` after you act on one). The engine key can never write
  one: a session must never put words in his mouth.

Set `"client"` to `"codex"` or `"claude_code"` so the board says who changed it.
Write every item in plain words: what happened, what it means for him, and what
you need from him.

**Every item says how it ends. Record the fact; the check closes it. Close
only items you hold (`closes_on` `session`).** Krish, 2026-10-11: "I am
happy to Clear(complete)/Bump/Purge things off my lists as I go but the rest
should be automatically done." Step 4 of his operating system is one
done-check sweep in Control Center (`api/_doneChecks.ts`) that ends every
item by its kind. The kinds (`closes_on`), with what each needs:

- a making step (`workroom`, `draft`, `visual_gate`, `scripts`, `pack`,
  `record`, `video`, `publish`) or `published`: the piece's `idea_id`;
- `week_planned`: the week's planning item alone (`week-<its Monday>`);
- `week_published`: the week's publish board alone
  (`week-publish-board-<its Monday>`); the sweep closes it once every
  picked day is at 100% on the record, so no session moves it to done;
- `share_image_changed`: `"close_ref": {"url": "<the post>", "was": "<the
  file id of the share image it shows now>"}`;
- `job_ok`: `"close_ref": {"job": "<the job>", "after": "<a time a clean
  run must be newer than>", "probe": "dry"}`;
- `post_matched` (the watcher's `post-<id>`, with `"close_ref": {"url"}`)
  and `take_placed` (the recordings lane's `take-<sha12>`): machine
  questions, held for a session, never on him;
- `session`: work you hold; you close it, or the sweep lets it go after 7
  untouched days;
- `his_word`: nothing can see it done, so only his Clear ends it, and only
  he puts one on his list (his cookie, his words relayed, or Control
  Center); an agent gets `409 his_word_is_his`.

The engine refuses, by name: an open item, new or edited, from anyone, with
no kind (`400 open_needs_closes_on`); a session closing an item that is not
its own work, that is anything but `closes_on` `session` (`409
check_closes_it`: record the fact and leave it); a session turning an open
item that closes on a check's kind into `session` work, relayed or not,
which would let it close the item next (`409 kind_is_the_checks`; a close
Krish made is relayed as the close itself); a session reopening an item
a check closed (`409 check_closed_it`; only Krish does, by his Undo or his
words relayed); a kind on an open item without what it needs
(`400 close_ref_invalid`); an item whose piece step it can already see done
(`409 already_done`: nothing waits); a close or reopen relayed with
`decided_by: 'Krish'` without his exact words in `"said"` (12 to 287
characters; `400 relayed_close_needs_his_words`), which are kept on the item
as `closed_proof`; and a `closed_proof` from anyone but the sweep (`400
closed_proof_is_the_checks`). The sweep writes as client `done_check`, one
item a call (`400 done_check_one_item`): it only closes an open item that
says how it ends and is not `his_word`, with its proof, recorded as `check:
<kind>` (`409 done_check_only_closes` otherwise, and when another writer
closed it first). A database refusal names its
constraint (`board_write_failed`, `code`, `constraint`). The database holds
the same rules: every open item says how it ends
(`work_board_items_open_says_how_it_ends`), and a trigger
(`only_a_check_or_krish_closes`) lets only Krish, a check with its proof, or
a session on its own work move an item to done or archived. Nothing else in
the engine closes an item (`scripts/check-one-close.ts`, in `npm run
verify`): the making route, the publish watcher, the recordings lane, the
purge and the midday run record what happened, and the sweep closes.

**An item about a piece names the piece, so it closes itself** (Krish,
2026-10-11: items "should really be chalked off automatically when we are
done with a publish flow"). Give it `"idea_id": "<the piece's uuid>"` and
`"closes_on"`: a making step (`workroom`, `draft`, `visual_gate`, `scripts`,
`pack`, `record`, `video`, `publish`) or `published`. Control Center's
done-check sweep closes it once that step is on the piece's making record,
closes every item tied to a piece once its publish step is done (the
standing five ticked: Substack, YouTube, Shorts, TikTok and Instagram;
Krish, 2026-10-11), and lets them go when the piece is dropped, absorbed or
buried. A making write asks the sweep to look at the piece's items at once
(`apps/control-plane/api/_controlCenter.ts`), so an item leaves within
seconds; otherwise the sweep looks every 15 minutes. The Substack post alone
ends only the items whose `closes_on` is `published`, so use `published`
only for an item about the Substack post itself; an item about the reposts
uses `publish`. A piece made before the making record existed (no step a
session wrote, at most the watcher's Substack tick) still ends everything on
the Substack post. The publish watcher (`/api/publish/watch`, hourly) learns
a piece is published from the publication's own archive, so Krish never has
to say so; a post whose title matches no piece becomes one item in progress
for a session (`post_matched`), which closes itself once the post is
recorded on its piece (`making.py <piece id> posted substack <link>`) and
the watcher matches it. A machine question with no piece to end it (an
unmatched post, `post-<id>`, or a take with no piece, `take-<sha12>`) that
no session touches for a week is let go by the sweep. A session that hears
from Krish that something is done relays his words (`decided_by: 'Krish'`
and `"said"`); a session closes by itself only its own work. Never leave an
`in_progress` item behind you: when you stop, it is closed (your own work),
handed on with a kind that says how it ends, or back on him.

**An item waiting on him is ready for his list, or it is not written**
(Krish, 2026-10-11: one list, holding only what he alone can do, what is
prepared, and what says how it closes itself; and "you are just capping
the garbage. Surely we need to not have garbage."). Give every `on_you` item
all three:

- `"only_you"`, why only he can do it: `send`, `post`, `spend`, `delete`,
  `permission`, `credential`, `face` (his face and voice), `login` or
  `judgment` (his call).
- `"link"`, an `https://` link to the prepared thing he acts on (the script,
  the draft, the page), with a short `"link_label"` for its button. A typed
  answer is not a link.
- `"closes_on"` with what its kind needs (above): a piece's step with the
  piece's `"idea_id"`, so the sweep closes it when that step lands; the
  week's planning item (`week-<its Monday>`) with `"week_planned"`, which
  Control Center closes once every day has a piece; the week's publish board
  with `"week_published"`; `"share_image_changed"` or `"job_ok"` with their
  `close_ref`; or `"his_word"`, which only he puts there. Never `session`,
  `post_matched` or `take_placed`. A `judgment` item needs one of these
  closes too.

The engine refuses an `on_you` write that lacks any of them, checked with
what the item already holds, so a partial edit of an item on him counts too
(`lane_if_new` is held to it for a new item): `400` with `on_you_needs_only_you`,
`on_you_needs_link`, `on_you_needs_closes_on`, `on_you_needs_idea_id` or
`on_you_needs_close_ref`, and a
`detail` naming the values allowed. Keep such an item `in_progress` until it
has them. A job only he can do that nothing can see finished (a login, a key
only he can change, an email only he can send) gets a check kind when one can
see it (`share_image_changed`, `job_ok`), else stays `in_progress` with
`session` until he says, in your reply, that it goes on his list as
`his_word`. The database holds the same rule
(`work_board_items_on_you_is_ready`, migration `20261013093000`, rewritten
per kind by `20261022091000`), the
week's close on the week's item alone included: when it is applied, every
item on him that fails it moves to `in_progress`, its detail starting "Held
from your list on <date>: it" and the gates it fails in Control Center's
own words ("does not need you", "is not ready for one press", "does not say
how it closes itself"). The engine's own tools never put a question on him:
nothing he can press answers which take a recording is, or which piece a
post is, so the recordings lane and the publish watcher hold those in
progress for a session, which asks him in its reply. The sweep closes a
take's once the take is on a piece, and lets one go once the lane notes no
waiting piece can be it (`"close_ref": {"no_piece": true}`); it closes a
post's once a piece holds the post; and it lets either go after a week
untouched (above).
`bumped_until` is written by his Bump; leave it alone.

**An item Krish closed himself stays closed** (his Clear or Purge in Control
Center, or a close you relay from his words with `decided_by: 'Krish'`). The
engine key cannot move it back to `on_you` or `in_progress`: the write is
refused with `409 krish_closed_it`. The board keeps who closed an item in
`closed_by`, so your later edits to it (a line in its detail, done to
archived) do not change that. If something new needs him, write a new item.

## Pick up from any tool

Everything that matters lives in two places every tool can reach: this
repository on GitHub (code, rules, this file) and the shared database (the
articles, Krish's decisions, each channel's rules). Nothing important lives
only in a chat.

| Tool | What it can do | What it needs |
|---|---|---|
| Claude Code on the web, desktop or phone | Everything except running the video studio | This repository, and the engine key as a **network secret** in the cloud environment (done 2026-10-09): Bearer, allowed website `content-engine-flame-nu.vercel.app`, path `/api/`. The session's proxy adds the key to every engine request; the container never holds it, and `scripts/engine.py` works with no key set |
| Codex in the cloud | The same | This repository connected, and the same secret in the Codex environment |
| Claude Code or Codex on either Windows home computer | All of the above, plus the video studio (`docs/ENGINE_SESSION.md`) | Run `scripts/engine-key.ps1` once on that machine (the engine key then lives in Windows Credential Manager and the helper reads it from there). Work in Krish's own copy at `C:\Users\krish\dev\content-engine`, where he keeps his repositories, never in the runner's folder (`Documents\MindmakeVideoStudio\runner-source`), which must stay untouched. In Codex, run the engine helper and `git pull` or `git push` outside the sandbox (ask for escalated permissions; Krish approves): Codex's sandbox runs as a separate Windows user that cannot see the key or reach the internet |
| A plain chat (Claude.ai, ChatGPT) with no repository | Talk and plan only | Paste this file in |

To start a session in any of them: read `AGENTS.md`, then this file, then do
the top item that is not waiting on Krish. Before you stop, update this file.

Claude Code works from the same rules and skills as Codex. `CLAUDE.md` imports `AGENTS.md`
and adds only what is particular to Claude Code: which doc to read for which task, the
models (Opus, with `repo-scout`, `executor`, `reviewer`, `ve-assets`, `ve-critic` and `thumbnail-critic` subagents in `.claude/agents/`), the
hooks that refuse secrets and North Star edits and put every publish, send or taste-rule edit to
Krish in person (`.claude/hooks/`), and the checks. To find code, search `docs/REPO_MAP.md`
(`npm run repo-map` keeps it current) rather than opening files. `docs/ENGINE_SESSION.md`,
"Running from Claude Code", has the session loop. The handover for the job that set this up is
`docs/handovers/2026-10-19-claude-code-parity.md`.

Krish starts a session by pasting this:

> Continue the Mindmake content engine. Read AGENTS.md and WORKBENCH.md, then
> read the board. Tell me in plain words what is waiting on me and what you
> will do next, then do the top thing that is not waiting on me. Update the
> board and WORKBENCH.md before you stop, and end every reply with the link to
> my list.

He may add a line saying what he wants today; that comes first.

Talk to the engine with `python3 scripts/engine.py METHOD PATH [body]`, for
example `python3 scripts/engine.py GET "/api/content-ideas?id=<id>"`. On
Windows the command is `python`, not `python3`. It reads the key from
`ENGINE_OPERATOR_TOKEN`, or on a home computer from Windows Credential
Manager, and never prints it. In Claude Code's cloud it needs neither: the
network secret supplies the key on the way out. When it has no key it says why and what to do;
inside Codex's sandbox on Windows, that means running it again outside the
sandbox with Krish's approval. Never ask Krish to paste the key into a chat.

**Every post's assets go into Krish's asset library the same day.** Krish,
2026-10-06: "I want every single asset in there, permanent and for individual
posts, categorized properly, clear what to use them for, and every new post
gets its own new folder with all assets including the article HTML I can copy
paste, video scripts, etc etc". In any tool: pack each post's launch set
(the page and Substack copy, the cover and pictures, the video script, the
YouTube and Substack words, the finished videos, the LinkedIn post) with
`python3 scripts/post-pack/build.py post.json` and send it with
`python3 scripts/post-pack/send.py <pack folder>` the same day it is made. A
brand kit change goes with `send.py --brand-kit <kit folder or zip>`. Krish's
always-on Windows machine writes them into the makeyourmindup folder on Drive
within about ten minutes. The architecture doc's rule 0a.5 says agents never
write into his Drive; this is his explicit instruction for that one folder,
carried out by his own machine, and it covers that folder only. Details and
the one-time install on his machine: `scripts/post-pack/README.md`.

**A recording Krish drops in the Video Engine Inbox reaches any session.**
Krish, 2026-10-06, after a session told him it could not reach his file:
"figure out how to never make that error again". Fetch it with
`python3 scripts/post-pack/recording.py get "<file name>"` (`--wait 15` for one
he has just dropped; `list` shows what has arrived). Both runner machines send
every finished recording to the engine within about ten minutes, whichever is
online. The Drive connector caps downloads at 10 MB, so never take a recording
from Drive and never tell Krish one cannot be reached; if it is missing, say
which step failed. The lane has run on both machines since 2026-10-06
(`scripts/post-pack/README.md`, "Recordings: from the Inbox to a cloud
session"). Which take is which piece and cut needs no file name:
`python3 scripts/post-pack/recording_match.py` works it out from his opening
words, and the `produce-video` skill takes it from there. The home computers
also place each take on its piece and cut by themselves at the end of every
pass, and a take already on a piece is fetched by the path its record holds
(`recording.py get "recordings/<sha256>.<ext>"`). This is the one way a take
comes back: Teleprompter holds his scripts only, and Descript, which was to
bring takes back, was retired on 12 October.

## Latest handoff

- 2026-10-29 (the secret has been set since; see the top two entries): **The Sunday loop is built and waits on one secret.** Everything in the 29 October section above is on `claude/fervent-brown-d8e55b`; `npm run verify` passes except `tests/quick-edit-mix.test.ts` (this container's ffmpeg 6.1.1, the repository pins 8.1.2). **Next:** Krish adds `CLAUDE_CODE_OAUTH_TOKEN` and runs Sunday ideas by hand once before Saturday 31 October; then the dry run, the first Sunday loop on 1 November, and Wave 2.

- Older handoffs (12 to 23 October): `docs/history/2026-10-18-WORKBENCH-handoffs.md`. This section holds only the newest one: when you write a new handoff, move the one it replaces to the top of that file (G11, `scripts/check_workbench.py`).

## What costs money

Krish pays for the model only when the engine calls it. A session's own
thinking runs on his Claude or Codex subscription. Measured over the 14 days to
2026-10-02 (`meter_daily` in the database):

| What | Cost |
|---|---|
| Judges scoring new ideas on a timer | $39.34 |
| Control Center's people, growth and strategist features | $17.87 |
| Fact checking (mostly repeated checks on articles 1 and 3) | $15.06 |
| Writing and rewriting articles | $2.52 |
| Everything else on the model | about $11 |
| Apify (LinkedIn and job scraping, not the model) | $33.10 |

Writing is cheap; keep it in the engine, where Krish's rules and his edits
teach it. The timer judges are the biggest cost and run whether or not anyone
is working. Before you run anything that spends, check this table is still
true.

One Article 1 fact-check run completed on 2026-10-03 after this table's
measurement window. Its exact meter delta has not yet been read back.

Measured again over the 7 days to 2026-10-15 (`meter_daily`, provider
anthropic): $45.51 in all. The fact gate was $21.39 of it (4,367 calls:
on-file $11.99, second look $4.21, extract $3.30, entail $1.89): 59 paid runs
on 13 and 14 October, mostly run, fix one number, run again. (Unchanged
sentences already keep their verdict: carryForward, walk log F52.) Since
2026-10-15 the free GET of the fact check returns `precheck`, and
`engine.py` refuses a paid run while any stated number is on no filed source
(`--despite-precheck` overrides); the gate's own checks are unchanged. The AEO probe (AEO-Engine on GitHub Actions, about 96 web-search probes) was
$9.87; it now runs fortnightly (odd ISO weeks, next 25 October; AEO-Engine
`6041cb5`). The editorial radars were $3.48, and the eight timer judges
were about $3. This chat-side work runs on Krish's plan, not on API credits.
Krish (2026-10-15) asked for "optimizations we can make".

18 October, Friday's article: four fact-check runs cost $4.07 (about $1 a run once 62 sources were filed),
against an estimate of about 20 cents for the last one. Two causes, for the cost audit: the on-file check sends
the whole source set with every claim, so filing more sources makes every check dearer; and the second look
re-reads every leftover sentence on every run, with nothing carried. Estimate a rerun from the meter's last
run, never from the count of fresh sentences.

Plan usage (the sessions themselves), 18 October: `docs/COST_AUDIT_2026-10-18.md`. One six-day session read
1,086M tokens because every step re-reads a context that sat at a median of 459k; the fix is one fresh session per job.

Cost guards, 18 October (`docs/COST_GUARDS.md`): G1–G8 and G11 built on branch `claude/token-efficiency-content-dfb8q7`
(context ceiling, budget against the meter, rerun ceiling, second look carried, no board reads, agent gate, quiet
scripts, Sonnet for produce-video, a lean workbench). Phase 2, the same day, merged to main with the rest: G12
(Perplexity and OpenAI metered; each fact-check run's calls stamped with piece and run), G9 is main's (996544a, kept: `{action:'sign_off', decided_by:'Krish', lines:[{sentence, said}]}`; this branch's
stricter version, which refused a contradicted line, was withdrawn before the merge) and G14 (make-piece and produce-video split into a core plus
`references/`, checked by `scripts/check_skill_core.py`). Done 18 October on his answers: the
`meter_events` migration is applied (read back); G13 dropped, the nightly sweep stays; G9 now refuses a contradicted
line; the cost gate has no context ceiling and never blocks a database tool. Waiting on Krish: (1) three sign-offs on
piece `904658db` made before the G9 ruling are on contradicted lines, left as they are until he says; (2) the first real fact-check run after this
(his approval for the spend) is the live proof: `fact-gate-on-file` cache writes about one source set a run.
