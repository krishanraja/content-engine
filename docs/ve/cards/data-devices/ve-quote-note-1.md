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
Finish the `note` mode of `pull_quote` (built once on this branch). Its cues, state and refusals are right: keep them. Put config/ve/devices.json back to main's one-line layout and change only this device's line. Record the baseline again from main's version of the device, rounded as below. Correct the note drawing only:

- The marked phrase is one unbroken mint bar on each line it covers, spaces included, with 8 px either side, not a block for each word.
- The quotation wraps as if there were no note: no line breaks early after the phrase.
- Type: the largest quotation size up to 104 in 1920x1080, 84 in 1080x1920 and 48 in the smaller boxes at which everything fits; the whole takes at least half of the area's height for a quotation of 12 words or more. Line height is 1.4, so a line can run between two rows of words.
- The note is 48 (30), 28 px or more under the quotation. When the phrase ends on the last row the line goes straight down from the bar to the note, which starts under it. Otherwise it leaves the bottom of the bar, runs right in the gap between the two rows, 6 px clear of the words, to a margin of 40 px kept free on the right, and down to the note, which ends there. Two bends are allowed.
- The date never splits: when source and date do not fit on one line, the date takes its own.

Extend the registered device `pull_quote`; do not build a second quotation device.

Add an optional param `note`: {from, to (zero-based word numbers of the phrase), text (at most 6 words)}, and one new verb. With `note` only:

1. `highlight`: `toState` is `phrase`. One mint sweep crosses the whole phrase in 10 frames, in reading order across line breaks. `word:N` works as before.
2. `connect`: `toState` is `note`. A thin line leaves the edge of the marked phrase in 8 frames and the note is complete at its end 12 frames after the cue. This is the landing moment: cue it 12 frames before the word the note explains.

The line touches the phrase and the note and crosses no word. The note is in Archivo, in cream, below or beside the quotation, and never covers the attribution or its date. The note is our words, so it carries no quotation marks.
Refuse with a plain error: a note over 6 words, word numbers outside the quotation, `connect` without `note`, a note cued before its phrase is marked, a number in the note that is not in the dataset, or a note that does not fit.
Test: both aspects, a phrase on one line and across two, the sweep's order, no line before its cue, everything finished at cue + 12, no crossing of other words, and seeking backwards.

Fixed whatever the motion style: the 10 frames of the sweep and the 12 of `connect`, because cues are placed that far ahead of the spoken word. Every existing cue keeps the timing it has.

Leave fixture.json and every existing test as they are, with one exception: add `connect` to this device's verbs in config/ve/devices.json, and in pull_quote/device.test.ts the one assertion that lists its verbs (`['enter', 'highlight']`) gains `connect`. Put the new fixtures in device.test.ts. Without the new param the device must draw byte for byte as before. houseGolden.test.ts proves that only with no motion style, so add one test with a style: record the sha256 of its markup, every decimal rounded to 0.001 the way houseGolden.test.ts does, for the present fixture on every frame in both aspects after `setMotionProfile(MOTION_PROFILES['data-story'])` (clock.ts, kit/motionProfiles.ts); then assert the same hashes with the new param absent, and reset the profile after the test. Update the catalogue entry in config/ve/device-catalogue.json, then run `python scripts/ve/device_catalogue.py --render`.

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
