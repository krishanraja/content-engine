import type { JSX } from 'react'
import { AbsoluteFill } from 'remotion'
import { CAPTION_FONT, HOUSE_GRAIN_IMAGE } from '../../house/geometry'
import { textWidth } from '../../house/metrics'
import { outCubic } from '../captions/kit'
import { quietCase } from '../captions/styles/outfit-quiet'
import { DEVICES } from '../devices/registry'
import type { Box } from '../devices/types'
import type { EngineBeat, EngineObject, EngineRenderProps } from '../props'
import { GRAMMAR_GROW, regionSlots } from './layout'

/** The cutaway shot (spec shot `cutaway`; Krish, 1 Dec 2026, of the Skool x Jack Roberts reference: "I quite like them for
 *  a lot of reasons"): for 1 to 3 seconds on one phrase of his, the frame leaves his face for a full-frame plate and hard
 *  cuts back to him after. Three things on it and nothing else:
 *
 *  - the ground: ink, warmed by a soft cream light in the middle and deepened to ink-deep at the edges, with moving grain;
 *  - the lock-up in the top third: the phrase's own words in his caption face, stacked by weight, the plain words light and
 *    the key words Outfit Black slanted 10 degrees and larger, all cream (one family, no second face, no colour change);
 *  - one device in the middle acting the words out, its state changing on the word that names it (the beat's events).
 *
 *  The captions leave the phrase to the lock-up (compile drops its words from the caption pages), so it is said once. */

export const CUTAWAY_BOXES: Record<EngineRenderProps['aspect'], { lockup: Box; object: Box }> = {
  '9:16': { lockup: { left: 80, top: 300, width: 920, height: 400 }, object: { left: 90, top: 760, width: 900, height: 860 } },
  '16:9': { lockup: { left: 192, top: 90, width: 1536, height: 300 }, object: { left: 460, top: 420, width: 1000, height: 600 } },
}
const LIGHT = 300
const KEY = 900
export const CUTAWAY_SLANT_DEG = -10
/** Frames an entrance on the cut in is landed early by (the house slap is 5). */
export const ENTER_LANDED = 6

/** The lock-up's lines and their sizes: the words before the key words light on one line, the key words heavy and larger on
 *  the next, and any words after them light and smaller under those (Krish, 1 Dec 2026: a cutaway holds its whole phrase,
 *  "not lasting long enough"), each as large as the box allows, the stack no taller than the box. */
export function lockupLayout(words: NonNullable<EngineBeat['cutaway']>['words'], box: Box) {
  const first = words.findIndex((w) => w.key)
  const last = words.length - 1 - [...words].reverse().findIndex((w) => w.key)
  const lead = first < 0 ? words : words.slice(0, first)
  const keys = first < 0 ? [] : words.slice(first, last + 1)
  const after = first < 0 ? [] : words.slice(last + 1)
  const say = (ws: typeof words) => ws.map((w) => quietCase(w.text)).join(' ')
  const plain = say(lead), key = say(keys), tail = say(after)
  const fit = (text: string, face: 'outfit400' | 'outfit900', max: number) =>
    text ? Math.min(max, Math.floor(box.width / Math.max(1e-6, textWidth(face, text, 1) * 1.04))) : 0
  let small = fit(plain, 'outfit400', 110), big = fit(key, 'outfit900', 230), tailSize = fit(tail, 'outfit400', 80)
  const tall = small * 1.0 + big * 0.98 + tailSize * 1.15
  if (tall > box.height) { const k = box.height / tall; small *= k; big *= k; tailSize *= k }
  return { plain, key, tail, small: Math.round(small), big: Math.round(big), tailSize: Math.round(tailSize),
    lead: lead.length, keys: keys.length }
}

/** The ease in and out (props beat.cutaway inFrames/outFrames; shot-grammar.json cutaway): a dip through dark (Ruling,
 *  Krish, 2026-12-01: "dip through dark"). Over the first half of the ease his face goes down to ink; over the second
 *  the plate rises out of the ink with a slight push in; the way back runs the same in reverse. His face and the plate
 *  are never seen through each other. `opacity` is the ink layer's, `content` the plate's and lock-up's; 1 in the hold. */
export function cutawayEase(frame: number, from: number, to: number, inFrames = 0, outFrames = 0) {
  const into = inFrames > 0 ? Math.min(1, Math.max(0, (frame - from + 1) / inFrames)) : 1
  const back = outFrames > 0 ? Math.min(1, Math.max(0, (to - frame) / outFrames)) : 1
  const t = Math.min(into, back)
  const opacity = outCubic(Math.min(1, 2 * t)), content = outCubic(Math.max(0, 2 * t - 1))
  return { opacity, content, scale: 1.035 - 0.035 * content }
}

export function CutawayLayer({ props, beat, frame, objects }: { props: EngineRenderProps; beat: EngineBeat; frame: number;
  objects: ReadonlyMap<string, EngineObject> }): JSX.Element {
  const { tokens, aspect } = props
  const boxes = CUTAWAY_BOXES[aspect]
  const words = beat.cutaway?.words ?? []
  const layout = lockupLayout(words, boxes.lockup)
  const since = (at: number) => (frame - at) / props.fps
  const word = (w: (typeof words)[number], i: number) => {
    const t = since(w.atFrame) / 0.16, shown = frame >= w.atFrame - 1
    return <span key={i} data-lockup-word={w.key ? 'key' : 'plain'} style={{ display: 'inline-block', visibility: shown ? 'visible' : 'hidden',
      opacity: shown ? 1 : 0,
      transform: `translateY(${((1 - outCubic(t)) * 0.12).toFixed(3)}em)${w.key ? ` skewX(${CUTAWAY_SLANT_DEG}deg)` : ''}` }}>{quietCase(w.text)}</span>
  }
  const plainWords = words.slice(0, layout.lead), keyWords = words.slice(layout.lead, layout.lead + layout.keys),
    tailWords = words.slice(layout.lead + layout.keys)
  const ease = cutawayEase(frame, beat.fromFrame, beat.toFrame, beat.cutaway?.inFrames, beat.cutaway?.outFrames)
  // A full-frame scene plate (a generated metaphor scene in the piece's plate look, config/ve/plate-looks.json) is the
  // cutaway's ground: it fills the frame under the lock-up, whose words sit on the plate's own dark top third, and the
  // ink ground is not drawn. Every other device acts the words out in the middle box as before.
  const isGround = (id: string) => { const o = objects.get(id); return o?.device === 'scene_plate' && (o.params as { full?: boolean }).full !== false }
  const grounds = beat.uses.filter(isGround), middle = beat.uses.filter((id) => !isGround(id))
  const slots = regionSlots(boxes.object, Math.max(1, middle.length), GRAMMAR_GROW)
  // The hard cut in shows the device already there: an entrance on the cutaway's first frame is landed by then, so the
  // plate never opens empty; every other state change keeps its own word's frame.
  const events = props.events.map((e) => e.verb === 'enter' && e.atFrame === beat.fromFrame && beat.uses.includes(e.obj)
    ? { ...e, atFrame: e.atFrame - ENTER_LANDED } : e)
  // The grain moves every other frame, so the plate is never still (MOTION_STANDARD: nothing static on a cutaway).
  const drift = Math.floor(frame / 2) % 8
  return <AbsoluteFill data-cutaway={beat.id} style={{ backgroundColor: tokens.ink, overflow: 'hidden', opacity: ease.opacity }}>
    <AbsoluteFill data-cutaway-content style={{ opacity: ease.content, transform: `scale(${ease.scale.toFixed(4)})` }}>
    <AbsoluteFill style={{ background: `radial-gradient(ellipse 85% 62% at 50% 48%, color-mix(in srgb, ${tokens.cream} 11%, ${tokens.ink}) 0%, ${tokens.ink} 58%, ${tokens.inkDeep} 100%)` }} />
    {grounds.map((id) => {
      const object = objects.get(id)!
      const Device = DEVICES[object.device]!
      const canvas = aspect === '9:16' ? { left: 0, top: 0, width: 1080, height: 1920 } : { left: 0, top: 0, width: 1920, height: 1080 }
      return <AbsoluteFill key={id} data-cutaway-ground={id}>
        <Device object={object} events={events} box={canvas} tokens={tokens} aspect={aspect} frame={frame} />
      </AbsoluteFill>
    })}
    <AbsoluteFill aria-hidden style={{ backgroundImage: HOUSE_GRAIN_IMAGE, backgroundPosition: `${drift * 29}px ${drift * 17}px`, opacity: 0.16, mixBlendMode: 'screen' }} />
    <div data-cutaway-lockup style={{ position: 'absolute', left: boxes.lockup.left, top: boxes.lockup.top, width: boxes.lockup.width,
      height: boxes.lockup.height, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
      fontFamily: CAPTION_FONT, color: tokens.cream, whiteSpace: 'nowrap', textShadow: `0 6px 30px color-mix(in srgb, ${tokens.inkDeep} 70%, transparent)` }}>
      {plainWords.length ? <div style={{ display: 'flex', columnGap: '0.24em', fontSize: layout.small, fontWeight: LIGHT, lineHeight: 1, letterSpacing: '-0.01em' }}>{plainWords.map(word)}</div> : null}
      {keyWords.length ? <div style={{ display: 'flex', columnGap: '0.2em', fontSize: layout.big, fontWeight: KEY, lineHeight: 0.98, letterSpacing: '-0.02em', marginTop: -layout.big * 0.04 }}>
        {keyWords.map((w, i) => word(w, layout.lead + i))}</div> : null}
      {tailWords.length ? <div style={{ display: 'flex', columnGap: '0.24em', fontSize: layout.tailSize, fontWeight: LIGHT, lineHeight: 1.15, letterSpacing: '-0.005em' }}>
        {tailWords.map((w, i) => word(w, layout.lead + layout.keys + i))}</div> : null}
    </div>
    {middle.map((id, index) => {
      const object = objects.get(id)
      if (!object) throw new Error(`ve: no object ${id}`)
      const Device = Object.hasOwn(DEVICES, object.device) ? DEVICES[object.device] : undefined
      if (!Device) throw new Error(`ve: no device ${object.device}`)
      const box = slots[index]!
      const clip = `inset(${box.top}px ${(aspect === '9:16' ? 1080 : 1920) - box.left - box.width}px ${(aspect === '9:16' ? 1920 : 1080) - box.top - box.height}px ${box.left}px)`
      return <AbsoluteFill key={id} data-cutaway-object={id} style={{ clipPath: clip }}>
        <Device object={object} events={events} box={box} tokens={tokens} aspect={aspect} frame={frame} />
      </AbsoluteFill>
    })}
    </AbsoluteFill>
  </AbsoluteFill>
}
