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
Finish device `data_chart` (it exists on this branch if you built it before; else build it). The first build passed its tests but its stills failed review: short titles and row names were stretched out of shape, the callout line ran down through the bar and its label, bar figures sat half on their bars, labels were too small, and the tall chart ran under the captions.

Params: `kind` (`columns`, `bars`, `line`), `title`, `order` (2 to 8 row labels), `callout` ({row, text of at most 6 words}). Values come only from `object.dataset`.

1. `enter`: axis and labels settle in `MOTION.enterFrames`.
2. `fill`: marks grow from zero in `MOTION.countFrames`, `MOTION.staggerFrames` apart; each exact figure appears with its finished mark.
3. `highlight`: `toState` is a row label. It turns mint, the others dim to no less than .5 opacity, in `MOTION.slapFrames`.
4. `mark`: `toState` is `callout`. The line and text finish exactly 10 frames after the cue, whatever the motion style.
5. `exit`: gone in `MOTION.exitFrames`.

Look:
- In a whole tall frame (1080x1920) draw only inside x 60 to 860 and y 280 to 1050; captions and app buttons own the rest. In 1920x1080 keep 96 px margins and end by y 780. In any other box use all of it.
- Never use textLength, lengthAdjust or a non-uniform scale on type. Measure with house/metrics.ts (textWidth, wrapWords, fitDisplaySize), then wrap to two lines or step the size down. Left-align title and unit.
- Title in the display face, 72 to 96 px in a whole frame. Row labels and source 34 px or more, unit 40, callout 56 in the structure face, figures 72, the called figure 120. All smaller only in a small box, never under 28 px.
- The marks fill the width: 86% or more of the drawing area from the first label or mark to the last. Columns take 62 to 72% of their step, bars 55 to 65%, line 10 px with dots of radius 14. Row names of 16 letters fit whole beside or above their bar.
- A figure never touches a mark or a line: above a positive column or point, below a negative one, past the end of a bar. Leave room for it inside the box.
- The callout sits in open space beside or above its figure, joined by one leader under 140 px that ends 16 px short of the figure. It never crosses a mark, figure or label. With no open space beside it, keep a band above the plot for it.
- Bars and columns start at zero. A line prints its lowest and highest value on its axis, without printing a row's figure twice.
- Unit and `producerLabel` stay on screen from `enter`.
Refuse with a plain error: a missing dataset or source, an unknown row, a callout over 6 words, or a callout number not in the dataset.
Tests: every kind in boxes 1080x1920, 1920x1080, 800x552 and 768x432, with 2 rows, 8 rows, a negative value and a 4 letter title. Assert from measured text boxes that no two texts overlap, that no text or leader meets a mark or label, that all of it lies inside the drawing area, and that no textLength is drawn. Also zero before fill, proportional bars, the callout absent before its cue and landed at cue + 10, and one frame drawn twice the same.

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
