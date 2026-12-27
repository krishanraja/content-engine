---
card: ve-bar-race-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-bar-race-1
write_allow: [apps/renderer/src/engine/devices/bar_race/**, apps/renderer/src/engine/devices/registry.ts, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# bar_race: ranked bars that change places from one sourced date to the next

## Goal
Finish device `bar_race` (built once on this branch). Its state, timing and refusals are right: keep them. Its picture failed: the period sat on the title in 1920x1080, names were in the serif face, figures waited in a far column, two rows made slabs, and the source ran to two lines. Rebuild the drawing only:

- Header: the period stands at the top right in Anton at the title's size, on the title's first line. The title wraps in the width left of it, at least 32 px away. The unit has its own line under the title. The source has the last line alone.
- Rows share the height between. A bar is 72% of its row, never thicker than 110 px, and the rows are centred when that leaves room.
- The name is left of the axis and the figure 12 px right of the bar's end, both centred on the bar and moving with it. The longest bar leaves room for the widest figure.
- The highlighted row is drawn last, so it passes in front. A row that another passes over is hidden behind it: put a plain ink panel behind the highlighted row's name and figure while it moves.
- Before a highlight every bar is the grey; no bar is ever cream.

Dataset rows are labelled `<period>|<name>`, for example `2024|Alpha`. Params: `periods` in order (2 to 12), `names` (2 to 10), `show` (how many bars, at most 7) and `title`.

1. `enter`: the first period stands complete within 12 frames, its bars, names, figures and large period label included.
2. `move`: `toState` is a period. Bars change length and rank together in 18 frames from the state actually reached, even when a move interrupts another. The period label and every printed figure change once, on frame 18. That frame is the landing moment: the cue sits 18 frames before the spoken date.
3. `highlight`: `toState` is a name. Its bar turns mint and keeps that colour through every later move.
4. `exit`: gone in `MOTION.exitFrames`.

Never print a figure between two sourced ones. The scale starts at zero and is the same for every period, so growth is visible. A name with no row in a period has no bar there; a missing value is never zero. Ties keep the order of `names`. The unit and `producerLabel` stay on screen from `enter`.
Refuse with a plain error: a missing source, an unknown or repeated row, a period with no rows, a negative value, or a move to a period not listed.
Test: both aspects, a rank swap with no two bars sharing a place at rest, an interrupted move, a missing name, a tie, printed figures always equal to a dataset value on every frame, and seeking backwards.

Fixed on purpose, whatever the motion style: the 18 frames of `move`, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, the enter is `MOTION.enterFrames`.

Make index.tsx, schema.ts, state.ts, fixture.json and device.test.ts; add one line to registry.ts, the verbs to config/ve/devices.json and verbs.test.ts, and a full entry to config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. Meet every line of "Picture rules" in CONTRACT.md and test each. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/blocks/bar-chart-race`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/bar_race apps/renderer/src/engine/devices/verbs.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-bar-race-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
