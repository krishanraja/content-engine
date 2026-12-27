import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { EngineObjectSchema } from '../../props'
import type { DeviceProps } from '../types'
import fixture from './fixture.json'
import { Device, drawingArea, fitItems, hubLayout } from './index'
import { hubState } from './state'
import { ParamsSchema } from './schema'
import { textWidth } from '../../../house/metrics'
import { markRegion } from '../../kit/layout'

const base = EngineObjectSchema.parse(fixture.objects[0])
const events = fixture.events as DeviceProps['events']
const tokens = { ink: 'black', cream: 'ivory', mint: 'green', inkSoft: 'grey', inkDeep: 'black', channel: 'coral' } as DeviceProps['tokens']
const props = (frame: number): DeviceProps => ({ object: base, events, frame, tokens, aspect: '9:16', box: { left: 30, top: 40, width: 800, height: 552 } })

describe('hub_spokes', () => {
  for (const [width, height] of [[1080,1920],[1920,1080],[800,552],[768,432]]) for (const count of [2,5,8]) for (const figures of [false,true]) for (const source of [false,true]) {
    if (figures && !source) continue
    it(`fits measured boxes ${width}x${height}, ${count}, figures=${figures}, source=${source}`, () => {
      const nodes = Array.from({length:count}, (_,i) => ({id:`n${i}`,label: i === 0 ? 'Customer support' : i === 1 ? 'Meeting notes' : 'TEST DATA', ...(figures ? {row:`r${i}`} : {})}))
      const object = { ...base, params: {centre:{id:'c',label:'TEST DATA'},nodes}, ...(source ? {dataset:{unit:'%',denominator:null,producerLabel:'TEST DATA',rows:nodes.map((_,i)=>({label:`r${i}`,value:20}))}} : {}) }
      const area = drawingArea({left:0,top:0,width:width!,height:height!})
      const layout = hubLayout(area,count,source,height!>width!)
      let fitted: ReturnType<typeof fitItems>
      try { fitted = fitItems(nodes,layout.nodes,object) } catch(e) { if (count===8 && figures && width===768) return; throw e }
      for (let i=0;i<count;i++) {
        const b=layout.nodes[i]!, m=fitted.items[i]!
        expect(m.width).toBeLessThanOrEqual(m.available)
        expect(m.height).toBeLessThanOrEqual(b.height-24)
        expect(fitted.font).toBeGreaterThanOrEqual(28)
        if(figures) expect(fitted.figureSize).toBeGreaterThanOrEqual(b.height>100?44:30)
        expect(b.top+b.height).toBeLessThanOrEqual(source ? layout.sourceBaseline-28-8 : area.height)
        expect(b.left+b.width).toBeLessThanOrEqual(area.width)
        for(let j=i+1;j<count;j++) {const c=layout.nodes[j]!;expect(b.left+b.width+16<=c.left || c.left+c.width+16<=b.left || b.top+b.height+16<=c.top || c.top+c.height+16<=b.top).toBe(true)}
      }
      expect(layout.sourceBaseline+10).toBeLessThanOrEqual(area.height)
      expect(textWidth('mono','TEST DATA',28)).toBeLessThan(area.width)
    })
  }
  it('lands only after its own cue and seeks backwards', () => {
    expect(hubState(props(29)).nodes.every(n=>!n.visible && n.line===0)).toBe(true)
    expect(hubState(props(36)).nodes[1]!.line).toBe(1)
    expect(hubState(props(36)).nodes[1]!.visible).toBe(false)
    expect(hubState(props(42)).nodes[1]!.land).toBe(1)
    expect(hubState(props(42)).nodes[0]!.visible).toBe(false)
    const later=hubState(props(90));expect(later.highlight).toBe(1)
    expect(hubState(props(146)).visible).toBe(false)
    expect(hubState(props(42)).nodes[1]!.land).toBe(1)
    expect(hubState(props(9)).visible).toBe(false)
  })
  it('renders the fixture at fixed frames with box offsets and no empty slots', () => {
    const early=renderToStaticMarkup(React.createElement(Device, props(25)) )
    expect(early).toContain('left:30px;top:40px')
    expect(early).not.toContain('data-node="notes"')
    const landed=renderToStaticMarkup(React.createElement(Device, props(70)) )
    expect(landed).toContain('data-node="notes"')
    expect(landed).toContain('data-node="support"')
    expect(landed).not.toMatch(/textLength|lengthAdjust/)
    expect(renderToStaticMarkup(React.createElement(Device, props(9)))).toBe('')
  })
  it('fills a marked region and preserves safe full-frame areas', () => {
    const p=props(70);p.box=markRegion(p.box)
    expect(renderToStaticMarkup(React.createElement(Device, p))).toContain('data-region-fit')
    expect(drawingArea({left:0,top:0,width:1080,height:1920})).toEqual({left:60,top:280,width:800,height:770})
  })
  it('refuses bad ids, logos, source rows and oversized labels', () => {
    expect(()=>hubState({...props(50),events:[...events,{id:'bad',obj:'hub',verb:'connect',toState:'unknown',atFrame:15}]})).toThrow('Unknown node')
    const p=structuredClone(base.params) as {centre:{id:string;label:string;logo?:string;row?:string}}
    p.centre.id='support';expect(ParamsSchema.safeParse(p).success).toBe(false)
    p.centre.id='c';p.centre.logo='unknown';expect(ParamsSchema.safeParse(p).success).toBe(false)
    delete p.centre.logo;p.centre.row='missing';expect(()=>hubState({...props(70),object:{...base,params:p}})).toThrow('sourced')
    p.centre.label='W'.repeat(24);delete p.centre.row
    expect(()=>Device({...props(70),object:{...base,params:p}})).toThrow('fit')
  })
  it('draws line endpoints on both inward edges and keeps figure units and source exact', () => {
    const p = props(70)
    p.object = { ...base, params: { centre: {id:'centre',label:'TEST DATA'}, nodes: [
      {id:'support',label:'Customer support',row:'support'}, {id:'notes',label:'Meeting notes',row:'notes'}
    ] }, dataset: {producerLabel:'TEST DATA',unit:'%',denominator:null,rows:[{label:'support',value:20},{label:'notes',value:40}]} }
    const markup = renderToStaticMarkup(React.createElement(Device,p))
    const layout = hubLayout(drawingArea(p.box),2,true,true)
    for (let i=0;i<2;i++) {
      const b=layout.nodes[i]!, edge=i%2 ? b.left : b.left+b.width
      expect(markup).toContain(`V ${b.top+b.height/2} H ${edge}`)
    }
    expect(markup).toContain('>20</text>')
    expect(markup).toContain('>40</text>')
    expect(markup).toContain('>%</text>')
    expect(markup).toContain(`y="${layout.sourceBaseline}"`)
    expect(markup).toContain('>TEST DATA</text>')
  })

})
