import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, it, expect } from 'vitest'
import { EngineObjectSchema, EngineEventSchema } from '../../props'
import type { DeviceProps } from '../types'
import { Device, geometry, mechanismState } from './index'
import { ParamsSchema } from './schema'
import fixture from './fixture.json'
const baselineFixture=JSON.stringify(fixture)
const tokens={ink:'black',inkDeep:'black',inkSoft:'gray',cream:'ivory',mint:'aqua',channel:'coral'}
const props=(frame:number,aspect:DeviceProps['aspect']='9:16'):DeviceProps=>({object:EngineObjectSchema.parse(fixture.objects[0]),events:fixture.events.map(e=>EngineEventSchema.parse(e)),frame,aspect,tokens,box:{left:0,top:0,width:aspect==='9:16'?1080:1920,height:aspect==='9:16'?1920:1080}})
const still=(p:DeviceProps)=>renderToStaticMarkup(React.createElement(Device,p))
describe('flat_mechanism',()=>{
 it('enters empty and adds exactly three evidence-bearing parts on cue',()=>{expect(still(props(0))).toBe('');expect(mechanismState(props(8)).parts).toHaveLength(0);const html=still(props(36));expect([...html.matchAll(/data-part=/g)]).toHaveLength(3);for(const id of ['source','compute','store'])expect(html).toContain(`href="${id}.png"`)})
 it('springs within six percent and settles within ten frames',()=>{for(let f=10;f<=20;f++)expect(mechanismState(props(f)).parts[0]!.arrival).toBeLessThanOrEqual(1.060001);expect(mechanismState(props(20)).parts[0]!.arrival).toBe(1)})
 it('moves along links to the named part and never jumps',()=>{const g=geometry(props(58));expect(g.token!.x).toBeCloseTo(g.parts[2]!.x);expect(g.token!.y).toBeCloseTo(g.parts[2]!.y);let last=geometry(props(40)).token!;for(let f=41;f<=58;f++){const next=geometry(props(f)).token!;expect(Math.hypot(next.x-last.x,next.y-last.y)).toBeLessThan(70);last=next}})
 it('uses labels without stand-in icons',()=>{const p=props(36);delete (p.object.params.parts as {image?:string}[])[0]!.image;const html=still(p);expect(html).toContain('Source</text>');expect(html).not.toContain('source.png');expect(html).not.toContain('<path')})
 it('fills, highlights, counts dataset figures and exits in reverse',()=>{expect(mechanismState(props(78)).parts[1]!.level).toBe(.7);const s=mechanismState(props(110));expect(s.parts[1]!.active).toBe(true);expect(s.parts[0]!.dim).toBe(true);expect(s.parts[2]!.number).toBe(42);expect(still(props(110))).toContain('House test evidence');const out=mechanismState(props(122)).parts;expect(out[2]!.out).toBeGreaterThan(out[0]!.out);expect(still(props(132))).toBe('')})
 it('renders deterministic token-colour SVG stills in both aspects and drifts between events',()=>{for(const aspect of fixture.aspects as DeviceProps['aspect'][])for(const f of fixture.stills){const p=props(f,aspect),html=still(p);expect(html).toBe(still(p));for(const m of html.matchAll(/(?:fill|stroke)="([^"]+)"/g))expect(Object.values(tokens)).toContain(m[1])}expect(still(props(110))).not.toBe(still(props(116)))})
 it('makes the count prominent and safe, with contrasting links and a visible token',()=>{
   for(const aspect of fixture.aspects as DeviceProps['aspect'][]){
     const p=props(110,aspect),g=geometry(p),part=g.parts.find(b=>b.number!==undefined)!,html=still(p)
     const count=html.match(/<text data-count="true"[^>]+>/)![0]
     expect(Number(count.match(/font-size="([^"]+)"/)![1])).toBeGreaterThanOrEqual(part.height/3)
     if(aspect==='9:16'){
       expect(part.y-part.height*.12).toBeLessThan(1090)
       expect(part.x+part.width*.01).toBeGreaterThanOrEqual(60)
       expect(part.x+part.width*.43).toBeLessThanOrEqual(860)
     }
     expect(html).toContain(`stroke="${tokens.cream}" stroke-width="4"`)
     expect(html).not.toContain(`stroke="${tokens.inkSoft}"`)
     expect(html).toContain('r="28"')
     expect(tokens.mint).not.toBe(tokens.ink)
   }
 })
 it('rejects missing images and bad link endpoints',()=>{expect(ParamsSchema.safeParse({parts:[{id:'a',image:'missing'}]}).success).toBe(false);expect(ParamsSchema.safeParse({parts:[{id:'a'}],links:[{from:'a',to:'b'}]}).success).toBe(false)})
})

import { flowGeometry, arrow } from './flow'
import { markRegion } from '../../kit/layout'
import { setMotionProfile } from '../../clock'
import { MOTION_PROFILES } from '../../kit/motionProfiles'
const flowProps=(frame:number,aspect:DeviceProps['aspect']='9:16')=>{
 const p=props(frame,aspect)
 p.object.params={parts:[{id:'a',label:'TEST DATA'},{id:'b',label:'Branch'},{id:'c',label:'Branch'},{id:'d',label:'Join'}],links:[{from:'a',to:'b'},{from:'a',to:'c'},{from:'b',to:'d'},{from:'c',to:'d'}],flow:{cells:{a:{col:0,row:0},b:{col:1,row:0},c:{col:0,row:1},d:{col:1,row:1}}}}
 p.object.dataset={unit:'',denominator:null,producerLabel:'TEST DATA',rows:[{label:'d',value:40}]}
 p.events=[['enter','frame',0],['add','a',1],['add','b',10],['add','c',12],['add','d',20],['connect','a>b',15],['connect','a>c',26],['connect','b>d',37],['connect','c>d',48],['move','d',60],['count_to','d',80],['highlight','d',100],['exit','gone',120]].map(([verb,toState,atFrame],i)=>EngineEventSchema.parse({id:`flow-${i}`,obj:p.object.obj,verb,toState,atFrame}))
 return p
}
describe('flat_mechanism flow',()=>{
 for(const aspect of ['9:16','16:9'] as const){
 it(`${aspect}: draws a branch and join in order with an edge landing at cue + 10`,()=>{
  expect(flowGeometry(flowProps(14,aspect)).lines).toHaveLength(0)
  expect(flowGeometry(flowProps(15,aspect)).lines).toHaveLength(0)
  for(const [cue,count] of [[15,1],[26,2],[37,3],[48,4]]){
   const g=flowGeometry(flowProps(cue!+10,aspect));expect(g.lines).toHaveLength(count!)
   const l=g.lines.at(-1)!,box=g.boxes.find(b=>b.id===l.to)!,tip=l.points.at(-1)!
   expect(Math.abs(Math.abs(tip.x-box.x)-box.width/2)<1e-8||Math.abs(Math.abs(tip.y-box.y)-box.height/2)<1e-8).toBe(true)
   expect(arrow(l.points)[0]).toEqual(tip)
  }
  const before=still(flowProps(24,aspect));still(flowProps(110,aspect));expect(still(flowProps(24,aspect))).toBe(before)
  expect(flowGeometry(flowProps(14,aspect)).lines).toHaveLength(0)
 })
 it(`${aspect}: moves only along completed arrows, highlights incoming lines, and exits`,()=>{
  const early=flowProps(20,aspect);early.events=[...early.events,EngineEventSchema.parse({id:'early',obj:early.object.obj,verb:'move',toState:'d',atFrame:19})];expect(flowGeometry(early).token).toBeUndefined()
  expect(flowGeometry(flowProps(78,aspect)).token).toEqual(flowGeometry(flowProps(78,aspect)).lines.find(l=>l.from==='b'&&l.to==='d')!.points.at(-1))
  const g=flowGeometry(flowProps(110,aspect));expect(g.lines.filter(l=>l.active)).toHaveLength(2);expect(g.lines.filter(l=>l.dim)).toHaveLength(2)
  expect(g.parts.find(b=>b.id==='d')!.number).toBe(40);expect(still(flowProps(110,aspect))).toContain('TEST DATA')
  expect(flowGeometry(flowProps(121,aspect)).lines.length).toBeLessThan(4)
 })
 }
 it('keeps connect at ten frames with a motion style',()=>{setMotionProfile(MOTION_PROFILES['data-story']);try{expect(flowGeometry(flowProps(24)).lines[0]!.points.at(-1)).not.toEqual(flowGeometry(flowProps(25)).lines[0]!.points.at(-1));expect(flowGeometry(flowProps(26)).lines[0]!.points).toEqual(flowGeometry(flowProps(25)).lines[0]!.points)}finally{setMotionProfile(undefined)}})
 it('refuses connect without flow, unknown pairs, late boxes, duplicate cells and blocked links',()=>{
  const no=props(20);no.events=[...no.events,EngineEventSchema.parse({id:'bad',obj:no.object.obj,verb:'connect',toState:'source>compute',atFrame:15})];expect(()=>still(no)).toThrow('connect requires flow')
  const pair=flowProps(60);pair.events.find(e=>e.verb==='connect')!.toState='a>d';expect(()=>still(pair)).toThrow('not in links')
  const late=flowProps(60);late.events.find(e=>e.verb==='add'&&e.toState==='b')!.atFrame=26;expect(()=>still(late)).toThrow('not there in time')
  const duplicate=flowProps(60);(duplicate.object.params.flow as {cells:Record<string,{col:number;row:number}>}).cells.b={col:0,row:0};expect(()=>still(duplicate)).toThrow('two parts in one cell')
  const blocked=flowProps(60);blocked.object.params={parts:[{id:'a'},{id:'b'},{id:'c'}],links:[{from:'a',to:'c'}],flow:{cells:{a:{col:0,row:0},b:{col:1,row:0},c:{col:2,row:0}}}};blocked.events=blocked.events.filter(e=>e.verb!=='connect');expect(()=>still(blocked)).toThrow('link cannot avoid a box')
 })
 it('fills marked regions and keeps settled boxes inside the drawing area in all four test boxes',()=>{
  for(const [width,height] of [[1080,1920],[1920,1080],[800,552],[768,432]]){
   const p=flowProps(110,width===1080?'9:16':'16:9');p.box={left:0,top:0,width:width!,height:height!};const g=flowGeometry(p)
   for(const b of g.parts){expect(b.x-b.width/2).toBeGreaterThanOrEqual(g.area.x);expect(b.x+b.width/2).toBeLessThanOrEqual(g.area.x+g.area.w);expect(b.y-b.height/2).toBeGreaterThanOrEqual(g.area.y);expect(b.y+b.height/2).toBeLessThanOrEqual(g.area.y+g.area.h-44);expect(b.labelSize).toBeGreaterThanOrEqual(36)}
   const top=Math.min(...g.boxes.map(b=>b.y-b.height/2)),bottom=Math.max(...g.boxes.map(b=>b.y+b.height/2));expect(bottom-top).toBeGreaterThan(g.area.h/2)
   const html=still(p);expect(html).not.toContain('textLength');expect(html).not.toContain('lengthAdjust');expect(html).toContain('stroke-width="5"');expect(html).toContain('opacity="0.65"')
   p.box=markRegion(p.box);expect(flowGeometry(p).area).toEqual({x:0,y:0,w:width,h:height})
  }
 })
})
it('routes a diagonal link with one bend and keeps all its segments clear of box interiors',()=>{
 const p=flowProps(40);p.object.params={parts:[{id:'a',label:'TEST DATA'},{id:'b',label:'Test result'}],links:[{from:'a',to:'b'}],flow:{cells:{a:{col:0,row:0},b:{col:1,row:1}}}};p.events=p.events.filter(e=>['enter','add'].includes(e.verb)&&e.toState!=='c'&&e.toState!=='d'||e.verb==='connect'&&e.toState==='a>b')
 const g=flowGeometry(p),points=g.lines[0]!.points;expect(points).toHaveLength(3)
 for(let i=1;i<points.length;i++){const a=points[i-1]!,b=points[i]!;expect(a.x===b.x||a.y===b.y).toBe(true);for(const box of g.boxes){const mid={x:(a.x+b.x)/2,y:(a.y+b.y)/2};expect(Math.abs(mid.x-box.x)<box.width/2&&Math.abs(mid.y-box.y)<box.height/2).toBe(false)}}
})

import { createHash } from 'node:crypto'
it('preserves the rounded data-story baseline without flow',()=>{
 setMotionProfile(MOTION_PROFILES['data-story'])
 try {for(const aspect of ['9:16','16:9'] as const){
 const last=Math.max(props(0).object.toFrame,...props(0).events.map(e=>e.atFrame))+12
 const frames=Array.from({length:last+1},(_,frame)=>{const original=JSON.parse(baselineFixture);const p=props(frame,aspect);p.object=EngineObjectSchema.parse(original.objects[0]);p.events=original.events.map((e:unknown)=>EngineEventSchema.parse(e));return still(p)}).map(html=>html.replace(/-?\d+\.\d+(?:e-?\d+)?/g,n=>{const r=Math.round(Number(n)*1000)/1000;return String(Object.is(r,-0)?0:r)}))
 expect(createHash('sha256').update(frames.join('\n')).digest('hex')).toBe(aspect==='9:16'?'fd5fb961386780d9fbee1b11e0f7abc79aa8c7afa315cbdd6ee5adf12b4239f6':'dc49d938b0523826ce2f4e596422ec3b52cc1d5c7cd059791f09ac66ed5a081f')
 }}finally{setMotionProfile(undefined)}
})

it('routes six TEST DATA boxes with a branch and join in all four boxes',()=>{
 for(const [width,height] of [[1080,1920],[1920,1080],[800,552],[768,432]]){
 const p=flowProps(110,width===1080?'9:16':'16:9');p.box={left:0,top:0,width:width!,height:height!}
 const ids=['a','b','c','d','e','f'],links=[['a','b'],['a','c'],['b','d'],['c','e'],['d','f'],['e','f']]
 p.object.params={parts:ids.map(id=>({id,label:'TEST DATA'})),links:links.map(([from,to])=>({from,to})),flow:{cells:{a:{col:0,row:0},b:{col:1,row:0},c:{col:0,row:1},d:{col:2,row:0},e:{col:1,row:1},f:{col:2,row:1}}}}
 p.events=[EngineEventSchema.parse({id:'enter',obj:p.object.obj,verb:'enter',toState:'frame',atFrame:0}),...ids.map((id,i)=>EngineEventSchema.parse({id:'add'+i,obj:p.object.obj,verb:'add',toState:id,atFrame:1})),...links.map(([from,to],i)=>EngineEventSchema.parse({id:'connect'+i,obj:p.object.obj,verb:'connect',toState:from+'>'+to,atFrame:15+i*11}))]
 const g=flowGeometry(p);expect(g.lines).toHaveLength(6)
 for(const b of g.parts){expect(b.height).toBeLessThanOrEqual(220);expect(b.labelSize).toBeGreaterThanOrEqual(28);expect(b.labels.length).toBeLessThanOrEqual(2);expect(b.blockHeight).toBeLessThanOrEqual(b.height-24)}
 for(const a of g.lines)for(const b of g.lines){if(a===b||a.from===b.from||a.to===b.to)continue
 for(let i=1;i<a.points.length;i++)for(let j=1;j<b.points.length;j++){
 const u=a.points[i-1]!,v=a.points[i]!,x=b.points[j-1]!,y=b.points[j]!
 expect(Math.max(Math.min(u.x,v.x),Math.min(x.x,y.x))<=Math.min(Math.max(u.x,v.x),Math.max(x.x,y.x))&&Math.max(Math.min(u.y,v.y),Math.min(x.y,y.y))<=Math.min(Math.max(u.y,v.y),Math.max(x.y,y.y))).toBe(false)
 }}
 }
})
