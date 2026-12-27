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

   Type is never stretched to fit: no `textLength`, `lengthAdjust` or uneven scale on words. Measure with
   `../../house/metrics` (`textWidth`, `wrapWords`, `fitDisplaySize`), then wrap or step the size down. The first
   `data_chart` build (27 Dec 2026) passed its tests with a four-letter title pulled across the whole frame.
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
