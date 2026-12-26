import React from 'react'
import { HOUSE, HOUSE_FONTS, SLAB_FONT, houseLandingFrame, houseLandingHeight, type HouseSafeZones } from '../../house/geometry'
import { balanceWords, typeset } from '../../house/metrics'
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
 *  (Anton capitals, every line one size, the largest that fits) and what this shows under it in Epunda Slab. No kicker,
 *  no border, no offset shadow, no rule, no italic. The words are the cut's own, unchanged.
 *
 *  Recomposed from the picture, which ran its words to x 1020 and y 1560: on the tall frame the words keep to the
 *  safe box every landing keeps to (ENDING_SAFE: x 100 to 900, nothing under y 1500), so the band's colour may run
 *  under the platforms' buttons and its words never do. The band starts no higher than the v5 card does (y 930) while
 *  the words fit under it at a readable size; only a landing too long for that climbs. */
export const BILL_LANDING = {
  // The question: Anton capitals with a cap height of at most 118 px (Anton's capitals are 0.859 of its size).
  questionSize: 137, questionLineHeight: 1, questionLetterSpacingEm: 0.005,
  // What this shows: Epunda Slab 480 at 69 / 1.08 / -.024em, the look's landing support line.
  showsSize: 69, showsLineHeight: 1.08, showsLetterSpacingEm: -0.024, showsWeight: 480, showsWordSpacingEm: -0.06,
  gap: 24, paddingTop: 50, paddingBottom: 60,
  // When the words are long (the contract allows 200 and 300 characters) the sizes step down, the question to half at
  // most and the support line to 44 px at least; the pair that gives up least of both is taken, the question winning a tie.
  questionScales: [1, 0.96, 0.92, 0.88, 0.84, 0.8, 0.76, 0.72, 0.68, 0.64, 0.6, 0.56, 0.52, 0.5],
  showsScales: [1, 0.92, 0.84, 0.76, 0.68, 0.64],
  // The question stays the larger line by half again at least, so it is always the one read first.
  questionOverShows: 1.5,
  wideWidth: 1200,
} as const

export interface BillLandingLayout {
  left: number; top: number; width: number; height: number
  band: { left: number; top: number; width: number; height: number }
  /** The words' box: what must sit inside the safe area. */
  box: { left: number; top: number; width: number; height: number }
  questionSize: number; showsSize: number; questionLines: string[]; showsLines: string[]
}

export function billLandingLayout(aspect: EngineRenderProps['aspect'], shows: string, openQuestion: string): BillLandingLayout {
  const c = BILL_LANDING
  const safe = ENDING_SAFE[aspect]
  const tall = aspect === '9:16'
  const [canvasWidth, canvasHeight] = tall ? [1080, 1920] : [1920, 1080]
  const width = tall ? canvasWidth - safe.leftPx - safe.rightPx : c.wideWidth
  const left = tall ? safe.leftPx : (canvasWidth - width) / 2
  const bottom = canvasHeight - safe.bottomPx
  // The words may climb to the safe top less the arrival's travel (the 60 px every landing keeps clear above it); on the
  // wide frame they sit in the middle, so the same is kept clear under them.
  const room = tall ? bottom - (safe.topPx + 60) : canvasHeight - 2 * (safe.topPx + 60)
  // On the tall frame the band starts no higher than the v5 card (HOUSE.landing.top) while the words fit under it.
  const preferred = tall ? bottom - HOUSE.landing.top - c.paddingTop : room
  const at = ([q, s]: readonly [number, number]) => {
    const questionSize = Math.round(c.questionSize * q), showsSize = Math.round(c.showsSize * s)
    const questionLines = balanceWords('anton', openQuestion.toUpperCase(), questionSize, width, c.questionLetterSpacingEm).map((line) => line.join(' '))
    const showsLines = balanceWords('epunda480', shows, showsSize, width, c.showsLetterSpacingEm).map((line) => line.join(' '))
    const height = questionLines.length * questionSize * c.questionLineHeight + c.gap + showsLines.length * showsSize * c.showsLineHeight
    return { questionSize, showsSize, questionLines, showsLines, height }
  }
  const pairs = c.questionScales.flatMap((q) => c.showsScales.map((s) => [q, s] as const))
    .sort((a, b) => (2 - a[0] - a[1]) - (2 - b[0] - b[1]) || b[0] - a[0])
  const tried = pairs.map(at).filter((t) => t.questionSize >= t.showsSize * c.questionOverShows)
  const fit = tried.find((t) => t.height <= preferred) ?? tried.find((t) => t.height <= room)
  if (!fit) throw new Error('ve: the landing does not fit the safe area in the News Bill look at a readable size: shorten what this shows or the open question')
  const top = tall ? bottom - fit.height : (canvasHeight - fit.height) / 2
  const band = { left: 0, top: top - c.paddingTop, width: canvasWidth, height: fit.height + c.paddingTop + c.paddingBottom }
  return { left, top, width, height: fit.height, band, box: { left, top, width, height: fit.height },
    questionSize: fit.questionSize, showsSize: fit.showsSize, questionLines: fit.questionLines, showsLines: fit.showsLines }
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
  if (props.look === 'news-bill') return <BillLanding props={props} shows={model.shows} openQuestion={model.openQuestion} arrival={model.arrival} />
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
function BillLanding({ props, shows, openQuestion, arrival }: { props: EngineRenderProps; shows: string; openQuestion: string; arrival: number }): React.ReactElement {
  const c = BILL_LANDING
  const layout = billLandingLayout(props.aspect, shows, openQuestion)
  const tokens = props.tokens
  return (
    <div data-landing="" data-look="news-bill" style={{ position: 'absolute', zIndex: 905, left: layout.band.left, top: layout.band.top, width: layout.band.width, height: layout.band.height,
      boxSizing: 'border-box', background: tokens.channel, color: tokens.ink, paddingTop: c.paddingTop, paddingLeft: layout.left,
      transform: `translateY(${(arrival - 1) * 40}px)`, opacity: arrival, pointerEvents: 'none' }}>
      <p data-open-question="" style={{ margin: 0, width: layout.width, fontFamily: HOUSE_FONTS.display, fontWeight: 400, fontSize: layout.questionSize,
        lineHeight: c.questionLineHeight, letterSpacing: `${c.questionLetterSpacingEm}em`, textTransform: 'uppercase' }}>
        {layout.questionLines.map((line, i) => <span key={i} style={{ display: 'block', whiteSpace: 'nowrap' }}>{typeset(line)}</span>)}
      </p>
      <p data-shows="" style={{ margin: `${c.gap}px 0 0`, width: layout.width, fontFamily: SLAB_FONT, fontWeight: c.showsWeight, fontSize: layout.showsSize,
        lineHeight: c.showsLineHeight, letterSpacing: `${c.showsLetterSpacingEm}em`, wordSpacing: `${c.showsWordSpacingEm}em`, fontVariantNumeric: 'lining-nums' }}>
        {layout.showsLines.map((line, i) => <span key={i} style={{ display: 'block', whiteSpace: 'nowrap' }}>{typeset(line)}</span>)}
      </p>
    </div>
  )
}
