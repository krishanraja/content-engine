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
  let calledSize = full ? 88 : 44, callSize = full ? 44 : 30
  const selected=s.rows.find(r=>r.label===s.callout.row)!
  const values=s.rows.map(r=>r.value)
  const low=s.kind==='line'?Math.min(...values):Math.min(0,...values)
  const high=s.kind==='line'?Math.max(...values):Math.max(0,...values)
  const span=high-low||1
  const step=area.width/s.rows.length
  const fit=(text:string,size:number,width:number,face:HouseFace='anton')=>Math.min(size,width/textWidth(face,text,1))
  let plot:Rect={...area}, leader={x1:0,y1:0,x2:0,y2:0}
  let marks:(Rect & {row:string;cx:number;cy:number})[]=[]
  let zeroX=0, zeroY=0
  // Rebuild measured stacks for each candidate height; the header never moves upward.
  const build=()=>{
    texts.length=0; marks=[]
    let lines=wrapWords('anton',s.title,titleSize,area.width)
    while(titleSize>28 && lines.length>2) {titleSize-=2; lines=wrapWords('anton',s.title,titleSize,area.width)}
    lines.forEach((line,i)=>add(line.join(' '),area.x,area.y+i*titleSize*1.15,titleSize,'anton','title'))
    const unit=add(s.dataset.unit,area.x,area.y+lines.length*titleSize*1.15+8,label,'archivo600','unit')
    const source=add(s.dataset.producerLabel,area.x,area.y+area.height-28*1.15,28,'mono','source')
    const top=unit.y+unit.height+8
    const sizes=s.rows.map(r=>fit(String(r.value),r===selected?calledSize:(full?56:30),step-8))
    const cs=fit(s.callout.text,callSize,area.width,'archivo600')
    const cw=textWidth('archivo600',s.callout.text,cs)
    if(s.kind==='bars') {
      const names=Math.max(...s.rows.map(r=>textWidth('archivo600',r.label,label)))
      const num=Math.max(...s.rows.map((r,i)=>textWidth('anton',String(r.value),sizes[i]!)))
      plot={x:area.x+names+12+num+12,y:unit.y+unit.height+16,width:area.width-names-num*2-48,height:source.y-12-(unit.y+unit.height+16)}
      const x=(v:number)=>plot.x+plot.width*(v-low)/span
      zeroX=x(0); zeroY=plot.y+plot.height
      // Ordinary rows reserve 40% for spacing; the called row adds only its annotation.
      const rh=(plot.height-8-cs*1.15)/(s.rows.length-.2)
      const rowGap=rh*.4
      let rowTop=plot.y
      s.rows.forEach((r,i)=>{
        const chosen=r===selected, cx=x(r.value*s.fills[i]!)
        const barHeight=rh*(chosen?.8:.6), cy=rowTop+barHeight/2
        const mark={x:Math.min(zeroX,cx),y:rowTop,width:Math.abs(cx-zeroX),height:barHeight,row:r.label,cx,cy}
        marks.push(mark)
        const fs=Math.min(sizes[i]!,barHeight/1.15), ls=Math.min(label,barHeight/1.15)
        add(r.label,area.x,cy-ls*.575,ls,'archivo600','label',r.label)
        add(String(r.value),r.value<0?cx-12-textWidth('anton',String(r.value),fs):cx+12,cy-fs*.575,fs,'anton',chosen?'called':'figure',r.label)
        rowTop+=barHeight
        if(chosen) {
          const ct=add(s.callout.text,Math.min(zeroX+32,area.x+area.width-cw),rowTop+8,cs,'archivo600','callout')
          leader={x1:zeroX,y1:ct.y+ct.height/2,x2:ct.x-8,y2:ct.y+ct.height/2}
          rowTop=ct.y+ct.height
        }
        rowTop+=rowGap
      })
      return {top,lines:lines.length}
    }
    const labels=s.rows.map((r,i)=>{
      const ls=fit(r.label,label,step-8,'archivo600'), cx=area.x+step*(i+.5)
      return add(r.label,cx-textWidth('archivo600',r.label,ls)/2,source.y-8-ls*1.15,ls,'archivo600','label',r.label)
    })
    const labelTop=Math.min(...labels.map(t=>t.y))
    const negativeSpace=low<0?24+Math.max(...s.rows.map((r,i)=>r.value<0?sizes[i]!*1.15+(s.kind==='line'?14:0):0)):12
    const bottom=labelTop-negativeSpace
    const cx=area.x+step*(s.rows.indexOf(selected)+.5)
    const tx=Math.max(area.x,Math.min(cx-cw/2,area.x+area.width-cw))
    const solve=(height:number)=>{
      const inset=s.kind==='line'?14:0
      const y=(v:number)=>bottom-inset-Math.max(0,height-2*inset)*(v-low)/span
      const stacks=s.rows.map((r,i)=>r.value<0?y(0):y(r.value)-12-sizes[i]!*1.15-(s.kind==='line'?14:0))
      const own=stacks[s.rows.indexOf(selected)]!
      let foot=own-12-24
      s.rows.forEach((r,i)=>{
        const center=area.x+step*(i+.5), half=Math.max(textWidth('anton',String(r.value),sizes[i]!)/2,s.kind==='columns'?step*.34:14)
        if(center+half>=tx-8 && center-half<=tx+cw+8) foot=Math.min(foot,stacks[i]!-16)
      })
      return {y,stacks,foot,valid:Math.min(...stacks,foot-cs*1.15)>=top}
    }
    let height=Math.max(0,bottom-top), result=solve(height)
    while(height>0&&!result.valid) {height=Math.max(0,height-2);result=solve(height)}
    plot={x:area.x,y:bottom-height,width:area.width,height}
    zeroX=area.x;zeroY=result.y(0)
    s.rows.forEach((r,i)=>{
      const center=area.x+step*(i+.5), f=s.fills[i]!, size=sizes[i]!
      const cy=result.y(s.kind==='line'?low+(r.value-low)*f:r.value*f)
      const mark=s.kind==='columns'?{x:center-step*.34,y:Math.min(zeroY,cy),width:step*.68,height:Math.abs(cy-zeroY)}:{x:center-14*f,y:cy-14*f,width:28*f,height:28*f}
      marks.push({...mark,row:r.label,cx:center,cy})
      const fy=r.value<0?cy+12+(s.kind==='line'?14:0):cy-12-size*1.15-(s.kind==='line'?14:0)
      add(String(r.value),center-textWidth('anton',String(r.value),size)/2,fy,size,'anton',r===selected?'called':'figure',r.label)
    })
    const ct=add(s.callout.text,tx,result.foot-cs*1.15,cs,'archivo600','callout')
    leader={x1:cx,y1:ct.y+ct.height,x2:cx,y2:result.stacks[s.rows.indexOf(selected)]!-12}
    return {top,lines:lines.length}
  }
  let header=build()
  if(s.kind!=='bars') {
    const floor=()=>area.height*(h===432?(low<0?.20:.28):header.lines===1?.36:.30)
    for(const role of ['called','callout','title']) {
      while(plot.height<floor() && (role==='called'?calledSize:role==='callout'?callSize:titleSize)>28) {
        if(role==='called') calledSize-=2
        else if(role==='callout') callSize-=2
        else titleSize-=2
        header=build()
      }
    }
  }

  return {area,texts,marks,leader,plot,zeroX,zeroY,low,high}
}
export function Device({object,events,frame,tokens,aspect,box}:DeviceProps) {
  const s=chartState(object,events,frame)
  if(!s.visible) return null
  const g=chartGeometry(s,box.width,box.height)
  const drawing=<svg data-device="data_chart" width={box.width} height={box.height} style={{position:'absolute',left:isRegion(box)?0:box.left,top:isRegion(box)?0:box.top,opacity:s.opacity}}>
    <path d={s.kind==='bars'?`M${g.zeroX} ${g.plot.y}v${g.plot.height}`:`M${g.plot.x} ${s.kind==='line'?g.plot.y+g.plot.height:g.zeroY}h${g.plot.width}`} stroke={tokens.cream} strokeWidth={2}/>
    {s.kind==='line'&&g.marks.slice(1).map((m,i)=><path key={`segment-${i}`} d={`M${g.marks[i]!.cx} ${g.marks[i]!.cy}L${m.cx} ${m.cy}`} stroke={tokens.cream} strokeWidth={10} opacity={s.fills[i+1]} fill="none"/>)}
    {g.marks.map((m,i)=>{
      const strength=s.selected&&s.selected!==m.row?1-s.emphasis*.5:1
      const grey=`color-mix(in srgb, ${tokens.cream} ${50*strength}%, ${tokens.ink})`
      const colour=s.selected===m.row&&s.emphasis>0?tokens.mint:s.kind==='line'?grey:tokens.cream
      return <g key={m.row} fill={colour} opacity={s.kind==='line'?1:strength}>
        {s.kind==='line'?<>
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
