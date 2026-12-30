import { z } from 'zod'
import type { Box } from '../devices/types'
import { REGIONS } from '../captions/kit'

/** The layout ingredient: how a graphics-only beat uses the frame (spec style.layout; docs/ve/INGREDIENTS.md).
 *
 *  Why (Krish, 2026-11-13, of the 3D style test cuts): "the use of the screen space is terrible". A STAGE beat hands
 *  every device the whole frame, and the devices that fit themselves (`fit.ts`) only ever shrank to fit and pinned
 *  themselves to the top, so a count drew 120 px tall at the top of a 1920 px frame. On the 13 Nov house-test cut the
 *  picture used 28 to 30% of the frame against 84% in his references (`ve pace`).
 *
 *  - `house`: as before (no style.layout means the same).
 *  - `fill`: each device on a graphics-only beat gets the free region (the channel-safe area the captions leave) and a
 *    device that fits itself grows to fill it, up to 3x, centred in it.
 *  - `stack`: the free region is shared top to bottom by the beat's devices, each filling its share.
 *  - `band`, `stage`, `tray`, `pillar`, `anchor`, `canvas`: stagings for the beats that show his take (kit/staging.ts); their graphics-only beats
 *    fill as under `fill`.
 *
 *  Only boxes this module hands out may grow (`isRegion`), so chrome and every other user of `fit.ts` draw exactly as
 *  before. Pure: the regions are a function of the props alone. */

export const LAYOUTS = ['house', 'fill', 'stack', 'band', 'stage', 'tray', 'pillar', 'anchor', 'canvas'] as const
/** The canvas staging's ground (kit/canvasGround.tsx): a type wall (ink, halftone, one giant Anton word behind him) or an
 *  echo grid of halftone tiles of his own frames (velib/matte.py echo tiles). */
export const CanvasGroundSchema = z.object({
  kind: z.enum(['type-wall', 'echo-grid']),
  word: z.string().min(1).max(12).optional(),
  tiles: z.array(z.string().min(1)).min(1).optional(),
}).strict()
/** `grammar`: the cut is drawn by the shot grammar (every beat carries its shot type; kit/staging.ts staged()).
 *  `ground`: the canvas staging's ground. `tallTake`: the take is vertical (a 16:9 canvas cut stages it as a column). */
export const EngineLayoutSchema = z.object({ mode: z.enum(LAYOUTS), grammar: z.literal(true).optional(),
  ground: CanvasGroundSchema.optional(), tallTake: z.boolean().optional(),
  /** `framing`: how a cut-out or anchor staging frames a 9:16 take (kit/staging.ts closeGeometry), measured by compile
   *  from his face track (velib/keepout.py framing) or forced by the spec's style.layout.framing. Absent is `wide`. */
  framing: z.enum(['wide', 'close']).optional() }).strict()
export type CanvasGround = z.infer<typeof CanvasGroundSchema>
export type EngineLayout = z.infer<typeof EngineLayoutSchema>

/** How far a device in a region may grow past its natural size. */
export const MAX_GROW = 3
const GAP = 24

/** How far a device may grow in a staged panel (every staging, not only a grammar cut): enough that a number or a checklist fills the region's width
 *  (Krish's coordinator, 20 Nov 2026, of the recipe samples: "a small number in a large dark field"). */
export const GRAMMAR_GROW = 6
const regions = new WeakMap<Box, number>()
/** Whether a box is a layout region: only then may a device grow to fill it and centre in it. */
export const isRegion = (box: Box): boolean => regions.has(box)
/** How far a device may grow in this region (MAX_GROW unless the grammar marked it). */
export const regionGrow = (box: Box): number => regions.get(box) ?? 1
const mark = (box: Box, grow: number = MAX_GROW): Box => { regions.set(box, grow); return box }
/** Mark a box as a region devices may grow into (the stagings, kit/staging.ts). */
export const markRegion = mark
/** Regions whose object fills their width (the stage staging, shot grammar step 5: a figure held to half the panel by its
 *  source line read as "a small number in a large dark field"). Band keeps the look Krish approved on 20 Nov. */
const widthFill = new WeakSet<Box>()
export const fillsWidth = (box: Box): boolean => widthFill.has(box)

type Aspect = '9:16' | '16:9'
type Placement = 'lower' | 'centre' | 'upper' | 'seam' | 'chin' | undefined

/** The free region on a graphics-only beat: the channel-safe area minus the band the captions sit in. 9:16 keeps type
 *  in x 60 to 860 (the action rail starts at 880), from y 280 under every top bar to y 1320 above the bottom band. */
export function freeRegion(aspect: Aspect, placement: Placement, themed: boolean): Box {
  if (aspect === '16:9') return { left: 96, top: 140, width: 1728, height: placement === 'upper' ? 640 : 600 }
  const top = 280, bottom = 1320, left = 60, width = 800
  if (!themed) return { left, top, width, height: 1060 - top }          // the house caption box starts at y 1090
  const band = REGIONS['9:16'][placement ?? 'lower']
  if (placement === 'upper') return { left, top: band.top + band.height + 24, width, height: bottom - (band.top + band.height + 24) }
  if (placement === 'centre' || placement === 'seam') return { left, top, width, height: band.top - 24 - top }
  return { left, top, width, height: band.top - 24 - top }
}

/** The boxes for a beat's devices under a layout, or undefined to keep the layout's own slots. */
export function layoutSlots(layout: EngineLayout | undefined, aspect: Aspect, placement: Placement, themed: boolean,
  count: number, reserved?: Box): Box[] | undefined {
  if (!layout || layout.mode === 'house' || count < 1) return undefined
  const r = reserved ?? freeRegion(aspect, placement, themed)
  // Under a staging a graphics-only beat is a full-frame takeover: its devices fill the free region.
  if (layout.mode !== 'stack' || count === 1) return Array.from({ length: count }, () => mark({ ...r }))
  const h = (r.height - GAP * (count - 1)) / count
  return Array.from({ length: count }, (_, i) => mark({ left: r.left, top: Math.round(r.top + i * (h + GAP)), width: r.width, height: Math.floor(h) }))
}

/** The boxes for a staged beat's devices: the staging's region, shared top to bottom when there are several. */
export function regionSlots(region: Box, count: number, grow: number = MAX_GROW, fill = false): Box[] {
  const made = (box: Box) => { const m = mark(box, grow); if (fill) widthFill.add(m); return m }
  if (count <= 1) return [made({ ...region })]
  const h = (region.height - GAP * (count - 1)) / count
  return Array.from({ length: count }, (_, i) => made({ left: region.left, top: Math.round(region.top + i * (h + GAP)), width: region.width, height: Math.floor(h) }))
}
