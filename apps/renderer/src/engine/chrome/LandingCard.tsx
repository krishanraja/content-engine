import React from 'react'
import { HOUSE, HOUSE_FONTS, SLAB_FONT, houseLandingFrame, houseLandingHeight, type HouseSafeZones } from '../../house/geometry'
import { balanceWords, textWidth, typeset } from '../../house/metrics'
import { MOTION, progress } from '../clock'
import type { EngineBeat, EngineRenderProps } from '../props'

/** Where the why-ladder lands (Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys; get rid of everything
 *  that suggests predictions, calls, dated, odds or scores"): what this shows, then the open question handed to the
 *  viewer. Never a verdict, a forecast, odds, a meter or a date. Structural and token-driven only: the final look comes
 *  from the concept stage. */
export interface LandingCardProps { props: EngineRenderProps; frame: number }

/** The card's kicker, the same words the page and the Short use (config/studio.json copy.landing_kicker). */
export const LANDING_KICKER = 'What this shows'

// Tall uses the intersection of the four delivery platforms' safe zones.
// Wide has its own 5% title-safe inset, rather than a rotated tall layout.
export const ENDING_SAFE = {
  '9:16': { leftPx: 100, rightPx: 180, topPx: 180, bottomPx: 420 },
  '16:9': { leftPx: 96, rightPx: 96, topPx: 54, bottomPx: 54 },
} satisfies Record<EngineRenderProps['aspect'], HouseSafeZones>

export function landingCardLayout(aspect: EngineRenderProps['aspect'], shows: string, openQuestion: string) {
  const c = HOUSE.landing
  const safe = ENDING_SAFE[aspect]
  const tall = aspect === '9:16'
  const width = tall ? houseLandingFrame(shows, openQuestion, { ...safe, rightPx: safe.rightPx + c.shadow }).width : 1200
  const left = tall ? safe.leftPx : (1920 - width) / 2
  const { height } = houseLandingHeight(shows, openQuestion, width)
  const canvasHeight = tall ? 1920 : 1080
  const top = tall ? Math.min(c.top, canvasHeight - safe.bottomPx - height - c.shadow) : (canvasHeight - height) / 2
  return { left, top, width, height, box: { left, top, width: width + c.shadow, height: height + c.shadow } }
}

/** The landing in the News Bill look (Ruling, Krish, 2026-12-25: "The rest you can upgrade", approved from the rendered
 *  picture caption-card-landing): a flat band of the series colour across the whole frame, the open question as a bill
 *  (Anton capitals, each line as large as the measure allows) and what this shows under it in Epunda Slab. No kicker,
 *  no border, no offset shadow, no rule, no italic. The words are the cut's own, unchanged.
 *
 *  Recomposed from the picture, which ran its words to x 1020 and y 1560, under Instagram's rail and caption. On the
 *  tall frame the words keep to `tallWords`, clear of every zone every channel draws its own buttons and text in
 *  (config/channel-safe-zones.json, shapes.tall, which billLanding.test.ts reads): only the band's flat colour runs
 *  under the action rail. The band stands clear of his face (the beat's faceKeepOut, velib/keepout.py): over his head
 *  or under his chin, whichever side sets the words larger. */
export const BILL_LANDING = {
  // The question: Anton capitals. Each line grows from the size the words were broken at until it fills the measure, or
  // until it is lineGrow times that size, so a short last line is never a shout.
  questionSize: 137, lineGrow: 1.35, questionLineHeight: 0.95, questionLetterSpacingEm: 0,
  // What this shows: Epunda Slab 480.
  showsSize: 69, showsLineHeight: 1.03, showsLetterSpacingEm: -0.01, showsWeight: 480,
  // The colour stands as far over the capitals as it does under the last line's descenders.
  gap: 12, paddingTop: 24, paddingBottom: 28,
  // Where the band has not the height for the question at the whole measure, its lines are set to one narrower width, so
  // they still make a block with two straight sides.
  blockWidths: [1, 0.98, 0.96, 0.94, 0.92, 0.9, 0.88, 0.86, 0.84, 0.82, 0.8],
  // When the words are long (the contract allows 200 and 300 characters) the sizes step down, the question to half at
  // most and the support line to 44 px at least. Of the settings that fit, the one whose question fills most of the measure
  // is taken, then the one that sets both largest.
  questionScales: [1, 0.96, 0.92, 0.88, 0.84, 0.8, 0.76, 0.72, 0.68, 0.64, 0.6, 0.56, 0.52, 0.5],
  showsScales: [1, 0.92, 0.84, 0.76, 0.68, 0.64],
  // The question stays the larger line by half again at least, so it is always the one read first.
  questionOverShows: 1.5,
  wideWidth: 1600,
  // The tall words' box: x 100 to 860, as the look's caption; y 272 to 1320, between the account row and Instagram's caption.
  tallWords: { left: 100, right: 860, top: 272, bottom: 1320 },
  // What the band leaves between itself and his face box. The box stops at his hairline or a little over it: on his 29
  // November take (box 363 px tall, top y 668) his hair starts between y 623 and 648, up to an eighth of the box over
  // it. So the band keeps a fifth of the box's own height clear over it, which holds at any framing, and 80 px under his chin.
  hairShare: 0.2, underChin: 80,
} as const

/** The room an accent takes over a line of capitals, as a share of the type's size: Anton's É stands .24 em over its H and
 *  its Å .37, where the lines are set .09 em apart. And what a cedilla hangs under the last line. */
export function accentRoom(line: string): { over: number; under: number } {
  const marks = line.toUpperCase().normalize('NFD')
  return { over: /\u030a/.test(marks) ? 0.38 : /[\u0300-\u0304\u0306-\u0309\u030b-\u0315]/.test(marks) ? 0.25 : 0, under: /[\u0326-\u0328]/.test(marks) ? 0.25 : 0 }
}

export interface BillLandingLayout {
  left: number; top: number; width: number; height: number
  band: { left: number; top: number; width: number; height: number }
  /** The words' box: what must sit inside the safe area. */
  box: { left: number; top: number; width: number; height: number }
  questionLines: string[]; questionSizes: number[]; /** px over each question line for its accents, and under the last. */ questionOver: number[]; questionUnder: number; showsSize: number; showsLines: string[]
  /** Where his head leaves the question no room for the support line too: that line's own band, under his chin. */
  apart?: { band: { left: number; top: number; width: number; height: number }; box: { left: number; top: number; width: number; height: number } }
}

export function billLandingLayout(aspect: EngineRenderProps['aspect'], shows: string, openQuestion: string, face?: EngineBeat['faceKeepOut']): BillLandingLayout {
  const c = BILL_LANDING
  const safe = ENDING_SAFE[aspect]
  const tall = aspect === '9:16'
  const [canvasWidth, canvasHeight] = tall ? [1080, 1920] : [1920, 1080]
  const words = tall ? c.tallWords
    : { left: (canvasWidth - c.wideWidth) / 2, right: (canvasWidth + c.wideWidth) / 2, top: safe.topPx + 60, bottom: canvasHeight - safe.bottomPx - 60 }
  const { left } = words, width = words.right - words.left
  const tracked = c.questionLetterSpacingEm
  const at = (grow: number | 'measure', share = 1) => ([q, s]: readonly [number, number]) => {
    const base = Math.floor(c.questionSize * q), showsSize = Math.round(c.showsSize * s)
    const questionLines = balanceWords('anton', openQuestion.toUpperCase(), base, width, tracked).map((line) => line.join(' '))
    // The size at which each line meets the measure. `measure` takes every line there, however small the size its words were
    // broken at, a short line no more than lineGrow times the smallest one; `share` takes them to that part of it instead.
    const full = questionLines.map((line) => base * width / textWidth('anton', typeset(line), base, tracked))
    const most = grow === 'measure' ? Math.min(c.questionSize, ...full) * share * c.lineGrow : base * grow
    const questionSizes = full.map((size) => Math.floor(Math.min(most, size * share)))
    const showsLines = balanceWords('epunda480', shows, showsSize, width, c.showsLetterSpacingEm).map((line) => line.join(' '))
    // Lines without an accent stand where they always did.
    const rooms = questionLines.map(accentRoom)
    const questionOver = rooms.map((room, i) => Math.ceil(room.over * questionSizes[i]! + (i ? rooms[i - 1]!.under * questionSizes[i - 1]! : 0)))
    const questionUnder = Math.ceil(rooms.at(-1)!.under * questionSizes.at(-1)!)
    // One word longer than the measure would run off the frame, whatever the height.
    const across = showsLines.every((line) => textWidth('epunda480', typeset(line), showsSize, c.showsLetterSpacingEm) <= width + 0.5)
    const questionHeight = questionSizes.reduce((sum, size, i) => sum + size * c.questionLineHeight + questionOver[i]!, 0) + questionUnder
    const showsHeight = showsLines.length * showsSize * c.showsLineHeight
    const height = questionHeight + c.gap + showsHeight
    // How much of the measure the question fills, then how large both are: a question over half a band of plain colour is a
    // caption, not a bill.
    const fill = questionSizes.reduce((sum, size, i) => sum + Math.min(1, size / full[i]!), 0) / full.length
    const block = questionSizes.every((size, i) => size > full[i]! * share - 1.5) ? 0.15 : 0
    const worth = 3 * fill + block + questionSizes.reduce((sum, size) => sum + size, 0) / full.length / c.questionSize + s
    return { q, s, worth, questionOver, questionUnder, questionSizes, showsSize, questionLines, showsLines, height, questionHeight, showsHeight, across }
  }
  const pairs = c.questionScales.flatMap((q) => c.showsScales.map((s) => [q, s] as const))
    .sort((a, b) => (2 - a[0] - a[1]) - (2 - b[0] - b[1]) || b[0] - a[0])
  // Only the longest words the contract allows need the last pass, where no line grows.
  const tried = [...c.blockWidths.flatMap((share) => pairs.map(at('measure', share))), ...pairs.map(at(c.lineGrow)), ...pairs.map(at(1))].filter((t) => t.across && Math.min(...t.questionSizes) >= t.showsSize * c.questionOverShows)
  // Where the words may stand. With his face known: under his chin or over his head, whichever sets them larger. With no
  // face on the beat the tall band starts no higher than the v5 card does (HOUSE.landing.top) while the words fit under
  // it, and climbs only for longer ones. On a wide frame with no face, or no room beside it, they stand in the middle.
  const fitting = (height: number) => tried.filter((t) => t.height <= height).reduce<typeof tried[number] | undefined>((kept, t) => (!kept || t.worth > kept.worth + 1e-6 ? t : kept), undefined)
  const places: { top: number; bottom: number; hold: 'top' | 'bottom' | 'middle' }[] = face
    ? [{ top: face.top + face.height + c.underChin + c.paddingTop, bottom: words.bottom, hold: 'bottom' },
       { top: words.top, bottom: face.top - c.hairShare * face.height - c.paddingBottom, hold: 'bottom' }]
    : tall ? [{ top: HOUSE.landing.top + c.paddingTop, bottom: words.bottom, hold: 'bottom' }, { top: words.top, bottom: words.bottom, hold: 'bottom' }]
      : [{ top: words.top, bottom: words.bottom, hold: 'middle' }]
  const best = places.map((place) => ({ place, fit: fitting(place.bottom - place.top) }))
    .filter((option) => option.fit)
    .sort((a, b) => face ? b.fit!.worth - a.fit!.worth : 0)[0]
    ?? (face && !tall ? { place: { top: words.top, bottom: words.bottom, hold: 'middle' as const }, fit: fitting(words.bottom - words.top) } : undefined)
  const fit = best?.fit
  // Over his head there is often room for the question at the whole measure and not for the words under it as well. Those then
  // take a band of their own under his chin, where they stand larger too. Only where both come out larger than together.
  const over = places[1], under = places[0]
  if (tall && face && over) {
    const split = tried.filter((t) => t.questionHeight <= over.bottom - over.top && t.showsHeight <= under!.bottom - under!.top)
      .reduce<typeof tried[number] | undefined>((kept, t) => (!kept || t.worth > kept.worth + 1e-6 ? t : kept), undefined)
    if (split && (!fit || split.worth > fit.worth + 0.05 && split.showsSize >= fit.showsSize && Math.max(...split.questionSizes) >= Math.max(...fit.questionSizes))) {
      const top = over.bottom - split.questionHeight, showsTop = under!.bottom - split.showsHeight
      const bandOf = (at: number, height: number) => ({ left: 0, top: at - c.paddingTop, width: canvasWidth, height: height + c.paddingTop + c.paddingBottom })
      const box = { left, top, width, height: split.questionHeight }
      return { ...box, band: bandOf(top, split.questionHeight), box, questionLines: split.questionLines, questionSizes: split.questionSizes, questionOver: split.questionOver,
        questionUnder: split.questionUnder, showsSize: split.showsSize, showsLines: split.showsLines,
        apart: { band: bandOf(showsTop, split.showsHeight), box: { left, top: showsTop, width, height: split.showsHeight } } }
    }
  }
  if (!best || !fit) {
    throw new Error('ve: the landing does not fit the safe area in the News Bill look at a readable size'
      + (face ? ' clear of his face' : '') + ': shorten what this shows or the open question')
  }
  const room = best.place.bottom - best.place.top - fit.height
  const top = best.place.top + (best.place.hold === 'middle' ? room / 2 : room)
  const band = { left: 0, top: top - c.paddingTop, width: canvasWidth, height: fit.height + c.paddingTop + c.paddingBottom }
  return { left, top, width, height: fit.height, band, box: { left, top, width, height: fit.height },
    questionLines: fit.questionLines, questionSizes: fit.questionSizes, questionOver: fit.questionOver, questionUnder: fit.questionUnder, showsSize: fit.showsSize, showsLines: fit.showsLines }
}

type LandingBeat = EngineBeat & { landing: NonNullable<EngineBeat['landing']> }

/** The landing beat on screen at a frame, when it carries its landing. A landing beat without one (an archived cut's
 *  closing beat) draws captions like any other. */
export function landingBeatAt(props: EngineRenderProps, frame: number): LandingBeat | null {
  if (props.ending && frame >= props.ending.fromFrame) return null
  const beat = props.beats.find((candidate) => candidate.role === 'landing' && !!candidate.landing && frame >= candidate.fromFrame && frame < candidate.toFrame)
  return beat?.landing ? beat as LandingBeat : null
}

export function landingCardModel(props: EngineRenderProps, frame: number) {
  const beat = landingBeatAt(props, frame)
  if (!beat) return null
  return {
    ...landingCardLayout(props.aspect, beat.landing.shows, beat.landing.open_question),
    kicker: LANDING_KICKER,
    face: beat.faceKeepOut,
    shows: beat.landing.shows,
    openQuestion: beat.landing.open_question,
    // A decelerating arrival: no bounce, overshoot or slap.
    arrival: progress(frame - beat.fromFrame, MOTION.enterFrames),
  }
}

/** The landing replaces the captions for the landing beat. Time comes from the master clock. */
export function LandingCard({ props, frame }: LandingCardProps): React.ReactElement | null {
  const model = landingCardModel(props, frame)
  if (!model) return null
  if (props.look === 'news-bill') return <BillLanding props={props} shows={model.shows} openQuestion={model.openQuestion} face={model.face} arrival={model.arrival} />
  const c = HOUSE.landing
  const tokens = props.tokens
  return (
    <div data-landing="" style={{ position: 'absolute', zIndex: 905, left: model.left, top: model.top, width: model.width,
      boxSizing: 'border-box', background: tokens.cream, color: tokens.ink,
      border: `${c.border}px solid ${tokens.ink}`, boxShadow: `${c.shadow}px ${c.shadow}px 0 ${tokens.ink}`,
      padding: `${c.paddingTop}px ${c.paddingX}px ${c.paddingBottom}px`, display: 'flex', flexDirection: 'column', gap: c.gap,
      transform: `translateY(${(model.arrival - 1) * 40}px)`, opacity: model.arrival, pointerEvents: 'none' }}>
      <span style={{ fontFamily: HOUSE_FONTS.data, fontWeight: 600, fontSize: c.kickerSize, lineHeight: 1.3, letterSpacing: `${c.kickerLetterSpacingEm}em`, textTransform: 'uppercase' }}>{model.kicker}</span>
      <p style={{ margin: 0, fontFamily: HOUSE_FONTS.structure, fontWeight: c.showsWeight, fontSize: c.showsSize, lineHeight: c.showsLineHeight, letterSpacing: `${c.showsLetterSpacingEm}em`, overflowWrap: 'anywhere' }}>{model.shows}</p>
      <p data-open-question="" style={{ margin: 0, borderTop: `${c.questionRule}px solid ${tokens.ink}`, paddingTop: c.questionPaddingTop, fontFamily: HOUSE_FONTS.dek, fontStyle: 'italic', fontWeight: 400, fontSize: c.questionSize, lineHeight: c.questionLineHeight, overflowWrap: 'anywhere' }}>{model.openQuestion}</p>
    </div>
  )
}

/** The landing drawn in the News Bill look (props.look, spec style.look). Each line is its own block, set where the
 *  layout measured it, so the frame is exactly the layout the safe-area check read. */
function BillLanding({ props, shows, openQuestion, face, arrival }: { props: EngineRenderProps; shows: string; openQuestion: string; face: EngineBeat['faceKeepOut']; arrival: number }): React.ReactElement {
  const c = BILL_LANDING
  const layout = billLandingLayout(props.aspect, shows, openQuestion, face)
  const tokens = props.tokens
  const band = (box: typeof layout.band): React.CSSProperties => ({ position: 'absolute', left: box.left, top: box.top, width: box.width, height: box.height,
    boxSizing: 'border-box', background: tokens.channel, color: tokens.ink, paddingTop: c.paddingTop, paddingLeft: layout.left, pointerEvents: 'none' })
  const move: React.CSSProperties = { transform: `translateY(${(arrival - 1) * 40}px)`, opacity: arrival }
  const support = (
    <p data-shows="" style={{ margin: `${layout.apart ? 0 : c.gap + layout.questionUnder}px 0 0`, width: layout.width, fontFamily: SLAB_FONT, fontWeight: c.showsWeight, fontSize: layout.showsSize,
      lineHeight: c.showsLineHeight, letterSpacing: `${c.showsLetterSpacingEm}em`, fontVariantNumeric: 'lining-nums' }}>
      {layout.showsLines.map((line, i) => <span key={i} style={{ display: 'block', whiteSpace: 'nowrap' }}>{typeset(line)}</span>)}
    </p>
  )
  return (
    <>
      <div data-landing="" data-look="news-bill" style={{ ...band(layout.band), zIndex: 905, ...move }}>
        <p data-open-question="" style={{ margin: 0, width: layout.width, fontFamily: HOUSE_FONTS.display, fontWeight: 400,
          lineHeight: c.questionLineHeight, letterSpacing: `${c.questionLetterSpacingEm}em`, textTransform: 'uppercase' }}>
          {layout.questionLines.map((line, i) => <span key={i} style={{ display: 'block', whiteSpace: 'nowrap', fontSize: layout.questionSizes[i], ...(layout.questionOver[i] ? { paddingTop: layout.questionOver[i] } : {}) }}>{typeset(line)}</span>)}
        </p>
        {layout.apart ? null : support}
      </div>
      {layout.apart ? <div data-landing-support="" data-look="news-bill" style={{ ...band(layout.apart.band), zIndex: 905, ...move }}>{support}</div> : null}
    </>
  )
}
