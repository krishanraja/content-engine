import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import { EngineObjectSchema, EngineEventSchema, type EngineEvent, type EngineTokens } from '../../props'
import { MOTION } from '../../clock'
import { markRegion } from '../../kit/layout'
import fixture from './fixture.json'
import { Device, compareLayout, printedDate } from './index'
import { ParamsSchema } from './schema'
import { compareState } from './state'

vi.mock('remotion', async importOriginal => ({ ...await importOriginal<typeof import('remotion')>(), Img: (props: React.ImgHTMLAttributes<HTMLImageElement>) => React.createElement('img', props) }))

const object = EngineObjectSchema.parse(fixture.objects[0])
const events = fixture.events.map(e => EngineEventSchema.parse(e))
const params = ParamsSchema.parse(object.params)
// TEST DATA: generated colour fields only, no screenshot is stored in this fixture.
const field = (fill: string) => `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000"><rect width="1000" height="1000" fill="${fill}"/></svg>`)}`
const tokens = { cream: 'ivory', mint: 'aquamarine', ink: 'black' } as EngineTokens
const cue = (atFrame: number, toState: string): EngineEvent => ({ id: `${atFrame}`, obj: object.obj, verb: 'move', toState, atFrame })
const boxes = [
  { left: 0, top: 0, width: 1080, height: 1920 }, { left: 0, top: 0, width: 1920, height: 1080 },
  { left: 0, top: 0, width: 800, height: 552 }, { left: 0, top: 0, width: 768, height: 432 },
]
function draw(frame: number, box = boxes[0]!, direction: 'x' | 'y' = 'x', list = events) {
  const testObject = { ...object, params: { ...params, direction, before: { ...params.before, image: { ...params.before.image, src: field('ivory') } }, after: { ...params.after, image: { ...params.after.image, src: field('aquamarine') } } } }
  return renderToStaticMarkup(React.createElement(Device, { object: testObject, events: list, box, tokens, aspect: box.height > box.width ? '9:16' : '16:9', frame }))
}

describe('compare_wipe cue state', () => {
  it('enters and exits on the active motion clock, with no unprompted movement', () => {
    expect(compareState(object, events, 9).visible).toBe(false)
    expect(compareState(object, events, 10 + MOTION.enterFrames)).toMatchObject({ visible: true, opacity: 1, amount: 0 })
    expect(compareState(object, events, 58).amount).toBe(0.5)
    expect(compareState(object, events, 149).amount).toBe(0.5)
    expect(compareState(object, events, 150 + MOTION.exitFrames).visible).toBe(false)
    expect(compareState(object, [{ ...events[0]!, atFrame: 0 }], 0).opacity).toBe(1)
  })
  it('interrupts at the current edge, returns to before, and lands in exactly 18 frames', () => {
    const list = [events[0]!, cue(40, 'after'), cue(49, 'before'), cue(80, 'half')]
    expect(compareState(object, list, 49).amount).toBe(0.5)
    expect(compareState(object, list, 58).amount).toBe(0.25)
    expect(compareState(object, list, 67).amount).toBe(0)
    expect(compareState(object, list, 98).amount).toBe(0.5)
    expect(compareState(object, [...list].reverse(), 58)).toEqual(compareState(object, list, 58))
  })
  it('shows labels exactly at one third and keeps them in their own place', () => {
    const list = [events[0]!, cue(40, 'after')]
    expect(compareState(object, list, 45).afterVisible).toBe(false)
    expect(compareState(object, list, 46).afterVisible).toBe(true)
    expect(compareState(object, list, 52).beforeVisible).toBe(true)
    expect(compareState(object, list, 53).beforeVisible).toBe(false)
    expect(draw(58, boxes[0], 'x', list)).not.toContain('data-label="before"')
    expect(draw(58, boxes[0], 'x', list)).not.toContain('data-line=')
    expect(draw(22)).not.toContain('data-line=')
  })
  it.each(['x', 'y'] as const)('keeps the %s clip edge and line on the same pixel on every frame', direction => {
    const list = [events[0]!, cue(40, 'after'), cue(49, 'before'), cue(80, 'half')]
    for (const box of boxes) for (let frame = 22; frame < 110; frame++) {
      const html = draw(frame, box, direction, list)
      const line = html.match(/data-line="([^"]+)"/)
      if (line) expect(line[1]).toBe(html.match(/data-after-edge="([^"]+)"/)![1])
      const state = compareState(object, list, frame)
      expect(state.edge).toBe(state.line)
    }
  })
})

describe('measured drawing', () => {
  for (const box of boxes) it(`fits complete pictures and readable labels in ${box.width}x${box.height}`, () => {
    for (const label of ['TEST', 'TEST DATA sixteen', 'TEST DATA thirty letter title']) {
      const p = { ...params, before: { ...params.before, label }, after: { ...params.after, label } }
      const l = compareLayout(box, p), r = l.picture, a = l.area
      expect(r.left).toBeGreaterThanOrEqual(a.left)
      expect(r.top).toBeGreaterThanOrEqual(a.top)
      expect(r.left + r.width).toBeLessThanOrEqual(a.left + a.width)
      expect(r.top + r.height).toBeLessThanOrEqual(a.top + a.height)
      expect(r.height).toBeGreaterThanOrEqual(a.height / 2)
      expect(r.width / r.height).toBeCloseTo(1)
      for (const key of ['before', 'after'] as const) {
        const b = key === 'before' ? l.beforeBox : l.afterBox
        expect(b.top + l[key].height).toBeLessThanOrEqual(a.top + a.height)
        expect(b.left + l.labelWidth).toBeLessThanOrEqual(a.left + a.width)
        expect(l[key].size).toBeGreaterThanOrEqual(28)
        expect(l[key].words.join(' ')).toBe(label)
      }
      if (l.wide) {
        expect(r.height).toBe(a.height)
        expect(l.labelWidth).toBeGreaterThanOrEqual(260)
        expect(l.beforeBox.left + l.labelWidth + 32).toBe(r.left)
        expect(l.afterBox.left).toBe(r.left + r.width + 32)
      } else {
        expect(l.beforeBox.top).toBe(r.top + r.height + 20)
        expect(l.afterBox.left).toBe(r.left + r.width / 2)
      }
    }
    const html = draw(58, box)
    expect(html).toContain('border-radius:12px')
    expect(html).toContain('4px solid black')
    expect(html).toContain('object-fit:contain')
    expect(html).not.toMatch(/textLength|lengthAdjust|scaleX|background-color:black/)
  })
  it('uses the identical contained rectangle for corresponding image points in both directions', () => {
    for (const direction of ['x', 'y'] as const) for (const box of boxes) {
      const html = draw(58, box, direction)
      const images = [...html.matchAll(/<img[^>]*style="([^"]+)"/g)]
      expect(images).toHaveLength(2)
      expect(images[0]![1]).toBe(images[1]![1])
      const l = compareLayout(box, params)
      const point = { x: l.picture.left + 0.25 * l.picture.width, y: l.picture.top + 0.75 * l.picture.height }
      expect(point.x).toBeGreaterThan(l.picture.left)
      expect(point.y).toBeLessThan(l.picture.top + l.picture.height)
    }
  })
  it('fills a layout region without scaling type and formats dates without locale dependence', () => {
    expect(draw(58, markRegion({ left: 120, top: 80, width: 800, height: 552 }))).toContain('data-region-fit')
    expect(printedDate('2026-01-04')).toBe('4 Jan 2026')
    expect(draw(58)).toContain('4 Jan 2026')
  })
})

describe('plain refusals', () => {
  it('refuses an aspect mismatch, missing source/date, invalid date and reversed chronology', () => {
    const bad = [
      { ...params, after: { ...params.after, image: { ...params.after.image, pixelWidth: 1020 } } },
      { ...params, before: { ...params.before, source: '' } },
      { ...params, after: { ...params.after, date: undefined } },
      { ...params, after: { ...params.after, date: '2026-02-30' } },
      { ...params, after: { ...params.after, date: '2025-01-04' } },
    ]
    for (const p of bad) expect(() => compareState({ ...object, params: p }, events, 22)).toThrow(Error)
    expect(ParamsSchema.safeParse({ ...params, after: { ...params.after, image: { ...params.after.image, pixelWidth: 1010 } } }).success).toBe(true)
  })
  it('refuses unknown states and unsupported verbs', () => {
    expect(() => compareState(object, [events[0]!, cue(40, 'unknown')], 50)).toThrow('unknown move state')
    expect(() => compareState(object, [{ ...events[0]!, toState: 'unknown' }], 22)).toThrow('unknown enter state')
    expect(() => compareState(object, [events[0]!, { ...events[2]!, toState: 'unknown' }], 160)).toThrow('unknown exit state')
    expect(() => compareState(object, [events[0]!, { ...cue(40, 'half'), verb: 'fill' }], 50)).toThrow('unsupported verb')
  })
})
