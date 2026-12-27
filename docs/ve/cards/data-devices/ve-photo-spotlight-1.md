---
card: ve-photo-spotlight-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-photo-spotlight-1
write_allow: [apps/renderer/src/engine/devices/photo_plate/**, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# photo_plate: a soft spotlight that travels with the camera across a real screenshot

## Goal
Extend the registered device `photo_plate`; do not build a second screenshot device. It already pushes in to named regions with `move`. It never darkens the rest and cannot pull back out. cursor_path darkens the rest, but in one jump and without zooming.

Add an optional param `spotlight`: {dim (0.2 to 0.7), feather (px, 20 to 120)}. With `spotlight` only:

1. `enter`: the whole picture shows with no darkening.
2. `move`: `toState` is a named region. The camera and a soft-edged light over that region travel on one progress value and arrive together in 12 frames, the camera's present `MOVE` in state.ts. This is the landing moment: cue the move 12 frames before the word that names the region. The next `move` starts from the light's actual place and size, so it glides from region to region and never jumps or blinks.
3. `move`: `toState` is `wide`. The camera pulls back to the whole picture as the darkening lifts, in the same time. `wide` cannot name a region in this mode.
4. `mark`: unchanged, and stays on its region while the camera travels.
5. `exit`: unchanged.

The light is a rounded rectangle fitted to the region plus its feather. The camera stays inside the picture, keeps the present zoom limit of 1.6 and never enlarges past it. The source chip stays bright and still. The darkening is `tokens.ink` over the picture; the region itself keeps its true colours. The verbs do not change.
Refuse with a plain error: an unknown region, or `wide` without `spotlight`.
Test: both aspects, camera and light sharing one progress on every frame, an interrupted move, a region at each corner with no empty edge, `wide` restoring the first view exactly, the mark aligned to its region, and seeking backwards.

Fixed on purpose, whatever the motion style: the 12 frames of `move`, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, every existing cue keeps the timing it has.

Leave fixture.json and every existing test as they are. Put the new fixtures in device.test.ts. Without the new param the device must draw byte for byte as before. houseGolden.test.ts proves that only with no motion style set, so add one test with a style: before editing the device, record the sha256 of its markup, every decimal rounded to 0.001 the way houseGolden.test.ts does (Node versions differ in the last digit), for the present fixture on every frame in both aspects after `setMotionProfile(MOTION_PROFILES['data-story'])` (clock.ts, kit/motionProfiles.ts); then assert the same hashes with the new param absent, and reset the profile after the test. Update the catalogue entry in config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. The new mode meets every line of "Picture rules" in CONTRACT.md, with a test of each; the old mode keeps its drawing. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/components/cursor-zoom-follow`, `registry/components/ui-focus-zoom` and `registry/components/yt-feather-highlight`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/photo_plate apps/renderer/src/engine/devices/verbs.test.ts
npx vitest run apps/renderer/src/engine/houseGolden.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-photo-spotlight-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
