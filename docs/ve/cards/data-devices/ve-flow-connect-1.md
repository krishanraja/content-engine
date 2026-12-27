---
card: ve-flow-connect-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-flow-connect-1
write_allow: [apps/renderer/src/engine/devices/flat_mechanism/**, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# flat_mechanism: arrows that draw in order, and a flow that can branch

## Goal
Extend the registered device `flat_mechanism`; do not build a second flow device. It already brings parts in one by one and sends a token along a route, but its lines have no arrowhead, appear at once, and its parts sit in one row or column.

Add an optional param `flow`: {cells: {<part id>: {col, row}}}, a grid of at most 4 columns by 4 rows, and one new verb. In flow mode only:

1. `add`: unchanged. The named box springs in over `Math.min(10, MOTION.dropFrames)`, which is 8 frames in the house motion, and brings no line with it.
2. `connect`: `toState` is `from>to`, one of `links`. The line leaves the first box and its arrowhead leads it to the edge of the second in 10 frames, and stops there. This is the landing moment: cue it 10 frames before the spoken word. The second box must have been added by the frame the arrow arrives.
3. `move`: the token travels only over lines already drawn.
4. `highlight`: also turns the lines into the named box mint, and dims the others.
5. `exit`: unchanged; a line leaves with the first of its boxes to go.

Lines run straight or with one right-angle bend and never cross a box. Labels in flow mode are 36 px or more. A figure on a box keeps coming from the dataset, with its source shown.
Refuse with a plain error: `connect` without `flow`, a pair not in `links`, an arrow to a box that is not there in time, two parts in one cell, or a link that cannot avoid a box.
Test: both aspects, order of arrival, a branch and a join, the arrow tip on the box edge at cue + 10, no line before its cue, and seeking backwards.

Fixed on purpose, whatever the motion style: the 10 frames of `connect`, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, every existing cue keeps the timing it has.

Leave fixture.json and every existing test as they are, with one exception: add `connect` to this device's verbs in config/ve/devices.json, and in devices/verbs.test.ts the one assertion that lists flat_mechanism's verbs gains `connect`. Nothing else in the existing tests changes. Put the new fixtures in device.test.ts. Without the new param the device must draw byte for byte as before. houseGolden.test.ts proves that only with no motion style set, so add one test with a style: before editing the device, record the sha256 of its markup for the present fixture on every frame in both aspects after `setMotionProfile(MOTION_PROFILES['data-story'])` (clock.ts, kit/motionProfiles.ts); then assert the same hashes with the new param absent, and reset the profile after the test. Update the catalogue entry in config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. The new mode meets every line of "Picture rules" in CONTRACT.md, with a test of each; the old mode keeps its drawing. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/blocks/hw-pipeline`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/flat_mechanism apps/renderer/src/engine/devices/verbs.test.ts
npx vitest run apps/renderer/src/engine/houseGolden.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-flow-connect-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
