import { HOUSE, SLAB_FONT } from '../../../house/geometry'
import { textWidth, typeset } from '../../../house/metrics'
import type { EngineRenderProps } from '../../props'
import { band, livePage, outCubic, scale, since, type Box } from '../kit'
import { root, type Draw } from '../draw'
import { quietCase, quietKey } from './outfit-quiet'

/** news-bill-quiet, the News Bill look's talking-head caption (Ruling, Krish, 2026-12-25: "The rest you can upgrade",
 *  approved from the rendered pictures caption-quiet-dark and caption-quiet-pale). Two or three words a page (compile
 *  pages it so, velib/compile.py CAPTION_MAX_WORDS), lower case as said (an acronym and "I" keep their capitals), ink
 *  words on a flat block of the series colour, centred on the frame as the pictures have it.
 *
 *  One family: the line is Epunda Slab 560 and the page's one key word (its emphasis, else its hero) is Epunda Slab
 *  850. The emphasis is weight alone: never a slant, a second face or a colour. The block is the ground the words are
 *  read on, so the style needs no glow, no halo and no reading of the wall behind it: ink on coral, lilac, butter or
 *  mint is 6.5:1 or better.
 *
 *  Where it sits: the pictures put the block at y 1250 to 1384 and out to x 886, which runs under the platforms' bottom
 *  band (y 1320) and into the action rail (x 880; config/channel-safe-zones.json). So it is moved, not the zones: on the
 *  tall frame's lower band it keeps to the locked caption zone, y 1090 to 1320 and no further right than x 860
 *  (config/ve/design-lock.json zones.caption), and takes the widest box centred on the frame that fits there, x 220 to
 *  860. One line at 92 px, a little smaller where that keeps a page on one line, or two lines.
 *
 *  How it builds: the page is laid out whole, so every word has its place before it is said. Each word appears there,
 *  whole, on the frame it is said (a small rise, no fade), and the line's block reaches out to it on that frame, so the
 *  block never stands half empty and no word already on screen moves (the lab render of 25 Dec on his 29 Nov take showed
 *  a block that was whole from the first word standing two thirds empty for half of every page). A second line gets
 *  its own block, joined to the first, as the look sets a highlight: a solid block behind the words of each line. A
 *  page hard-cuts to the next. */

export const BILL_SIZE = 92
export const BILL_WEIGHT = 560
export const BILL_KEY_WEIGHT = 850
export const BILL_TRACKING_EM = -0.03
/** The space between words: Epunda's own space (0.263 em at 560) with the look's tracking on it, so three words at a
 *  glance stay three words at phone size, where the slabs reach towards each other. */
const GAP = 0.24
/** The block's padding as shares of the type size (16, 30 and 26 px at 92): a little more under the line than over it,
 *  because a line with line-height 1 sits high in its box. */
const PAD = { top: 16 / 92, x: 30 / 92, bottom: 26 / 92 }
const ROW_GAP = 0.02
/** The locked caption zone's height on the tall frame (config/ve/design-lock.json zones.caption h). */
const ZONE_HEIGHT = 230
const MIN_SIZE = 44
/** A page stays on one line while it fits at this share of the size or more; below it, two lines at full size read better. */
const ONE_LINE_FLOOR = 0.9

/** The box the block is centred in: the widest box inside the piece's band that is centred on the frame, so the block
 *  sits under him and never drifts sideways from page to page. On the tall frame, under the action rail, the band's
 *  right edge is held to the locked caption zone's (x 860); and on its lower band the box is the locked zone at the
 *  band's foot (y 1090 to 1320), so two lines never climb onto his chin. */
export function billBox(props: Pick<EngineRenderProps, 'aspect' | 'captionPlacement'>): Box {
  const box = band(props), tall = props.aspect === '9:16', frameWidth = tall ? 1080 : 1920
  const railed = tall && box.top + box.height > 520
  const right = Math.min(box.left + box.width, railed ? HOUSE.width - HOUSE.caption.right : frameWidth)
  const left = Math.max(box.left, frameWidth - right)
  const lower = tall && (props.captionPlacement ?? 'lower') === 'lower'
  return { left, width: right - left, top: lower ? box.top + box.height - ZONE_HEIGHT : box.top, height: lower ? ZONE_HEIGHT : box.height }
}

const wordWidth = (word: string, key: boolean, size: number) => textWidth(key ? 'epunda850' : 'epunda560', word, size, BILL_TRACKING_EM)
const rowWidth = (words: string[], row: number[], key: number, size: number) =>
  row.reduce((sum, i) => sum + wordWidth(words[i]!, i === key, size), 0) + size * GAP * (row.length - 1)

/** The page's rows at a size: words in order, wrapped to the width the block's padding leaves. */
function rowsAt(words: string[], key: number, size: number, width: number): number[][] {
  const rows: number[][] = []
  let row: number[] = [], used = 0
  words.forEach((w, i) => {
    const wd = wordWidth(w, i === key, size)
    if (row.length && used + size * GAP + wd > width) { rows.push(row); row = []; used = 0 }
    used += (row.length ? size * GAP : 0) + wd; row.push(i)
  })
  if (row.length) rows.push(row)
  if (rows.length !== 2) return rows
  // Two lines break where they come out most alike, so no line is left with one short word under a long one.
  const all = rows.flat(), widest = (split: number[][]) => Math.max(...split.map((r) => rowWidth(words, r, key, size)))
  return all.slice(1).map((_, i) => [all.slice(0, i + 1), all.slice(i + 1)]).reduce((best, split) => widest(split) < widest(best) - 1e-6 ? split : best, rows)
}

export const billBlockHeight = (rows: number, size: number) => size * (rows + ROW_GAP * (rows - 1) + PAD.top + PAD.bottom)

export interface BillRow { words: number[]; left: number; top: number; width: number; height: number; ends: number[] }

/** How a page is set: on one line while that fits at nine tenths of BILL_SIZE or more; else the largest size, no bigger
 *  than BILL_SIZE, at which it takes two lines at most and the blocks, padding included, fit the box both ways. Each
 *  row is its own block, centred; `ends` is where each of its words ends inside the block, padding included, which is
 *  how far the block has reached once that word is said. Positions are within the page's own box (width, height). */
export function billLayout(words: string[], key: number, box: Box, aspect: EngineRenderProps['aspect']): { size: number; rows: number[][]; width: number; height: number; blocks: BillRow[] } {
  const max = Math.round(BILL_SIZE * scale(aspect))
  const fits = (s: number) => {
    const rows = rowsAt(words, key, s, box.width - 2 * PAD.x * s)
    const width = Math.max(...rows.map((r) => rowWidth(words, r, key, s))) + 2 * PAD.x * s
    return { size: s, rows, width, height: billBlockHeight(rows.length, s), ok: rows.length <= 2 && width <= box.width && billBlockHeight(rows.length, s) <= box.height }
  }
  const done = ({ size, rows, width, height }: ReturnType<typeof fits>) => ({ size, rows, width, height,
    blocks: rows.map((row, r): BillRow => {
      const own = rowWidth(words, row, key, size) + 2 * PAD.x * size
      let x = PAD.x * size
      const ends = row.map((i, j) => { x += (j ? size * GAP : 0) + wordWidth(words[i]!, i === key, size); return j === row.length - 1 ? own : x + PAD.x * size })
      return { words: row, left: (width - own) / 2, top: r * size * (1 + ROW_GAP), width: own, height: billBlockHeight(1, size), ends }
    }) })
  for (let s = max; s >= max * ONE_LINE_FLOOR; s -= 2) { const at = fits(s); if (at.ok && at.rows.length === 1) return done(at) }
  let at = fits(max)
  while (!at.ok && at.size > MIN_SIZE) at = fits(at.size - 2)
  return done(at)
}

export const newsBillQuiet: Draw = (props, frame) => {
  const live = livePage(props, frame); if (!live) return null
  const { page } = live, box = billBox(props), kw = quietKey(page)
  const words = page.words.map((w) => quietCase(w.text))
  const { size, width, height, blocks } = billLayout(words, kw, box, props.aspect)
  const t = props.tokens
  const said = (i: number) => frame >= page.words[i]!.atFrame - 1
  const px = (n: number) => Math.round(n * 100) / 100
  return root('news-bill-quiet', box, (
    <div style={{ position: 'absolute', inset: 0, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
      <div data-bill-block style={{ position: 'relative', flex: 'none', width: px(width), height: px(height) }}>
        {/* The grounds first, so a second line's block never covers the tails of the first line's letters. */}
        {blocks.map((b, r) => {
          const reached = b.words.filter(said).length
          return reached ? <div key={`g${r}`} data-bill-ground style={{ position: 'absolute', left: px(b.left), top: px(b.top),
            width: px(b.ends[reached - 1]!), height: px(b.height), background: t.channel }} /> : null
        })}
        {blocks.map((b) => b.words.map((i, j) => {
          const w = page.words[i]!, key = i === kw, shown = said(i)
          const wide = wordWidth(words[i]!, key, size)
          const rise = (1 - outCubic(since(frame, w.atFrame, props.fps) / 0.18)) * size * 0.1
          return <span key={i} data-bill-key={key || undefined} style={{ position: 'absolute', left: px(b.left + b.ends[j]! - PAD.x * size - wide),
            top: px(b.top + PAD.top * size), width: px(wide), height: size, whiteSpace: 'nowrap', fontFamily: SLAB_FONT, fontSize: size,
            lineHeight: 1, fontWeight: key ? BILL_KEY_WEIGHT : BILL_WEIGHT, letterSpacing: `${BILL_TRACKING_EM}em`,
            fontVariantNumeric: 'lining-nums', color: t.ink, visibility: shown ? 'visible' : 'hidden', opacity: shown ? 1 : 0,
            transform: `translateY(${rise.toFixed(2)}px)` }}>{typeset(words[i]!)}</span>
        }))}
      </div>
    </div>))
}

/** Themes that carry their own flat ground: no halo is laid over them (BrandFrame TAKE_HALO), since a shadow round a
 *  flat block is exactly what the look leaves out. */
export const BLOCK_THEMES = ['news-bill-quiet'] as const
export const ownGround = (theme: string | undefined) => (BLOCK_THEMES as readonly string[]).includes(theme ?? '')
