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
    const p = projection({ west:-180, east:180, south:-58, north:84 }, { left:0, top:0, width:720, height:284 })
    expect(p.point(-90,30)).toEqual({x:180,y:108})
  })
  it('dot area is proportional to the sourced value including zero', () => {
    expect(dotRadius(100,400)**2 / dotRadius(400,400)**2).toBeCloseTo(.25)
    expect(dotRadius(0,400)).toBe(6)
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
    expect(l.map.height).toBeGreaterThan(0)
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
  it('keeps six sourced places readable in the tall drawing area', () => {
    const places = [
      ['us','New York',-74,41], ['br','Rio',-43,-23], ['uk','London',0,52],
      ['za','Cape Town',18,-34], ['jp','Tokyo',140,36], ['au','Sydney',151,-34],
    ].map(([id,label,lon,lat],i)=>({id:String(id),label:String(label),lon:Number(lon),lat:Number(lat),row:String(i)}))
    const dataObject = {...object, params:{...object.params,places}, dataset:{producerLabel:'TEST DATA',unit:'units',denominator:null,rows:places.map((p,i)=>({label:p.row,value:(i+1)*100}))}}
    const adds = places.map((p,i)=>({id:String(i),obj:object.obj,verb:'add',toState:p.id,atFrame:10+i*10}))
    const state=mapState(dataObject,[events[0]!,...adds],100)
    const layout=mapLayout({left:0,top:0,width:1080,height:1920},state,'9:16')
    expect(layout.labels).toHaveLength(6)
    expect(layout.unit).toBe('units')
    expect(layout.labels.every(p=>!p.figure.includes('units'))).toBe(true)
    expect(Math.max(...layout.marks.map(p=>p.radius))).toBe(34)
    expect(layout.project.point(-180,84).x).toBeCloseTo(layout.map.left)
    expect(layout.project.point(180,-58).y).toBeCloseTo(layout.map.top+layout.map.height)
    for(const [i,a] of layout.labels.entries()) for(const b of layout.labels.slice(i+1)) {
      expect(a.left>=b.left+b.width+8 || b.left>=a.left+a.width+8 || a.top>=b.top+b.height+8 || b.top>=a.top+a.height+8).toBe(true)
    }
    const markup=renderToStaticMarkup(React.createElement(Device,{object:dataObject,events:[events[0]!,...adds,{id:'highlight',obj:object.obj,verb:'highlight',toState:'jp',atFrame:90}],box:{left:0,top:0,width:1080,height:1920},aspect:'9:16',tokens,frame:100}))
    expect(markup).toContain('opacity="0.6"')
    expect(markup).toContain('stroke-width="6"')
    expect(markup).toContain('28%')
  })

})
