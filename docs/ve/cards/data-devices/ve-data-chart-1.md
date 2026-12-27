---
card: ve-data-chart-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-data-chart-1
write_allow: [apps/renderer/src/engine/devices/data_chart/**, apps/renderer/src/engine/devices/registry.ts, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# data_chart: a general chart of sourced numbers, with a callout that lands on one figure

## Goal
Finish device `data_chart` (built twice on this branch). The second build fixed the stretched type but its type ate the space: columns drew almost flat, a title of 28 letters was refused in a tall frame, and the callout sat in a header far from its mark. Keep the state, measured text and tests; replace the layout.

Params: `kind` (`columns`, `bars`, `line`), `title`, `order` (2 to 8 row labels), `callout` ({row, text of at most 6 words}). Values come only from `object.dataset`.

1. `enter`: axis and labels settle in `MOTION.enterFrames`.
2. `fill`: marks grow from zero in `MOTION.countFrames`, `MOTION.staggerFrames` apart; each exact figure appears with its finished mark.
3. `highlight`: `toState` is a row label. It turns mint, the others dim to .5 opacity at least, in `MOTION.slapFrames`.
4. `mark`: `toState` is `callout`. The line and text finish exactly 10 frames after the cue, whatever the motion style.
5. `exit`: gone in `MOTION.exitFrames`.

Drawing area: x 60 to 860, y 280 to 1050 of 1080x1920; x 96 to 1824, y 96 to 780 of 1920x1080; the whole of any other box. Draw no ground of your own.

Layout, top to bottom:
- Title: display face, at most 80 px (44 in a small box), stepped down or wrapped to two lines, never over 24% of the height. Unit under it, 34 px (28 small).
- Columns and line: the callout text, 44 px (30 small), is one line straight above its own mark, moved sideways only to stay inside the area. A leader drops from the text to 12 px above the called figure and touches nothing. For a negative mark it stops 12 px above the zero line.
- The plot. Each figure sits 12 px from its own mark: 56 px (30 small), the called one 88 (44 small). Figures step down to fit 90% of their step. On a line chart figures carry an outline in `tokens.ink` so a segment never cuts one.
- Row labels 12 px under the plot, 34 px (28 small). Source at the foot, 28 px. Gaps between blocks 8 to 16 px.
- Bars: names left of the axis, figure past the bar's end, all rows filling the plot. The called row is 1.6 times as tall and its callout sits under its own bar, starting at the axis, with a 24 px leader.
- Columns 62 to 72% of their step, bars 55 to 65%, line 10 px with dots of radius 14. Marks span 86% or more of the width.
- Plot height (highest mark to lowest) is at least 40% of the area with a one line title, 32% with two or in 768x432. Bars: rows fill at least 60%. Type gives way before the plot does, to 28 px.
- A chart that fits these rules is never refused for size.
- No textLength, lengthAdjust or uneven scale. Bars and columns start at zero; a line prints its low and high on the axis unless a row already prints them. Unit and `producerLabel` show from `enter`.
Refuse with a plain error: a missing dataset or source, an unknown row, a callout over 6 words, a callout number not in the dataset.
Tests: every kind in 1080x1920, 1920x1080, 800x552 and 768x432, with titles 'Loss' and 'Companies using AI every week', 2 and 8 rows, a negative value, and the callout on the first, middle and last row. Assert the plot height floors above, the callout within one step of its mark, no overlap between texts, marks and leader, and all of it inside the area. Also zero before fill, proportional bars, the callout landed at cue + 10, one frame drawn twice the same.

Files: index.tsx, schema.ts, state.ts, fixture.json, device.test.ts; one line in registry.ts; the verbs in config/ve/devices.json and verbs.test.ts; a full entry in config/ve/device-catalogue.json, then `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/components/chart-story` and `registry/blocks/data-chart`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/data_chart apps/renderer/src/engine/devices/verbs.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-data-chart-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
