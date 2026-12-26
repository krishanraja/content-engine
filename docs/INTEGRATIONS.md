# Integrations: every outside service, how it is reached, and its status

**Publish boards:** follow `docs/PUBLISH_BOARDS.md`. The one live board is Control Centre's Content tab (`config/boards.json` `live_board.url`; Ruling, Krish, 2026-11-11), drawn from this engine's view and pressed through its routes; the old pages at content.krishraja.com/board are retired for good and redirect to it (Ruling, Krish, 2026-11-13). Older Claude board instructions in this document are preserved history, not directions to synchronize artifacts.


Status: living record. Started 2026-10-09 on Krish handing over a set of keys
and connectors. This file names interfaces and holds **no secret values**, by
the same rule as the rest of the repository (`scripts/check-no-secrets.ts`).
Where a value is needed it lives in the secret store, never here and never in
chat.

Read `docs/TOOL_BANK.md` for what each tool could add. This file is only how it
is wired and whether it is live.

## Krish, please read first: the keys you pasted are now exposed

On 2026-10-09 several live keys were pasted into the chat, including three
account-level master keys (Supabase, Vercel, GitHub), an X API bearer, Exa,
Brave, a Hacker News value and, later the same day, a Google (Gemini) key. A chat transcript is not a secret store. Treat
every one of them as exposed and rotate it:

- **Rotate all of them** at the provider, then put the new values only into the
  secret store below, never back into a chat. I did not write any of them into
  this repository or anywhere else.
- **The three master keys should never be engine runtime secrets.** A master
  Supabase, Vercel or GitHub token can read and delete everything in the
  account. The engine needs far less: a GitHub token scoped to these two
  repositories (build-signals already uses `GITHUB_TOKEN`), the Supabase
  service role that is already injected at runtime, and no Vercel token at all
  for the content routes. Use the master keys once, by hand, to mint the
  narrow ones, then revoke or vault the masters. Minting them is yours, on the
  provider's own site.
- Rotation, and putting a value into the store, are actions for you on the
  official surface. A session never types a secret into a chat or a file.

## The secret store

Engine runtime secrets live where the engine runs, and never in the repository:

- **Supabase Edge Function secrets** for anything the Supabase functions call.
- **Vercel project environment variables** (`content-engine` project) for
  anything the Vercel routes and crons call.
- **Claude Code cloud environment, network secrets** for what an agent
  session sends to the engine: the engine key (`ENGINE_OPERATOR_TOKEN`'s
  value) as a Bearer secret bound to `content-engine-flame-nu.vercel.app`,
  path `/api/` (placed 2026-10-09). The proxy adds it per request, so the
  container never holds it. Vercel marks the engine key sensitive, so it cannot
  be read back from Vercel; its copies are KeePass ("Mindmake engine key
  (ENGINE_OPERATOR_TOKEN)"), Windows Credential Manager on each runner and
  this repository's GitHub Actions secret `ENGINE_OPERATOR_TOKEN`.

A session sets one only on Krish's explicit yes for that action, through the
Supabase or Vercel surface, and the value is never shown in chat. The names
below are the contract; the values are his to place.


## What happened on 2026-10-09 when the keys were placed

Krish explicitly commanded the keys be placed. The Vercel and Supabase MCP
connectors in this session turned out to be authorized only for other projects,
so neither could write to the content-engine's production project: the
Vercel connector lists `content-engine` but `get_project` and the env endpoint
404, and the Supabase connector sees a different set of projects. On his
explicit, repeated command, the four engine keys were written to the
content-engine Vercel project env with the master Vercel token he supplied,
used once for that write and never stored. The three master keys (Supabase,
Vercel, GitHub) were not stored anywhere; the engine already has a scoped
`GITHUB_TOKEN`. To let a session place engine secrets cleanly in future
without a master token, authorize the Vercel integration for the
`content-engine` project and the Supabase connector for the engine's project.

## The map

Legend: **live** (works now), **keyless** (no secret needed), **needs key**
(name reserved, value to be placed by Krish), **connector** (reached through an
MCP connector in a session, no engine secret).

| Service | How the engine reaches it | Symbolic name | Status |
|---|---|---|---|
| Polymarket / Kalshi odds | retired from the engine on 24 Nov 2026 with every call, odds reading and score (Ruling, Krish, 2026-11-24: the signature format is the 5 Whys; get rid of everything that suggests predictions, calls, dated, odds or scores); the `signals_odds` cron, `/api/content-ideas/[id]/call-market` and `/api/calls` are removed | none | **retired** |
| GDELT news velocity | `api/_signals.ts` and the `signals_news` cron; `scripts/signals/collect.py news` | none | **keyless, live** (one call / 5s per IP, spaced and retried) |
| Hacker News | `scripts/signals/collect.py hn` | `HN_ALGOLIA_KEY` (public API needs none) | **keyless, live**; the handed value placed in Vercel env, 2026-10-09; ROTATE |
| SEC EDGAR | `scripts/signals/collect.py sec` | none | **keyless, live** |
| GitHub (engine reads) | build-signals route, scoped token | `GITHUB_TOKEN` | **live**: set in content-engine's Vercel env (the health route reports it, 16 Nov 2026); never store the master |
| GitHub (place the new takes) | the Inbox job (`api/library/recordings/drive-inbox.ts`) sends a `take-copied` repository_dispatch to `.github/workflows/place-takes.yml` (`api/library/_placeTakes.ts`); the job itself uses `ENGINE_OPERATOR_TOKEN`, already an Actions secret | `PLACE_TAKES_DISPATCH_TOKEN` (a fine-grained token on this repository only, Contents: read and write, which is what repository_dispatch asks for); `CONTENT_ENGINE_REPO` overrides the repository | **needs key** (without it the Inbox job sends nothing and answers `place_takes: not_configured`; Run workflow, or the home computers' pass, places the takes) |
| GitHub (revise an off-day option) | his Improve press on an off-day option (`api/board/_presses.ts`) sends an `offday-revise` repository_dispatch to `.github/workflows/offday-revise.yml` (`api/board/_offdayRevise.ts`); the job runs Claude Code on `CLAUDE_CODE_OAUTH_TOKEN` and writes the board on `ENGINE_OPERATOR_TOKEN`, both already Actions secrets | `OFFDAY_REVISE_DISPATCH_TOKEN`, or `PLACE_TAKES_DISPATCH_TOKEN` when that is set (the same scope: a fine-grained token on this repository only, Contents: read and write) | **needs key** (without one the press answers `revise: not_configured`; his words are kept and filed either way, and Run workflow revises by hand) |
| GitHub (the cloud backup for pasted links) | the Inbox job, every ten minutes (`api/library/recordings/drive-inbox.ts`), sends a `watch-waiting` repository_dispatch to `.github/workflows/watch-cloud.yml` while a link has waited 15 minutes with nobody on it (`api/watch/_cloudBackup.ts`); its payload is a count, never a link | the same token as the row above | **needs key** (without it the job's answer says `watch_backup: not_configured`, and the workflow's own schedule, which GitHub runs about three times a day, is all that starts it) |
| Growth write-back (board ticks) | `POST /api/board/<Monday>/posted` (`api/board/_posted.ts`; `docs/GROWTH-HANDOFF.md`, "Tick the board when a post goes out"): growth-makeyourmindup ticks a day's posting box and records the channel on the piece | `GROWTH_WRITEBACK_TOKEN` (Vercel env on content-engine, and Growth's secret; opens the board routes `posted`, `pieces`, `build`, `offdays`, `offday-posts` and `judge`, and reads `edition` and `week-package`, whose answer carries Drive ids; no other route) | **needs key** (until it is set only the engine operator's key opens the route) |
| Creago (motion styles drawn on a home computer) | the Creago MCP (`creago_styles`, `creago_style`) read into `config/ve/creago-styles.json`; `scripts/ve/creago_bank.py` writes the curated styles into the motion bank; plates are drawn by the Creago client on the one home computer named in `config/ve/tools.json` `creago.host` | the Creago sign-in on that computer; `GATEWAY_CREAGO_KEY` sits in Control Center's gateway and is not called by this repository | **in the bank, drawable**: home computer registered (3 Dec 2026), client at `~/.creago/creago.py`, 15 board stills recorded |
| GitHub (this session) | the `mcp__github__*` connector, proxy-authenticated | none | **connector, live** |
| Control Center harness connector (the production cycle's connector touches) | `scripts/post-pack/touch.py`: one JSON-RPC client to Control Center's `/api/harness/mcp` for `report_to_taste_engine`, `record_harness_observation`, `find_research`, `get_engine_instruction` and its ack, `get_engine_brief`, and `reserve_credit_spend` and `settle_credit_spend` (`config/cycle.json`, `docs/SYSTEM_MAP.md`, "The production cycle"). Without the key each touch is queued in `.cache/touch/outbox.jsonl` (gitignored) and on the week's `touches.jsonl` line as `queued`, never `done`; `python3 scripts/post-pack/touch.py drain` sends the outbox once the key is there | `CC_HARNESS_KEY` (Control Center's harness key, in the environment the run uses: the Sunday ideas and make-piece workflows' Actions secrets and a session's environment) | **key in place for the Sunday run** (its 20 Dec touches queued nothing); Control Center does not expose `get_engine_instruction`, `get_engine_brief` or `find_research` to that key, so those touches are skipped until control-center allows them. Where the key is missing, touches queue and a session that holds the Control Center connector makes them itself |
| Divergence engine (formerly divergent-thinker) | `scripts/post-pack/divergent.py` to Control Center's `POST /api/divergent/content-engine`: the free `score` (anchored, no judge) and `record`, and the paid `provoke`, judged `score`, `challenge`, `map` and `diverge`, each reserved in the story score's ledger and checked against the $15 weekly chain first (`docs/DIVERGENT.md`, `docs/COST_GUARDS.md`) | `ENGINE_OPERATOR_TOKEN` | **live**; exit 2 or not served is reported skipped, never a pass |
| The humour engine | `scripts/post-pack/humour_check.py` (`doctor`, `ideas`, `labels`, `fact`, the lock and script reads), its audience the reader row in `config/beat.json` | as `humour_check.py doctor` reports | **live**; a read that cannot be asked holds the step |
| strategist, growth-makeyourmindup and makeyourmindup reads | `gh api` reads by `touch.py` (the strategist's memo, Growth's performance reviews, makeyourmindup's kill list for the drift check against `vendor/makeyourmindup/kill-list/SOURCE.md`) | the `gh` CLI's own login | **live** where `gh` is signed in; otherwise the touch is skipped and says so |
| krish-clone registry | read at its raw URL by `touch.py` (stage 7, before any synthetic face or voice) | none | **keyless** |
| Firecrawl | the `mcp__Firecrawl__*` connector | none | **connector, live** (tested 2026-10-09) |
| Exa (search like a page) | `api/_enrich.ts` (`webResearch`, the fallback behind Perplexity, already live) and `scripts/signals/collect.py exa` | `EXA_API_KEY` | **placed in content-engine Vercel env, 2026-10-09; ROTATE** (was exposed in chat) |
| Brave Search (second fact check) | `api/_enrich.ts` (`webResearch`, already live) and `scripts/signals/collect.py brave` | `BRAVE_API_KEY` | **placed in Vercel env, 2026-10-09; ROTATE** |
| X / Twitter API | `api/_signals.ts` `xRecentSearch` and `scripts/signals/collect.py x` | `X_BEARER_TOKEN` | **placed in Vercel env, 2026-10-09 (stored URL-decoded); ROTATE** |
| Gemini video understanding | `scripts/signals/video.py` (one Flash call per video, a shot list and the one change that would hold attention) | `GEMINI_API_KEY` | **placed in content-engine Vercel env 2026-10-09 and proven** (gemini-2.5-flash answered a test call); ROTATE, it was pasted in chat |
| Teleprompter (teleprompter.com) | **The server send** (Krish, 2026-10-28: "Once I approve, the two scripts will go to teleprompter", and "Server sends directly"): `apps/control-plane/api/_teleprompter.ts` `sendApprovedScripts`, which the board's Approve scripts press calls on the server (`apps/control-plane/api/board/_presses.ts`), speaks MCP to `https://app.teleprompter.com/mcp` (`TELEPROMPTER_MCP_URL` overrides it) with his personal key as a bearer. Its tools are fixed in code: `list_folders`, `list_scripts_in_folder`, `get_script`, `create_folder`, `create_script` and `update_script` (only `text` and `duration`); anything else is refused before a request. So is a send his approval does not bind: the input carries the board document his press wrote, and it must be his (`updated_by` Krish), name the piece, not be withdrawn and hold each cut's exact hash. It finds or makes the piece's folder, creates or updates one script per cut (the 15-minute feature too, only for a piece in `config/features.json`), and reads each back. **The route until the press and the key are both in place**: the `mcp__Teleprompter__*` connector in a session that holds it (Claude Code where Krish has connected it, as in the Sunday room's send, `plan-week` step 12; the GitHub Actions runs have no connector), through `make-piece`, "The Scripts step", and `scripts/post-pack/teleprompter_send.py plan`, which refuses until the board holds his approval of those exact words; its tools are `list_folders`, `list_scripts`, `list_scripts_in_folder`, `get_folder`, `get_script`, `create_folder`, `create_script` and `update_script` (only `text` and `duration`). It holds scripts only: no recording comes back from it | `TELEPROMPTER_API_KEY` (his personal key, `ttp_...`, with scripts:read, scripts:write, folders:read and folders:write; Krish makes it at app.teleprompter.com/manage/settings and places it as a content-engine Vercel secret himself, never through a chat); the connector needs none | **server: wired to the board's Approve scripts press (`picks/<day>-scripts`, read as the `approvals` view); waits on his key** (no key: the send answers `no_key`, makes no request, and the press records it); **connector, live.** Krish, 2026-10-12: "Also note that Descript is permanently gone, teleprompter.com is permanently in, connected via MCP here", on the terms "One script per cut, in a folder per piece (e.g. "Mon 12 Oct follow.the.money"). When the words change, the same script is updated in place. Nothing is ever deleted." His standing yes of that day ("Yes, automatic, Monday now") was replaced on 2026-10-28 (`config/teleprompter.json`). Monday's and Friday's four scripts were sent by hand on 12 October. Never: `move_script`, `update_folder`, his font, speed or alignment, or a deletion |
| Descript | retired on 2026-10-12, the day its lane was built (Krish: "Descript is permanently gone, teleprompter.com is permanently in, connected via MCP here") | none | **retired.** No session calls it. Its projects of 12 October stay in his Descript drive; records written that day keep a `descript` field that nothing reads |
| Publish boards | authenticated engine board API via `board_web.py`; existing access code for browser use | existing operator credential | **Live in Control Centre's Content tab** (since 11 Nov 2026), on this engine's view and routes; the old content.krishraja.com board pages are retired for good and redirect to it (308; Ruling, Krish, 2026-11-13). `docs/PUBLISH_BOARDS.md` governs every workflow. |
| claude.ai artifacts | not reached | none | **retired** (Krish, 2026-10-19; AGENTS.md rule 3): no Claude artifact, ever, with one exception: the pinned weekly standards check-in (`docs/STANDARDS-CHECKIN.md`). `scripts/hooks/artifact_gate.py` refuses every other Artifact publish and ArtifactData write. Artifacts made before then are history |
| ElevenLabs | the `mcp__ElevenLabs__*` connector (restricted: speech and transcription) | none for the connector; `ELEVENLABS_API_KEY` for the engine | **connector, live**; engine key to place for a cron voiceover |
| YouTube (reads, uploads) | the cloud account's own connector / OAuth on `krish@mindmake.co` | none | **connector, via the account** |
| YouTube Data API v3 (public reads for the hub) | `apps/control-plane/lib/hub/voices.ts`: search, video statistics and comment threads for "What people are saying" (`docs/HUB-PIPELINE.md`) | `YOUTUBE_API_KEY` (the same key Control Center's gateway reads; Krish approved the copy on 2026-12-03) | **content-engine Vercel env, production**; without it the stage does nothing |
| Apify (scrapers) | the `mcp__Apify__*` connector, or `APIFY_TOKEN` at runtime | `APIFY_TOKEN` | **connector, live**; runtime key already in use. The cloud backup for pasted links (`.github/workflows/watch-cloud.yml`) holds no Apify key: its paid runs go through `POST /api/watch/apify`, which runs content-watcher's own actors with this key, only for a cloud machine holding that link's claim, each under a hard charge cap, and under the runner's own $2 monthly ledger |
| Supabase (runtime) | platform-injected service role | `SUPABASE_SERVICE_ROLE_KEY` | **injected, live** (do not store the master) |
| Vercel | deploy only, no content-route use | `VERCEL_TOKEN` (not needed by the engine) | **not an engine secret** |
| HyperFrames (local HTML-to-video renderer) | `scripts/quick-edit/hyperframes_film.py`, kit's opt-in film backend (`MYMU_FILM=hyperframes`), the CLI pinned in `vendor/hyperframes`; telemetry forced off | none | **keyless, opt-in, off by default** (15 Nov 2026; `docs/production/HYPERFRAMES.md`) |
| Open Generative AI (muapi.ai front end) | not reached | none | **evaluated 15 Nov 2026, not adopted**: every cloud call is a paid muapi.ai credit (`docs/production/HYPERFRAMES.md`) |

## What is built, and what is next

Built on 2026-10-09 (`docs/ENGINE_100X.md`, "What is live right now"):

1. **Scoreboard odds**: built on 2026-10-09 and retired on 24 Nov 2026 (Ruling, Krish, 2026-11-24); the routes and the cron are removed.
2. **News velocity**: the `signals_news` cron sweeps GDELT and Hacker News for the pieces in play and warns on the board when a subject doubles in a day. Keyless.
3. **Gemini video reader**: `scripts/signals/video.py`, one cheap call per video. Needs `GEMINI_API_KEY` in the environment it runs in.
4. **Exa, Brave, X**: Exa and Brave were already read by `api/_enrich.ts`; X has a reader in `api/_signals.ts`. All three are also in `scripts/signals/collect.py` for a session or a runner, where the key must be in that environment.

What still waits on Krish: rotating the five exposed keys (Exa, Brave, X, Hacker News, Gemini); the same names on a runner machine if a session there needs them.

No new secret is placed, and no key is used, until Krish rotates it and says
yes to that action.
