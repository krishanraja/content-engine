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

it('solves stacks across value orders and called rows without moving the header', () => {
  for (const [w,h] of [[1080,1920],[1920,1080],[800,552],[768,432]] as const)
    for (const kind of ['columns','line','bars']) for (const n of [2,5,8])
      for (const pattern of ['rising','falling','equal','negative']) for (const called of [0,Math.floor(n/2),n-1]) {
        const rows=Array.from({length:n},(_,i)=>({label:`Row ${i+1}`,value:pattern==='equal'?40:pattern==='falling'?(n-i)*20:pattern==='negative'&&i===0?-20:(i+1)*20}))
        const o={...object,dataset:{...object.dataset!,rows},params:{kind,title:'TEST DATA',order:rows.map(r=>r.label),callout:{row:rows[called]!.label,text:'The chosen figure'}}}
        const g=chartGeometry(chartState(o,events.filter(e=>e.verb!=='highlight'),100),w,h)
        const context=`${w} ${kind} ${n} ${pattern} ${called}`
        const overlaps=(a:{x:number;y:number;width:number;height:number},b:{x:number;y:number;width:number;height:number})=>a.x<b.x+b.width-.01&&a.x+a.width>b.x+.01&&a.y<b.y+b.height-.01&&a.y+a.height>b.y+.01
        for(const t of g.texts) {
          expect(t.y,context+' '+t.role).toBeGreaterThanOrEqual(g.area.y-.01)
          expect(t.y+t.height,context+' '+t.role).toBeLessThanOrEqual(g.area.y+g.area.height+.01)
          for(const other of g.texts) if(other!==t) expect(overlaps(t,other),context+' '+t.role+' '+other.role).toBe(false)
          for(const mark of g.marks) expect(overlaps(t,mark),context+' '+t.role+' mark '+mark.row).toBe(false)
        }
        if(kind!=='bars') {
          expect(g.plot.height,context).toBeGreaterThanOrEqual(g.area.height*(h===432?(pattern==='negative'?.20:.28):g.texts.filter(t=>t.role==='title').length===1?.36:.30))
          if(pattern!=='negative') expect(Math.min(...g.texts.filter(t=>t.role==='label').map(t=>t.y))-(g.plot.y+g.plot.height),context).toBeCloseTo(12)
          const ct=g.texts.find(t=>t.role==='callout')!
          expect(ct.y,context).toBeGreaterThanOrEqual(g.texts.find(t=>t.role==='unit')!.y+g.texts.find(t=>t.role==='unit')!.height+8-.01)
        }
      }
})


it('uses opaque mixed grey dots even after highlighting', () => {
  const svg=draw(100,'line')
  const dots=[...svg.matchAll(/<g fill="([^"]+)" opacity="([^"]+)"><circle/g)]
  expect(dots).toHaveLength(3)
  expect(dots.every(dot=>dot[2]==='1')).toBe(true)
  expect(dots[0]![1]).toBe('color-mix(in srgb, ivory 25%, black)')
  expect(dots[1]![1]).toBe('aquamarine')
})

it('centres bars on their words and gives the called row only its annotation space', () => {
  for(const [w,h] of [[1080,1920],[1920,1080],[800,552],[768,432]] as const) {
    const g=chartGeometry({...state(100),kind:'bars'},w,h)
    const ordinary=g.marks[0]!, called=g.marks[1]!, last=g.marks[2]!
    const rowHeight=ordinary.height/.6
    expect(called.height).toBeCloseTo(rowHeight*.8)
    for(const mark of g.marks) {
      for(const text of g.texts.filter(t=>t.row===mark.row))
        expect(text.y+text.height/2).toBeCloseTo(mark.cy)
    }
    const callout=g.texts.find(t=>t.role==='callout')!
    expect(callout.y-called.y-called.height).toBeCloseTo(8)
    expect(last.y-callout.y-callout.height).toBeCloseTo(called.y-ordinary.y-ordinary.height)
    expect(last.y+last.height).toBeCloseTo(g.plot.y+g.plot.height)
    expect(callout.x-g.zeroX).toBeCloseTo(32)
    expect(callout.x-g.leader.x2).toBeCloseTo(8)
  }
})

it('clears every spanned neighbouring stack by sixteen pixels', () => {
  for(const kind of ['columns','line'] as const) {
    const g=chartGeometry({...state(100),kind},768,432)
    const callout=g.texts.find(t=>t.role==='callout')!
    for(const mark of g.marks.filter(m=>m.row!==state(100).callout.row)) {
      const figure=g.texts.find(t=>t.row===mark.row&&(t.role==='figure'||t.role==='called'))!
      const left=Math.min(mark.x,figure.x), right=Math.max(mark.x+mark.width,figure.x+figure.width)
      if(right>=callout.x-8&&left<=callout.x+callout.width+8) {
        const stack=mark.cy>g.zeroY?g.zeroY:Math.min(mark.y,figure.y)
        expect(stack-callout.y-callout.height).toBeGreaterThanOrEqual(16-.01)
      }
    }
  }
})
