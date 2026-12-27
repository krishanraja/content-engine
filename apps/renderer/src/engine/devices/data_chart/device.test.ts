import { describe, expect, it } from 'vitest'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { EngineEventSchema, EngineObjectSchema, EngineTokensSchema } from '../../props'
import fixture from './fixture.json'
import { Device, chartGeometry } from './index'
import { chartState } from './state'
import { MOTION } from '../../clock'

const object = EngineObjectSchema.parse(fixture.objects[0])
const events = fixture.events.map(e => EngineEventSchema.parse(e))
const tokens = EngineTokensSchema.parse({ink:'black',inkDeep:'black',inkSoft:'gray',cream:'ivory',mint:'aquamarine',channel:'orange'})
const state = (f: number) => chartState(object, events, f)
const draw = (frame: number, kind = 'columns', aspect: '9:16' | '16:9' = '16:9') => renderToStaticMarkup(createElement(Device, {
  object: {...object, params: {...object.params, kind}}, events, frame, tokens, aspect,
  box: {left:0,top:0,width:aspect === '9:16' ? 1080 : 1920,height:aspect === '9:16' ? 1920 : 1080},
}))

describe('data_chart', () => {
  it('draws every kind in both aspects deterministically, including negative values', () => {
    for (const aspect of ['9:16','16:9'] as const) for (const kind of ['columns','bars','line']) {
      const svg = draw(100,kind,aspect)
      expect(svg).toBe(draw(100,kind,aspect))
      expect(svg).toContain('TEST DATA · fixture only')
      expect(svg).toContain('>-20</text>')
      expect(svg).not.toMatch(/NaN|Infinity/)
      expect(svg).toContain('data-figure="Beta"')
    }
  })
  it('settles, staggers finished figures, highlights and exits on cue', () => {
    expect(draw(9)).toBe('')
    expect(state(10+MOTION.enterFrames).enter).toBe(1)
    expect(state(30).fills).toEqual([0,0,0])
    expect(draw(47)).not.toContain('data-figure="Alpha"')
    expect(draw(48)).toContain('data-figure="Alpha"')
    expect(draw(48)).not.toContain('data-figure="Beta"')
    expect(state(70)).toMatchObject({selected:'Beta',emphasis:1})
    expect(draw(150+MOTION.exitFrames)).toBe('')
  })
  it('lands the callout on its row exactly ten frames after the cue', () => {
    expect(draw(79)).not.toContain('data-callout-row')
    expect(state(89).mark).toBeLessThan(1)
    expect(draw(90)).toContain('data-callout-row="Beta" data-landed="true"')
    expect(state(90).mark).toBe(1)
    for (const kind of ['columns','bars','line']) {
      const svg = draw(90,kind)
      expect(svg).not.toMatch(/textLength|lengthAdjust/)
      expect(svg).toContain('data-role="called"')
    }
  })
  it('keeps positive bar lengths proportional and starts at zero', () => {
    const svg = draw(60,'bars')
    const widths = [...svg.matchAll(/data-mark=""[^>]*width="([\d.]+)"/g)].map(m => Number(m[1]))
    expect(widths).toHaveLength(3)
    expect(widths[1]!/widths[0]!).toBeCloseTo(2)
    expect(widths[2]).toBeCloseTo(widths[0]!)
  })
  it('keeps measured text inside every drawing area with two and eight rows', () => {
    for (const [width,height] of [[1080,1920],[1920,1080],[800,552],[768,432]])
      for (const kind of ['columns','bars','line']) for (const count of [2,8]) {
        const rows = Array.from({length:count},(_,i)=>({label:`Row ${i+1}`,value:i===0?-20:(i+1)*20}))
        const o = {...object,dataset:{...object.dataset!,rows},params:{kind,title:'TEST',order:rows.map(r=>r.label),callout:{row:rows[1]!.label,text:'The leading figure'}}}
        const e = events.filter(e=>e.verb!=='highlight')
        const g = chartGeometry(chartState(o,e,100),width!,height!)
        for (const t of g.texts) {
          expect(t.x,`${kind} ${count} ${width} ${t.role} x`).toBeGreaterThanOrEqual(g.area.x)
          expect(t.y,`${kind} ${count} ${width} ${t.role} y`).toBeGreaterThanOrEqual(g.area.y)
          expect(t.x+t.width,`${kind} ${count} ${width} ${t.role} right`).toBeLessThanOrEqual(g.area.x+g.area.width)
          expect(t.y+t.height,`${kind} ${count} ${width} ${t.role} bottom`).toBeLessThanOrEqual(g.area.y+g.area.height)
        }
        expect(Math.hypot(g.leader.x2-g.leader.x1,g.leader.y2-g.leader.y1)).toBeLessThan(140)
      }
  })
  it('refuses missing data, provenance, unknown rows and unsupported callout numbers', () => {
    const check = (o: typeof object) => chartState(o,events,100)
    expect(() => check({...object,dataset:undefined})).toThrow('dataset')
    expect(() => check({...object,dataset:{...object.dataset!,producerLabel:' '}})).toThrow('source')
    expect(() => check({...object,params:{...object.params,order:['Unknown','Beta']}})).toThrow('Unknown row')
    for (const text of ['999 leads','one two three four five six seven'])
      expect(() => check({...object,params:{...object.params,callout:{row:'Beta',text}}})).toThrow()
    expect(() => check({...object,params:{...object.params,callout:{row:'Unknown',text:'Leads'}}})).toThrow('Unknown row')
  })
})
