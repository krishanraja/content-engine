---
card: ve-quote-note-1
kind: device
model: gpt-6.1-sol
effort: medium
max_minutes: 60
max_calls: 60
cwd: /root/dev/content-engine/.wt/ve-card/ve-quote-note-1
write_allow: [apps/renderer/src/engine/devices/pull_quote/**, apps/renderer/src/engine/devices/verbs.test.ts, config/ve/devices.json, config/ve/device-catalogue.json, docs/ve/DEVICES.md]
read: apps/renderer/src/engine/**, docs/ve/MOTION_STANDARD.md, config/ve/brand-tokens.json
never: NOW.md, WORKBENCH.md, docs/plans/**, git commands, network, MCP tools, publishing, new dependencies, raw hex colours, useCurrentFrame outside apps/renderer/src/engine/clock.ts, edits outside write_allow
---

# pull_quote: a phrase marked in one sweep, with a line drawn to a short note

## Goal
Extend the registered device `pull_quote`; do not build a second quotation device. It already shows a sourced quotation, lights each word as it is spoken and sweeps single words in mint. It cannot mark a phrase in one move or explain it.

Add an optional param `note`: {from, to (zero-based word numbers of the phrase), text (at most 6 words)}, and one new verb. With `note` only:

1. `highlight`: `toState` is `phrase`. One mint sweep crosses the whole phrase in 10 frames, in reading order across line breaks. `word:N` works as before.
2. `connect`: `toState` is `note`. A thin line leaves the edge of the marked phrase in 8 frames and the note is complete at its end 12 frames after the cue. This is the landing moment: cue it 12 frames before the word the note explains.

The line is one straight run or one bend, touches the phrase and the note, and crosses no other word. The note is in Archivo at 40 px or more, in cream, below or beside the quotation, and never covers the attribution or its date. The note is our words, so it carries no quotation marks. It should add a fact or a plain meaning, never repeat the voice.
Refuse with a plain error: a note over 6 words, word numbers outside the quotation, `connect` without `note`, a note cued before its phrase is marked, a number in the note that is not in the dataset, or a note that does not fit.
Test: both aspects, a phrase on one line and across two, the sweep's order, no line before its cue, everything finished at cue + 12, no crossing of other words, and seeking backwards.

Fixed on purpose, whatever the motion style: the 10 frames of the phrase sweep and the 12 of `connect`, 8 of them for the line, because cues are placed that many frames ahead of the spoken word and must still land on it. For everything else, every existing cue keeps the timing it has.

Leave fixture.json and every existing test as they are, with one exception: add `connect` to this device's verbs in config/ve/devices.json, and in pull_quote/device.test.ts the one assertion that lists its verbs (`['enter', 'highlight']`) gains `connect`. Nothing else in the existing tests changes. Put the new fixtures in device.test.ts. Without the new param the device must draw byte for byte as before. houseGolden.test.ts proves that only with no motion style set, so add one test with a style: before editing the device, record the sha256 of its markup for the present fixture on every frame in both aspects after `setMotionProfile(MOTION_PROFILES['data-story'])` (clock.ts, kit/motionProfiles.ts); then assert the same hashes with the new param absent, and reset the profile after the test. Update the catalogue entry in config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

## Contract
Device rules: apps/renderer/src/engine/devices/CONTRACT.md; motion: docs/ve/MOTION_STANDARD.md. The device is a pure function of its props and the frame: no useCurrentFrame, Math.random, wall clock, fetch or `f % N`. Timing comes from `progress` and `MOTION` in clock.ts, read at draw time, except the frame counts the goal calls fixed. Colours only from `tokens`; mint marks the one answer. The new mode meets every line of "Picture rules" in CONTRACT.md, with a test of each; the old mode keeps its drawing. Lay out 1080x1920 and 1920x1080 separately and fill a layout region (kit/layout.ts isRegion, kit/regionFit.tsx).
Design idea from HyperFrames `registry/components/vox-annotate` and `registry/components/marker-highlight`, commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0 (github.com/heygen-com/hyperframes). Name it in the header comment of index.tsx. Rebuild the idea; copy no code, GSAP, link or demo number.
Test values are round and labelled `TEST DATA`; they never reach a piece.

## Acceptance (every command must exit 0 inside your sandbox)
npx vitest run apps/renderer/src/engine/devices/pull_quote apps/renderer/src/engine/devices/verbs.test.ts
npx vitest run apps/renderer/src/engine/houseGolden.test.ts
python scripts/ve/device_catalogue.py --check
python scripts/ve/check_route.py
node node_modules/typescript/bin/tsc --noEmit --pretty false

## Return
Your final message is only JSON matching config/ve/task-result.schema.json:
{"card": "ve-quote-note-1", "files_changed": [...], "commands": [{"cmd": "...", "exit_code": 0}], "open_questions": [...]}
Stop after two failed attempts at the same acceptance command and report the failure in open_questions.
