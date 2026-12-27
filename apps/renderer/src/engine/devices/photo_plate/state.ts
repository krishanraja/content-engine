import { EXIT, FPS, drift, progress, stateAt } from '../../clock'
import type { EngineEvent, EngineObject } from '../../props'
import type { Box } from '../types'
import { ParamsSchema } from './schema'

const WIPE_IN = 0.45 * FPS
const WIPE_OUT = 0.35 * FPS
const DRAW = 0.35 * FPS
const MOVE = 0.4 * FPS
const REGION_SHARE = 0.55
const MAX_ZOOM = 1.6
const CENTRE = { x: 0.5, y: 0.5 }

type Picture = { pixelWidth: number; pixelHeight: number }
type Size = Pick<Box, 'width' | 'height'>
type Focus = { x: number; y: number }
type Region = Focus & { w: number; h: number }
type Camera = { focus: Focus; zoom: number }

function coverScale(picture: Picture, box: Size): number {
  return Math.max(box.width / picture.pixelWidth, box.height / picture.pixelHeight)
}

/** A cover crop in box-local pixels, with the push anchored to the visible point of focus. */
export function coverCrop(picture: Picture, box: Size, focus = CENTRE, push = 0, zoom = 1): Box {
  const scale = coverScale(picture, box) * zoom
  const width = scale * picture.pixelWidth
  const height = scale * picture.pixelHeight
  const offset = (slot: number, picture: number, fraction: number) =>
    Math.min(0, Math.max(slot - picture, slot / 2 - fraction * picture))
  return {
    left: offset(box.width, width, focus.x) - push * focus.x * width,
    top: offset(box.height, height, focus.y) - push * focus.y * height,
    width: width * (1 + push),
    height: height * (1 + push),
  }
}

function moveCamera(from: Camera, to: Camera, elapsed: number): Camera {
  const t = progress(elapsed, MOVE)
  if (t <= 0) return from
  if (t >= 1) return to
  const mix = (a: number, b: number) => a + (b - a) * t
  return { focus: { x: mix(from.focus.x, to.focus.x), y: mix(from.focus.y, to.focus.y) },
    zoom: mix(from.zoom, to.zoom) }
}

/** Camera poses hold between cues. The ambient push runs on the plate's original clock. */
export function photoPlateCrop(box: Size, state: ReturnType<typeof photoPlateState>): Box {
  if (state.params.spotlight) return photoPlateSpotlight(box, state).crop
  const { params, moves, cameraFrame, push } = state
  const picture = 'video' in params ? params.video : params.image
  const base = coverCrop(picture, box, params.focus, push)
  if (!moves.length) return base

  // Start at the actual crop centre, including any edge clamp and the push already in progress.
  const initial = {
    focus: { x: (box.width / 2 - base.left) / base.width, y: (box.height / 2 - base.top) / base.height },
    zoom: 1,
  }
  const cover = coverScale(picture, box)
  const shortIsWidth = box.width <= box.height
  const shortSide = shortIsWidth ? box.width : box.height
  let from = initial
  let to = from
  let start = state.playbackFrom
  for (const { atFrame, region } of moves) {
    if (!region) continue
    from = moveCamera(from, to, atFrame - start)
    const regionSpan = shortIsWidth ? region.w * picture.pixelWidth : region.h * picture.pixelHeight
    const zoom = REGION_SHARE * shortSide / (regionSpan * cover)
    to = {
      focus: { x: region.x + region.w / 2, y: region.y + region.h / 2 },
      zoom: Math.min(MAX_ZOOM, Math.max(from.zoom, zoom)),
    }
    start = atFrame
  }
  const camera = moveCamera(from, to, cameraFrame - start)
  if (camera === initial) return base
  const zoom = Math.min(MAX_ZOOM, camera.zoom * (1 + push))
  return coverCrop(picture, box, camera.focus, 0, zoom)
}

export function photoPlateState(object: EngineObject, events: readonly EngineEvent[], frame: number) {
  const params = ParamsSchema.parse(object.params)
  const { fired } = stateAt(events, object.obj, frame)
  const enter = fired.findLast(event => event.verb === 'enter')
  const cue = fired.findLast(event => event.verb === 'enter' || event.verb === 'exit')
  const exit = cue?.verb === 'exit' ? cue : undefined
  // stateAt pre-rolls opening entrances so they land on the hook. Playback and the push still start at frame zero.
  const playbackFrom = Math.max(0, enter?.atFrame ?? 0)
  const nextExit = exit ?? stateAt(events, object.obj, Infinity).fired.find(event =>
    event.verb === 'exit' && event.atFrame > frame)
  const pushEnd = Math.min(object.toFrame, nextExit?.atFrame ?? object.toFrame)
  const cameraFrame = Math.min(frame, pushEnd)
  const entered = enter?.toState === 'wipe'
    ? Math.min(1, progress(cameraFrame - enter.atFrame, WIPE_IN)) : 1
  const remaining = exit ? exit.toState === 'wipe' ? 1 - progress(frame - exit.atFrame, WIPE_OUT, EXIT) : 0 : 1
  const reveal = entered * remaining

  const mark = fired.findLast(event => event.verb === 'mark')
  const region = mark && mark.toState !== 'none' && Object.hasOwn(params.regions, mark.toState)
    ? params.regions[mark.toState] : undefined
  if (mark && mark.toState !== 'none' && !region) throw new Error('photo_plate mark needs a named region or none')

  const moves = fired.filter(event =>
    event.verb === 'move' && event.atFrame >= playbackFrom && event.atFrame <= cameraFrame).map(event => {
    const target: Region | undefined = Object.hasOwn(params.regions, event.toState) ? params.regions[event.toState] : undefined
    if (event.toState === 'wide' && params.spotlight) return { atFrame: event.atFrame, region: null as Region | null }
    if (!target) throw new Error('photo_plate move needs a named region')
    return { atFrame: event.atFrame, region: target }
  })

  return {
    params,
    visible: !!enter && frame >= object.fromFrame && frame < object.toFrame && remaining > 0,
    playbackFrom,
    reveal,
    push: drift(frame, playbackFrom, pushEnd, params.push * 100),
    cameraFrame,
    moves,
    region,
    drawn: region && mark ? Math.min(1, progress(frame - mark.atFrame, DRAW)) : 0,
    loops: loopMarks(params, fired, frame),
  }
}

/** The loops on a recording (markStyle 'loop'): each named region's loop from its own mark, the latest only unless
 *  keepMarks; drawn on in 8 frames on the utility curve, its 3 px echo 3 frames later; 'none' clears them. */
export const LOOP = { drawFrames: 8, echoDelay: 3, stroke: 9, echo: 3, echoTurnDegrees: 4 } as const
const UTILITY = (t: number) => { // cubic-bezier(0.2, 0, 0, 1)
  if (t <= 0) return 0
  if (t >= 1) return 1
  let lo = 0, hi = 1
  for (let i = 0; i < 30; i++) {
    const m = (lo + hi) / 2, x = 3 * (1 - m) ** 2 * m * 0.2 + m ** 3
    if (x < t) lo = m; else hi = m
  }
  const m = (lo + hi) / 2
  return 3 * (1 - m) * m ** 2 + m ** 3
}
function loopMarks(params: ReturnType<typeof ParamsSchema.parse>, fired: readonly EngineEvent[], frame: number) {
  if (params.markStyle !== 'loop') return []
  const marks = fired.filter(event => event.verb === 'mark')
  const cleared = marks.findLastIndex(event => event.toState === 'none')
  const live = marks.slice(cleared + 1)
  return (params.keepMarks ? live : live.slice(-1)).map(event => {
    const region = params.regions[event.toState]
    if (!region) throw new Error('photo_plate mark needs a named region or none')
    const since = frame - event.atFrame
    const clamp = (v: number) => Math.min(1, Math.max(0, v))
    return { name: event.toState, region, drawn: UTILITY(clamp(since / LOOP.drawFrames)),
      echo: UTILITY(clamp((since - LOOP.echoDelay) / LOOP.drawFrames)) }
  })
}

/** Spotlight poses interpolate together; crop interpolation preserves coverage even at opposite corners. */
export function photoPlateSpotlight(box: Size, state: ReturnType<typeof photoPlateState>) {
  const { params } = state
  const picture = 'video' in params ? params.video : params.image
  const base = coverCrop(picture, box, params.focus)
  const initial = { crop: base, light: { x: 0, y: 0, w: 1, h: 1 }, strength: 0 }
  type Pose = typeof initial
  const mix = (a: number, b: number, t: number) => a + (b - a) * t
  const interpolatePose = (a: Pose, b: Pose, elapsed: number): Pose => {
    // Fixed cue lead, independent of the selected motion profile's entrance curve.
    const t = progress(elapsed, MOVE, value => value * value * (3 - 2 * value))
    if (t === 0) return a
    if (t === 1) return b
    return {
      crop: { left: mix(a.crop.left, b.crop.left, t), top: mix(a.crop.top, b.crop.top, t),
        width: mix(a.crop.width, b.crop.width, t), height: mix(a.crop.height, b.crop.height, t) },
      light: { x: mix(a.light.x, b.light.x, t), y: mix(a.light.y, b.light.y, t),
        w: mix(a.light.w, b.light.w, t), h: mix(a.light.h, b.light.h, t) },
      strength: mix(a.strength, b.strength, t),
    }
  }
  let from = initial, to = initial, start = state.playbackFrom
  for (const move of state.moves) {
    from = interpolatePose(from, to, move.atFrame - start)
    const region = move.region
    if (!region) to = { ...initial, light: from.light }
    else {
      const shortIsWidth = box.width <= box.height
      const span = shortIsWidth ? region.w * base.width : region.h * base.height
      const zoom = Math.min(MAX_ZOOM, Math.max(1, REGION_SHARE * (shortIsWidth ? box.width : box.height) / span))
      to = { crop: coverCrop(picture, box, { x: region.x + region.w / 2, y: region.y + region.h / 2 }, 0, zoom),
        light: region, strength: 1 }
    }
    start = move.atFrame
  }
  return interpolatePose(from, to, state.cameraFrame - start)
}
