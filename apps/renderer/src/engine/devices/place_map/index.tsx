/** Idea: HyperFrames world-map and us-map-flow, commit 199c12c743425dcdbef7feecef6284c3b3998b9e,
 * Apache-2.0. Independently implemented; no upstream code or demo data. */
import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords } from '../../../house/metrics'
import { MOTION, progress } from '../../clock'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { Box, DeviceProps } from '../types'
import { LAND } from './land'
import { mapState } from './state'
import type { View } from './schema'
export function drawingBox(box: Box): Box {
  if (box.width === 1080 && box.height === 1920) return { left: box.left + 60, top: box.top + 280, width: 800, height: 770 }
  if (box.width === 1920 && box.height === 1080) return { left: box.left + 96, top: box.top + 96, width: 1728, height: 684 }
  return box
}
// Expand the view rather than crop it; the geographic limits may shorten the box.
export function projection(view: View, box: Box) {
  const west = Math.max(-180, view.west), east = Math.min(180, view.east)
  const south = Math.max(-58, view.south), north = Math.min(84, view.north)
  const spanX = east - west, spanY = north - south
  const scale = Math.max(Math.min(box.width / spanX, box.height / spanY), box.width / 360)
  const fittedScale = Math.min(scale, box.width / spanX)
  const height = Math.min(box.height, 142 * fittedScale)
  const widthDegrees = box.width / fittedScale, heightDegrees = height / fittedScale
  const w = Math.max(-180, Math.min(180 - widthDegrees, (west + east - widthDegrees) / 2))
  const n = Math.min(84, Math.max(-58 + heightDegrees, (north + south + heightDegrees) / 2))
  const x = box.left - (w + 180) * fittedScale
  const y = box.top + (box.height - height) / 2 - (90 - n) * fittedScale
  return { scale: fittedScale, x, y, height, point: (lon: number, lat: number) => ({ x: x + (lon + 180) * fittedScale, y: y + (90 - lat) * fittedScale }) }
}
export const dotRadius = (value: number | undefined, maximum: number, small = false) => value === undefined ? (small ? 8 : 12) : Math.max(6, maximum > 0 ? (small ? 22 : 34) * Math.sqrt(value / maximum) : 6)
const separated = (a: Box, b: Box, gap = 8) => a.left >= b.left + b.width + gap || b.left >= a.left + a.width + gap || a.top >= b.top + b.height + gap || b.top >= a.top + a.height + gap
export function mapLayout(box: Box, state: ReturnType<typeof mapState>, aspect: DeviceProps['aspect']) {
  const area = drawingBox(box), small = box.width !== 1080 && box.width !== 1920
  let titleSize = small ? 44 : 80
  while (titleSize > 28 && (textWidth('anton', state.params.title, titleSize) > area.width * 1.8 || state.params.title.split(' ').some(w => textWidth('anton', w, titleSize) > area.width))) titleSize -= 2
  const title = wrapWords('anton', state.params.title, titleSize, area.width).map(l => l.join(' '))
  const unit = state.places.some(p => p.value !== undefined) ? state.unit : ''
  const unitSize = small ? 28 : 34
  const header = title.length * titleSize * 1.15 + (unit ? 8 + unitSize * 1.2 : 0) + 16
  const source = [state.source, 'Natural Earth 1:110m'].filter(Boolean).join(' · ')
  const sources = textWidth('mono', source, 28) <= area.width ? [source] : [state.source, 'Natural Earth 1:110m'].filter(Boolean)
  const available = { left: area.left, top: area.top + header, width: area.width, height: area.height - header - sources.length * 34 - 16 }
  const project = projection(state.camera, available)
  const map = { ...available, top: available.top + (available.height - project.height) / 2, height: project.height }
  const maximum = Math.max(0, ...state.places.map(p => p.value ?? 0))
  const marks = state.places.filter(p => state.shown.has(p.id)).map(p => ({ ...p, ...project.point(p.lon, p.lat), radius: dotRadius(p.value, maximum, small) }))
  if (marks.some((p, i) => marks.slice(i + 1).some(q => Math.hypot(p.x - q.x, p.y - q.y) < p.radius + q.radius + 8))) throw new Error('place_map: labels overlap at rest near coincident places')
  const labels: (Box & { id: string; text: string; figure: string; nameSize: number; figureSize: number; leader: boolean })[] = []
  for (const p of marks) {
    if (p.x < map.left || p.x > map.left + map.width || p.y < map.top || p.y > map.top + map.height) continue
    let found: typeof labels[number] | undefined
    for (const extra of [0, 12, 24, 36, 48, 60]) {
      for (const nameSize of small ? [28] : [34, 28]) {
        const figureSize = small ? 30 : 48
        const width = Math.max(textWidth('archivo600', p.label, nameSize), textWidth('anton', p.figure, figureSize)) + 6
        const height = nameSize * 1.2 + (p.figure ? figureSize * 1.2 + 8 : 0) + 6
        const gap = p.radius + 12 + extra
        const candidates = [[p.x + gap, p.y - height / 2], [p.x - gap - width, p.y - height / 2], [p.x - width / 2, p.y + gap], [p.x - width / 2, p.y - gap - height], [p.x + gap, p.y + gap], [p.x - gap - width, p.y + gap], [p.x + gap, p.y - gap - height], [p.x - gap - width, p.y - gap - height]]
        const fit = candidates.map(([left, top]) => ({ left: left!, top: top!, width, height })).find(r =>
          r.left >= area.left && r.left + width <= area.left + area.width && r.top >= map.top && r.top + height <= map.top + map.height &&
          labels.every(q => separated(r, q)) && marks.every(q => separated(r, { left:q.x-q.radius, top:q.y-q.radius, width:q.radius*2, height:q.radius*2 })))
        if (fit) { found = { ...fit, id:p.id, text:p.label, figure:p.figure, nameSize, figureSize, leader:extra > 0 }; break }
      }
      if (found) break
    }
    if (!found) throw new Error('place_map: labels overlap at rest: ' + p.id)
    labels.push(found)
  }
  return { area, title, titleSize, map, project, marks, labels, fontSize:small ? 28 : 34, unit, unitSize, sources }
}
export function connectionPath(a: {x:number;y:number;radius:number}, b: {x:number;y:number;radius:number}, labels: Box[]) {
  const dx=b.x-a.x, dy=b.y-a.y, length=Math.hypot(dx,dy)
  for (const bend of [36,-36,72,-72,120,-120,200,-200,320,-320]) {
    const cx=(a.x+b.x)/2-dy/length*bend, cy=(a.y+b.y)/2+dx/length*bend
    const da=Math.hypot(cx-a.x,cy-a.y), db=Math.hypot(cx-b.x,cy-b.y)
    const start={x:a.x+(cx-a.x)*a.radius/da,y:a.y+(cy-a.y)*a.radius/da}
    const end={x:b.x+(cx-b.x)*b.radius/db,y:b.y+(cy-b.y)*b.radius/db}
    const clear=Array.from({length:101},(_,i)=>i/100).every(t=> {
      const x=(1-t)**2*start.x+2*(1-t)*t*cx+t*t*end.x, y=(1-t)**2*start.y+2*(1-t)*t*cy+t*t*end.y
      return labels.every(r=>x<r.left-12||x>r.left+r.width+12||y<r.top-12||y>r.top+r.height+12)
    })
    if(clear) return `M${start.x} ${start.y} Q${cx} ${cy} ${end.x} ${end.y}`
  }
  throw new Error('place_map: joining line cannot clear labels')
}
export function Device(props: DeviceProps) {
  const { object, events, frame, tokens, aspect, box } = props
  if (isRegion(box)) return <RegionFit natural={{ width: box.width, height: box.height }} box={box}><Device {...props} box={{ left: 0, top: 0, width: box.width, height: box.height }} /></RegionFit>
  const s = mapState(object, events, frame), l = mapLayout(box, s, aspect)
  if (s.alpha <= 0) return null
  const emphasis = (id: string) => s.highlight && s.highlight.toState !== id ? 1 - .4 * progress(frame - s.highlight.atFrame, MOTION.slapFrames) : 1
  return <svg style={{ position: 'absolute', left: l.area.left, top: l.area.top, overflow: 'hidden', opacity: s.alpha }} width={l.area.width} height={l.area.height} viewBox={`${l.area.left} ${l.area.top} ${l.area.width} ${l.area.height}`}>
    {l.title.map((line, i) => <text key={i} x={l.area.left} y={l.area.top + l.titleSize * (i + 1) * 1.15} fontFamily={HOUSE_FONTS.display} fontSize={l.titleSize} fill={tokens.cream}>{line}</text>)}
    <svg style={{ borderRadius:12, overflow:'hidden' }} x={l.map.left} y={l.map.top} width={l.map.width} height={l.map.height} viewBox={`${l.map.left} ${l.map.top} ${l.map.width} ${l.map.height}`}>
      <path d={LAND} transform={`translate(${l.project.x} ${l.project.y}) scale(${l.project.scale})`} fill={`color-mix(in srgb, ${tokens.cream} 28%, ${tokens.ink})`} />
      {s.connections.map(e => {
        const [a, b] = e.toState.split('>').map(id => l.marks.find(p => p.id === id)!)
        const p = progress(frame - e.atFrame, 18)
        return <path key={e.id} d={connectionPath(a!, b!, l.labels)} fill="none" stroke={s.highlight && [a!.id,b!.id].includes(s.highlight.toState) ? tokens.mint : tokens.cream} strokeWidth={l.fontSize === 28 ? 3 : 5} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} opacity={Math.min(emphasis(a!.id), emphasis(b!.id))} />
      })}
      {l.marks.map(p => <circle stroke={tokens.ink} strokeWidth={4} key={p.id} cx={p.x} cy={p.y} r={p.radius} fill={s.highlight?.toState === p.id ? tokens.mint : tokens.cream} opacity={emphasis(p.id) * progress(frame - s.shown.get(p.id)!.atFrame, 8)} />)}
    </svg>
    {l.unit && <text x={l.area.left} y={l.area.top + l.title.length*l.titleSize*1.15 + 8 + l.unitSize} fill={tokens.cream} fontFamily={HOUSE_FONTS.structure} fontSize={l.unitSize}>{l.unit}</text>}
    {l.labels.map(p => <g key={p.id} fill={s.highlight?.toState === p.id ? tokens.mint : tokens.cream} opacity={emphasis(p.id) * progress(frame - s.shown.get(p.id)!.atFrame, 8)} stroke={tokens.ink} strokeWidth={6} paintOrder="stroke" strokeLinejoin="round">
      {p.leader && (() => { const m=l.marks.find(m=>m.id===p.id)!; const x=Math.max(p.left,Math.min(p.left+p.width,m.x)), y=Math.max(p.top,Math.min(p.top+p.height,m.y)); const d=Math.hypot(x-m.x,y-m.y); return <line x1={m.x+(x-m.x)*m.radius/d} y1={m.y+(y-m.y)*m.radius/d} x2={m.x+(x-m.x)*(d-12)/d} y2={m.y+(y-m.y)*(d-12)/d} stroke={tokens.cream} strokeWidth={2}/> })()}
      <text x={p.left+3} y={p.top+3+p.nameSize} fontFamily={HOUSE_FONTS.structure} fontSize={p.nameSize}>{p.text}</text>
      {p.figure && <text x={p.left+3} y={p.top+3+p.nameSize*1.2+8+p.figureSize} fontFamily={HOUSE_FONTS.display} fontSize={p.figureSize}>{p.figure}</text>}
    </g>)}
    {l.sources.map((text, i) => <text key={i} x={l.area.left} y={l.area.top + l.area.height - (l.sources.length-1-i)*34 - 6} fill={tokens.cream} fontFamily={HOUSE_FONTS.data} fontSize={28}>{text}</text>)}
  </svg>
}
