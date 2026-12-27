---
card: ve-place-map-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-place-map-1
write_allow: [apps/renderer/src/engine/devices/place_map/**, apps/renderer/src/engine/devices/registry.ts, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json, docs/ve/cards/library/media/world-land.svg
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# place_map: sourced places on a public-domain world outline

## Goal
Finish device `place_map` (built twice on this branch). Its look, land, header, type sizes, dots, state, timing and refusals are right: keep them. Change only where labels and lines go, then make tsc pass:

- Labels are refused too soon. They may stand anywhere between the header and the source lines, over the land or the empty ground above and below it, not only inside the map box. Each may also be one line, name then figure 12 px apart. Search all labels together (with backtracking, the most crowded first), not one by one. Order of preference for each: beside the dot, then further out by steps of 12 px to 160 px with its thin line. Two thin lines never cross. Six places with figures (New York, Rio, London, Cape Town, Tokyo, Sydney; and San Francisco, New York, London, Delhi, Tokyo, Sao Paulo) must fit the world view in all four test boxes. Refuse only when the whole search fails.
- Labels jump. A label's place is now chosen again on every frame. Choose it once for each resting view, from every place and line that will be shown before the camera leaves that view, so nothing shifts when a later place lands. During `move` each label glides from its offset in the first view to its offset in the second on the camera's progress. No frame between two resting views may refuse.
- Lines leave the map or are refused. A line bends by 18% of its length, at most 90 px, up or down, and stays inside the map box on every point; labels are placed after the lines and keep 8 px clear of them. When no such place exists the line passes behind the label, which its ink outline allows. A line is never refused.
- Test: both sets of six in all four boxes, no label moving when a place is added, every frame of a `move` drawn without a jump over 40 px between two frames beyond the camera's own travel, and every point of a line inside the map box.

Params: `places` (1 to 12: id, label, lon, lat, optional dataset `row`), `views` (named boxes in degrees), `start` and `title`.

1. `enter`: the land and the starting view settle within 12 frames.
2. `add`: `toState` is a place id. Its dot, label and sourced figure land in 8 frames. This is the landing moment.
3. `connect`: `toState` is `from>to`. A curved line between two places already shown draws in 18 frames.
4. `move`: `toState` is a view. The camera arrives in 18 frames and dot and label sizes stay constant on screen.
5. `highlight`: `toState` is a place id. It turns mint and the others dim within 5 frames.
6. `exit`: gone in `MOTION.exitFrames`.

When places carry figures, dot area is proportional to the value. Show `producerLabel` when a dataset is used, and always `Natural Earth 1:110m`.
Refuse with a plain error: coordinates out of range, an unknown id, view or row, a figure without a source, or two labels that overlap at rest.
Test: both aspects, a known longitude and latitude landing on its pixel, dot area against value, a line refused before both places exist, and seeking backwards.

Fixed on purpose, whatever the motion style: the 8 frames of `add` and the 18 of `connect` and `move`, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, the enter is `MOTION.enterFrames` and the highlight `MOTION.slapFrames`.

Keep the registry, verbs and catalogue lines this branch already has; after any change to the catalogue run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. Meet every line of "Picture rules" in CONTRACT.md and test each. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/blocks/world-map` and `registry/blocks/us-map-flow`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/place_map apps/renderer/src/engine/devices/verbs.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-place-map-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
