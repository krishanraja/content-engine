/** Idea: HyperFrames chart-story and data-chart, commit 199c12c743425dcdbef7feecef6284c3b3998b9e,
 * Apache-2.0. Independently rebuilt; no upstream code or demo data. */
import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords, type HouseFace } from '../../../house/metrics'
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
  const label = full ? 34 : 28, gap = 12, texts: Text[] = []
  const add = (text: string, x: number, y: number, size: number, face: HouseFace, role: string, row?: string) => {
    const t = {text,x,y,size,face,role,row,width:textWidth(face,text,size),height:size*1.15}; texts.push(t); return t
  }
  let titleSize = full ? 80 : 44
  let lines = wrapWords('anton',s.title,titleSize,area.width)
  while(titleSize>28 && (lines.length>2 || lines.length*titleSize*1.15>area.height*.24)) {
    titleSize-=2; lines=wrapWords('anton',s.title,titleSize,area.width)
  }
  lines.forEach((line,i)=>add(line.join(' '),area.x,area.y+i*titleSize*1.15,titleSize,'anton','title'))
  const unitY=area.y+lines.length*titleSize*1.15+8
  add(s.dataset.unit,area.x,unitY,label,'archivo600','unit')
  const source=add(s.dataset.producerLabel,area.x,area.y+area.height-28*1.15,28,'mono','source')
  const top=unitY+label*1.15+8, bottom=source.y-8
  const selected=s.rows.find(r=>r.label===s.callout.row)!
  const values=s.rows.map(r=>r.value)
  const low=s.kind==='line'?Math.min(...values):Math.min(0,...values)
  const high=s.kind==='line'?Math.max(...values):Math.max(0,...values)
  const span=high-low||1
  const step=area.width/s.rows.length
  const fit=(text:string,size:number,width:number,face:HouseFace='anton')=>Math.min(size,width/textWidth(face,text,1))
  const figureSizes=s.rows.map(r=>fit(String(r.value),r===selected?(full?88:44):(full?56:30),step*.9))
  const callSize=fit(s.callout.text,full?44:30,area.width,'archivo600')
  const maxFigure=Math.max(...figureSizes)*1.15
  const names=Math.max(...s.rows.map(r=>textWidth('archivo600',r.label,label)))
  const numberWidth=Math.max(...s.rows.map((r,i)=>textWidth('anton',String(r.value),figureSizes[i]!)))
  const plot:Rect=s.kind==='bars'
    ?{x:area.x+names+12+numberWidth+12,y:top,width:area.width-names-numberWidth*2-48,height:bottom-top}
    :{x:area.x,y:top+callSize*1.15+maxFigure+36,width:area.width,height:bottom-top-callSize*1.15-maxFigure*2-72-label*1.15}
  // Preserve the quantitative area first. Smaller typography yields to the plot floor.
  if(s.kind!=='bars') {
    const floor=area.height*((lines.length>1||h===432)?.32:.4)
    if(plot.height<floor) { const delta=floor-plot.height; plot.y-=delta; plot.height=floor }
  }
  const y=(v:number)=>plot.y+plot.height*(1-(v-low)/span)
  const x=(v:number)=>plot.x+plot.width*(v-low)/span
  const marks:(Rect & {row:string;cx:number;cy:number})[]=[]
  let leader={x1:0,y1:0,x2:0,y2:0}
  const rowStep=plot.height/(s.rows.length+.6)
  let rowTop=plot.y
  s.rows.forEach((r,i)=>{
    const f=s.fills[i]!, chosen=r===selected, size=figureSizes[i]!
    const rowHeight=rowStep*(chosen?1.6:1)
    const cx=s.kind==='bars'?x(r.value*f):plot.x+step*(i+.5)
    const cy=s.kind==='bars'?rowTop+rowHeight*.3:y(s.kind==='line'?low+(r.value-low)*f:r.value*f)
    const mark=s.kind==='bars'?{x:Math.min(x(0),cx),y:cy-rowHeight*.3,width:Math.abs(cx-x(0)),height:rowHeight*.6}
      :s.kind==='columns'?{x:cx-step*.34,y:Math.min(y(0),cy),width:step*.68,height:Math.abs(cy-y(0))}
      :{x:cx-14*f,y:cy-14*f,width:28*f,height:28*f}
    marks.push({...mark,row:r.label,cx,cy})
    if(s.kind==='bars') {
      const rowSize=Math.min(label,rowStep/1.15)
      add(r.label,area.x,cy-rowSize*.575,rowSize,'archivo600','label',r.label)
      const fs=Math.min(size,rowStep/1.15)
      add(String(r.value),r.value<0?cx-12-textWidth('anton',String(r.value),fs):cx+12,cy-fs*.575,fs,'anton',chosen?'called':'figure',r.label)
      if(chosen) {
        const cs=Math.min(callSize,rowHeight*.4/1.15)
        const t=add(s.callout.text,x(0)+24,mark.y+mark.height+4,cs,'archivo600','callout')
        leader={x1:x(0),y1:t.y+cs*.5,x2:x(0)+24,y2:t.y+cs*.5}
      }
      rowTop+=rowHeight
    } else {
      const ls=fit(r.label,label,step-8,'archivo600')
      add(r.label,cx-textWidth('archivo600',r.label,ls)/2,plot.y+plot.height+maxFigure+24,ls,'archivo600','label',r.label)
      const fy=r.value<0?cy+12+(s.kind==='line'?14:0):cy-12-size*1.15-(s.kind==='line'?14:0)
      const t=add(String(r.value),cx-textWidth('anton',String(r.value),size)/2,fy,size,'anton',chosen?'called':'figure',r.label)
      if(chosen) {
        const tx=Math.max(area.x,Math.min(cx-textWidth('archivo600',s.callout.text,callSize)/2,area.x+area.width-textWidth('archivo600',s.callout.text,callSize)))
        const target=r.value<0?y(0)-12:t.y-12
        const ct=add(s.callout.text,tx,target-24-callSize*1.15,callSize,'archivo600','callout')
        leader={x1:cx,y1:ct.y+ct.height+4,x2:cx,y2:target}
      }
    }
  })
  return {area,texts,marks,leader,plot,zeroX:x(0),zeroY:y(0),low,high}
}
export function Device({object,events,frame,tokens,aspect,box}:DeviceProps) {
  const s=chartState(object,events,frame)
  if(!s.visible) return null
  const g=chartGeometry(s,box.width,box.height)
  const drawing=<svg data-device="data_chart" width={box.width} height={box.height} style={{position:'absolute',left:isRegion(box)?0:box.left,top:isRegion(box)?0:box.top,opacity:s.opacity}}>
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
        stroke={s.kind==='line'&&(t.role==='figure'||t.role==='called')?tokens.ink:undefined} strokeWidth={s.kind==='line'?6:0} paintOrder="stroke" fontFamily={t.face==='anton'?HOUSE_FONTS.display:t.face==='mono'?HOUSE_FONTS.data:HOUSE_FONTS.structure}
        fill={t.role==='callout'||t.role==='called'?tokens.mint:tokens.cream} opacity={t.role==='callout'?s.mark:1}>{t.text}</text>
    })}
    {s.marked&&<g data-callout-row={s.callout.row} data-landed={s.mark===1}><path d={`M${g.leader.x1} ${g.leader.y1}L${g.leader.x2} ${g.leader.y2}`} stroke={tokens.mint} strokeWidth={3} pathLength={1} strokeDasharray={1} strokeDashoffset={1-s.mark}/></g>}
  </svg>
  return isRegion(box)?<RegionFit natural={{width:box.width,height:box.height}} box={box}>{drawing}</RegionFit>:drawing
}
