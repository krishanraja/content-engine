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
export function projection(view: View, box: Box) {
  const scale = Math.min(box.width / (view.east - view.west), box.height / (view.north - view.south))
  const x = box.left + (box.width - (view.east - view.west) * scale) / 2 - (view.west + 180) * scale
  const y = box.top + (box.height - (view.north - view.south) * scale) / 2 - (90 - view.north) * scale
  return { scale, x, y, point: (lon: number, lat: number) => ({ x: x + (lon + 180) * scale, y: y + (90 - lat) * scale }) }
}
export const dotRadius = (value: number | undefined, maximum: number) => value === undefined ? 7 : maximum > 0 ? 18 * Math.sqrt(value / maximum) : 0
export function mapLayout(box: Box, state: ReturnType<typeof mapState>, aspect: DeviceProps['aspect']) {
  const area = drawingBox(box), fontSize = 28
  let titleSize = aspect === '9:16' ? 48 : 56
  while (titleSize > 28 && textWidth('anton', state.params.title, titleSize) > area.width * 1.8) titleSize -= 2
  const title = wrapWords('anton', state.params.title, titleSize, area.width).map(l => l.join(' '))
  const header = title.length * titleSize * 1.15 + 16
  const map = { left: area.left, top: area.top + header, width: area.width, height: area.height - header - 84 }
  const project = projection(state.camera, map)
  const maximum = Math.max(0, ...state.places.map(p => p.value ?? 0))
  const marks = state.places.filter(p => state.shown.has(p.id)).map(p => ({ ...p, ...project.point(p.lon, p.lat), radius: dotRadius(p.value, maximum) }))
  if (marks.some((p, i) => marks.slice(i + 1).some(q => Math.hypot(p.x - q.x, p.y - q.y) < p.radius + q.radius + 8))) throw new Error('place_map: labels overlap at rest near coincident places')
  const labels: (Box & { id: string; text: string; figure: string })[] = []
  for (const p of marks) {
    if (p.x < map.left || p.x > map.left + map.width || p.y < map.top || p.y > map.top + map.height) continue
    const width = Math.max(textWidth('mono', p.label, fontSize), textWidth('mono', p.figure, fontSize)), height = p.figure ? 64 : 32
    const candidates = [[p.x + p.radius + 12, p.y - height / 2], [p.x - p.radius - 12 - width, p.y - height / 2], [p.x - width / 2, p.y + p.radius + 12], [p.x - width / 2, p.y - p.radius - 12 - height]]
    const found = candidates.map(([left, top]) => ({ left: left!, top: top!, width, height })).find(r =>
      r.left >= area.left && r.left + width <= area.left + area.width && r.top >= map.top && r.top + height <= map.top + map.height &&
      labels.every(q => r.left >= q.left + q.width + 8 || q.left >= r.left + width + 8 || r.top >= q.top + q.height + 8 || q.top >= r.top + height + 8) &&
      marks.every(q => q.id === p.id || r.left > q.x + q.radius + 8 || r.left + width < q.x - q.radius - 8 || r.top > q.y + q.radius + 8 || r.top + height < q.y - q.radius - 8))
    if (!found) throw new Error('place_map: labels overlap at rest: ' + p.id)
    labels.push({ ...found, id: p.id, text: p.label, figure: p.figure })
  }
  return { area, title, titleSize, map, project, marks, labels, fontSize }
}
export function Device(props: DeviceProps) {
  const { object, events, frame, tokens, aspect, box } = props
  if (isRegion(box)) return <RegionFit natural={{ width: box.width, height: box.height }} box={box}><Device {...props} box={{ left: 0, top: 0, width: box.width, height: box.height }} /></RegionFit>
  const s = mapState(object, events, frame), l = mapLayout(box, s, aspect)
  if (s.alpha <= 0) return null
  const emphasis = (id: string) => s.highlight && s.highlight.toState !== id ? 1 - .75 * progress(frame - s.highlight.atFrame, MOTION.slapFrames) : 1
  return <svg style={{ position: 'absolute', left: l.area.left, top: l.area.top, overflow: 'hidden', opacity: s.alpha }} width={l.area.width} height={l.area.height} viewBox={`${l.area.left} ${l.area.top} ${l.area.width} ${l.area.height}`}>
    {l.title.map((line, i) => <text key={i} x={l.area.left} y={l.area.top + l.titleSize * (i + 1) * 1.15} fontFamily={HOUSE_FONTS.display} fontSize={l.titleSize} fill={tokens.cream}>{line}</text>)}
    <svg x={l.map.left} y={l.map.top} width={l.map.width} height={l.map.height} viewBox={`${l.map.left} ${l.map.top} ${l.map.width} ${l.map.height}`}>
      <path d={LAND} transform={`translate(${l.project.x} ${l.project.y}) scale(${l.project.scale})`} fill={tokens.inkSoft} />
      {s.connections.map(e => {
        const [a, b] = e.toState.split('>').map(id => l.marks.find(p => p.id === id)!)
        const p = progress(frame - e.atFrame, 18)
        return <path key={e.id} d={`M${a!.x} ${a!.y} Q${(a!.x + b!.x) / 2} ${Math.min(a!.y, b!.y) - 36} ${b!.x} ${b!.y}`} fill="none" stroke={tokens.cream} strokeWidth={2} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - p} opacity={Math.min(emphasis(a!.id), emphasis(b!.id))} />
      })}
      {l.marks.map(p => <circle key={p.id} cx={p.x} cy={p.y} r={p.radius} fill={s.highlight?.toState === p.id ? tokens.mint : tokens.cream} opacity={emphasis(p.id) * progress(frame - s.shown.get(p.id)!.atFrame, 8)} />)}
    </svg>
    {l.labels.map(p => <g key={p.id} fill={s.highlight?.toState === p.id ? tokens.mint : tokens.cream} opacity={emphasis(p.id) * progress(frame - s.shown.get(p.id)!.atFrame, 8)} fontFamily={HOUSE_FONTS.data} fontSize={l.fontSize}><text x={p.left} y={p.top + 28}>{p.text}</text>{p.figure && <text x={p.left} y={p.top + 60}>{p.figure}</text>}</g>)}
    {[object.dataset?.producerLabel, 'Natural Earth 1:110m'].filter(Boolean).map((text, i) => <text key={i} x={l.area.left} y={l.area.top + l.area.height - 48 + i * 32} fill={tokens.cream} fontFamily={HOUSE_FONTS.data} fontSize={28}>{text}</text>)}
  </svg>
}
