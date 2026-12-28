import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import fixture from './fixture.json'
import { textWidth } from '../../../house/metrics'
import { Device, drawingBox, geometry } from './index'
import { barRaceState } from './state'
import { MOTION } from '../../clock'
import { regionSlots } from '../../kit/layout'
import type { EngineObject, EngineEvent } from '../../props'
const object = fixture.objects[0] as EngineObject
const events = fixture.events as EngineEvent[]
const tokens = { ink: 'black', inkDeep: 'black', inkSoft: 'grey', cream: 'white', mint: 'aquamarine', channel: 'grey' }
const at = (f: number, cues = events, obj = object) => barRaceState(obj, cues, f)
const row = (f: number, name: string, cues = events) => at(f, cues).rows.find(r => r.name === name)!
describe('bar_race sourced state', () => {
  it('enters complete, swaps ranks and switches figures only at landing', () => {
    expect(at(12).enter).toBe(1)
    expect(row(47, 'Alpha').value).toBe(100)
    expect(at(47).period).toBe('2024')
    expect(at(48).period).toBe('2025')
    expect(row(48, 'Alpha').value).toBe(60)
    expect(row(48, 'Beta').position).toBe(0)
    const resting = at(48).rows.filter(r => r.opacity > 0)
    expect(new Set(resting.map(r => r.position)).size).toBe(resting.length)
    expect(row(48, 'Gamma').opacity).toBe(0)
    expect(row(48, 'Gamma').value).toBeUndefined()
    expect(at(88).selected).toBe('Alpha')
    expect(row(88, 'Alpha').position).toBeLessThan(row(88, 'Beta').position)
    expect(at(170 + MOTION.exitFrames).visible).toBe(false)
  })
  it('interrupts from the geometry reached and lands 18 frames later', () => {
    const interrupted: EngineEvent[] = [...events.filter(e => e.atFrame < 40), { id: 'interrupt', obj: 'race', verb: 'move', toState: '2026', atFrame: 40 }]
    expect(row(40, 'Alpha', interrupted).length).toBe(row(40, 'Alpha').length)
    expect(row(40, 'Alpha', interrupted).position).toBe(row(40, 'Alpha').position)
    expect(at(57, interrupted).period).toBe('2024')
    expect(at(58, interrupted).period).toBe('2026')
    expect(row(58, 'Gamma', interrupted).position).toBe(0)
  })
  it('prints only sourced figures on every frame and seeks backwards identically', () => {
    const results = Array.from({ length: 180 }, (_, f) => at(f))
    for (let f = 179; f >= 0; f--) {
      expect(at(f)).toEqual(results[f])
      for (const r of at(f).rows) if (r.value !== undefined) expect(object.dataset!.rows.some(d => d.label === `${at(f).period}|${r.name}` && d.value === r.value)).toBe(true)
    }
  })
  it('uses a common zero scale, retains unit and source, and keeps highlight mint', () => {
    expect(row(12, 'Alpha').length).toBe(100 / 120)
    expect(row(48, 'Alpha').length).toBe(60 / 120)
    expect(at(88).unit).toBe(object.dataset!.unit)
    expect(at(88).producerLabel).toBe(object.dataset!.producerLabel)
    const html = renderToStaticMarkup(React.createElement(Device, { object, events, frame: 88, tokens, aspect: '9:16', box: { left: 0, top: 0, width: 1080, height: 1920 } }))
    expect(html).toContain('aquamarine')
    expect(html).toContain('TEST DATA source')
    expect(html).not.toContain('textLength')
    expect(html).toContain('background:black')
  })
  it('refuses bad source rows, empty periods, negative values and unknown moves', () => {
    expect(() => at(0, events, { ...object, dataset: undefined })).toThrow('source')
    const bad = (rows: NonNullable<EngineObject['dataset']>['rows']) => ({ ...object, dataset: { ...object.dataset!, rows } })
    for (const rows of [ [...object.dataset!.rows, object.dataset!.rows[0]!], [...object.dataset!.rows, { label: '2024|Unknown', value: 2 }], object.dataset!.rows.filter(r => !r.label.startsWith('2025')), [{ label: '2024|Alpha', value: -1 }] ]) expect(() => at(0, events, bad(rows))).toThrow()
    expect(() => at(0, [...events, { id: 'bad', obj: 'race', verb: 'move', toState: '2099', atFrame: 100 }])).toThrow('Unknown bar_race period')
  })
})
describe('bar_race measured pictures', () => {
  for (const [width, height] of [[1080,1920], [1920,1080], [800,552], [768,432]]) {
    for (const count of [2, 10]) for (const title of ['TEST', 'A'.repeat(30)]) it(`${width}x${height}, ${count} names, title ${title.length}`, () => {
      const names = Array.from({ length: count }, (_, i) => `Name${i}`.padEnd(16, 'W'))
      const box = { left: 0, top: 0, width: width!, height: height! }
      const show = Math.min(7, count)
      const g = geometry(box, names, title, show, ['100', '80'])
      expect(g.chartHeight).toBeGreaterThanOrEqual(g.area.height / 2)
      expect(g.labelSize).toBeGreaterThanOrEqual(28)
      expect(g.barLeft - g.labelWidth).toBeGreaterThanOrEqual(8)
      expect(g.rowHeight - 8).toBeGreaterThanOrEqual(g.labelSize)
      expect(g.barWidth).toBeGreaterThan(0)
      expect(g.barHeight).toBeLessThanOrEqual(110)
      expect(g.barHeight).toBeCloseTo(Math.min(110, g.rowHeight * .72))
      expect(g.periodTop).toBeGreaterThanOrEqual(g.titleHeight + 8)
      expect(g.unitTop).toBeGreaterThanOrEqual(g.titleHeight + 8)
      expect(g.chartTop).toBeGreaterThanOrEqual(Math.max(g.unitTop + g.unitSize, g.periodTop + g.periodSize) + 16 - .001)
      expect(g.sourceTop + g.sourceSize).toBe(g.area.height)
      for (const line of g.titleLines) expect(textWidth('anton', line, g.titleSize)).toBeLessThanOrEqual(g.titleWidth)

      expect(g.barLeft + g.barWidth + 12 + g.figureWidth).toBeLessThanOrEqual(g.area.width + 0.001)
      expect(g.chartTop + g.chartHeight + 8).toBeLessThanOrEqual(g.area.height - 28)
      expect(g.area.left + g.area.width).toBeLessThanOrEqual(width === 1080 ? 860 : width === 1920 ? 1824 : width!)
      expect(g.area.top + g.area.height).toBeLessThanOrEqual(height === 1920 ? 1050 : height === 1080 ? 780 : height!)
      const obj = { ...object, params: { ...object.params, names, show, title }, dataset: { ...object.dataset!, rows: ['2024','2025','2026'].flatMap(p => names.map((n, i) => ({ label: `${p}|${n}`, value: (i + 1) * 10 }))) } }
      const html = renderToStaticMarkup(React.createElement(Device, { object: obj, events: events.filter(e => e.verb === 'enter'), frame: 12, box, tokens, aspect: height === 1920 ? '9:16' : '16:9' }))
      expect(html).toContain(title)
      expect(html).not.toContain('scale(')
      expect(html).not.toContain('lengthAdjust')
    })
  }
  it('keeps the period off every line of the title, and the unit readable beside or under it', () => {
    for (const [width, height] of [[1080,1920], [1920,1080], [800,552], [768,432]]) for (const unit of ['Millions of weekly users', 'Millions of people who opened the product at least once in the week']) {
      const g = geometry({ left: 0, top: 0, width: width!, height: height! }, ['Tool A', 'Tool B'], 'Who people use every week now', 2, ['900', '8'], ['2023', '2025'], unit, 'TEST DATA')
      expect(g.periodTop).toBeGreaterThanOrEqual(g.titleLines.length * g.titleSize * 1.1)
      expect(g.unitSize).toBeGreaterThanOrEqual(width === 768 || width === 800 ? 22 : 24)
      const beside = g.unitTop < g.periodTop + g.periodSize
      if (beside) expect(textWidth('archivo600', unit, g.unitSize) + 32 + textWidth('anton', '2025', g.periodSize)).toBeLessThanOrEqual(g.area.width + .001)
    }
  })
  it('fills a supplied region', () => {
    const box = regionSlots({ left: 10, top: 20, width: 800, height: 552 }, 1)[0]!
    expect(drawingBox(box)).toBe(box)
    const html = renderToStaticMarkup(React.createElement(Device, { object, events, frame: 12, box, tokens, aspect: '9:16' }))
    expect(html).toContain('data-region-fit')
  })
})
