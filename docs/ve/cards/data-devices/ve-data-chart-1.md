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
Finish device `data_chart` (built four times on this branch). Columns are right: keep them as they are. Four corrections only:
1. Bars: a bar is 60% of its row's height and the called bar 80% of the same height, vertically centred on its name and figure. The gap under the callout equals the gap between other rows, so the called row is only as tall as its bar, 8 px, the callout and one gap.
2. Line: every dot is fully opaque, in one flat grey made by mixing cream into ink, so no line shows through it.
3. Columns and line: the callout sits 16 px, not 8, above any neighbour's stack.
4. The floor for 768x432 with a negative row is 20%; the test expected 28% there and failed.

Params: `kind` (`columns`, `bars`, `line`), `title`, `order` (2 to 8 row labels), `callout` ({row, text of at most 6 words}). Values come only from `object.dataset`.

1. `enter`: axis and labels settle in `MOTION.enterFrames`.
2. `fill`: marks grow from zero in `MOTION.countFrames`, `MOTION.staggerFrames` apart; each exact figure appears with its finished mark.
3. `highlight`: `toState` is a row label. It turns mint, the others dim to .5 opacity at least, in `MOTION.slapFrames`.
4. `mark`: `toState` is `callout`. The line and text finish exactly 10 frames after the cue, whatever the motion style.
5. `exit`: gone in `MOTION.exitFrames`.

Layout of columns and line. Never force the plot upward; solve its height:
- `top` is 8 px under the unit. The source sits at the foot. Row labels end 8 px above it. The plot's lowest edge is 12 px above the labels, or, when the lowest row is negative, 12 px above that row's figure, which sits 12 px above the labels. With no negative row nothing is kept free there.
- A row's stack is what stands above its mark: gap 12 and its figure (none for a negative row). The called row adds gap 12, a leader of 24 and the callout text.
- The callout is one line centred on its mark, moved sideways only to stay inside the area. Its foot is above the called row's own stack and 16 px above the stack of every neighbour it spans, so its leader may be longer than 24. The leader stays over its own column and ends 12 px above the called figure, or above the zero line for a negative row.
- Plot height is the largest value, stepping down 2 px at a time, for which every stack and the callout stay under `top`.
- If that is under 36% of the area with a one line title, 30% with two, 28% in 768x432, or 20% there with a negative row, step down first the called figure, then the callout, then the title, each to 28 px, and solve again.
Layout of bars: rows start 16 px under the unit and end 12 px above the source; the axis line is exactly as long as the rows. Callout under its own bar, 32 px in from the axis, its leader ending 8 px before the text.
Bars and columns start at zero. A line prints its low and high only if no row does.
Refuse with a plain error: a missing dataset or source, an unknown row, a callout over 6 words, a callout number not in the dataset. Never refuse for size.
Tests, besides the picture rules: each kind with 2, 5 and 8 rows; rising, falling and equal values; the lowest, highest and a middle row called; the only negative row called beside the highest. Assert no overlap at all between texts, marks and leader, the floors above, labels 12 px under the plot when nothing is negative, proportional bars, zero before fill, the callout landed at cue + 10, one frame drawn twice the same.

Files: index.tsx, schema.ts, state.ts, fixture.json, device.test.ts; one line in registry.ts; the verbs in config/ve/devices.json and verbs.test.ts; a full entry in config/ve/device-catalogue.json, then `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. Meet every line of "Picture rules" in CONTRACT.md and test each. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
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
