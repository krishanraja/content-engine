---
card: ve-compare-wipe-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-compare-wipe-1
write_allow: [apps/renderer/src/engine/devices/compare_wipe/**, apps/renderer/src/engine/devices/registry.ts, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# compare_wipe: a dividing line that wipes between two real screenshots

## Goal
Finish device `compare_wipe` (built once on this branch). Its state, timing and refusals are right: keep them. Its picture failed: the screenshots were cut at the edges, the line vanished on a light page, "after" stood left of "before", and the words were small. Rebuild the drawing only:

- The whole picture is always shown, never cropped: the largest size that fits its space, both on one rectangle, centred, with 12 px corners.
- The after picture comes in from the right (`x`) or from below (`y`), so at `half` before is left or on top and after is right or beneath.
- The line is 8 px of cream with 4 px of ink on both sides, so it shows on any page.
- Label: its words in Archivo 44 (30 in the smaller boxes), cream for before and mint for after; under them the source and the date on one line in `HOUSE_FONTS.data` 28, two lines when they do not fit. The date is printed as `4 Jan 2026`.
- 1920x1080: the picture takes the full height of the drawing area. The before label stands in the free column left of it, right-aligned to the picture with 32 px between; the after label in the right column, left-aligned. Both are centred on the picture's height. When a column is under 260 px, make the picture smaller.
- Other boxes: the labels stand 20 px under the picture, before at its left edge and after at its middle, each as wide as half the picture less 16 px. Picture and labels are centred in the box as one block.
- A label shown alone keeps its own place.

Params: `before` and `after`, each {image (EngineImageSchema), label, source, date as YYYY-MM-DD}, and `direction` (`x` or `y`). Both pictures are real screenshots of the same page or product in the same framing.

1. `enter`: the before picture stands complete within 12 frames, with its label, source and date.
2. `move`: `toState` is `after`, `half` or `before`. One progress value drives both the edge of the after picture and the dividing line, so they can never part. The line arrives in 18 frames from wherever it is. This is the landing moment: cue it 18 frames before the spoken word.
3. `exit`: gone in `MOTION.exitFrames`.

Both pictures share one crop and one scale, so a point stays at the same pixel on each side. Each label, source and date belongs to its side and shows only while that side covers at least a third of the picture. The line has no handle, arrow or icon. At rest on `after` or `before` the line is outside the picture. No other movement is added.
Refuse with a plain error: pictures whose width to height differs by more than 1 per cent, a missing source or date, an after date earlier than the before date, or an unknown state.
Test: both aspects and directions, edge and line equal on every frame, an interrupted move and a move back, the same picture point at the same pixel on both sides, label visibility at the third, and each refusal.

Fixed on purpose, whatever the motion style: the 18 frames of `move`, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, the enter is `MOTION.enterFrames`.

Make index.tsx, schema.ts, state.ts, fixture.json and device.test.ts; add one line to registry.ts, the verbs to config/ve/devices.json and verbs.test.ts, and a full entry to config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. Meet every line of "Picture rules" in CONTRACT.md and test each. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/components/before-after-wipe`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece. Test pictures are plain generated colour fields inside the test, never a committed screenshot.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/compare_wipe apps/renderer/src/engine/devices/verbs.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-compare-wipe-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
