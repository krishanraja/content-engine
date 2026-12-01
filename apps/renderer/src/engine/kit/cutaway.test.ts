import { describe, expect, it } from 'vitest'
import { CAPTION_FONT, HOUSE_FONTS, displayWeight, setHouseOneFace } from '../../house/geometry'
import { textWidth } from '../../house/metrics'
import { quietCase, quietInk, quietKey } from '../captions/styles/outfit-quiet'
import { CUTAWAY_BOXES, cutawayEase, lockupLayout } from './cutaway'
import { EngineBeatSchema } from '../props'

const page = (texts: string[], swipeIndex: number | null = null) =>
  ({ fromFrame: 0, toFrame: 60, words: texts.map((text, i) => ({ text, atFrame: i * 8 })), swipeIndex })

describe('captions in Outfit (Ruling, Krish, 2026-12-01)', () => {
  it('sets words lower case as said, an acronym and I keeping their capitals', () => {
    expect(['Number', 'two,', 'AI', "I'm", 'Forwarding.'].map(quietCase)).toEqual(['number', 'two', 'AI', "I'm", 'forwarding'])
  })

  it('marks the emphasis first, else the hero', () => {
    expect(quietKey(page(['that', 'you', "haven't", 'read'], 3))).toBe(3)
    expect(quietKey(page(['the', 'twenty', '20%']))).toBe(2)
  })

  it('reads ink on a pale ground and cream on a dark one, with a glow and never mint', () => {
    const tokens = { ink: '#0C1512', cream: '#F4EFE4', mint: '#7EF0C0' } as never
    expect(quietInk(tokens, 'ink').color).toBe('#0C1512')
    expect(quietInk(tokens, 'cream').color).toBe('#F4EFE4')
    expect(quietInk(tokens, undefined).color).toBe('#F4EFE4')
    expect(JSON.stringify(quietInk(tokens, 'ink'))).not.toContain('7EF0C0')
  })

  it('has its own advance widths, Black wider than Regular', () => {
    expect(textWidth('outfit900', 'forwarding', 100)).toBeGreaterThan(textWidth('outfit400', 'forwarding', 100))
  })

  it('sets every house role in the caption face while one face is on, and only then', () => {
    const before = { ...HOUSE_FONTS }
    setHouseOneFace(true)
    try {
      for (const role of ['display', 'structure', 'dek', 'data'] as const) expect(HOUSE_FONTS[role]).toBe(CAPTION_FONT)
      expect(displayWeight()).toBe(800)
    } finally { setHouseOneFace(false) }
    expect(HOUSE_FONTS.display).toBe(before.display)
    expect(HOUSE_FONTS.structure).toBe(before.structure)
    expect(displayWeight()).toBe(400)
  })
})

describe('the cutaway (Krish, 1 Dec 2026, of the Skool x Jack Roberts reference)', () => {
  const words = [{ text: 'forwarding', atFrame: 33, key: false }, { text: 'AI', atFrame: 48, key: true }, { text: 'work', atFrame: 54, key: true }]

  it('stacks the plain words light over the key words heavy, inside the top third', () => {
    const box = CUTAWAY_BOXES['9:16'].lockup
    const l = lockupLayout(words, box)
    expect(l.plain).toBe('forwarding')
    expect(l.key).toBe('AI work')
    expect(l.big).toBeGreaterThan(l.small)
    expect(l.small + l.big).toBeLessThanOrEqual(box.height + 1)
    expect(textWidth('outfit900', l.key, l.big)).toBeLessThanOrEqual(box.width)
    expect(box.top + box.height).toBeLessThanOrEqual(1920 / 2.6)
  })

  it('holds the whole phrase: the words after the key words sit light under them', () => {
    const box = CUTAWAY_BOXES['9:16'].lockup
    const all = [...words, ...['that', 'you', "haven't", 'read'].map((text, i) => ({ text, atFrame: 60 + 6 * i, key: false }))]
    const l = lockupLayout(all, box)
    expect([l.plain, l.key, l.tail]).toEqual(['forwarding', 'AI work', "that you haven't read"])
    expect(l.tailSize).toBeLessThan(l.big)
    expect(l.small + l.big * 0.98 + l.tailSize * 1.15).toBeLessThanOrEqual(box.height + 1)
  })

  it('dips through dark in and back to his face, never a hard cut or a double exposure (Krish, 1 Dec 2026)', () => {
    const mid = cutawayEase(103, 100, 175, 8, 10)            // half way in: all ink, no plate yet
    expect(mid.opacity).toBeCloseTo(1, 6)
    expect(mid.content).toBe(0)
    const early = cutawayEase(100, 100, 175, 8, 10)
    expect(early.opacity).toBeLessThan(0.7)
    expect(early.content).toBe(0)
    const held = cutawayEase(140, 100, 175, 8, 10)
    expect(held.opacity).toBe(1)
    expect(held.scale).toBeCloseTo(1, 6)
    expect(cutawayEase(174, 100, 175, 8, 10).opacity).toBeLessThan(0.6)
    expect(cutawayEase(170, 100, 175, 8, 10).content).toBe(0)  // half way out: ink, then his face
    expect(cutawayEase(100, 100, 175).opacity).toBe(1)
  })

  it('is a shot a beat may carry, with its lock-up', () => {
    const beat = { id: 'away', role: 'payoff', layout: 'P1', shot: 'cutaway', fromFrame: 33, toFrame: 65, uses: ['fwd'],
      transitionOut: 'cut', cutaway: { words } }
    expect(EngineBeatSchema.safeParse(beat).success).toBe(true)
  })
})
