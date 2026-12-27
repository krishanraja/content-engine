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
Finish device `hub_spokes` (built twice on this branch). Its look, boxes, lines, type sizes, state, timing and refusals are right: keep them. Correct only this:

- Figures are refused: five nodes with a figure in 1080x1920, and five in 768x432. When name and figure do not fit one under the other, put them on one line, 16 px apart and centred together: the name (one line, never under 28 px, two lines when the box is high enough), then the figure, then its unit. In a box over 100 px high the figure keeps at least 44 px, else 30. Inner margins may go down to 12 px and the gaps between boxes to 16. All nodes of one drawing use the same arrangement and the same type sizes.
- The source line is cut at the bottom: its letters below the line fall outside the drawing. Keep 10 px under its baseline.
- A smaller box that is not a layout region is drawn at 0,0. Place it at `box.left`, `box.top`.
- The words of the centre box sit 4 px too high. Centre them on the height of their capitals.
- Test: 2, 5 and 8 nodes, each with and without figures and a source, with `Customer support` and `Meeting notes` among the names, in all four test boxes: none refused, no text outside its box, the whole source line inside the area. Eight nodes with figures in 768x432 may be refused.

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
