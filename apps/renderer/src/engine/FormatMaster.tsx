import { setHouseDataFace, setHouseLook, setHouseOneFace } from '../house/geometry'
import retiredStyles from '../../../../config/retired-styles.json'
import { CharacterLayer } from './character'
import { Fragment, type ReactElement } from 'react'
import { z } from 'zod'
import { AbsoluteFill, Img, OffthreadVideo, Sequence } from 'remotion'
import { BrandFrame } from './BrandFrame'
import { onTwos, progress, setMotionProfile, useEngineFrame } from './clock'
import { stageBubbleBox } from './devices/typing_bubble'
import { headlineLayout } from './devices/headline'
import { lightStage } from './chrome/lightStage'
import { headlineState } from './devices/headline/state'
import { DEVICES } from './devices/registry'
import { FOCUS, PEN } from './devices/focus'
import type { Box } from './devices/types'
import { slotsFor, splitCameraBox, splitPlatePosition, windowCameraState } from './layouts'
import { setActiveCanvas } from './kit/lock'
import { resolveMotion, type MotionProfile } from './kit/motionProfiles'
import { beatMotion, focusMotion, groundTexture, halftoneTexture, keepsOutgoing, stageGround, sweepStyle, transitionFrames, type CameraView } from './kit/beatMotion'
import { focusRoom, placed } from './kit/focus'
import { Brackets, PaperTexture, SketchFrame, TORN_DEVICES, TornFilter, TornSeam, cutoutPose, darkGround, scanLines, splitGroundColour, tokensFor } from './kit/overlays'
import { HeroType, heroArea, heroLayout, heroPhrase } from './kit/heroType'
import { impactStyle } from './kit/impact'
import { FOCUS_SCALE, LEAD_AFTER, TRANSITION_FRAMES, cameraAt, cameraStyle, flashAt, hitFrames, leadMoveAt, leadStyle, leads } from './kit/ingredients'
import { GRAMMAR_GROW, regionSlots } from './kit/layout'
import { boxStyle, featherMask, isStaging, staged, stagingGeometry, trayRise } from './kit/staging'
import { layoutSlots } from './kit/layout'
import { evidenceBox } from './kit/editorialMotion'
import {LadderSequence} from './v5/Sequence'
import { EngineAudio } from './audio'
import { GradedBackdrop } from './treatments/Grade'
import { band } from './captions/kit'
import { TitleMoment } from './title/TitleMoment'
import { DepthLayer, liveItems, type DepthItem } from './depth/DepthLayer'
import { isDepthTheme } from './captions/names'
import { DEPTH_STYLES } from './captions/depth'
import { CanvasGround, canvasHeadY } from './kit/canvasGround'
import { Vignette, liftFilter } from './treatments/Finish'
import { CutawayLayer } from './kit/cutaway'
import type { EngineBeat, EngineObject, EngineRenderProps } from './props'

// Placement belongs to the composition, never to a strict device schema.
const PlaceSchema = z.object({
  left: z.number().finite(), top: z.number().finite(),
  width: z.number().finite().positive(), height: z.number().finite().positive(),
  scale: z.number().finite().positive(),
}).strict()

/** What the camera sees on a beat (kit/focus.ts): for zoomToFocus (or focus on the event, `wantFocus`) the first device
 *  that reports a focus line, mapped through its SPLIT placement, and the room it must stay in; for followPen the first
 *  scribble's pen tip. Read under a motion style, or for focus on the event alone. */
function cameraView(profile: MotionProfile | undefined, beat: EngineBeat, slots: readonly Box[], objects: ReadonlyMap<string, EngineObject>,
  props: EngineRenderProps, at: number, wantFocus = false): CameraView & { focusIndex: number } {
  const placeOf = (object: EngineObject) => {
    const place = Object.hasOwn(object.params, 'place') ? PlaceSchema.safeParse(object.params.place) : undefined
    return place?.success ? place.data : undefined
  }
  const first = beat.uses.length ? objects.get(beat.uses[0]!) : undefined
  const firstPlace = first ? placeOf(first) : undefined
  const fallback = firstPlace ? { left: firstPlace.left, top: firstPlace.top,
    width: firstPlace.width * firstPlace.scale, height: firstPlace.height * firstPlace.scale } : slots[0]
  const focusable = wantFocus && beat.uses.some((id) => { const object = objects.get(id); return !!object && Object.hasOwn(FOCUS, object.device) })
  if (profile?.camera.kind === 'zoomToFocus' || profile?.overlays?.includes('brackets') || focusable) {
    for (const [index, id] of beat.uses.entries()) {
      const object = objects.get(id)
      const report = object && Object.hasOwn(FOCUS, object.device) ? FOCUS[object.device] : undefined
      if (!object || !report) continue
      const place = placeOf(object)
      const box = place ? { left: 0, top: 0, width: place.width, height: place.height } : slots[index]
      if (!box) continue
      const { place: _place, ...params } = object.params
      const focus = report({ object: place ? { ...object, params } : object, events: props.events, box, aspect: props.aspect, frame: at })
      if (!focus) continue
      const room = focusRoom(props.aspect, beat.layout, beat.plate?.source !== 'none', slots)
      return { focusIndex: index, room, fallback, focusable, focus: { ...focus, rect: placed(focus.rect, place),
        ...(focus.from ? { from: placed(focus.from, place) } : {}) } }
    }
  }
  if (profile?.camera.kind === 'followPen') {
    for (const id of beat.uses) {
      const object = objects.get(id)
      const track = object && Object.hasOwn(PEN, object.device) ? PEN[object.device] : undefined
      if (!object || !track) continue
      const place = placeOf(object)
      const { place: _place, ...params } = object.params
      const tip = track(place ? { ...object, params } : object, props.events)
      return { focusIndex: 0, fallback, pen: (f) => {
        const p = tip(f)
        return p && place ? [place.left + p[0] * place.scale, place.top + p[1] * place.scale] : p
      } }
    }
  }
  return { focusIndex: 0, fallback, ...(focusable ? { focusable } : {}) }
}

/** The composition owns the clock; every device and chrome layer receives global frames. `stem={false}` leaves the
 *  stem to the wrapper that plays it from the render's frame 0, under the sting (VeCut); with no flag the tree is the
 *  one it always was (houseGolden.test.ts). */
/** One real picture under a beat's graphics, fitted by cover (never stretched: F53), with an ink scrim at its foot so
 *  the graphics and captions over it stay readable (Krish, 2026-11-18: "making actual use of the full screen"). */
/** One world (Krish, 2026-11-18: "create visual consistency between the two styles interchanging in a world class art
 *  directed way"): a beat with a drawn device stands on its photograph thrown out of focus and graded down (focus 1), a
 *  beat with none shows the photograph sharp (focus 0), both in one grade (treatments/Grade.tsx), and the focus racks
 *  across RACK_FRAMES after a cut between the two kinds, so the picture never says the same thing twice. */
const RACK_FRAMES = 12
const FIGURE_DEVICES = new Set(['kinetic_stat', 'stat_strip'])
export function backdropFocus(beats: readonly EngineBeat[], beat: EngineBeat, frame: number): number {
  const kind = (b: EngineBeat) => (b.uses.length > 0 ? 1 : 0)
  const index = beats.indexOf(beat), before = index > 0 ? beats[index - 1]! : undefined
  const from = before?.backdrop ? kind(before) : kind(beat), to = kind(beat)
  const t = Math.min(1, Math.max(0, (frame - beat.fromFrame) / RACK_FRAMES)), eased = t * t * (3 - 2 * t)
  return from + (to - from) * eased
}

function Backdrop({ src, tokens, focus, frame, width, height }: { src: string; tokens: EngineRenderProps['tokens']; focus: number; frame: number; width: number; height: number }) {
  return <AbsoluteFill data-backdrop data-backdrop-focus={focus.toFixed(3)}>
    <GradedBackdrop src={src} focus={focus} tokens={tokens as unknown as Record<string, string>} frame={frame} width={width} height={height} />
    <AbsoluteFill style={{ background: `linear-gradient(180deg, color-mix(in srgb, ${tokens.ink} 38%, transparent) 0%, transparent 42%, color-mix(in srgb, ${tokens.ink} 72%, transparent) 100%)` }} />
  </AbsoluteFill>
}

/** The ink scrim behind the devices above his head on an anchor beat: ink from the top of the frame to the region's foot,
 *  then clear by his forehead. Nothing on a beat with no device. */
export function anchorScrim(staging: { region: Box } | undefined, beat: EngineBeat, mode: string | undefined, tokens: EngineRenderProps['tokens']) {
  if (!staging || mode !== 'anchor' || !beat.uses.length) return null
  const foot = staging.region.top + staging.region.height
  return <AbsoluteFill data-anchor-scrim style={{ background: `linear-gradient(180deg, color-mix(in srgb, ${tokens.ink} 92%, transparent) 0px, color-mix(in srgb, ${tokens.ink} 86%, transparent) ${foot}px, transparent ${foot + 90}px)` }} />
}

/** A staged beat's staging: its devices' region is the beat's deviceRegion when compile moved them clear of a depth
 *  caption's lines (velib/keepout.py device_band), else the staging's own. */
export function beatStaging<S extends { region: Box }>(staging: S, beat: Pick<EngineBeat, 'deviceRegion'>): S {
  return beat.deviceRegion ? { ...staging, region: { ...beat.deviceRegion } } : staging
}

/** A device that draws a real picture: a photo plate, or any device whose params name a picture (`src`, `logoSrc`). */
export function realImage(object: EngineObject | undefined): boolean {
  if (!object) return false
  if (object.device === 'photo_plate') return true
  const visit = (v: unknown): boolean => Array.isArray(v) ? v.some(visit)
    : !!v && typeof v === 'object' && Object.entries(v as Record<string, unknown>).some(([k, x]) => ((k === 'src' || k === 'logoSrc') && typeof x === 'string') || visit(x))
  return visit(object.params)
}

/** The boxes for a staged beat's devices: props in the staging's prop boxes, the others sharing its region. */
export function anchorSlots(uses: readonly string[], isProp: (id: string) => boolean, staging: { region: Box; props?: Box[] | undefined },
  fill = false): Box[] {
  const rest = uses.filter(id => !isProp(id))
  const shared = regionSlots(staging.region, rest.length, GRAMMAR_GROW, fill)
  let r = 0, p = 0
  return uses.map(id => isProp(id) ? staging.props![Math.min(p++, staging.props!.length - 1)]! : shared[r++]!)
}

/** The title lockup's wordmark: the stacked mark on a cut dated before 26 Nov, as it was signed (F33), and none from 26 Nov
 *  (props.titleMoment.wordmark false), when S3h on the v5 outro is the cut's one wordmark and the stacked V10 is retired. */
export function titleWordmark(props: EngineRenderProps) {
  return props.titleMoment?.wordmark === false ? undefined : props.brand.stacked
}

export function FormatMaster({ stem = true, ...props }: EngineRenderProps & { stem?: boolean }) {
  const v5 = props.renderTheme === 'makeyourmindup-v5' || props.format === 'why-ladder-v5'
  setHouseDataFace(v5)
  // One family a frame (props.oneFace, spec style.layout.one_typeface): every house role resolves to the caption face.
  setHouseOneFace(!!props.oneFace)
  // The look (props.look, spec style.look): under the News Bill every role but the Anton display resolves to Epunda Slab.
  setHouseLook(props.look)
  for (const {kind, id} of (v5 ? retiredStyles : [])) {
    if ((kind === 'motion_style' && props.motion?.style === id) ||
        (kind === 'format_look' && props.format === id) ||
        (kind === 'caption_theme' && props.captionTheme === id) ||
        (kind === 'device' && props.objects.some(object => object.device === id))) {
      throw new Error(`${kind} ${id} is retired by the v5 ruling`)
    }
  }
  const frame = useEngineFrame()
  if (props.format === 'why-ladder-v5') return <LadderSequence props={props} frame={frame} stem={stem}/>
  const objects = new Map(props.objects.map((object) => [object.obj, object]))
  const width = props.aspect === '9:16' ? 1080 : 1920
  const height = props.aspect === '9:16' ? 1920 : 1080
  const activeBeat = props.beats.find((beat) => frame >= beat.fromFrame && frame < beat.toFrame)
  const split = activeBeat?.layout === 'SPLIT'
  const camera = split ? splitCameraBox(props.aspect) : undefined
  const hasWindow = props.beats.some(beat => beat.layout === 'WINDOW')
  const faceState = hasWindow ? windowCameraState(props.beats, props.aspect, frame) : undefined
  setActiveCanvas(width, height)
  // The motion style he picked (props.motion), or the house motion when there is none: every device reads it.
  const ingredients = props.ingredients
  // A crossfade handover (style.transitions crossfade) dissolves beat into beat on the style's own clock, its length
  // set by the energy and kept within the 6 to 10 frames a crossfade may take.
  const chosen = resolveMotion(props.motion)
  // A leading handover (style.transitions.lead, kit/ingredients.ts) is the handover: the style's own crossfade or
  // curve entrance would fade or move the incoming beat a second time, so under a lead the style's beats cut.
  const leading = leads(ingredients)
  const profile = chosen && ingredients?.transition === 'crossfade'
    ? { ...chosen, transition: 'crossfade' as const, transitionFrames: Math.min(10, Math.max(6, TRANSITION_FRAMES[ingredients.energy])) }
    : chosen && leading ? { ...chosen, transition: 'cut' as const } : chosen
  setMotionProfile(profile)
  // Focus on the event (style.camera.focus): the graphics layer pushes onto the line a device reports, for a style that
  // does not already zoom to it. Never a zoom of the camera, so his take is never cropped by it.
  const focusOn = !!ingredients?.focus && profile?.camera.kind !== 'zoomToFocus'
  // A staging (kit/staging.ts) places his take and a graphics panel on every beat that shows him; a piece with a
  // WINDOW beat keeps the window's own moves.
  // Stage with a subject matte (props.matte) cuts his take out of his wall, so the panel shows round him (shot grammar step 5).
  // Canvas (kit/staging.ts) is always cut out: his wall is gone and he stands over the ground.
  if (props.layout?.mode === 'canvas' && !props.matte) throw new Error('ve: the canvas staging needs props.matte')
  const staging = !hasWindow && isStaging(props.layout?.mode, props.aspect)
    ? stagingGeometry(props.layout!.mode as 'band', props.aspect, props.captionPlacement, !!props.captionTheme,
      props.layout?.mode === 'stage' && !!props.matte, !!props.layout?.tallTake, props.layout?.framing ?? 'wide') : undefined
  // A depth caption (captions/depth) crosses his head through the matte: only on the anchor or canvas staging, and never
  // drawn in front of him instead.
  const depthTheme = isDepthTheme(props.captionTheme) ? props.captionTheme : undefined
  if (depthTheme && !props.matte) throw new Error(`ve: depth caption ${depthTheme} needs props.matte`)
  if (depthTheme && !(staging && (props.layout?.mode === 'anchor' || props.layout?.mode === 'canvas')))
    throw new Error(`ve: depth caption ${depthTheme} needs the anchor or canvas staging`)
  // Under the shot grammar (props.layout.grammar; Ruling, Krish, 2026-11-20: one staging per cut) a band or stage cut's
  // graphics-only beat stays in the panel with his face on screen; only an anchor cut's plate takes the whole frame.
  const grammar = props.layout?.grammar ? props.layout : undefined
  const stagedNow = staging && activeBeat && staged(activeBeat, grammar) ? staging : undefined
  // A full-frame graphic beat: no plate, and not held in the staging by the grammar.
  const plateBeat = (b: EngineBeat) => b.layout === 'STAGE' && b.plate?.source === 'none' && !(staging && staged(b, grammar))
  const stagedTake = stagedNow ? { ...boxStyle(stagedNow.take), borderRadius: stagedNow.take.radius,
    ...(stagedNow.take.border ? { border: `6px solid ${props.tokens.cream}`, boxSizing: 'border-box' as const, boxShadow: `14px 14px 0 ${props.tokens.inkDeep}` } : {}) } : undefined
  // Close framing (kit/staging.ts closeGeometry): the box's edges fade out by a mask, never a blur of him. On a cut-out the
  // mask is on him (his shoulders end soft); on an anchor it is on his wall, and his matted subject is drawn whole over it.
  const feathered = stagedTake && stagedNow?.feather && (stagedNow.cutout || props.matte) ? { ...stagedTake, ...featherMask(stagedNow.feather) } : stagedTake

  // His take, drawn once as the picture and, through the subject matte, once more over the type set behind him (the depth
  // layer): the same box, the same crop and lift, frame for frame, so he lands exactly on himself.
  // Impact zoom (kit/impact.ts): a push about his eyes on the take layer only, composed outside the segment's own crop or
  // face lift, so the captions, graphics and frame stay still. With no props.impact the tree is the one it always was.
  const impact = props.impact ? impactStyle(props.impact, frame) : undefined
  const pushed = (video: ReactElement) => props.impact
    ? <AbsoluteFill data-impact={impact ? 'push' : 'rest'} style={impact}>{video}</AbsoluteFill> : video
  const takeLayer = (src: string | undefined, transparent: boolean, keyPrefix: string, whole = false) => props.segments.map((segment, index) => (
        <Sequence key={`${keyPrefix}-${index}`} from={segment.fromFrame} durationInFrames={segment.durationFrames}>
          <AbsoluteFill style={{ overflow: 'hidden', ...(faceState?.box ?? camera ?? (whole ? stagedTake : feathered) ?? {}), ...(faceState ? { borderRadius: 210 * faceState.windowed, border: `${6 * faceState.windowed}px solid ${props.tokens.cream}`, boxSizing: 'border-box' as const, boxShadow: `${10 * faceState.windowed}px ${10 * faceState.windowed}px 0 ${props.tokens.inkDeep}`, transform: `scale(${faceState.scale})`, transformOrigin: 'center center' } : {}) }}>
            {pushed(<OffthreadVideo
              src={src ?? segment.src}
              trimBefore={segment.trimBeforeFrames}
              muted
              {...(transparent ? { transparent: true } : {})}
              style={{
                width: '100%', height: '100%', objectFit: 'cover',
                ...(split ? { objectPosition: splitPlatePosition(activeBeat?.plate?.crop) } : segment.crop && (!faceState || faceState.windowed === 0) ? {
                  transformOrigin: 'center center',
                  transform: `translate(${segment.crop.x}px, ${segment.crop.y}px) scale(${segment.crop.scale})`,
                } : faceLift(props.aspect, faceState?.windowed ?? 0) > 1 ? {
                  transformOrigin: 'center bottom',
                  transform: `scale(${faceLift(props.aspect, faceState?.windowed ?? 0)})`,
                } : {}),
              }}
            />)}
            {!transparent && profile?.ground.texture === 'halftone' && <AbsoluteFill style={halftoneTexture(props.tokens)} />}
          </AbsoluteFill>
        </Sequence>
      ))
  const cutout = !!staging?.cutout && !!props.matte
  const take = takeLayer(cutout ? props.matte!.src : undefined, cutout, 'segment')
  // Depth (kit/depth.ts): type behind him needs the matted take laid over it; mounted only while such type is on screen.
  const depthItems = (props.depth ?? []) as DepthItem[]
  const titleBehind = !!props.titleMoment?.behind && frame >= props.titleMoment.fromFrame && frame < props.titleMoment.toFrame
  // A depth caption's behind role (captions/depth) joins the type set behind him.
  const capBehind = depthTheme ? DEPTH_STYLES[depthTheme].behind(props, frame) : null
  const behindNow = liveItems(depthItems, frame, true).length > 0 || titleBehind || !!capBehind
  const depthLayer = <DepthLayer items={depthItems} frame={frame} tokens={props.tokens} width={width} height={height} back />
  const titleBack = titleBehind ? <TitleMoment words={props.titleMoment!.words} fromFrame={props.titleMoment!.fromFrame} toFrame={props.titleMoment!.toFrame}
        frame={frame} aspect={props.aspect} width={width} height={height} tokens={props.tokens as unknown as Record<string, string>}
        wordmark={titleWordmark(props)} Image={Img} behind={props.titleMoment!.behind} /> : null
  const depthBehind = !behindNow ? null : capBehind
    ? <AbsoluteFill key="depth-behind" data-depth-behind>{depthLayer}{titleBack}{capBehind}</AbsoluteFill>
    : <AbsoluteFill key="depth-behind" data-depth-behind>{depthLayer}{titleBack}</AbsoluteFill>
  // The finish's lift (treatments/Finish.tsx) brightens him only, never his wall: on a cut-out staging the take is only
  // him; elsewhere the matted subject carries it over his take, and with no matte there is no lift.
  const lift = liftFilter(props.finish)
  const wallFades = !!stagedNow?.feather && !cutout && !!props.matte
  const subject = (behindNow || lift || wallFades) && props.matte && !cutout ? <AbsoluteFill key="depth-subject" data-depth-subject {...(lift ? { style: { filter: lift } } : {})}>
      {takeLayer(props.matte.src, true, 'subject', wallFades)}</AbsoluteFill> : null
  const takeDrawn = lift && cutout ? [<AbsoluteFill key="finish-lift" data-finish-lift style={{ filter: lift }}>{take}</AbsoluteFill>] : take
  const depthFront = liveItems(depthItems, frame, false).length ? <AbsoluteFill key="depth-front" data-depth-front>
      <DepthLayer items={depthItems} frame={frame} tokens={props.tokens} width={width} height={height} back={false} /></AbsoluteFill> : null

  const beatLayers = props.beats.map((beat, beatIndex) => {
        // Beats mount by frame range with no time offset, so media nested inside a device (a recording's own
        // Sequence) runs on the same global clock as everything else (INV-ONE-CLOCK).
        // A cutaway (kit/cutaway.tsx) draws its own full frame over everything under the captions; it is never a staged layer.
        if (beat.shot === 'cutaway') return null
        const next = props.beats[beatIndex + 1]
        const prev = beatIndex > 0 ? props.beats[beatIndex - 1] : undefined
        // A crossfade (or a carry) keeps the outgoing beat mounted, held on its last frame, fading out under the
        // incoming one for the transition's frames. With no style every beat still cuts. A leading handover keeps it
        // LEAD_AFTER frames more, its clock still running so its exit carries on while the next beat arrives over it.
        const leadOut = leading && beat.transitionOut !== 'carry' && keepsOutgoing(profile, beat, next, true)
        // A full-screen picture and a beat that shows his face never dissolve into each other: half of each is his face
        // as a ghost through the picture (Krish, 2026-11-18, yes to cutting them clean). They cut; same kinds still dissolve.
        const fullScreen = plateBeat
        const kindChange = !!next && !!props.layout && fullScreen(beat) !== fullScreen(next)
        const overlap = leadOut ? LEAD_AFTER : profile && !kindChange && keepsOutgoing(profile, beat, next) ? transitionFrames(profile) : 0
        const outgoing = frame >= beat.toFrame && frame < beat.toFrame + overlap
        if ((frame < beat.fromFrame || frame >= beat.toFrame) && !outgoing) return null
        const now = outgoing && !leadOut ? beat.toFrame - 1 : frame
        // The layout ingredient (kit/layout.ts): a graphics-only beat's devices fill the region the captions leave.
        const graphicsOnly = plateBeat(beat)
        // A depth caption's lines are a second keep-out for the devices (velib/keepout.py): where a line meets the staging's
        // region, compile moves the devices to the band of the region clear of every line (beat.deviceRegion) or refuses.
        const stagedBeat = staging && staged(beat, grammar) ? beatStaging(staging, beat) : undefined
        // Anchor: a real image or document stands beside him at his scale (its prop box); the rest share the space above
        // his head (kit/staging.ts). Elsewhere every device shares the staging's region.
        const isProp = (id: string) => !!stagedBeat?.props?.length && realImage(objects.get(id))
        const usesEvidence = (device?: string) =>
          (profile?.evidence === 'measure-line' && device === 'kinetic_stat') ||
          (profile?.evidence === 'source-fold' && device === 'quote_card')
        // Reserve the caption band before dividing a wide graphics stage between stacked devices.
        const reserved = graphicsOnly && props.aspect === '16:9' && beat.uses.some(id => usesEvidence(objects.get(id)?.device))
          ? evidenceBox({ left: 0, top: 0, width, height }, props.aspect, props.captionPlacement) : undefined
        const slots = (stagedBeat ? anchorSlots(beat.uses, isProp, stagedBeat, props.layout?.mode === 'stage') : undefined)
          ?? (graphicsOnly ? layoutSlots(props.layout, props.aspect, props.captionPlacement, !!props.captionTheme, beat.uses.length, reserved) : undefined)
          ?? slotsFor(beat.layout, props.aspect, beat.uses.length)
        if (beat.layout === 'WINDOW' && slots.length)
          slots[0] = { left: 0, top: 0, width, height }
        // A style on twos steps its graphics; the take and captions stay on every frame.
        const at = profile?.onTwos ? onTwos(now, beat.fromFrame) : now
        // What a leaving beat shows never runs past its own end: its objects hold their last frame (one that lives on
        // into the next beat keeps running), so nothing on it blinks out while it is still on screen.
        const shown = outgoing ? Math.min(at, beat.toFrame - 1) : at
        const layerHeight = beat.layout === 'SPLIT' ? splitCameraBox(props.aspect).top : height
        const view = profile || focusOn ? cameraView(profile, beat, slots, objects, props, shown, focusOn) : undefined
        // The push keeps a graphics-only beat's layout region inside the frame, as it does a staged beat's: a full-width
        // proof card pushed 1.2x from the frame's centre lost its left edge (Fri 20 Nov short, ai-music-slam, 19 Nov 2026).
        const layoutRegion = graphicsOnly && props.layout && props.layout.mode !== 'house' && slots.length ? {
          left: Math.min(...slots.map(b => b.left)), top: Math.min(...slots.map(b => b.top)),
          width: Math.max(...slots.map(b => b.left + b.width)) - Math.min(...slots.map(b => b.left)),
          height: Math.max(...slots.map(b => b.top + b.height)) - Math.min(...slots.map(b => b.top)) } : undefined
        const motion = profile ? beatMotion(profile, props.beats, beatIndex, now, view!, width, layerHeight, stagedBeat?.region ?? layoutRegion, focusOn ? FOCUS_SCALE : undefined)
          : view?.focusable ? focusMotion(view, now, beat, FOCUS_SCALE, width, layerHeight) : undefined
        // Between two full-screen pictures the outgoing one stays solid under the incoming one's fade, so nothing under
        // both (his take) shows through the dissolve.
        const underFullScreen = outgoing && !!next && fullScreen(beat) && fullScreen(next)
        const fade = (motion?.fade ?? 1) * (outgoing && !leadOut && !underFullScreen ? 1 - progress(frame - beat.toFrame, overlap, (t) => t) : 1)
        // The beat's own move in a leading handover: arriving over the one before, and leaving, dimming to dark.
        const lead = leading ? leadMoveAt(ingredients!, beat, !!prev && prev.transitionOut !== 'carry', leadOut, frame, width, height) : undefined
        const sweep = profile && (beat.layout === 'STAGE' || beat.layout === 'SPLIT') ? sweepStyle(profile, props.tokens, beat, now) : null
        const ground = beat.layout === 'SPLIT' ? { height: splitCameraBox(props.aspect).top, backgroundColor: profile ? splitGroundColour(profile, props.tokens) : props.tokens.cream, overflow: 'hidden' as const }
          // A STAGE beat with no plate is voice over graphics: the take is hidden under the house ink ground,
          // the ground StageHeader's logo is drawn for.
          // face-with-proof (lightStage) sits on the light wash of its SPLIT stage.
          : plateBeat(beat) ? (lightStage(props)
            ? { background: `radial-gradient(ellipse at 50% 40%, ${props.tokens.cream} 0%, color-mix(in srgb, ${props.tokens.cream} 86%, ${props.tokens.mint}) 100%)` }
            : stageGround(profile, props.tokens)) : {}
        // What the style lays on a graphic ground (kit/overlays.tsx): only a SPLIT stage or a graphics-only STAGE beat
        // has one; over his take full frame nothing is laid.
        const grounded = beat.layout === 'SPLIT' || plateBeat(beat)
        const overlays = profile?.overlays ?? []
        const sinceBeat = at - beat.fromFrame
        const hero = profile?.type?.hero && grounded ? heroPhrase(beat, objects, props.events, props.captions, shown) : undefined
        const heroDraw = hero ? heroLayout(hero, heroArea(props.aspect, layerHeight, beat.uses.some(id => !hero.replaces.includes(id)))) : undefined
        const torn = overlays.includes('torn')
        const styleGround = (profile ? <>
              {sweep && <AbsoluteFill style={sweep} />}
              {grounded && groundTexture(profile.ground.texture, props.tokens, frame) && <AbsoluteFill data-ground-texture style={groundTexture(profile.ground.texture, props.tokens, frame)!} />}
              {grounded && profile.ground.texture === 'paper' && <PaperTexture id={beat.id} width={width} height={layerHeight} tokens={props.tokens} />}
              {grounded && overlays.includes('scanLines') && <AbsoluteFill data-scan-lines style={scanLines(props.tokens)} />}
              {grounded && overlays.includes('sketchFrame') && profile.boil && <SketchFrame id={beat.id} width={width} height={layerHeight}
                tokens={props.tokens} sinceFrames={sinceBeat} boil={profile.boil} />}
              {torn && <TornFilter id={beat.id} tokens={props.tokens} />}
            </> : sweep && <AbsoluteFill style={sweep} />)
        const backdropEl = graphicsOnly && beat.backdrop ? <Backdrop src={beat.backdrop.src} tokens={props.tokens} focus={backdropFocus(props.beats, beat, at)} frame={at} width={width} height={layerHeight} /> : undefined
        const scrim = anchorScrim(stagedBeat, beat, props.layout?.mode, props.tokens)
        const layer = (
          <AbsoluteFill key={`devices-${beat.id}`} style={fade < 1 ? { ...ground, opacity: fade } : ground}>
            {/* With no style this slot holds nothing, exactly as before (houseGolden.test.ts); a backdrop joins it only
                when the beat has one, so every cut without one draws the same tree. */}
            {/* Anchor: his wall is pale, so the space above his head gets an ink scrim falling from the top of the frame,
                the ground the house devices are drawn for (step 5; white type on his wall measured unreadable). With none,
                the slot is exactly as before (houseGolden.test.ts). */}
            {scrim ? <>{backdropEl ? <>{styleGround}{backdropEl}</> : styleGround}{scrim}</> : backdropEl ? <>{styleGround}{backdropEl}</> : styleGround}
            <AbsoluteFill style={motion?.layer}>
            {[heroDraw ? <HeroType key="hero-type" layout={heroDraw} frame={at} tokens={props.tokens} width={width} height={layerHeight} onDark={darkGround(profile)} /> : null,
              ...beat.uses.map((id, index) => {
              const object = objects.get(id)
              if (!object) throw new Error(`ve: no object ${id}`)
              // Type as hero stands in for the text devices whose words it sets.
              if (hero?.replaces.includes(id)) return null
              const Device = Object.hasOwn(DEVICES, object.device) ? DEVICES[object.device] : undefined
              if (!Device) throw new Error(`ve: no device ${object.device}`)
              const { place, ...params } = object.params
              if (Object.hasOwn(object.params, 'place') && beat.layout !== 'SPLIT')
                throw new Error(`ve: place on non-SPLIT object ${id}`)
              const placement = Object.hasOwn(object.params, 'place')
                ? PlaceSchema.parse(place) : undefined
              const deviceObject = placement ? { ...object, params } : object
              let box = placement ? { left: 0, top: 0, width: placement.width, height: placement.height } : slots[index]
              // A full scene plate on a graphics-only beat is the frame itself (18 Nov 2026: clipped to its slot it drew a
              // small square on bare ink and cut the crocodile out of the Wed 18 hook).
              if (object.device === 'scene_plate' && beat.layout === 'STAGE' && object.params.full !== false)
                box = { left: 0, top: 0, width, height }
              if (!box) throw new Error(`ve: no slot ${index} in ${beat.layout}`)
              if (usesEvidence(object.device))
                box = evidenceBox(box, props.aspect, props.captionPlacement)
              if (beat.layout === 'STAGE' && object.device === 'cursor_buddy') {
                let bottom = 0
                for (const peerId of beat.uses) {
                  const peer = objects.get(peerId)
                  if (peer?.device === 'typing_bubble') {
                    const card = stageBubbleBox(peer.params, width, height)
                    bottom = Math.max(bottom, card.top + card.height)
                  } else if (peer?.device === 'headline') {
                    const h = headlineState(peer, props.events, at)
                    const area = h.at ?? { x: 60, y: height === 1920 ? 220 : 180, w: width - 120, h: height === 1920 ? 987 : 720 }
                    const text = headlineLayout(h.lines, area.w, h.swipe?.line, 'h' in area ? area.h : undefined)
                    const top = h.at ? area.y : area.y + ((height === 1920 ? 987 : 720) - text.height - (h.dek ? 134 : 0)) / 2
                    bottom = Math.max(bottom, top + text.height + (h.dek ? 134 : 0))
                  }
                }
                if (bottom) {
                  const top = bottom + 24
                  const room = (height === 1920 ? 1207 : 900) - top
                  // No text-free space means the supporting character cannot be shown safely.
                  if (room < 60) return null
                  box = { left: 60, top, width: width - 120, height: room }
                }
              }
              // Clip in frame coordinates so the device receives the original slot box.
              // STAGE shares the whole canvas; other layouts retain their slot clips.
              const clipPath = `inset(${box.top}px ${width - box.left - box.width}px ${height - box.top - box.height}px ${box.left}px${beat.layout === 'P6' && index === 1 ? ' round 40px' : ''})`
              const cutout = torn && TORN_DEVICES.includes(object.device)
              const device = <Device object={deviceObject} events={props.events} box={box} tokens={tokensFor(object.device, props.tokens, profile)} aspect={props.aspect}
                frame={leadOut && outgoing ? Math.min(at, Math.max(object.toFrame, beat.toFrame) - 1) : at} />
              // paper-cutout: the piece leans a little on its own centre and is nudged by hand each step (on twos);
              // the torn edge and shadow are drawn round it afterwards, so the shadow falls straight down.
              // Logo tiles lean one by one inside the device (tileLean), so the device itself does not.
              const pose = cutout ? cutoutPose(id, object.device, Math.floor(sinceBeat / 2), !(object.device === 'logo_card' && object.params.tiles === true)) : undefined
              return (
                <AbsoluteFill key={id} style={{ ...(placement ? { left: placement.left, top: placement.top, width: placement.width, height: placement.height, transform: `scale(${placement.scale})`, transformOrigin: 'top left' } : beat.layout === 'SPLIT' ? {} : { clipPath }),
                  // Everything outside the proof dims (living-ui), once the camera is on it.
                  // A figure is never dimmed: a number on screen is read, not set dressing (Tue 17, 18 Nov 2026: the
                  // ban share and the 41 votes went dark behind the block).
                  ...(motion && index !== (view?.focusIndex ?? 0) && motion.dim < 1 && !FIGURE_DEVICES.has(object.device) ? { opacity: motion.dim } : {}),
                  // paper-cutout: a card or logo tile is cut out with a torn edge and a hard shadow.
                  ...(cutout ? { filter: `url(#torn-${beat.id})` } : {}) }}>
                  {pose ? <div data-cutout={id} style={{ position: 'absolute', inset: 0,
                    transform: `translate(${pose.dx}px, ${pose.dy}px) rotate(${pose.tiltDeg}deg)`,
                    transformOrigin: `${box.left + box.width / 2}px ${box.top + box.height / 2}px` }}>{device}</div> : device}
                </AbsoluteFill>
              )
            }),
              overlays.includes('brackets') && view?.focus ? <Brackets key="brackets" focus={view.focus} width={width} height={layerHeight} tokens={props.tokens} /> : null,
            ].filter((node, i, all) => profile ? true : i > 0 && i < all.length - 1)}
            </AbsoluteFill>
          </AbsoluteFill>
        )
        // A leading handover moves the whole beat, its tray and torn seam included, and dims it as it leaves.
        const moved = (drawn: ReactElement) => lead
          ? <AbsoluteFill key={`lead-${beat.id}`} data-lead={beat.id} style={leadStyle(lead)}>{drawn}</AbsoluteFill> : drawn
        // tray: the graphics sit in a cream tray that rises from bottom left over his chest, with a hard ink drop.
        if (stagedBeat?.rises) {
          const rise = trayRise(frame, beat.fromFrame)
          return moved(<Fragment key={`devices-${beat.id}`}>
            <div data-staging-tray style={{ ...boxStyle(stagedBeat.panel), borderRadius: stagedBeat.panel.radius, backgroundColor: props.tokens.cream,
              boxShadow: `16px 16px 0 ${props.tokens.inkDeep}`, opacity: rise.opacity * fade,
              transform: `translateY(${rise.ty}px) scale(${rise.scale})`, transformOrigin: 'bottom left' }} />
            <AbsoluteFill style={{ opacity: rise.opacity, transform: `translateY(${rise.ty}px) scale(${rise.scale})`,
              transformOrigin: `${stagedBeat.panel.left}px ${stagedBeat.panel.top + stagedBeat.panel.height}px` }}>{layer}</AbsoluteFill>
          </Fragment>)
        }
        // paper-cutout: the stock is torn where it meets his take, under the captions and the mark tile.
        return moved(torn && beat.layout === 'SPLIT' ? <Fragment key={`devices-${beat.id}`}>{layer}
          <AbsoluteFill style={fade < 1 ? { opacity: fade } : undefined}>
            <TornSeam id={beat.id} width={width} seam={layerHeight} tokens={props.tokens} />
          </AbsoluteFill></Fragment> : layer)
      }).concat(hasWindow ? take : [])
  const brandLayers = props.beats.map((beat) => (frame < beat.fromFrame || frame >= beat.toFrame ? null : (
        <AbsoluteFill key={`brand-${beat.id}`}>
          <BrandFrame props={props} beat={beat} frame={frame} />
        </AbsoluteFill>
      )))
  // The episode title moment (props.titleMoment): the line he says becomes ONE full-frame lockup with the stacked wordmark
  // inside it (none from 26 Nov: titleWordmark), over his face panel on a wide cut and over the band on a short (Ruling,
  // Krish, 2026-11-19; title/TitleMoment.tsx).
  // The wordmark is the lockup's own, from config/brand-palette.json through props.brand: it never comes or goes on its own.
  // A panel that is the whole frame (stage's) builds the title in the devices' region, never over his take.
  const titlePanel = staging ? (staging.panel.height > 0 && staging.panel.height < height ? staging.panel : staging.region) : undefined
  const titleLayer = props.titleMoment && !props.titleMoment.behind && frame >= props.titleMoment.fromFrame && frame < props.titleMoment.toFrame ? (
    <AbsoluteFill key="title-moment" data-title-moment>
      <TitleMoment words={props.titleMoment.words} fromFrame={props.titleMoment.fromFrame} toFrame={props.titleMoment.toFrame}
        frame={frame} aspect={props.aspect} width={width} height={height} tokens={props.tokens as unknown as Record<string, string>}
        wordmark={titleWordmark(props)} Image={Img} fullFrom={props.titleMoment.fullFrom}
        panel={props.titleMoment.fullFrom !== undefined ? titlePanel : undefined} />
    </AbsoluteFill>) : null
  // The staging's ground: stage's cream band, the ink panel and band's series-colour hairline, all under his take.
  const stagingGround = stagedNow && props.layout?.mode === 'canvas' ? (
    <AbsoluteFill key="staging-ground" data-staging="canvas">
      <CanvasGround ground={props.layout.ground} tokens={props.tokens} width={width} height={height} frame={frame}
        headY={canvasHeadY(stagedNow.take, props.beats.find((beat) => beat.faceKeepOut)?.faceKeepOut)} />
    </AbsoluteFill>)
    : stagedNow && !stagedNow.rises ? (
    <AbsoluteFill key="staging-ground" data-staging={props.layout!.mode} style={{ backgroundColor: stagedNow.under === 'cream' ? props.tokens.cream : props.tokens.ink }}>
      <div style={{ ...boxStyle(stagedNow.panel), borderRadius: stagedNow.panel.radius, background: `radial-gradient(ellipse at 30% 30%, ${props.tokens.inkSoft} 0%, ${props.tokens.ink} 70%)` }} />
      {groundTexture(profile?.ground.texture, props.tokens, frame) ? <div data-ground-texture style={{ ...boxStyle(stagedNow.panel), borderRadius: stagedNow.panel.radius, ...groundTexture(profile?.ground.texture, props.tokens, frame)! }} /> : null}
      {/* Stage's corner shares the hairline's slot (only band draws a hairline), so a band cut's tree is unchanged. */}
      {stagedNow.hairline ? <div style={{ ...boxStyle(stagedNow.hairline), backgroundColor: props.tokens.channel }} />
        : stagedNow.corner ? <div data-staging-corner style={{ ...boxStyle(stagedNow.corner), borderRadius: stagedNow.corner.radius,
          backgroundColor: props.tokens.inkDeep, boxShadow: `inset 6px 6px 0 color-mix(in srgb, ${props.tokens.mint} 22%, transparent)` }} /> : null}
    </AbsoluteFill>) : undefined
  // A backdrop fills the panel above his face, over the ink panel and under the take and the graphics; with none the
  // staging ground is exactly as before.
  const panelBackdrop = stagingGround && activeBeat?.backdrop ? (
    <AbsoluteFill key="staging-backdrop" data-backdrop-panel>
      <div style={{ ...boxStyle(stagedNow!.panel), borderRadius: stagedNow!.panel.radius, overflow: 'hidden' }}>
        <Backdrop src={activeBeat.backdrop.src} tokens={props.tokens} focus={backdropFocus(props.beats, activeBeat, frame)} frame={frame} width={stagedNow!.panel.width} height={stagedNow!.panel.height} /></div>
    </AbsoluteFill>) : undefined
  // On a cut-out staging the take is only him, so the type behind him goes under it; elsewhere the matted subject is laid
  // over the type to put him back in front of it.
  const depthPicture = [...(depthBehind ? [depthBehind] : []), ...(subject ? [subject] : [])]
  const framed = cutout ? [...(depthBehind ? [depthBehind] : []), ...takeDrawn] : [...takeDrawn, ...depthPicture]
  const picture = stagingGround ? [stagingGround, ...(panelBackdrop ? [panelBackdrop] : []), ...(!hasWindow ? framed : depthPicture)]
    : (!hasWindow ? framed : false)
  const drawPicture = !!stagingGround || depthPicture.length > 0 || takeDrawn !== take
  // The finish's vignette sits over the picture and under the graphics and captions.
  const vignette = props.finish?.vignette ? [<Vignette key="finish-vignette" tokens={props.tokens} />] : []
  // A graphics-only STAGE beat with no staging draws its backdrop across the whole frame, under its graphics, so a proof sits
  // on its own page and the frame is never bare ink (Krish, 2026-11-18: "making actual use of the full screen when it isn't
  // my face"; Wed 18's full-frame proof beats filled 11 to 32% of the frame). With no backdrop the tree is unchanged.
  const fullBackdrop = !stagedNow && !isStaging(props.layout?.mode, props.aspect) && activeBeat?.backdrop && activeBeat.layout === 'STAGE' && activeBeat.plate?.source === 'none' ? (
    <AbsoluteFill key="full-backdrop" data-backdrop-full>
      <Backdrop src={activeBeat.backdrop.src} tokens={props.tokens} focus={backdropFocus(props.beats, activeBeat, frame)} frame={frame} width={width} height={height} />
    </AbsoluteFill>) : null
  // The cutaway (spec shot `cutaway`): a full-frame plate over his take and the graphics, under the frame's chrome; it cuts in
  // and out hard on its beat's own frames. With none on the frame the tree is unchanged.
  const cutaway = activeBeat?.shot === 'cutaway' ? [<CutawayLayer key={`cutaway-${activeBeat.id}`} props={props} beat={activeBeat} frame={frame} objects={objects} />] : []
  // With no ingredients the tree is exactly what it was before them (houseGolden.test.ts flattens it).
  if (!ingredients) return (
    <AbsoluteFill style={{ backgroundColor: props.tokens.ink, overflow: 'hidden' }}>
      {drawPicture ? picture : !hasWindow && take}
      {[...(fullBackdrop ? [fullBackdrop] : []), ...vignette, ...beatLayers, ...(depthFront ? [depthFront] : [])]}
      {[...cutaway, ...(props.character ? [<CharacterLayer key="character" track={props.character} frame={frame} />] : []), ...brandLayers, ...(titleLayer ? [titleLayer] : [])]}
      <EngineAudio audio={props.audio} stem={stem} />
    </AbsoluteFill>
  )
  // The camera and the handover (kit/ingredients.ts) move the whole picture, his take and the graphics together; the
  // captions and the frame stay still over it, and a flash of cream lands over the picture under the captions. A
  // leading handover moves the two beats instead (above), so the camera makes no handover move of its own.
  const hits = ingredients.hits ? hitFrames(props.events) : []
  const flash = flashAt(ingredients, props.beats, hits, frame)
  return (
    <AbsoluteFill style={{ backgroundColor: props.tokens.ink, overflow: 'hidden' }}>
      <AbsoluteFill data-ingredient-camera style={cameraStyle(cameraAt(ingredients, props.beats, hits, frame, width, height), width, height)}>
        {drawPicture ? picture : !hasWindow && take}
        {[...(fullBackdrop ? [fullBackdrop] : []), ...vignette, ...beatLayers, ...(depthFront ? [depthFront] : [])]}
      </AbsoluteFill>
      {flash > 0 ? <AbsoluteFill data-flash style={{ backgroundColor: props.tokens.cream, opacity: flash }} /> : null}
      {[...cutaway, ...(props.character ? [<CharacterLayer key="character" track={props.character} frame={frame} />] : []), ...brandLayers, ...(titleLayer ? [titleLayer] : [])]}
      <EngineAudio audio={props.audio} stem={stem} />
    </AbsoluteFill>
  )
}

/** His full-frame take on a tall cut is framed FACE_LIFT from its bottom edge, so his face sits about 85 px higher and
 *  clears the caption band under his chin (Ruling, Krish, 2026-11-19: "Halo + frame me higher"; Fri 20 Nov: the take
 *  framed his chin 12 px above the art-directed captions, which cannot go lower than Instagram's caption zone). The lift
 *  eases out as the take shrinks into its window, so a face beat and a window beat meet without a jump. */
export const FACE_LIFT = 1.1
export function faceLift(aspect: string, windowed: number): number {
  if (aspect !== '9:16') return 1
  const w = Math.min(1, Math.max(0, windowed))
  return 1 + (FACE_LIFT - 1) * (1 - w)
}
