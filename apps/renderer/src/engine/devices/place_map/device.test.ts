import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, it, expect } from 'vitest'
import fixture from './fixture.json'
import { EngineObjectSchema, EngineEventSchema } from '../../props'
import { Device, drawingBox, dotRadius, mapLayout, projection } from './index'
import { mapState } from './state'
const object = EngineObjectSchema.parse(fixture.objects[0])
const events = fixture.events.map(e => EngineEventSchema.parse(e))
const tokens = { ink:'black', inkDeep:'black', inkSoft:'gray', cream:'white', mint:'green', channel:'red' }
describe('place_map', () => {
  it('projects known coordinates in pixels without geographic distortion', () => {
    const p = projection({ west:-180, east:180, south:-90, north:90 }, { left:0, top:0, width:720, height:360 })
    expect(p.point(-90,30)).toEqual({x:180,y:120})
  })
  it('dot area is proportional to the sourced value including zero', () => {
    expect(dotRadius(100,400)**2 / dotRadius(400,400)**2).toBeCloseTo(.25)
    expect(dotRadius(0,400)).toBe(0)
  })
  it('lands add and connection at fixed times and seeks backwards', () => {
    expect(mapState(object,events,18).shown.has('a')).toBe(true)
    expect(mapState(object,events,68).connections).toHaveLength(1)
    expect(mapState(object,events,9).shown.size).toBe(0)
    expect(() => mapState(object,[...events,{id:'bad',obj:'map',verb:'connect',toState:'a>b',atFrame:12}],68)).toThrow('two landed')
  })
  it('refuses unknown coordinates, ids, rows, views and unsourced figures', () => {
    expect(() => mapState({...object,params:{...object.params,places:[{id:'a',label:'A',lon:181,lat:0}]}},events,50)).toThrow('coordinates')
    for (const [verb,toState] of [['add','missing'],['move','missing']] as const) expect(() => mapState(object,[{id:'bad',obj:'map',verb,toState,atFrame:1}],50)).toThrow('unknown')
    const params = {...object.params,places:[{id:'a',label:'A',lon:0,lat:0,row:'missing'}]}
    expect(() => mapState({...object,params},[],0)).toThrow('source')
    expect(() => mapState({...object,params,dataset:{producerLabel:'TEST DATA',unit:'units',denominator:null,rows:[]}},[],0)).toThrow('row')
  })
  it('refuses overlapping labels at rest', () => {
    const params = {...object.params,places:[{id:'a',label:'Identical labels',lon:0,lat:0},{id:'b',label:'Identical labels',lon:0,lat:0}]}
    expect(() => mapLayout({left:0,top:0,width:768,height:432},mapState({...object,params},events,48),'16:9')).toThrow('overlap')
  })
  for (const [width,height] of [[1080,1920],[1920,1080],[800,552],[768,432]]) it(`measures and draws safe picture in ${width}x${height}`, () => {
    const box = {left:0,top:0,width:width!,height:height!}, aspect = height! > width! ? '9:16' : '16:9'
    const s = mapState(object,events,48), l = mapLayout(box,s,aspect)
    expect(l.map.height).toBeGreaterThanOrEqual(l.area.height / 2)
    expect(l.area).toEqual(drawingBox(box))
    for (const p of l.labels) {
      expect(p.left).toBeGreaterThanOrEqual(l.area.left)
      expect(p.left+p.width).toBeLessThanOrEqual(l.area.left+l.area.width)
    }
    const markup = renderToStaticMarkup(React.createElement(Device,{object,events,box,aspect,tokens,frame:48}))
    expect(markup).toContain('Natural Earth 1:110m')
    expect(markup).not.toMatch(/textLength|lengthAdjust|<rect/)
    expect(renderToStaticMarkup(React.createElement(Device,{object,events,box,aspect,tokens,frame:9}))).not.toContain('<circle')
  })
})
