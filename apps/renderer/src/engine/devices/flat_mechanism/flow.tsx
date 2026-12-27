import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { wrapWords } from '../../../house/metrics'
import { MOTION, progress } from '../../clock'
import { isRegion } from '../../kit/layout'
import type { DeviceProps } from '../types'
import { mechanismState } from './state'
type Point={x:number;y:number}
const distance=(a:Point,b:Point)=>Math.hypot(b.x-a.x,b.y-a.y)
export function trim(points:Point[],t:number):Point[]{
  if(t>=1)return points.slice()
  let left=points.slice(1).reduce((n,b,i)=>n+distance(points[i]!,b),0)*t
  const result=[points[0]!]
  for(let i=1;i<points.length;i++){const a=points[i-1]!,b=points[i]!,d=distance(a,b);if(left<d){result.push({x:a.x+(b.x-a.x)*left/d,y:a.y+(b.y-a.y)*left/d});break}result.push(b);left-=d}
  return result
}
export function flowGeometry(p:DeviceProps){
 const s=mechanismState(p),cells=s.params.flow!.cells
 const tall=p.aspect==='9:16',whole=!isRegion(p.box)&&p.box.left===0&&p.box.top===0&&p.box.width===(tall?1080:1920)&&p.box.height===(tall?1920:1080)
 const area=whole?(tall?{x:60,y:280,w:800,h:770}:{x:96,y:96,w:1728,h:684}):{x:0,y:0,w:p.box.width,h:p.box.height}
 const cols=Math.max(...Object.values(cells).map(c=>c.col))+1,rows=Math.max(...Object.values(cells).map(c=>c.row))+1
 const cw=area.w/cols,ch=(area.h-44)/rows,width=cw*.78,height=ch*.78
 const boxes=s.params.parts.map(b=>({...b,x:area.x+(cells[b.id]!.col+.5)*cw,y:area.y+(cells[b.id]!.row+.5)*ch,width,height}))
 const edge=(a:Point,b:Point)=>{const dx=b.x-a.x,dy=b.y-a.y,k=Math.min(dx?width/2/Math.abs(dx):Infinity,dy?height/2/Math.abs(dy):Infinity);return {x:a.x+dx*k,y:a.y+dy*k}}
 const routes=s.params.links.map(link=>{
  const a=boxes.find(b=>b.id===link.from)!,b=boxes.find(b=>b.id===link.to)!
  const candidates=a.x===b.x||a.y===b.y?[[edge(a,b),edge(b,a)]]:[[{x:a.x+Math.sign(b.x-a.x)*width/2,y:a.y},{x:b.x,y:a.y},{x:b.x,y:b.y-Math.sign(b.y-a.y)*height/2}],[{x:a.x,y:a.y+Math.sign(b.y-a.y)*height/2},{x:a.x,y:b.y},{x:b.x-Math.sign(b.x-a.x)*width/2,y:b.y}]]
  const points=candidates.find(path=>path.slice(1).every((end,i)=>boxes.every(box=>{const start=path[i]!;return end.x===start.x?!(start.x>box.x-width/2&&start.x<box.x+width/2&&Math.max(start.y,end.y)>box.y-height/2&&Math.min(start.y,end.y)<box.y+height/2):!(start.y>box.y-height/2&&start.y<box.y+height/2&&Math.max(start.x,end.x)>box.x-width/2&&Math.min(start.x,end.x)<box.x+width/2)})))
  if(!points)throw new Error('link cannot avoid a box')
  return {...link,points}
 })
 const highlighted=s.parts.find(b=>b.active)?.id
 const lines=routes.flatMap(l=>{const cue=p.events.filter(e=>e.obj===p.object.obj&&e.verb==='connect'&&e.toState===`${l.from}>${l.to}`).sort((a,b)=>a.atFrame-b.atFrame)[0];if(!cue||p.frame<=cue.atFrame)return []
  const ends=[l.from,l.to].map(id=>s.parts.find(b=>b.id===id));if(ends.some(b=>b&&b.out>0))return []
  return [{...l,points:trim(l.points,progress(p.frame-cue.atFrame,10,t=>t)),active:highlighted===l.to,dim:!!highlighted&&highlighted!==l.to}]
 })
 const parts=s.parts.map(b=>{const box=boxes.find(a=>a.id===b.id)!;const labels=wrapWords('archivo600',b.label??'',36,width-24).map(words=>words.join(' '));return {...b,...box,labels,labelSize:36}})
 let token:Point|undefined
 for(const j of s.journeys){const points:Point[]=[];for(let i=1;i<j.path.length;i++){const r=routes.find(l=>l.from===j.path[i-1]&&l.to===j.path[i]);if(r)points.push(...r.points)}if(points.length)token=trim(points,progress(p.frame-j.at,Math.min(18,MOTION.slideFrames),t=>t)).at(-1)}
 return {s,area,boxes,parts,lines,token}
}
const path=(points:Point[])=>points.map((a,i)=>`${i?'L':'M'}${a.x},${a.y}`).join(' ')
export function arrow(points:Point[]){const tip=points.at(-1)!,prev=points.at(-2)!,d=distance(prev,tip)||1,dx=(tip.x-prev.x)/d,dy=(tip.y-prev.y)/d;return [tip,{x:tip.x-12*dx+7*dy,y:tip.y-12*dy-7*dx},{x:tip.x-12*dx-7*dy,y:tip.y-12*dy+7*dx},tip]}
export function FlowDevice(p:DeviceProps){const g=flowGeometry(p),t=p.tokens;if(!g.s.visible)return null
 const gray=`color-mix(in srgb, ${t.cream} 50%, ${t.ink})`
 return <svg width={p.box.width} height={p.box.height} style={{position:'absolute',left:p.box.left,top:p.box.top,overflow:'hidden'}}>
 {g.lines.map(l=><g key={`${l.from}>${l.to}`} data-connect={`${l.from}>${l.to}`} opacity={l.dim?.6:1}><path d={path(l.points)} fill="none" stroke={l.active?t.mint:gray} strokeWidth={5}/><path d={path(arrow(l.points))} fill={l.active?t.mint:gray}/></g>)}
 {g.parts.filter(b=>b.out<1).map(b=><g key={b.id} data-part={b.id} opacity={b.dim?.65:1} transform={`translate(${b.x+b.out*p.box.width} ${b.y}) scale(${Math.max(0,b.arrival)})`}>
 <rect x={-b.width/2} y={-b.height/2} width={b.width} height={b.height} rx={12} fill={b.active?t.mint:gray}/>
 {b.level>0&&<rect x={-b.width/2} y={b.height/2-b.height*b.level} width={b.width} height={b.height*b.level} fill={t.mint}/>}
 {b.image&&<image href={g.s.params.images[b.image]!.src} x={-b.width/2+12} y={-b.height/2+12} width={b.width-24} height={b.height*.3} preserveAspectRatio="xMidYMid meet"/>}
 {b.labels.map((label,i)=><text key={i} textAnchor="middle" y={(i-(b.labels.length-1)/2)*42+12} fontFamily={HOUSE_FONTS.structure} fontSize={36} fill={t.ink}>{label}</text>)}
 {b.number!==undefined&&<text textAnchor="middle" y={b.height/2-16} fontFamily={HOUSE_FONTS.display} fontSize={30} fill={t.ink}>{Math.round(b.number)}{p.object.dataset?.unit}</text>}
 </g>)}
 {g.token&&<circle cx={g.token.x} cy={g.token.y} r={10} fill={t.mint}/>}
 {p.object.dataset&&<text x={g.area.x} y={g.area.y+g.area.h-8} fontSize={28} fontFamily={HOUSE_FONTS.data} fill={t.cream}>{p.object.dataset.producerLabel}</text>}
 </svg>
}
export function drawFlowCanvas(ctx:CanvasRenderingContext2D,p:DeviceProps,images:Readonly<Record<string,CanvasImageSource>>){
 const g=flowGeometry(p),t=p.tokens;if(!g.s.visible)return
 const gray=`color-mix(in srgb, ${t.cream} 50%, ${t.ink})`
 const line=(points:Point[],fill=false)=>{ctx.beginPath();points.forEach((v,i)=>i?ctx.lineTo(v.x,v.y):ctx.moveTo(v.x,v.y));if(fill)ctx.fill();else ctx.stroke()}
 ctx.save();ctx.translate(p.box.left,p.box.top);ctx.beginPath();ctx.rect(0,0,p.box.width,p.box.height);ctx.clip()
 for(const l of g.lines){ctx.globalAlpha=l.dim?.6:1;ctx.strokeStyle=ctx.fillStyle=l.active?t.mint:gray;ctx.lineWidth=5;line(l.points);line(arrow(l.points),true)}
 for(const b of g.parts.filter(b=>b.out<1)){ctx.save();ctx.globalAlpha=b.dim?.65:1;ctx.translate(b.x+b.out*p.box.width,b.y);ctx.scale(Math.max(0,b.arrival),Math.max(0,b.arrival));ctx.fillStyle=b.active?t.mint:gray;ctx.fillRect(-b.width/2,-b.height/2,b.width,b.height);ctx.fillStyle=t.mint;ctx.fillRect(-b.width/2,b.height/2-b.height*b.level,b.width,b.height*b.level)
 const pic=b.image&&g.s.params.images[b.image],img=pic&&images[pic.src];if(pic&&img){const k=Math.min((b.width-24)/pic.pixelWidth,b.height*.3/pic.pixelHeight);ctx.drawImage(img,-pic.pixelWidth*k/2,-b.height/2+12,pic.pixelWidth*k,pic.pixelHeight*k)}
 ctx.fillStyle=t.ink;ctx.textAlign='center';ctx.font=`36px ${HOUSE_FONTS.structure}`;b.labels.forEach((label,i)=>ctx.fillText(label,0,(i-(b.labels.length-1)/2)*42+12));if(b.number!==undefined){ctx.font=`30px ${HOUSE_FONTS.display}`;ctx.fillText(`${Math.round(b.number)}${p.object.dataset?.unit??''}`,0,b.height/2-16)}ctx.restore()}
 ctx.globalAlpha=1;if(g.token){ctx.fillStyle=t.mint;ctx.beginPath();ctx.arc(g.token.x,g.token.y,10,0,Math.PI*2);ctx.fill()}if(p.object.dataset){ctx.fillStyle=t.cream;ctx.font=`28px ${HOUSE_FONTS.data}`;ctx.fillText(p.object.dataset.producerLabel,g.area.x,g.area.y+g.area.h-8)}ctx.restore()
}
