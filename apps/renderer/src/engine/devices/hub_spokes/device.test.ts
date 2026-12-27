import { describe, expect, it } from 'vitest'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { EngineEventSchema, EngineObjectSchema } from '../../props'
import { Device, fitLabel, fitNodes, hubLayout } from './index'
import { hubState } from './state'
import { ParamsSchema } from './schema'
import fixture from './fixture.json'
const object = EngineObjectSchema.parse(fixture.objects[0])
const events = fixture.events.map(e => EngineEventSchema.parse(e))
const tokens = { ink: 'black', inkDeep: 'black', inkSoft: 'dimgray', cream: 'ivory', mint: 'aquamarine', channel: 'gray' }
const boxes = [[1080,1920],[1920,1080],[800,552],[768,432]]
describe('hub_spokes', () => {
  it('uses independent cues, including out of array order, and seeks backwards', () => {
    const at = (f: number) => hubState(object, events, f)
    expect(at(9).visible).toBe(false)
    expect(at(29).nodes.every(n => n.land === 0 && n.line === 0)).toBe(true)
    expect(at(36).nodes[1]).toMatchObject({ line: 1, land: 0 })
    expect(at(42).nodes[1]).toMatchObject({ line: 1, land: 1 })
    expect(at(59).nodes[0]!.line).toBe(0)
    expect(at(72).nodes[0]!.land).toBe(1)
    expect(at(95).emphasis).toBe(1)
    expect(at(186).visible).toBe(false)
    expect(hubState(object, [...events].reverse(), 42)).toEqual(at(42))
    at(185)
    expect(at(29).nodes.every(n => n.land === 0)).toBe(true)
  })
  it('refuses unknown and repeated ids, missing sources, and unknown logos', () => {
    expect(() => ParamsSchema.parse({centre:{id:'a',label:'A'},nodes:[{id:'a',label:'B'},{id:'b',label:'C'}]})).toThrow()
    expect(() => ParamsSchema.parse({centre:{id:'a',label:'A'},nodes:[{id:'b',label:'B',logo:'unregistered'},{id:'c',label:'C'}]})).toThrow()
    for (const toState of ['absent', 'two']) {
      expect(() => hubState(object,[...events,{...events[1]!,id:'bad',atFrame:80,toState}],100)).toThrow()
    }
    expect(() => Device({object:{...object,dataset:undefined},events,frame:72,box:{left:0,top:0,width:800,height:552},tokens,aspect:'16:9'})).toThrow('source')
    expect(() => fitLabel('WWWWWWWWWWWWWWWWWWWWWWWW','archivo600',40,100,100)).toThrow('fit')
  })
  for (const [width,height] of boxes) for (const count of [2,5,8]) for (const figures of [false,true]) {
    if (figures && count === 8 && height === 432) continue // too small for eight figures: it may refuse
    it(`keeps one arrangement and size inside its boxes at ${width}x${height}, ${count} nodes${figures ? ' with figures' : ''}`, () => {
      const names = ['Email','Calendar','Customer support','Invoices','Meeting notes','Research','Travel','Hiring']
      const l = hubLayout({left:0,top:0,width:width!,height:height!},count,figures)
      const nodes = fitNodes(names.slice(count === 2 ? 2 : 0, count === 2 ? 4 : count).map((label,i)=>({label,figure:figures?String(i*7+3):'',unit:figures?'hours':'',image:false})),l.nodes,l.small)
      expect(new Set(nodes.map(n=>`${n.label.size} ${n.beside} ${n.number}`)).size).toBe(1)
      nodes.forEach((n,i)=>{
        expect(n.height).toBeLessThanOrEqual(l.nodes[i]!.height-16)
        expect(n.beside && figures ? n.nameWidth+16+n.reading : Math.max(n.nameWidth,n.reading)).toBeLessThanOrEqual(l.nodes[i]!.width-24)
      })
    })
  }
  for (const [width,height] of boxes) for (const count of [2,5,8]) {
    it(`measures nonoverlapping boxes and edge joins at ${width}x${height}, ${count} nodes`, () => {
      const box = {left:0,top:0,width:width!,height:height!}
      const l = hubLayout(box,count)
      const all = [l.centre,...l.nodes]
      for (const b of all) {
        expect(b.left).toBeGreaterThanOrEqual(0)
        expect(b.top).toBeGreaterThanOrEqual(0)
        expect(b.left+b.width).toBeLessThanOrEqual(l.area.width)
        expect(b.top+b.height).toBeLessThanOrEqual(l.area.height)
        for (const other of all.filter(o => o !== b)) expect(b.left+b.width <= other.left || other.left+other.width <= b.left || b.top+b.height <= other.top || other.top+other.height <= b.top).toBe(true)
      }
      const extent = Math.max(...all.map(b=>b.top+b.height))-Math.min(...all.map(b=>b.top))
      expect(extent/l.area.height).toBeGreaterThanOrEqual(count===2 ? .3 : .5)
      const edge = (p:number[],b:typeof box) => ((p[0]===b.left || p[0]===b.left+b.width) && p[1]!>=b.top && p[1]!<=b.top+b.height) || ((p[1]===b.top || p[1]===b.top+b.height) && p[0]!>=b.left && p[0]!<=b.left+b.width)
      l.paths.forEach((p,i)=>{expect(edge(p[0]!,l.centre)).toBe(true);expect(edge(p.at(-1)!,l.nodes[i]!)).toBe(true)})
      for (const label of ['TEST','Sixteen letters!']) for (const b of l.nodes) expect(fitLabel(label,'archivo600',l.small?28:40,b.width-32,b.height-24).lines.length).toBeLessThanOrEqual(2)
      const obj = {...object,dataset:undefined,params:{centre:{id:'centre',label:'TEST'},nodes:Array.from({length:count},(_,i)=>({id:`n${i}`,label:'TEST'}))}}
      const cues = [events[0]!,...Array.from({length:count},(_,i)=>({...events[1]!,id:`cue${i}`,toState:`n${i}`,atFrame:30+i*15}))]
      const html=renderToStaticMarkup(React.createElement(Device,{object:obj,events:cues,box,tokens,aspect:height!>width!?'9:16':'16:9',frame:170}))
      expect(html).not.toMatch(/textLength|lengthAdjust/)
      expect((html.match(/data-node=/g)||[]).length).toBe(count+1)
    })
  }
})
