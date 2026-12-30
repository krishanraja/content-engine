import { describe, expect, it } from 'vitest'
import { HOUSE, HOUSE_FONTS, SLAB_FONT, houseLook, setHouseLook, setHouseOneFace } from '../../house/geometry'
import { textWidth } from '../../house/metrics'
import { BrandFrame } from '../BrandFrame'
import { EngineRenderPropsSchema } from '../props'
import { STILL_CAPTIONS } from '../stills/plan'
import { THEMES } from './themes'
import { BILL_KEY_WEIGHT, BILL_SIZE, BILL_WEIGHT, billBlockHeight, billBox, billLayout, ownGround } from './styles/news-bill-quiet'
import { quietCase } from './styles/outfit-quiet'
import fixture from '../../../../../fixtures/ve/engine-core/props.json'

/** news-bill-quiet, the News Bill look's caption (Ruling, Krish, 2026-12-25: "The rest you can upgrade", approved from
 *  the pictures caption-quiet-dark and caption-quiet-pale), and the look switch it arrives with. A spec names the look
 *  (config/look.json): nothing here may move a cut that does not ask for it. */

const SAFE_TALL = { top: 270, right: 880, bottom: 1320 }   // config/channel-safe-zones.json, every platform
const ZONE = { left: 60, top: 1090, right: 860, bottom: 1320 }   // config/ve/design-lock.json zones.caption
const base = EngineRenderPropsSchema.parse(fixture)
const page = (texts: string[], swipeIndex: number | null = null, from = 0) =>
  ({ fromFrame: from, toFrame: from + 60, words: texts.map((text, i) => ({ text, atFrame: from + i * 8 })), swipeIndex })
const props = (captions: ReturnType<typeof page>[], extra: Record<string, unknown> = {}) =>
  ({ ...base, captionTheme: 'news-bill-quiet' as const, captions, ...extra })
const draw = THEMES['news-bill-quiet']
/** Every element of a React tree. */
function all(node: any, out: any[] = []): any[] {
  if (!node || typeof node !== 'object') return out
  if (Array.isArray(node)) { node.forEach((n) => all(n, out)); return out }
  if (node.props) out.push(node)
  all(node.props?.children, out)
  return out
}
const block = (node: any) => all(node).find((e) => e.props['data-bill-block'])
const grounds = (node: any) => all(node).filter((e) => e.props['data-bill-ground'])
const spans = (node: any) => all(node).filter((e) => e.type === 'span')
const PAGES: [string[], number | null][] = [
  [['ranked', 'by', 'AI', 'use'], 0], [['they', 'gamed', 'it'], 1], [['sixty', 'trillion', 'tokens,', 'counted'], 1],
  [['infrastructure', 'spending', 'everywhere'], 0], [['makeyourmindup.ai'], null], [['I'], null],
  [['responsibilities', 'notwithstanding', 'counterintuitively', 'acknowledged'], 3],
]

describe('news-bill-quiet, the News Bill caption', () => {
  it('sits in the locked caption zone on the tall lower band, centred on the frame, clear of every platform', () => {
    const box = billBox({ aspect: '9:16', captionPlacement: undefined })
    expect(box).toEqual({ left: 220, top: 1090, width: 640, height: 230 })
    expect(box.left).toBeGreaterThanOrEqual(ZONE.left); expect(box.left + box.width).toBeLessThanOrEqual(ZONE.right)
    expect(box.top).toBe(ZONE.top); expect(box.top + box.height).toBe(ZONE.bottom)
    for (const placement of ['lower', 'centre', 'upper', 'seam', 'chin'] as const) {
      const b = billBox({ aspect: '9:16', captionPlacement: placement })
      expect(b.left + b.width / 2, placement).toBe(HOUSE.width / 2)
      expect(b.top).toBeGreaterThanOrEqual(SAFE_TALL.top); expect(b.top + b.height).toBeLessThanOrEqual(SAFE_TALL.bottom)
      if (b.top + b.height > 520) expect(b.left + b.width, placement).toBeLessThanOrEqual(SAFE_TALL.right)
      const wide = billBox({ aspect: '16:9', captionPlacement: placement })
      expect(wide.left).toBeGreaterThanOrEqual(192); expect(wide.left + wide.width).toBeLessThanOrEqual(1728)
    }
  })

  it('fits every page in its box on two lines at most, and never grows past 92 px', () => {
    for (const placement of ['lower', 'centre', 'upper', 'seam', 'chin'] as const) for (const [texts, key] of PAGES) {
      const box = billBox({ aspect: '9:16', captionPlacement: placement })
      const words = texts.map(quietCase)
      const layout = billLayout(words, key ?? -1, box, '9:16')
      const name = `${placement}: ${texts.join(' ')}`
      expect(layout.rows.length, name).toBeLessThanOrEqual(2)
      expect(layout.rows.flat(), name).toEqual(words.map((_, i) => i))
      expect(layout.size, name).toBeLessThanOrEqual(BILL_SIZE)
      expect(layout.width, name).toBeLessThanOrEqual(box.width)
      expect(layout.height, name).toBeLessThanOrEqual(box.height)
      expect(layout.height, name).toBeCloseTo(billBlockHeight(layout.rows.length, layout.size), 5)
      for (const b of layout.blocks) {
        expect(b.left, name).toBeGreaterThanOrEqual(-1e-6); expect(b.left + b.width, name).toBeLessThanOrEqual(layout.width + 1e-6)
        expect(b.top + b.height, name).toBeLessThanOrEqual(layout.height + 1e-6)
        expect(b.ends.at(-1), name).toBe(b.width)
        expect([...b.ends].sort((x, y) => x - y), name).toEqual(b.ends)
      }
    }
    // the pictures' pages stay on one line; a page that would have to shrink below nine tenths takes two lines at 92
    const lower = billBox({ aspect: '9:16', captionPlacement: 'lower' })
    expect(billLayout(['they', 'gamed', 'it'], 1, lower, '9:16')).toMatchObject({ size: 92, rows: [[0, 1, 2]] })
    expect(billLayout(['ranked', 'by', 'AI', 'use'], 0, lower, '9:16').rows).toEqual([[0, 1, 2, 3]])
    expect(billLayout(['sixty', 'trillion', 'tokens', 'counted'], 1, lower, '9:16')).toMatchObject({ size: 92, rows: [[0, 1], [2, 3]] })
    expect(billLayout(['forwarding', 'AI', 'work'], -1, lower, '9:16').rows).toEqual([[0], [1, 2]])
  })

  it('keeps the words of a page apart: a full word space, and the longest three words still clear the action rail', () => {
    for (const texts of [['that', 'you', "haven't", 'read'], ['they', 'gamed', 'it'], ['infrastructure', 'spending', 'everywhere']]) {
      const drawn = draw(props([page(texts, 1)]), 50), words = spans(drawn).map((s) => s.props.style)
      const pair = words.slice(1).map((w, i) => [words[i], w]).filter(([a, b]) => a.top === b.top)
      for (const [a, b] of pair) expect((b.left - a.left - a.width) / b.fontSize, texts.join(' ')).toBeGreaterThanOrEqual(0.2398)
      const box = billBox({ aspect: '9:16', captionPlacement: 'lower' }), whole = block(drawn).props.style.width
      expect(box.left + (box.width + whole) / 2, texts.join(' ')).toBeLessThanOrEqual(ZONE.right)
    }
  })

  it('measures with Epunda Slab own advances, read from the font file, never an estimate', () => {
    // H is 688 units at 560 and 693 at 850 (fontTools, EpundaSlab-Variable.ttf); the heavier weight is the wider one
    expect(textWidth('epunda560', 'H', 1000)).toBe(688)
    expect(textWidth('epunda850', 'H', 1000)).toBe(693)
    expect(textWidth('epunda850', 'ranked', 92)).toBeGreaterThan(textWidth('epunda560', 'ranked', 92))
  })

  it('is one family and two weights: ink on a flat block of the series colour, nothing slanted, tracked out or in capitals', () => {
    const p = props([page(['Ranked', 'by', 'AI', 'use.'], 0)])
    const drawn = draw(p, 50)
    expect(grounds(drawn)).toHaveLength(1)
    for (const g of [...grounds(drawn), block(drawn)]) {
      for (const key of ['borderRadius', 'boxShadow', 'border', 'borderLeft', 'filter', 'backdropFilter', 'backgroundImage', 'transform']) expect(g.props.style[key], key).toBeUndefined()
    }
    expect(grounds(drawn)[0].props.style.background).toBe(p.tokens.channel)
    const words = spans(drawn)
    expect(words.map((s) => s.props.children)).toEqual(['ranked', 'by', 'AI', 'use'])   // lower case as said; an acronym keeps its capitals
    for (const s of words) {
      const st = s.props.style
      expect(st.fontFamily).toBe(SLAB_FONT)
      expect(st.color).toBe(p.tokens.ink)
      expect(st.fontStyle).toBeUndefined(); expect(st.textTransform).toBeUndefined(); expect(st.textShadow).toBeUndefined()
      expect(parseFloat(st.letterSpacing)).toBeLessThanOrEqual(0)
      expect(st.transform).toMatch(/^translateY\(-?[\d.]+px\)$/)   // a rise only: no skew, scale or turn
    }
    expect(words.map((s) => s.props.style.fontWeight)).toEqual([BILL_KEY_WEIGHT, BILL_WEIGHT, BILL_WEIGHT, BILL_WEIGHT])
    // a page with no emphasis and no hero marks nothing
    expect(spans(draw(props([page(['it', 'is', 'so'])]), 50)).every((s) => s.props.style.fontWeight === BILL_WEIGHT)).toBe(true)
  })

  it('lays the page out whole: a word lands where it was kept, no word on screen moves, and the block reaches out to each word as it is said', () => {
    const p = props([page(['Ranked', 'by', 'AI', 'use.'], 0)])
    const place = (frame: number) => JSON.stringify([block(draw(p, frame)).props.style, spans(draw(p, frame)).map((s) => [s.props.children, s.props.style.left, s.props.style.top, s.props.style.width, s.props.style.fontSize])])
    expect(place(0)).toBe(place(9)); expect(place(9)).toBe(place(50))
    const hidden = (frame: number) => spans(draw(p, frame)).filter((s) => s.props.style.visibility === 'hidden').map((s) => s.props.children)
    expect(hidden(0)).toEqual(['by', 'AI', 'use'])
    expect(hidden(7)).toEqual(['AI', 'use'])   // "by" is said on frame 8 and is on screen one frame early
    expect(hidden(50)).toEqual([])
    for (const s of spans(draw(p, 50))) expect(s.props.style.opacity).toBe(1)
    // the ground: never ahead of the words, never short of them, its left edge still, whole when the line is
    const ground = (frame: number) => grounds(draw(p, frame))[0].props.style
    const shown = (frame: number) => spans(draw(p, frame)).filter((s) => s.props.style.visibility === 'visible')
    for (const frame of [0, 7, 15, 23, 50]) {
      const g = ground(frame), first = shown(frame)[0]!.props.style, last = shown(frame).at(-1)!.props.style
      expect(g.left).toBe(ground(50).left); expect(g.top).toBe(ground(50).top); expect(g.height).toBe(ground(50).height)
      // the same padding after the newest word as before the first: 30 px at 92
      expect(g.left + g.width - (last.left + last.width), `frame ${frame}`).toBeCloseTo(first.left - g.left, 1)
      expect(first.left - g.left, `frame ${frame}`).toBeCloseTo(first.fontSize * 30 / 92, 1)
    }
    expect(ground(0).width).toBeLessThan(ground(7).width); expect(ground(23).width).toBeCloseTo(block(draw(p, 50)).props.style.width, 1)
  })

  it('gives a second line its own block, joined to the first and drawn under every word', () => {
    const p = props([page(['Sixty', 'trillion', 'tokens,', 'counted.'], 1)])
    expect(grounds(draw(p, 9))).toHaveLength(1)   // the second line has no block until its first word is said
    const drawn = draw(p, 50), [first, second] = grounds(drawn).map((g) => g.props.style)
    expect(grounds(drawn)).toHaveLength(2)
    expect(second.top).toBeLessThan(first.top + first.height)   // joined: no gap of picture between the lines
    const size = spans(drawn)[0].props.style.fontSize
    expect(second.top + second.height).toBeCloseTo(billBlockHeight(2, size), 1)
    // both blocks are centred on the same line, and each word sits inside its own line's block
    expect(first.left + first.width / 2).toBeCloseTo(second.left + second.width / 2, 1)
    const order = (block(drawn).props.children as unknown[]).flat(3).filter(Boolean) as any[]
    expect(order.findIndex((e) => e.type === 'span')).toBeGreaterThan(order.map((e) => !!e.props['data-bill-ground']).lastIndexOf(true))
  })

  it('hard-cuts page to page: on the frame the next page lands only the new page is drawn', () => {
    const p = props([page(['Ranked', 'by', 'AI', 'use.'], 0), page(['They', 'gamed', 'it.'], 1, 60)])
    expect(spans(draw(p, 58)).map((s) => s.props.children)).toEqual(['ranked', 'by', 'AI', 'use'])
    expect(spans(draw(p, 59)).map((s) => s.props.children)).toEqual(['they', 'gamed', 'it'])
    expect(draw({ ...p, captions: [page(['Ranked'])] }, 200)).toBeNull()
  })

  it('wears no halo over his take: the block is its own ground', () => {
    expect(ownGround('news-bill-quiet')).toBe(true); expect(ownGround('outfit-quiet')).toBe(false); expect(ownGround(undefined)).toBe(false)
    const withTheme = (captionTheme: string) => ({ ...base, captionTheme: captionTheme as never })
    const haloed = (captionTheme: string) => {
      const p = withTheme(captionTheme), beat = { ...p.beats[0]!, plate: { source: 'take' } } as never
      return all(BrandFrame({ props: p, beat, frame: 5 })).some((e) => e.props['data-caption-halo'])
    }
    expect(haloed('cinematic')).toBe(true)
    expect(haloed('news-bill-quiet')).toBe(false)
  })

  it('can draw a private style cover for each News Bill option', () => {
    expect(STILL_CAPTIONS).toEqual(expect.arrayContaining(['news-bill-quiet', 'news-bill-turn', 'news-bill-column', 'news-bill-underline']))
    expect(STILL_CAPTIONS).toHaveLength(32)
  })
})

describe('the look switch (house/geometry.ts setHouseLook)', () => {
  it('is v5 unless a cut asks, and v5 is every role exactly as it was', () => {
    setHouseLook(undefined)
    expect(houseLook()).toBe('v5')
    expect({ ...HOUSE_FONTS }).toEqual({
      display: '"MYMU Anton", "Arial Narrow", sans-serif', structure: '"MYMU Archivo", system-ui, sans-serif',
      dek: '"MYMU Fraunces", Georgia, serif', data: '"MYMU Plex Mono", ui-monospace, monospace', caption: '"MYMU Outfit", system-ui, sans-serif',
    })
  })

  it('under the News Bill the display stays Anton and every other role is Epunda Slab, and it goes back when the next frame asks for v5', () => {
    setHouseLook('news-bill')
    try {
      expect(HOUSE_FONTS.display).toBe('"MYMU Anton", "Arial Narrow", sans-serif')
      for (const role of ['structure', 'dek', 'data', 'caption'] as const) expect(HOUSE_FONTS[role], role).toBe(SLAB_FONT)
      // one face still wins where it is on (compile refuses a spec that asks for both)
      setHouseOneFace(true)
      expect(HOUSE_FONTS.structure).toBe('"MYMU Outfit", system-ui, sans-serif')
    } finally { setHouseOneFace(false); setHouseLook(undefined) }
    expect(HOUSE_FONTS.dek).toBe('"MYMU Fraunces", Georgia, serif')
  })

  it('names no banned face and no italic', () => {
    expect(SLAB_FONT).toMatch(/^"MYMU Epunda Slab"/)
    expect(SLAB_FONT).not.toMatch(/italic/i)
  })
})

describe('News Bill alternatives', () => {
  const cue = page(['the', 'fee', 'doubled'], 2)
  it.each(['news-bill-column', 'news-bill-turn', 'news-bill-underline'] as const)('%s holds the spoken text and clears the whole page on time', theme => {
    const p = { ...props([cue]), captionTheme: theme }
    const paint = THEMES[theme]
    expect(ownGround(theme)).toBe(true)
    expect(paint({ ...p, captions: [] }, 0)).toBeNull()
    const initial = spans(paint(p, 6))
    const end = spans(paint(p, 52))
    expect(initial.filter(s => s.props.style.visibility === 'visible').map(s => s.props.children)).toEqual(['the'])
    expect(initial[0].props.style).toEqual(end[0].props.style)
    expect(end.map(s => s.props.style.fontWeight)).toEqual([560, 560, 850])
    expect(end.every(s => s.props.style.fontFamily === SLAB_FONT)).toBe(true)
    expect(paint(p, 60)).toBeNull()
    for (const aspect of ['9:16', '16:9'] as const) for (const captionPlacement of ['lower', 'chin', 'upper', 'seam', 'centre'] as const) {
      const box = billBox({ aspect, captionPlacement }, theme)
      for (const [texts, key] of PAGES) {
        const layout = billLayout(texts.map(quietCase), key ?? -1, box, aspect, theme)
        expect(layout.width).toBeLessThanOrEqual(box.width)
        expect(layout.height).toBeLessThanOrEqual(box.height)
        expect(layout.rows.flat()).toEqual(texts.map((_, i) => i))
        expect(layout.rows.length).toBeLessThanOrEqual(2)
      }
      expect(() => billLayout(['W'.repeat(100)], 0, box, aspect, theme)).toThrow(/does not fit/)
    }
  })

  it.each([
    [['the', 'fee', 'doubled'], 2],
    [['sixty', 'trillion', 'tokens', 'counted'], 1],
    [['sixty', 'trillion', 'tokens', 'counted'], 3],
  ] as [string[], number][])('underlines only the spoken key on a fixed cream page for %j at index %i', (texts, index) => {
    const phrase = page(texts, index), start = phrase.words[index]!.atFrame
    const paint = (frame: number) => THEMES['news-bill-underline'](props([phrase]), frame)
    const rule = (frame: number) => all(paint(frame)).find(e => e.props['data-bill-underline'])?.props.style
    const final = paint(50), words = spans(final).map(s => s.props.style)
    const key = words[index]
    expect(grounds(paint(0))).toHaveLength(1)
    expect(grounds(paint(0))[0].props.style).toMatchObject({ inset: 0, background: base.tokens.cream })
    expect(block(paint(0)).props.style).toEqual(block(final).props.style)
    expect(key.color).toBe(base.tokens.ink)
    expect(rule(start - 1)).toBeUndefined()
    expect(rule(start).width).toBeGreaterThan(0)
    expect(rule(start).width).toBeLessThan(key.width)
    expect(rule(50)).toMatchObject({ height: 3, background: base.tokens.channel, left: key.left, width: key.width })
    expect(rule(50).top).toBeGreaterThan(key.top + key.height)
    const below = words.find(w => w.top > key.top)
    expect(rule(50).top + 3).toBeLessThan(below?.top ?? block(final).props.style.height)
  })

  it('leaves an unaccented page free of underlines', () => {
    const plain = THEMES['news-bill-underline'](props([page(['it', 'is', 'so'])]), 50)
    expect(all(plain).some(e => e.props['data-bill-underline'])).toBe(false)
  })

  it('sets the turn on a separate line, in spoken order, from either end of the phrase', () => {
    const box = billBox(base)
    const words = cue.words.map(w => w.text)
    expect(billLayout(words, 2, box, '9:16').rows).toEqual([[0, 1, 2]])
    expect(billLayout(words, 2, box, '9:16', 'news-bill-turn').rows).toEqual([[0, 1], [2]])
    expect(billLayout(words, 0, box, '9:16', 'news-bill-turn').rows).toEqual([[0], [1, 2]])
    expect(grounds(THEMES['news-bill-turn'](props([cue]), 14))).toHaveLength(1)
    expect(grounds(THEMES['news-bill-turn'](props([cue]), 16))).toHaveLength(2)
  })

  it('keeps the same margin across short and long pages on every placement', () => {
    for (const aspect of ['9:16', '16:9'] as const) for (const captionPlacement of ['lower', 'chin', 'upper', 'seam', 'centre'] as const) {
      const start = (words: string[]) => {
        const node = THEMES['news-bill-column'](props([page(words)], { aspect, captionPlacement }), 50)!
        const [root, wrapper] = all(node)
        expect(wrapper.props.style.justifyContent).toBe('flex-start')
        return root.props.style.left + (wrapper.props.style.paddingLeft ?? 0) + grounds(node)[0].props.style.left
      }
      expect(start(['he', 'left'])).toBe(start(['three', 'companies', 'backed', 'down']))
    }
  })

  it('keeps the column fixed and advances the line only on the spoken cue', () => {
    const at = (frame: number) => THEMES['news-bill-column'](props([cue]), frame)
    const line = (frame: number) => all(at(frame)).find(e => e.props['data-bill-rule']).props.style
    expect(grounds(at(0))[0].props.style).toMatchObject({ left: 0, background: base.tokens.ink })
    expect(spans(at(52))[0].props.style.color).toBe(base.tokens.cream)
    expect(line(6).background).toBe(base.tokens.channel)
    expect(line(6).width).toBeLessThan(line(9).width)
    expect(line(9).width).toBeLessThan(line(14).width)
    expect(line(24).width).toBe(line(52).width)
  })
})
