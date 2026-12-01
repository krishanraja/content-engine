import { isValidElement, type ReactElement, type ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'
import fixture from '../../../../fixtures/ve/engine-core/props.json'
import { FormatMaster, anchorSlots, beatStaging } from './FormatMaster'
import { stagingGeometry } from './kit/staging'
import { BrandFrame } from './BrandFrame'
import { ThemedCaption } from './chrome/ThemedCaption'
import { THEMES } from './captions/themes'
import { DEPTH_THEMES } from './captions/names'
import { DEPTH_STYLES, rolesOf } from './captions/depth'
import { chipDesign } from './captions/depth/chip'
import { LIFT_FILTER } from './treatments/Finish'
import { EngineRenderPropsSchema, type EngineRenderProps } from './props'

vi.mock('./clock', async (o) => ({ ...await o<typeof import('./clock')>(), useEngineFrame: vi.fn(() => 75) }))

const SHA = 'a'.repeat(64)
const head = { top: 900, left: 500, right: 800, centreY: 1000 }
type El = ReactElement<Record<string, any>>
const els = (node: ReactNode): El[] => Array.isArray(node) ? node.flatMap(els)
  : isValidElement(node) ? [node as El, ...els((node as El).props.children as ReactNode)] : []
const keys = (nodes: ReactNode): string[] => ([] as ReactNode[]).concat(nodes).flatMap((n) => isValidElement(n) ? [String(n.key)] : [])
const children = (props: EngineRenderProps) => (FormatMaster(props) as El).props.children as ReactNode[]
/** The picture: the first child of the composition, his take and what is laid round it, bottom to top. */
const picture = (props: EngineRenderProps) => keys(children(props)[0])
/** Every string on screen: text under no hidden or zero-opacity ancestor. */
function visible(node: any, out: string[] = [], hidden = false): string[] {
  if (node === null || node === undefined || node === false) return out
  if (typeof node === 'string' || typeof node === 'number') { if (!hidden) out.push(String(node)); return out }
  if (Array.isArray(node)) { node.forEach((n) => visible(n, out, hidden)); return out }
  const st = node.props?.style ?? {}
  return visible(node.props?.children, out, hidden || st.visibility === 'hidden' || st.opacity === 0)
}
const parse = (extra: Record<string, unknown>) => EngineRenderPropsSchema.parse({ ...fixture,
  segments: [{ src: 'take.mp4', trimBeforeFrames: 0, fromFrame: 0, durationFrames: 120 }],
  matte: { src: 'matte.webm', sha256: SHA, takeSha256: SHA }, ...extra })
const words = (texts: string[], from = 60) => texts.map((text, i) => ({ text, atFrame: from + i * 4 }))
/** "FIX YOUR / VERTICAL framing": the behind role at cap height, the front role under his chin, as compile writes them. */
const splitPage = { fromFrame: 60, toFrame: 120, words: words(['Fix', 'your', 'vertical', 'framing']), swipeIndex: null,
  depth: { behind: { words: [0, 1], box: { left: 70, top: 430, width: 940, height: 330 } },
    front: { words: [2, 3], box: { left: 70, top: 1136, width: 786, height: 168 } } } }
const chipPage = { fromFrame: 60, toFrame: 120, words: words(['the', 'outcome', 'that', 'they', 'fear', 'most']), swipeIndex: 4,
  depth: { kicker: { words: [0, 1, 2, 3], box: { left: 70, top: 340, width: 940, height: 80 } },
    behind: { words: [4], box: { left: 70, top: 430, width: 940, height: 330 } },
    tag: { words: [5], box: { left: 70, top: 1150, width: 600, height: 120 } } } }
const anchor = (theme: string, page: object = splitPage, extra: Record<string, unknown> = {}) => parse({
  layout: { mode: 'anchor' }, captionTheme: theme, captions: [fixture.captions[0], page], ...extra })
const canvas = (theme: string, page: object = splitPage, extra: Record<string, unknown> = {}) => parse({
  layout: { mode: 'canvas', ground: { kind: 'type-wall', word: 'FRAME' } }, captionTheme: theme, captions: [fixture.captions[0], page], ...extra })

describe('the depth layer order (29 Nov 2026)', () => {
  it('a cut-out stage draws type behind him under his take, never over it', () => {
    const props = parse({ layout: { mode: 'stage' }, depth: [{ kind: 'number', text: '40', fromFrame: 0, atFrame: 0, toFrame: 120, head }] })
    const order = picture(props)
    expect(order.indexOf('depth-behind')).toBeGreaterThanOrEqual(0)
    expect(order.indexOf('depth-behind')).toBeLessThan(order.indexOf('segment-0'))
    expect(order).not.toContain('depth-subject')
  })
  it('on his real wall (anchor) the behind role sits between his take and his matted subject', () => {
    expect(picture(anchor('depth-split'))).toEqual(['staging-ground', 'segment-0', 'depth-behind', 'depth-subject'])
  })
  it('on a canvas the behind role sits on the ground and under his cut-out take', () => {
    expect(picture(canvas('depth-split'))).toEqual(['staging-ground', 'depth-behind', 'segment-0'])
  })
})

describe('the depth captions', () => {
  it('are caption themes whose name draws only the front roles', () => {
    for (const name of DEPTH_THEMES) expect(THEMES[name]).toBe(DEPTH_STYLES[name].front)
    const props = anchor('depth-split')
    const nodes = els(BrandFrame({ props, beat: props.beats[1]!, frame: 75 }))
    expect(nodes.find((n) => n.type === ThemedCaption)?.props.theme).toBe('depth-split')
  })

  it('split: the behind words only in the behind layer, the front words only in front', () => {
    const props = anchor('depth-split')
    const back = visible(DEPTH_STYLES['depth-split'].behind(props, 75)).join(' ')
    const front = visible(THEMES['depth-split'](props, 75)).join(' ')
    // In his caption face since 1 Dec 2026 (Ruling, Krish, 2026-12-01: captions in Outfit): lower case as said.
    expect(back).toBe('fix your')
    expect(front).toBe('vertical framing')
    // FormatMaster lays the behind role inside its depth-behind layer, under his matted subject.
    const behind = els(children(props)[0]).find((n) => n.key === 'depth-behind')!
    expect(els(behind).some((n) => n.props['data-depth-layer'] === 'behind')).toBe(true)
  })

  it('dek: the last word in Fraunces italic in front, the rest in Anton behind', () => {
    const page = { ...splitPage, depth: { behind: { words: [0, 1, 2], box: splitPage.depth.behind.box }, hero: { words: [3], box: splitPage.depth.front.box } } }
    const props = anchor('depth-dek', page)
    expect(visible(DEPTH_STYLES['depth-dek'].behind(props, 75)).join(' ')).toBe('FIX YOUR VERTICAL')
    const front = els(THEMES['depth-dek'](props, 75)).find((n) => n.props['data-depth-role'] === 'hero')!
    expect(front.props.style.fontFamily).toMatch(/Fraunces/)
    expect(front.props.style.fontStyle).toBe('italic')
    expect(visible(front).join(' ')).toBe('framing')
  })

  it('chip: a kicker, the hero in Fraunces italic behind his head, the last word on a chip in the channel colour', () => {
    const props = canvas('depth-chip', chipPage)
    const back = els(DEPTH_STYLES['depth-chip'].behind(props, 90)).find((n) => n.props['data-depth-role'] === 'behind')!
    expect(back.props.style.fontStyle).toBe('italic')
    expect(visible(back).join(' ')).toBe('fear')
    const front = els(THEMES['depth-chip'](props, 90))
    expect(visible(front.find((n) => n.props['data-depth-role'] === 'kicker')).join(' ')).toBe('THE OUTCOME THAT THEY')
    const chip = front.find((n) => n.props.style?.background === props.tokens.channel)!
    expect(visible(chip).join(' ')).toBe('MOST')
    expect(front.find((n) => n.props['data-depth-role'] === 'tag')!.props.style.color).toBe(props.tokens.ink)
  })

  it('anchor sets an Anton behind line (depth-dek) in ink with a hard mint offset; a canvas sets it in cream', () => {
    const style = (props: EngineRenderProps) => els(DEPTH_STYLES['depth-dek'].behind(props, 75)).find((n) => n.props['data-depth-role'])!.props.style
    const onWall = style(anchor('depth-dek')), onGround = style(canvas('depth-dek'))
    const offset = (colour: string) => new RegExp(`^\\d+px \\d+px 0 ${colour.replace(/[()]/g, '\\$&')}$`)
    expect(onWall.color).toBe(fixture.tokens.ink)
    expect(onWall.textShadow).toMatch(offset(fixture.tokens.mint))
    expect(onGround.color).toBe(fixture.tokens.cream)
    expect(onGround.textShadow).toMatch(offset(fixture.tokens.channel))
    // The glow is the serif hero's only (the plan's "a subtle cream glow on hero type"), never the big Anton lines.
    expect(style(canvas('depth-dek', splitPage, { finish: { glow: true } })).textShadow).not.toContain('color-mix')
    const page = { ...splitPage, depth: { behind: { words: [0, 1, 2], box: splitPage.depth.behind.box }, hero: { words: [3], box: splitPage.depth.front.box } } }
    const hero = els(THEMES['depth-dek'](anchor('depth-dek', page, { finish: { glow: true } }), 75)).find((n) => n.props['data-depth-role'] === 'hero')!
    expect(hero.props.style.textShadow).toContain(`color-mix(in srgb, ${fixture.tokens.cream} 40%`)
  })

  it('depth-split is one family, his caption face: Outfit Black behind, Regular in front, the key word Black and slanted, coloured by the ground with a glow', () => {
    const page = { ...splitPage, swipeIndex: 3, depth: { behind: { ...splitPage.depth.behind, tone: 'ink' as const },
      front: { ...splitPage.depth.front, tone: 'cream' as const } } }
    const props = anchor('depth-split', page)
    const back = els(DEPTH_STYLES['depth-split'].behind(props, 75)).find((n) => n.props['data-depth-role'])!.props.style
    const front = els(THEMES['depth-split'](props, 75)).find((n) => n.props['data-depth-role'] === 'front')!
    expect(back.fontFamily).toMatch(/MYMU Outfit/)
    expect(back.fontWeight).toBe(900)
    expect(back.color).toBe(fixture.tokens.ink)
    expect(back.textShadow).not.toContain(fixture.tokens.mint)
    expect(front.props.style.fontFamily).toMatch(/MYMU Outfit/)
    expect(front.props.style.fontWeight).toBe(400)
    expect(front.props.style.color).toBe(fixture.tokens.cream)
    const key = els(front).find((n) => n.props['data-depth-key'])!
    expect(visible(key).join(' ')).toBe('framing')
    expect(key.props.style.transform).toContain('skewX(-10deg)')
    expect(key.props.style.fontWeight).toBe(900)
  })

  it('each word appears on its own frame, and nothing moves as the others arrive', () => {
    const props = anchor('depth-split')
    const at = (frame: number) => els(THEMES['depth-split'](props, frame)).find((n) => n.props['data-depth-role'] === 'front')!
    expect(visible(at(69)).join(' ')).toBe('vertical')
    expect(visible(at(73)).join(' ')).toBe('vertical framing')
    const place = (n: El) => [n.props.style.left, n.props.style.top, n.props.style.fontSize]
    expect(place(at(69))).toEqual(place(at(100)))
    expect(els(at(69)).filter((n) => n.props.style?.visibility === 'hidden').length).toBe(1)
    // In his caption face (1 Dec 2026) a page hard-cuts to the next, as outfit-quiet does: on screen to its last frame.
    expect(THEMES['depth-split'](props, 119)).not.toBeNull()
    expect(visible(THEMES['depth-split'](props, 119)).join(' ')).toBe('vertical framing')
  })

  it('keeps every role inside its box and in the house faces and tokens', () => {
    const props = canvas('depth-chip', chipPage)
    const nodes = [...els(DEPTH_STYLES['depth-chip'].behind(props, 100)), ...els(THEMES['depth-chip'](props, 100))]
    const allowed = new Set(Object.values(props.tokens))
    for (const n of nodes) {
      const st = n.props.style ?? {}
      if (st.fontFamily) expect(st.fontFamily).toMatch(/MYMU (Anton|Archivo|Fraunces)/)
      for (const c of [st.color, st.background].filter((c) => typeof c === 'string' && c.startsWith('rgb'))) expect(allowed.has(c)).toBe(true)
    }
    expect(JSON.stringify(nodes.map((n) => n.props.style))).not.toMatch(/Instrument|blur/)
  })

  it('falls back to its own split when compile wrote no roles', () => {
    const page = { fromFrame: 0, toFrame: 60, words: words(['the', 'outcome', 'they', 'fear', 'most'], 0), swipeIndex: 3 }
    const roles = rolesOf(chipDesign, { aspect: '9:16' }, page)
    expect(roles.kicker?.words).toEqual([0, 1, 2])
    expect(roles.behind?.words).toEqual([3])
    expect(roles.tag?.words).toEqual([4])
  })

  it('refuses a depth caption with no matte, off the anchor and canvas stagings, and a canvas with no matte', () => {
    const { matte: _m, ...bare } = anchor('depth-split')
    expect(() => FormatMaster(bare as EngineRenderProps)).toThrow('ve: depth caption depth-split needs props.matte')
    expect(() => FormatMaster(anchor('depth-chip', chipPage, { layout: { mode: 'band' } }))).toThrow(/needs the anchor or canvas staging/)
    const { matte: _c, ...noMatte } = canvas('pop')
    expect(() => FormatMaster(noMatte as EngineRenderProps)).toThrow('ve: the canvas staging needs props.matte')
  })

  it('refuses a role that names a word not on its page', () => {
    const page = { ...splitPage, depth: { behind: { words: [9], box: splitPage.depth.behind.box } } }
    expect(() => anchor('depth-split', page)).toThrow(/word 9 is not on the page/)
  })
})

describe('the classy finish', () => {
  it('lifts his cut-out take on a canvas, and only the matted subject on his real wall', () => {
    const lifted = els(children(canvas('pop', splitPage, { finish: { lift: true } }))[0]).find((n) => n.key === 'finish-lift')!
    expect(lifted.props.style.filter).toBe(LIFT_FILTER)
    const wall = parse({ layout: { mode: 'anchor' }, finish: { lift: true } })
    expect(picture(wall)).toEqual(['staging-ground', 'segment-0', 'depth-subject'])
    expect(els(children(wall)[0]).find((n) => n.key === 'depth-subject')!.props.style.filter).toBe(LIFT_FILTER)
    expect(LIFT_FILTER).not.toMatch(/blur/)
    const { matte: _m, ...bare } = parse({ layout: { mode: 'band' }, finish: { lift: true } })
    expect(JSON.stringify(picture(bare as EngineRenderProps))).not.toMatch(/finish-lift|depth-subject/)
  })
  it('lays the vignette over the picture and under the graphics, and nothing without a finish', () => {
    const graphics = (props: EngineRenderProps) => keys(children(props)[1])
    expect(graphics(parse({ layout: { mode: 'anchor' }, finish: { vignette: true } }))[0]).toBe('finish-vignette')
    expect(graphics(parse({ layout: { mode: 'anchor' } }))).not.toContain('finish-vignette')
    expect(picture(parse({ layout: { mode: 'anchor' } }))).toEqual(['staging-ground', 'segment-0'])
  })
})

/** WCAG contrast of two rgb() colours. */
function contrast(a: string, b: string): number {
  const lum = (c: string) => {
    const [r, g, bl] = c.match(/\d+/g)!.map(Number).map((v) => v / 255).map((v) => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * r! + 0.7152 * g! + 0.0722 * bl!
  }
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x)
  return (hi! + 0.05) / (lo! + 0.05)
}

describe('the behind line follows what sits behind it (29 Nov 2026 fix)', () => {
  // depth-split on a close anchor: his take box starts at y 430 and fades into the ink above it, so a line set over that
  // band was ink on ink. Compile measures the ground under the line (velib/depth_captions.py ground_tone).
  const style = (ground: 'pale' | 'dark' | undefined, mode: 'anchor' | 'canvas' = 'anchor') => {
    const page = { ...splitPage, depth: { ...splitPage.depth, behind: { ...splitPage.depth.behind, ...(ground ? { ground } : {}) } } }
    const props = mode === 'anchor' ? anchor('depth-dek', page) : canvas('depth-dek', page)
    return els(DEPTH_STYLES['depth-dek'].behind(props, 75)).find((n) => n.props['data-depth-role'])!.props.style
  }
  const WALL = 'rgb(221, 217, 210)'   // his pale wall as drawn on the 28 Nov take

  it('is ink with a mint offset on his pale wall, cream on the ink band or a canvas', () => {
    expect(style('pale').color).toBe(fixture.tokens.ink)
    expect(style('pale').textShadow).toContain(fixture.tokens.mint)
    expect(style('dark').color).toBe(fixture.tokens.cream)
    expect(style('dark', 'canvas').color).toBe(fixture.tokens.cream)
    expect(style(undefined, 'canvas').color).toBe(fixture.tokens.cream)
    expect(style(undefined).color).toBe(fixture.tokens.ink)
  })

  it('reads at 4.5:1 or better on either ground; ink on the ink band was the fault', () => {
    expect(contrast(style('pale').color, WALL)).toBeGreaterThanOrEqual(4.5)
    expect(contrast(style('dark').color, fixture.tokens.ink)).toBeGreaterThanOrEqual(4.5)
    expect(contrast(fixture.tokens.ink, fixture.tokens.ink)).toBeLessThan(1.5)
  })

  it('never offsets cream type with cream: in v5 the channel is cream, so the offset on a dark ground is mint', () => {
    // 29 Nov 2026, depth-split on his close take: a cream offset under cream Anton filled each letter's inner corners into
    // steps ("SO IT'S" read as notched type), with no offset to be seen.
    const v5 = (mode: 'anchor' | 'canvas') => {
      const page = { ...splitPage, depth: { ...splitPage.depth, behind: { ...splitPage.depth.behind, ground: 'dark' as const } } }
      const tokens = { ...fixture.tokens, channel: fixture.tokens.cream }
      const props = mode === 'anchor' ? anchor('depth-dek', page, { tokens }) : canvas('depth-dek', page, { tokens })
      return els(DEPTH_STYLES['depth-dek'].behind(props, 75)).find((n) => n.props['data-depth-role'])!.props.style
    }
    for (const mode of ['anchor', 'canvas'] as const) {
      expect(v5(mode).color).toBe(fixture.tokens.cream)
      expect(v5(mode).textShadow).toContain(fixture.tokens.mint)
      expect(v5(mode).textShadow).not.toContain(fixture.tokens.cream)
    }
  })

  it('takes the ground on the behind role only', () => {
    expect(EngineRenderPropsSchema.safeParse({ ...anchor('depth-split'), captions: [{ ...splitPage,
      depth: { ...splitPage.depth, behind: { ...splitPage.depth.behind, ground: 'grey' } } }] }).success).toBe(false)
  })
})

describe('depth-chip\'s chip is the channel colour (29 Nov 2026 trace)', () => {
  // compile sets tokens.channel (velib/compile.py channel_token): the series' channel colour on a series day, mint on an off
  // day. In v5 the series' channel colour is cream (its day colours are retired), which is why the lab piece's chip was cream.
  const chipOf = (channel: string) => {
    const props = canvas('depth-chip', chipPage, { tokens: { ...fixture.tokens, channel } })
    return els(THEMES['depth-chip'](props, 90)).find((n) => n.props['data-depth-role'] === 'tag')!
  }
  const chipBox = (n: El) => els(n).find((c) => c.props.style?.background)!.props.style.background
  it('is mint on an off day and the series colour on a series day, with ink type on it', () => {
    expect(chipBox(chipOf(fixture.tokens.mint))).toBe(fixture.tokens.mint)
    expect(chipBox(chipOf('rgb(255, 106, 77)'))).toBe('rgb(255, 106, 77)')
    expect(chipBox(chipOf(fixture.tokens.cream))).toBe(fixture.tokens.cream)
    expect(chipOf(fixture.tokens.mint).props.style.color).toBe(fixture.tokens.ink)
  })
})

describe('a depth line keeps the devices out (29 Nov 2026 fix)', () => {
  it('draws a beat\'s devices in its deviceRegion when compile moved them', () => {
    const base = canvas('depth-chip', chipPage)
    const beat = base.beats.find((b) => b.uses.length) ?? base.beats[0]!
    const moved = { left: 60, top: 290, width: 960, height: 150 }
    const props = EngineRenderPropsSchema.parse({ ...base, layout: { ...base.layout, grammar: true },
      beats: base.beats.map((b) => b === beat ? { ...b, deviceRegion: moved } : b) })
    expect(props.beats.find((b) => b.deviceRegion)?.deviceRegion).toEqual(moved)
    const staging = stagingGeometry('canvas', '9:16', 'lower', true, true, false, 'close')
    const slots = anchorSlots(['a', 'b'], () => false, beatStaging(staging, { deviceRegion: moved }))
    for (const slot of slots) {
      expect(slot.top).toBeGreaterThanOrEqual(moved.top)
      expect(slot.top + slot.height).toBeLessThanOrEqual(moved.top + moved.height)
    }
    expect(beatStaging(staging, {})).toBe(staging)
    expect(EngineRenderPropsSchema.safeParse({ ...base, beats: base.beats.map((b) => ({ ...b, deviceRegion: { left: 0 } })) }).success).toBe(false)
  })
})
