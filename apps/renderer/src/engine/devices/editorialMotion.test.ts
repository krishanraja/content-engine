import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it } from 'vitest'
import { setHouseLook, setHouseOneFace } from '../../house/geometry'
import { textWidth } from '../../house/metrics'
import { setMotionProfile } from '../clock'
import { band } from '../captions/kit'
import { layoutSlots } from '../kit/layout'
import { evidenceBox } from '../kit/editorialMotion'
import { MOTION_PROFILES } from '../kit/motionProfiles'
import { overlayTestProps } from '../kit/overlayInvariants'
import { EngineEventSchema, EngineObjectSchema } from '../props'
import { Device as measure } from './kinetic_stat'
import { Device as source } from './quote_card'
import statFixture from './kinetic_stat/fixture.json'
import quoteFixture from './quote_card/fixture.json'

const stat = EngineObjectSchema.parse(statFixture.objects[0])
const quote = EngineObjectSchema.parse(quoteFixture.objects[0])
const counts = statFixture.events.map(e => EngineEventSchema.parse(e))
const quotes = quoteFixture.events.map(e => EngineEventSchema.parse(e))
const number = (frame: number, object = stat, events = counts) =>
  renderToStaticMarkup(measure({ ...overlayTestProps, object, events, frame }))
const cited = (frame: number, events = quotes) =>
  renderToStaticMarkup(source({ ...overlayTestProps, object: quote, events, frame }))

afterEach(() => {
  setMotionProfile(undefined)
  setHouseLook(undefined)
  setHouseOneFace(false)
})

describe('the evidence in a motion style', () => {
  it('keeps its own device and leaves an unstyled cut alone', () => {
    const before = [number(60), cited(60)]
    setMotionProfile(MOTION_PROFILES['source-fold'])
    expect(number(60)).toBe(before[0])
    setMotionProfile(MOTION_PROFILES['measure-line'])
    expect(cited(60)).toBe(before[1])
    setMotionProfile(undefined)
    expect([number(60), cited(60)]).toEqual(before)
  })

  it('uses the same share as the figure, keeps the source, and never loops', () => {
    setMotionProfile(MOTION_PROFILES['measure-line'])
    setHouseLook('news-bill')
    expect(number(9)).toBe('')
    for (const frame of [30, 31, 32, 40, 45]) {
      const html = number(frame)
      const count = Number(html.match(/>(\d+)\/100</)?.[1])
      expect(html).toContain(`data-share="${count / 100}"`)
      expect(html).toContain('Fixture audit')
      expect(html).toContain('checks')
      expect(html).toContain('MYMU Epunda Slab')
      expect(html).not.toMatch(/border-radius|box-shadow|gradient/)
    }
    expect(number(45)).toContain('72/100')
    expect(number(45)).toBe(number(160))
    expect(number(180)).toBe('')
  })

  it('fits the figure and its label using the face actually drawn in a single-family cut', () => {
    setMotionProfile(MOTION_PROFILES['measure-line'])
    setHouseOneFace(true)
    const dataset = { ...stat.dataset!, denominator: 1000, rows: [{ label: 'passed', value: 500 }] }
    const html = number(80, { ...stat, dataset })
    const size = Number(html.match(/MYMU Outfit[^>]+font-weight:900;font-size:(\d+)px[^>]*>500\/1000</)?.[1])
    expect(size).toBeGreaterThan(0)
    expect(textWidth('outfit900', '500/1000', size)).toBeLessThanOrEqual(720)
    expect(html).toMatch(/MYMU Outfit[^>]+font-weight:400/)
  })

  it('opens on the actual figure when enter and count are both on frame zero', () => {
    const opening = counts.map(e => e.verb === 'carry' ? e : { ...e, atFrame: 0 })
    expect(number(0, stat, opening)).toContain('0/100')
    setMotionProfile(MOTION_PROFILES['measure-line'])
    for (const ghost of [false, true]) {
      const object = { ...stat, params: { ghost } }
      const first = number(0, object, opening)
      expect(first).toContain('72/100')
      expect(first).toContain('data-share="0.72"')
      expect(first).toContain('opacity:1')
      expect(first).toBe(number(40, object, opening))
    }
  })

  it('gives no proportion to money, a missing or zero whole, or a figure outside the whole', () => {
    setMotionProfile(MOTION_PROFILES['measure-line'])
    for (const [value, denominator] of [[195, null], [42, 0], [-1, 100], [201, 100]] as const) {
      const dataset = { ...stat.dataset!, denominator, unit: denominator === null ? 'THOUSAND DOLLARS' : 'checks',
        rows: [{ label: 'passed', value }] }
      const html = number(80, { ...stat, dataset })
      expect(html).not.toContain('data-share')
      expect(html).toContain(denominator === null ? '$195,000' : `${value}/${denominator}`)
    }
  })

  it('retains a requested previous figure after a fall and draws the new share', () => {
    setMotionProfile(MOTION_PROFILES['measure-line'])
    const object = { ...stat, params: { ghost: true }, dataset: { ...stat.dataset!,
      rows: [...stat.dataset!.rows, { label: 'later', value: 16 }] } }
    const html = number(100, object, [...counts, { ...counts[1]!, id: 'drop', atFrame: 70, toState: 'later' }])
    expect(html).toContain('72/100')
    expect(html).toContain('16/100')
    expect(html).toContain('data-share="0.16"')
  })

  it('opens the credit first, holds the quote still, respects exits and pre-rolls an opening cue', () => {
    setMotionProfile(MOTION_PROFILES['source-fold'])
    setHouseLook('news-bill')
    expect(cited(9)).toBe('')
    expect(cited(12)).toContain('clip-path:inset(0 0 100% 0)')
    expect(cited(14)).not.toBe(cited(12))
    const held = cited(17)
    expect(held).toContain('DeepSeek wrote')
    expect(held).toContain('“Xinjiang cotton”')
    expect(held).toContain('MYMU Epunda Slab')
    expect(held).not.toMatch(/border-radius|box-shadow|gradient/)
    expect(held).toBe(cited(99))
    expect(held).toBe(cited(0, [{ ...quotes[0]!, atFrame: 0 }]))
    expect(cited(104)).toBe('')
  })

  it('uses a safe column on a whole frame and honours a supplied slot on either aspect', () => {
    const tall = evidenceBox(overlayTestProps.box, '9:16')
    expect(tall.left + tall.width).toBeLessThanOrEqual(860)
    expect(tall.top).toBeGreaterThanOrEqual(280)
    expect(tall.top + tall.height).toBeLessThanOrEqual(1050)
    const wide = evidenceBox({ left: 0, top: 0, width: 1920, height: 1080 }, '16:9')
    expect(wide.left + wide.width).toBeLessThanOrEqual(1824)
    expect(wide.top + wide.height).toBeLessThanOrEqual(780)
    for (const aspect of ['9:16', '16:9'] as const) {
      const frame = aspect === '9:16' ? overlayTestProps.box : { left: 0, top: 0, width: 1920, height: 1080 }
      for (const captionPlacement of ['lower', 'upper', 'centre', 'chin', 'seam'] as const) {
        const slot = evidenceBox(frame, aspect, captionPlacement)
        const caption = band({ aspect, captionPlacement })
        for (const mode of ['fill', 'stack'] as const) {
          const regions = layoutSlots({ mode }, aspect, captionPlacement, true, 2, slot)!
          for (const r of regions) {
            expect(r.height).toBeGreaterThan(0)
            expect(r.top + r.height + 24 <= caption.top || r.top >= caption.top + caption.height + 24).toBe(true)
          }
        }
        expect(slot.height).toBeGreaterThan(0)
        expect(slot.top + slot.height + 24 <= caption.top || slot.top >= caption.top + caption.height + 24).toBe(true)
      }
    }
    for (const [width, height] of [[800, 552], [768, 432]] as const) {
      const slot = { left: 0, top: 0, width, height }
      for (const aspect of ['9:16', '16:9'] as const) expect(evidenceBox(slot, aspect)).toEqual(slot)
    }
  })
})
