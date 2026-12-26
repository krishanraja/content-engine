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
Build device `data_chart`. Nothing registered does this: quota_chart tells one fixed story, leaderboard prints no values, and living_screen's chart belongs to its rebuilt dashboard.

Params: `kind` (`columns`, `bars` or `line`), `title`, `order` (2 to 8 dataset row labels) and `callout` ({row, text of at most 6 words}). Values come only from `object.dataset`.

1. `enter`: the axis and row labels settle within 12 frames.
2. `fill`: the marks grow from zero in `MOTION.countFrames`, 3 frames apart. Each printed figure appears with its finished mark, exactly as the dataset has it.
3. `highlight`: `toState` is a row label. That mark turns mint and the others dim within 5 frames.
4. `mark`: `toState` is `callout`. A short line runs from the called figure to its text and is finished 10 frames after the cue. This is the landing moment: the cue sits 10 frames before the spoken word.
5. `exit`: gone in `MOTION.exitFrames`.

Bars and columns start at zero. A line chart prints the lowest and highest value on its axis. The unit and `producerLabel` stay on screen from `enter` at 28 px or more; figures are 40 px or more.
Refuse with a plain error: a missing dataset or source, an unknown row, a callout over 6 words, or a number in the callout that is not in the dataset.
Test: both aspects, all three kinds, a negative value, bar length in proportion to value, the callout on its row at cue + 10 and absent before the cue, and the same frame drawn twice.

Fixed on purpose, whatever the motion style: the 10 frames of `mark`, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, the enter is `MOTION.enterFrames`, the gap between marks `MOTION.staggerFrames` and the highlight `MOTION.slapFrames`.

Make index.tsx, schema.ts, state.ts, fixture.json and device.test.ts; add one line to registry.ts, the verbs to config/ve/devices.json and verbs.test.ts, and a full entry to config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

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
