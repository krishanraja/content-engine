# Device contract (ve)

A device is a persistent, state-driven object. It is never a scene.

## Files

`apps/renderer/src/engine/devices/<id>/` holds:
- `index.tsx`: the component;
- `schema.ts`: zod schema for `object.params`;
- `fixture.json`: a minimal EngineRenderProps slice;
- `device.test.ts`;
- often `state.ts`, the device's pure state reducer.

A registered device also has an entry in `config/ve/device-catalogue.json` (use when, avoid when, pairs with, and when
each of its verbs lands). `python3 scripts/ve/device_catalogue.py --render` rewrites `docs/ve/DEVICES.md` from it, and
`npm run check:ve-devices` fails without it.

## Signature

```ts
export function Device({ object, events, box, tokens, aspect, frame }: DeviceProps): JSX.Element
```

- **`frame` is passed in.** Do not call `useCurrentFrame()` in a device. `FormatMaster` calls `useEngineFrame()` from `../clock` once and passes it down.
- **State comes only from `stateAt(events, object.obj, frame)`.** Animation comes only from `progress()` and `drift()` in `../clock`.

## Rules

1. **Pure function of `(frame, events, object)`.** No `f % N`, no `Math.random`, no wall clock, no fetch.
2. **Every state change is an event.** Between events the device holds its state and drifts. It never redraws on its own.
3. **Colours come from `tokens` only. Raw hex is refused.**
   - `tokens.mint` means answer, brand or next action.
   - `tokens.channel` is series identity only, never a status colour.
4. **Type roles:**
   - Anton for headlines and big numbers;
   - Archivo for structure and quoted answers;
   - Fraunces italic for the human line;
   - Plex Mono for labels, dates and provenance.

   Use the `HOUSE_FONTS` names from `../../house/geometry`.

5. **Numbers.** A device that shows a number reads it from `object.dataset` and shows `dataset.producerLabel` somewhere legible. `unit` and `denominator` never change during the object's life.
6. **Logos** come in as images and are never rotated.
7. **Both aspects are authored.**
   - `box` is the layout slot in frame pixels.
   - Design for 1080x1920 slots and 1920x1080 slots separately. Never scale one into the other.
8. **Motion grammar is slide, drop, slap.** Timing comes from `MOTION` in `../clock`, read at draw time; never hard-code it. With no motion style it is the house motion (`HOUSE_MOTION`):
   - enter 12 frames;
   - exit 6 frames;
   - stagger 3 frames;
   - slap 5 frames;
   - drop 8 frames.

   A cut's motion style (`props.motion`, which FormatMaster sets with `setMotionProfile`) changes these inside the signed floor (`docs/ve/MOTION_STANDARD.md`: entrances settle in 4 to 7 frames).
9. **The test renders stills at given frames from `fixture.json` and asserts state.** For example: no tick before its event frame, a tick 6 frames after it, and a denominator that never changes.

## Picture rules

A new device, or a new mode of an old one, is judged on its pictures. The first three `data_chart` builds (27 Dec 2026)
met their tests and still showed stretched titles, nearly flat columns and a callout on top of the title. A card that
names these rules asks for a test of each one, made on measured boxes and not on markup:

1. **Drawing area.** In a whole tall frame (1080x1920) draw only inside x 60 to 860 and y 280 to 1050: captions and
   the apps' own buttons take the rest. In 1920x1080 draw inside x 96 to 1824 and y 96 to 780. Any other box is used
   whole. Draw no ground behind the device; the frame has one. A device whose picture is the ground itself is exempt.
2. **The picture comes first.** The marks, map, boxes or screenshot take at least half of the drawing area's height
   unless the card says otherwise. Words get smaller, down to 28 px, before the picture does.
3. **Type is never stretched.** No `textLength`, `lengthAdjust` or uneven scale on words. Measure with
   `../../house/metrics` (`textWidth`, `wrapWords`, `fitDisplaySize`), then wrap to two lines or step the size down.
4. **Nothing touches.** No text overlaps another text, a mark it does not belong to, or a line. Leave 8 px or more
   between any two. A line that joins two things stops 12 px short of the words it points at.
5. **What fits is drawn.** A title of 30 letters and labels of 16 letters are never refused in the four boxes below.
6. **Test boxes:** 1080x1920, 1920x1080, 800x552 and 768x432, each with the fewest and the most items the device takes,
   a title of 4 letters and one of 30.
7. **One look, the one `data_chart` set.** Whole frame first, smaller box second:

   | Part | Type | Size |
   |---|---|---|
   | Title | Anton (`HOUSE_FONTS.display`) | 80, 44 |
   | Figure | Anton | 56, 30 |
   | The answer's figure | Anton, mint | 88, 44 |
   | Name, label, unit | Archivo (`HOUSE_FONTS.structure`) | 34, 28 |
   | Callout, note | Archivo, mint for the answer | 44, 30 |
   | Source, date | `HOUSE_FONTS.data` | 28 |

   `HOUSE_FONTS.dek` and the serif are for a quotation or the human line only. Bars, lines, dots and boxes are one
   opaque grey, cream mixed half into ink; only the answer is mint.
8. **Positions come from measured heights.** Title at the top, unit 8 px under it, picture 16 px under that, source on
   the last line. Never place a line of text at a fixed height that another line can grow into.
9. **A name and a figure belong to their mark.** Each is centred on its mark, 12 px from it, and moves with it. A figure
   never waits in a column at the far side.
10. **Dimmed is still readable.** After a highlight the other marks keep at least half their strength and the other
    words at least 60% of the cream, so the picture never goes out around the answer.
11. **Words break only at spaces.** Never inside a word. When a word is wider than its space, step the size down.
12. **Lines join, they do not float.** A joining line is 5 px or thicker (3 px in the smaller boxes), ends exactly on
    the edge of what it joins, and passes behind no words.
