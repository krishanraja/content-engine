---
card: ve-hub-spokes-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-hub-spokes-1
write_allow: [apps/renderer/src/engine/devices/hub_spokes/**, apps/renderer/src/engine/devices/registry.ts, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# hub_spokes: one thing joined to many, each landing on its spoken word

## Goal
Finish device `hub_spokes` (built once on this branch). Its state, timing and refusals are right: keep them. Its picture failed: words were cut in half, dimmed boxes could not be read, boxes were thin strips, and two nodes left the frame empty. Rebuild the drawing only:

- Centre: a solid cream box, radius 20, its label in Anton 72 (44 in the smaller boxes) in ink, at most two lines.
- Node: a box, radius 16, filled `tokens.inkSoft` with a 4 px grey outline, its label in Archivo 40 (28) in cream, and under it its figure in Anton 56 (30) with the unit after it in Archivo 28. A logo or picture, 72 px (48), stands left of the label. The highlighted node is filled mint with ink words and no outline.
- Words and figure are centred in the box as one block, by measured height.
- Tall frame: the centre is 800 wide and 150 high in the middle. Nodes stand above and below it, half each, the extra one above, two to a row; a row with one node centres it. Rows share the height, 32 px apart; a node is at most 170 high.
- Every other box: three columns. The centre is in the middle with 28% of the width, 45% of the height at most and never under 120. Nodes fill a left and a right column of 29% each, the extra one left, sharing the height 24 px apart, at most 170 high.
- Lines have right angles, with one trunk in the free space between the columns (tall) or beside the centre (others), and end on the middle of the node's near edge. Shared trunk pieces lie exactly on each other; the highlighted node's whole line is mint and drawn last.
- With 2 nodes the drawing may take 30% of the height, else at least half.

Params: `centre` and `nodes` (2 to 8), each with an id, a label of at most 24 letters, optionally one of a registry logo (reuse the resolver in devices/logo_card) or a real picture (EngineImageSchema), and optionally a dataset `row`.

1. `enter`: the centre lands within 12 frames. No node or empty slot shows yet.
2. `connect`: `toState` is a node id. The line leaves the centre for 6 frames, then the node lands at its end; both are finished 12 frames after the cue. This is the landing moment: cue it 12 frames before the node's spoken word. Each node has its own cue and never a fixed stagger.
3. `highlight`: `toState` is a node id. The node and its line turn mint and the others dim within 5 frames.
4. `exit`: the lines draw back to the centre in `MOTION.exitFrames`.

Places are fixed by the number of nodes and their order, so nothing moves when another node arrives. Between cues only the house drift moves, carrying the whole picture together. A node's figure is printed exactly as its dataset row, with the unit and `producerLabel` shown.
Refuse with a plain error: an unknown or repeated id, an unknown logo, a figure without a source, or a label that does not fit.
Test: both aspects with 2, 5 and 8 nodes, no overlaps, no node before its cue, cues out of order, line ends on both edges, and seeking backwards.

Fixed on purpose, whatever the motion style: the 12 frames of `connect`, 6 for the line and 6 for the node, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, the enter is `MOTION.enterFrames` and the highlight `MOTION.slapFrames`.

Make index.tsx, schema.ts, state.ts, fixture.json and device.test.ts; add one line to registry.ts, the verbs to config/ve/devices.json and verbs.test.ts, and a full entry to config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. Meet every line of "Picture rules" in CONTRACT.md and test each. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/components/constellation-hub`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/hub_spokes apps/renderer/src/engine/devices/verbs.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-hub-spokes-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
