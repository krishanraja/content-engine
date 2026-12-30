import { HOUSE_FONTS, SLAB_FONT, houseLook, houseOneFace } from '../../house/geometry'
import { balanceWords, textWidth, typeset } from '../../house/metrics'
import { MOTION, progress } from '../clock'
import type { Box, DeviceProps } from '../devices/types'
import type { kineticState } from '../devices/kinetic_stat/state'
import type { quoteCardState } from '../devices/quote_card/state'
import { band } from '../captions/kit'
import type { EngineRenderProps } from '../props'
import { freeRegion } from './layout'
import { RegionFit } from './regionFit'

/** A stage passes the entire frame. Keep the evidence in the unoccupied column. For a split, a stack or an
 *  explicitly placed object the layout already supplied the drawing area. */
export function evidenceBox(box: Box, aspect: DeviceProps['aspect'], captionPlacement?: EngineRenderProps['captionPlacement']): Box {
  if (box.width === 1080 && box.height === 1920) return freeRegion(aspect, captionPlacement, true)
  if (box.width !== 1920 || box.height !== 1080) return box
  const area = freeRegion(aspect, captionPlacement, true)
  const caption = band({ aspect, captionPlacement })
  const below = caption.top + caption.height + 24
  return captionPlacement === 'upper' ? { ...area, top: below, height: Math.min(area.height, 780 - below) }
    : { ...area, height: Math.min(area.height, caption.top - area.top - 24) }
}

type Stat = Pick<ReturnType<typeof kineticState>, 'unit' | 'producerLabel' | 'text' | 'ghostText' | 'value' | 'target' | 'denominator'>
type Quote = Pick<ReturnType<typeof quoteCardState>, 'label' | 'quote' | 'age' | 'exit'>
type Sheet = Pick<DeviceProps, 'box' | 'tokens' | 'aspect'> & { bill?: boolean }

/** Both treatments print a source in the house text face. Measure before the entrance so no line reflows in motion. */
function lines(text: string, width: number, maxSize: number, bill: boolean, heavy = false) {
  const single = !bill && houseOneFace()
  const face = bill ? (heavy ? 'epunda850' : 'epunda560')
    : single ? (heavy ? 'outfit900' : 'outfit400') : (heavy ? 'archivo700' : 'archivo600')
  const copy = bill ? typeset(text) : text
  const longest = Math.max(1, ...copy.split(/\s+/).map(w => textWidth(face, w, 1)))
  const size = Math.min(maxSize, Math.floor(width / longest))
  if (size < 30) throw new Error('Evidence copy needs a shorter word or a wider slot')
  const rows = balanceWords(face, copy, size, width)
  const line = Math.ceil(size * 1.13)
  const weight = bill ? (heavy ? 850 : 560) : single ? (heavy ? 900 : 400) : (heavy ? 700 : 600)
  return { height: rows.length * line, content: <div style={{ fontFamily: bill ? SLAB_FONT : HOUSE_FONTS.structure,
    fontSize: size, fontWeight: weight, lineHeight: `${line}px`, whiteSpace: 'nowrap' }}>
    {rows.map((row, i) => <div key={i}>{row.join(' ')}</div>)}
  </div> }
}

/** A track is quantitative, never decoration. Neither an unbounded count nor a ratio over one is a part of a whole. */
export function shareOfWhole({ value, target, denominator }: Stat): number | null {
  return denominator !== null && denominator > 0 && target >= 0 && target <= denominator && value >= 0 && value <= denominator
    ? value / denominator : null
}

export function MeasureLine({ bill = houseLook() === 'news-bill', box, tokens, aspect, stat, enter, figures, ghost }: Sheet & {
  stat: Stat; enter: number; figures: string[]; ghost: boolean
}) {
  const width = aspect === '9:16' ? 800 : 1080
  const measure = width - 80
  const source = lines(stat.producerLabel, measure, 34, bill)
  const unit = lines(stat.unit, measure, 42, bill, true)
  // Reserve the full width of every authored number, using the widest digit. A falling count keeps a separate
  // place for the crossed-out old reading, above the figure rather than printed over it.
  const single = !bill && houseOneFace()
  const digitFace = single ? 'outfit900' : 'anton'
  const weight = single ? 900 : 400
  const digit = [...'0123456789'].reduce((a, b) => textWidth(digitFace, a, 1) >= textWidth(digitFace, b, 1) ? a : b)
  const em = (s: string) => textWidth(digitFace, s.replace(/\d/g, digit), 1)
  const widest = Math.max(1, ...figures.map(em))
  const size = Math.min(aspect === '9:16' ? 224 : 250, Math.floor(measure / widest))
  const row = Math.ceil(size * 1.22)
  const share = shareOfWhole(stat)
  const height = 56 + (ghost ? 58 : 0) + row + (unit.height ? unit.height + 12 : 0)
    + (share === null ? 0 : 48) + source.height + 39
  return <RegionFit box={evidenceBox(box, aspect)} natural={{ width, height }}>
    <div data-measure-line="" style={{ width, height, overflow: 'hidden', background: tokens.channel, color: tokens.ink }}>
      <div style={{ padding: '28px 40px', opacity: enter, clipPath: `inset(0 0 ${MOTION.risePx * (1 - enter)}px 0)`,
        transform: `translateY(${MOTION.risePx * (1 - enter)}px)` }}>
        {ghost && <div style={{ height: 58, fontFamily: HOUSE_FONTS.display, fontWeight: weight,
          fontSize: Math.min(42, Math.floor(measure / widest)), whiteSpace: 'nowrap', textDecoration: 'line-through' }}>
          {stat.ghostText}</div>}
        <div style={{ fontFamily: HOUSE_FONTS.display, fontWeight: weight, fontSize: Math.min(size, Math.floor(measure / em(stat.text))),
          lineHeight: `${row}px`, whiteSpace: 'nowrap' }}>{stat.text}</div>
        {unit.height > 0 && <div style={{ marginTop: 12 }}>{unit.content}</div>}
        {share !== null && <div style={{ marginTop: 24, height: 24, background: tokens.cream }}>
          <div data-share={share} style={{ height: '100%', width: `${share * 100}%`, background: tokens.ink }} />
        </div>}
      </div>
      <div style={{ padding: '18px 40px', background: tokens.cream, borderTop: `3px solid ${tokens.ink}` }}>{source.content}</div>
    </div>
  </RegionFit>
}

/** The source opens across the top first, then the words unfold from the rule underneath, with no distortion or
 *  word-by-word repetition of the caption track. An opening cue at frame zero is already completely legible. */
export function SourceFold({ bill = houseLook() === 'news-bill', box, tokens, aspect, quote }: Sheet & { quote: Quote }) {
  const width = aspect === '9:16' ? 800 : 1080
  const label = lines(quote.label, width - 80, 36, bill, true)
  const body = lines(quote.quote, width - 80, aspect === '9:16' ? 66 : 74, bill)
  const height = label.height + 40 + 3 + body.height + 72
  const delay = Math.min(MOTION.staggerFrames, MOTION.enterFrames - 1)
  const duration = MOTION.enterFrames - delay
  const across = progress(quote.age, duration)
  const down = progress(quote.age - delay, duration)
  return <RegionFit box={evidenceBox(box, aspect)} natural={{ width, height }}>
    <div data-source-fold="" style={{ width, height, color: tokens.ink, opacity: 1 - quote.exit }}>
      <div style={{ background: tokens.channel, padding: '20px 40px', borderBottom: `3px solid ${tokens.ink}`,
        clipPath: `inset(0 ${(1 - across) * 100}% 0 0)` }}>{label.content}</div>
      <div style={{ background: tokens.cream, padding: '36px 40px', clipPath: `inset(0 0 ${(1 - down) * 100}% 0)` }}>
        {body.content}
      </div>
    </div>
  </RegionFit>
}
