# Data devices: charts, maps, flows and screenshots

These eight build cards give the video engine (ve) the graphics it lacks for explaining sourced numbers, places,
processes and real screens. Each `*.fields.json` is a card's source, and `ve card` writes the `.md` beside it.
`ve-data-chart-1` was built four times on 27 December 2026 and sent back each time on its
pictures; what went wrong is now "Picture rules" in the device contract, which every card here asks for. Krish asked
for all eight that day ("Finish it all."). Each design idea comes from one or more items of the HyperFrames registry
(github.com/heygen-com/hyperframes, commit 199c12c, Apache-2.0); the cards name them and forbid copying their code or
their demo numbers.

Every registered device was read first, so that no card builds something ve already has:

| Card | What it makes | Nearest existing device, and the decision |
|---|---|---|
| `ve-data-chart-1` | New device `data_chart`: columns, bars or a line, with a callout that lands on one figure | `quota_chart` tells one fixed story, `leaderboard` prints no values and the chart in `living_screen` belongs to its dashboard, so this is new |
| `ve-bar-race-1` | New device `bar_race`: ranked bars that change places from one sourced date to the next | `leaderboard` holds two orders and no dates or figures, so this is new |
| `ve-place-map-1` | New device `place_map`: sourced places on a world outline | No device draws geography, so this is new |
| `ve-flow-connect-1` | `flat_mechanism` gains arrows that draw in order and a layout that can branch | `flat_mechanism` already has the boxes, their order and the travelling token, so this extends it |
| `ve-hub-spokes-1` | New device `hub_spokes`: one thing joined to many, each on its spoken word | `logo_orbit` keeps turning, never draws its centre and has no lines, so this is new |
| `ve-quote-note-1` | `pull_quote` gains a phrase marked in one sweep and a line to a short note | `pull_quote` already shows, speaks and sweeps the words, so this extends it |
| `ve-compare-wipe-1` | New device `compare_wipe`: a wipe between two real screenshots | No device compares two pictures, so this is new |
| `ve-photo-spotlight-1` | `photo_plate` gains a soft light that travels with its camera | `photo_plate` already pushes in to named regions, so this extends it |

The map uses the outline already in the Library, `media/world-land.svg`: Natural Earth land at 1:110 million, in the
public domain. It holds land only, with no borders or country names, so the device can place points and routes but can
never shade a country.

## How to build one

The cards may be queued together: each is built from main in its own folder. Every card adds its lines to the same
device lists and catalogue page, so the session that checks them merges one branch at a time, keeps both sides of those
lists, and writes the catalogue page again with `python scripts/ve/device_catalogue.py --render`.
Do not start while a piece is being made (the engine freeze, `config/failures.json` F33).

1. Merge this folder to main; the home computer reads each card from there.
2. `python scripts/ve.py dispatch docs/ve/cards/data-devices/<card>.md --queue` puts the card in the build queue.
3. `python scripts/ve.py lane status` shows the result. The build is checked again with
   `python scripts/ve.py verify-card docs/ve/cards/data-devices/<card>.md --cwd <worktree>`.
4. For a new device, the session that checks the build adds that device's own lines to `houseGolden.json`
   (`VE_WRITE_HOUSE_GOLDEN=1 npx vitest run apps/renderer/src/engine/houseGolden.test.ts`) and confirms that no
   existing line changed. An extension must pass that test with no edit at all. That test draws with no motion
   style, so each extension card also asks for one test under a named style that proves the old drawing is unchanged.
5. Render stills and a short clip on the drawn graphic, and show them to Krish. No piece may use a new look before
   Krish says yes to it in their own words (Gate 2, `docs/ve/SPRINT.md`).

The `cwd` line in each card is the folder on the machine that wrote it. The build queue replaces it with its own, and a
direct dispatch on another machine needs `python scripts/ve.py card <card>.fields.json` run there first.

- A year, a date or any other changing label never stands beside a title: it is read as part of the sentence (Krish, 28 Dec 2026, about the racing bars: "Who people use 2025 every week now looks wrong"). Put it on the figures' own line, smaller and quieter than the title.
