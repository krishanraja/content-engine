/** Idea: HyperFrames chart-story and data-chart, commit 199c12c743425dcdbef7feecef6284c3b3998b9e,
 * Apache-2.0. Independently rebuilt; no upstream code or demo data. */
import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { fitDisplaySize, textWidth, wrapWords, type HouseFace } from '../../../house/metrics'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { DeviceProps } from '../types'
import { chartState } from './state'

type Rect = { x: number; y: number; width: number; height: number }
type Text = Rect & { text: string; size: number; face: HouseFace; role: string; row?: string | undefined }
export function chartLayout(w: number, h: number, _tall = false): Rect {
  if (w === 1080 && h === 1920) return {x:60,y:280,width:800,height:770}
  if (w === 1920 && h === 1080) return {x:96,y:96,width:1728,height:684}
  return {x:0,y:0,width:w,height:h}
}

/** The measured geometry is shared by drawing and collision tests. Top-aligned text
 * uses a conservative full-em box, including the descender allowance. */
export function chartGeometry(s: ReturnType<typeof chartState>, w: number, h: number) {
  const area = chartLayout(w,h), full = (w === 1080 && h === 1920) || (w === 1920 && h === 1080)
  const label = full ? 34 : 28, figure = full ? 72 : 28, called = full ? 120 : 48
  const gap = 16, texts: Text[] = []
  const add = (text: string, x: number, y: number, size: number, face: HouseFace, role: string, row?: string) => {
    const t = {text,x,y,size,face,role,row,width:textWidth(face,text,size),height:size*1.15}; texts.push(t); return t
  }
  const titleSize = fitDisplaySize(s.title,{maxSizePx:full?96:48,minSizePx:full?72:28,maxWidthPx:area.width,maxHeightPx:full?180:100}).sizePx
  const titleLines = wrapWords('anton',s.title,titleSize,area.width).map(l=>l.join(' '))
  titleLines.forEach((line,i)=>add(line,area.x,area.y+i*titleSize*1.15,titleSize,'anton','title'))
  let top = area.y+titleLines.length*titleSize*1.15+8
  add(s.dataset.unit,area.x,top,full?40:28,'archivo600','unit'); top += (full?46:33)+8
  const selected = s.rows.find(r=>r.label===s.callout.row)!
  const number = add(String(selected.value),area.x,top,called,'anton','called',selected.label)
  const callX = number.x+number.width+64
  const callSize = full?56:28
  const callLines = wrapWords('archivo600',s.callout.text,callSize,area.x+area.width-callX).map(l=>l.join(' '))
  callLines.forEach((line,i)=>add(line,callX,top+i*callSize*1.15,callSize,'archivo600','callout'))
  const leader = {x1:number.x+number.width+16,y1:top+called*.5,x2:callX-16,y2:top+called*.5}
  top += Math.max(number.height,callLines.length*callSize*1.15)+gap
  const source = add(s.dataset.producerLabel,area.x,area.y+area.height-label*1.15,label,'mono','source')
  const bottom = source.y-gap
  const values = s.rows.map(r=>r.value)
  const low = s.kind==='line'?Math.min(...values):Math.min(0,...values)
  const high = s.kind==='line'?Math.max(...values):Math.max(0,...values)
  const span = high-low || 1
  let plot: Rect
  if(s.kind==='bars') {
    const names = Math.max(...s.rows.map(r=>textWidth('archivo600',r.label,label)))
    const nums = Math.max(...s.rows.map(r=>textWidth('anton',String(r.value),figure)))
    plot = {x:area.x+names+nums+gap*2,y:top,width:area.width-names-nums*2-gap*4,height:bottom-top}
  } else plot = {x:area.x,y:top+figure*1.15+gap,width:area.width,height:bottom-top-figure*2.3-gap*3-label*2.3}
  if(plot.width<=0 || plot.height<=0) throw new Error('data_chart text does not fit this box')
  const y = (v:number)=>plot.y+plot.height*(1-(v-low)/span)
  const x = (v:number)=>plot.x+plot.width*(v-low)/span
  const step = (s.kind==='bars'?plot.height:plot.width)/s.rows.length
  const marks: (Rect & {row:string;cx:number;cy:number})[] = []
  s.rows.forEach((r,i)=>{
    const f=s.fills[i]!, cx=s.kind==='bars'?x(r.value*f):plot.x+step*(i+.5)
    const cy=s.kind==='bars'?plot.y+step*(i+.5):y(s.kind==='line'?low+(r.value-low)*f:r.value*f)
    const mark = s.kind==='bars'?{x:Math.min(x(0),cx),y:cy-step*.3,width:Math.abs(cx-x(0)),height:step*.6}
      :s.kind==='columns'?{x:cx-step*.33,y:Math.min(y(0),cy),width:step*.66,height:Math.abs(cy-y(0))}
      :{x:cx-14*f,y:cy-14*f,width:28*f,height:28*f}
    marks.push({...mark,row:r.label,cx,cy})
    if(s.kind==='bars') {
      add(r.label,area.x,cy-label*.575,label,'archivo600','label',r.label)
      if(r.label!==selected.label) {
        const width=textWidth('anton',String(r.value),figure)
        add(String(r.value),r.value<0?cx-gap-width:cx+gap,cy-figure*.575,figure,'anton','figure',r.label)
      }
    } else {
      const lines=wrapWords('archivo600',r.label,label,step-8).map(l=>l.join(' '))
      lines.forEach((line,j)=>add(line,cx-textWidth('archivo600',line,label)/2,bottom-label*2.3+j*label*1.15,label,'archivo600','label',r.label))
      if(r.label!==selected.label && (s.kind!=='line' || (r.value!==low && r.value!==high))) {
        const size=figure, width=textWidth('anton',String(r.value),size)
        add(String(r.value),cx-width/2,r.value<0?cy+gap+(s.kind==='line'?14:0):cy-gap-size*1.15-(s.kind==='line'?14:0),size,'anton','figure',r.label)
      }
    }
  })
  if(s.kind==='line') {
    for(const value of new Set([low,high])) {
      if(value===selected.value) continue
      add(String(value),area.x,value===high?plot.y-figure*1.15-30:plot.y+plot.height+30,figure,'anton','axis')
    }
  }
  return {area,texts,marks,leader,plot,zeroX:x(0),zeroY:y(0),low,high}
}
export function Device({object,events,frame,tokens,aspect,box}:DeviceProps) {
  const s=chartState(object,events,frame)
  if(!s.visible) return null
  const g=chartGeometry(s,box.width,box.height)
  const drawing=<svg data-device="data_chart" width={box.width} height={box.height} style={{position:'absolute',left:isRegion(box)?0:box.left,top:isRegion(box)?0:box.top,opacity:s.opacity}}>
    <rect x={g.area.x} y={g.area.y} width={g.area.width} height={g.area.height} fill={tokens.ink}/>
    <path d={s.kind==='bars'?`M${g.zeroX} ${g.plot.y}v${g.plot.height}`:`M${g.plot.x} ${s.kind==='line'?g.plot.y+g.plot.height:g.zeroY}h${g.plot.width}`} stroke={tokens.cream} strokeWidth={2}/>
    {g.marks.map((m,i)=>{
      const colour=s.selected===m.row&&s.emphasis>0?tokens.mint:tokens.cream
      return <g key={m.row} fill={colour} opacity={s.selected&&s.selected!==m.row?1-s.emphasis*.5:1}>
        {s.kind==='line'?<>
          {i>0&&<path d={`M${g.marks[i-1]!.cx} ${g.marks[i-1]!.cy}L${m.cx} ${m.cy}`} stroke={colour} strokeWidth={10} opacity={s.fills[i]} fill="none"/>}
          <circle data-mark="" cx={m.cx} cy={m.cy} r={14*s.fills[i]!}/>
        </>:<rect data-mark="" x={m.x} y={m.y} width={m.width} height={m.height}/>}
      </g>
    })}
    {g.texts.map((t,i)=>{
      if((t.role==='figure'||t.role==='called')&&s.fills[s.order.indexOf(t.row!)]!==1) return null
      if(t.role==='callout'&&!s.marked) return null
      return <text key={i} data-role={t.role} data-figure={t.role==='figure'||t.role==='called'?t.row:undefined} x={t.x} y={t.y+t.size*.88} fontSize={t.size}
        fontFamily={t.face==='anton'?HOUSE_FONTS.display:t.face==='mono'?HOUSE_FONTS.data:HOUSE_FONTS.structure}
        fill={t.role==='callout'||t.role==='called'?tokens.mint:tokens.cream} opacity={t.role==='callout'?s.mark:1}>{t.text}</text>
    })}
    {s.marked&&<g data-callout-row={s.callout.row} data-landed={s.mark===1}><path d={`M${g.leader.x1} ${g.leader.y1}L${g.leader.x2} ${g.leader.y2}`} stroke={tokens.mint} strokeWidth={3} pathLength={1} strokeDasharray={1} strokeDashoffset={1-s.mark}/></g>}
  </svg>
  return isRegion(box)?<RegionFit natural={{width:box.width,height:box.height}} box={box}>{drawing}</RegionFit>:drawing
}
