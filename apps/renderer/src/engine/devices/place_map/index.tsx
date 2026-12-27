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
import { GAP, leader, placeLabels, type Dot, type Measure, type Style } from './labels'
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
const PAD = 3
const measure: Measure = (words, style) => {
  const name = textWidth('archivo600', words.name, style.nameSize), figure = words.figure ? textWidth('anton', words.figure, style.figureSize) : 0
  return style.inline
    ? { width: name + (figure ? 12 + figure : 0) + PAD * 2, height: Math.max(style.nameSize, figure ? style.figureSize : 0) * 1.2 + PAD * 2 }
    : { width: Math.max(name, figure) + PAD * 2, height: style.nameSize * 1.2 + (figure ? style.figureSize * 1.2 : 0) + PAD * 2 }
}
type Spot = { x: number; y: number; radius: number }
/** A joining line bends by `bend` of its length, at most 90 pixels, and runs from dot edge to dot edge. */
export function curve(a: Spot, b: Spot, bend: number) {
  const dx = b.x - a.x, dy = b.y - a.y, length = Math.max(1, Math.hypot(dx, dy))
  const rise = Math.sign(bend) * Math.min(90, Math.abs(bend) * length) * 2
  const c = { x: (a.x + b.x) / 2 - dy / length * rise, y: (a.y + b.y) / 2 + dx / length * rise }
  const edge = (p: Spot) => { const d = Math.max(1, Math.hypot(c.x - p.x, c.y - p.y)); return { x: p.x + (c.x - p.x) * p.radius / d, y: p.y + (c.y - p.y) * p.radius / d } }
  const from = edge(a), to = edge(b)
  const points = Array.from({ length: 41 }, (_, i) => i / 40).map(t => ({ x: (1 - t) ** 2 * from.x + 2 * (1 - t) * t * c.x + t * t * to.x, y: (1 - t) ** 2 * from.y + 2 * (1 - t) * t * c.y + t * t * to.y }))
  return { path: `M${from.x} ${from.y} Q${c.x} ${c.y} ${to.x} ${to.y}`, points }
}
const within = (p: { x: number; y: number }, b: Box) => p.x >= b.left && p.x <= b.left + b.width && p.y >= b.top && p.y <= b.top + b.height
type Rests = { style: Style; views: { labels: Map<string, { dx: number; dy: number }>; bends: Map<string, number> }[] }
// The search is the same for every frame of a shot, so its answer is kept for the inputs it came from.
const kept = new Map<string, Rests>()
function restingLabels(state: ReturnType<typeof mapState>, area: Box, available: Box, small: boolean, frameOf: (view: View) => { map: Box; dots: Dot[] }): Rests {
  const key = JSON.stringify([state.places, state.rests.map(r => [r.view, [...r.shown], r.connections]), area, available])
  const known = kept.get(key)
  if (known) return known
  const words = new Map(state.places.map(p => [p.id, { name: p.label, figure: p.figure }]))
  const figures = state.places.some(p => p.figure)
  const styles: Style[] = (small ? [[28, 30]] : [[34, 48], [28, 40]]).flatMap(([nameSize, figureSize]) => (figures ? [false, true] : [false]).map(inline => ({ nameSize: nameSize!, figureSize: figureSize!, inline })))
  const room = { left: area.left, top: available.top, width: area.width, height: available.height }
  const scenes = state.rests.map(rest => {
    const { map, dots } = frameOf(rest.view)
    const seen = dots.filter(d => rest.shown.has(d.id) && within(d, map))
    if (seen.some((p, i) => seen.slice(i + 1).some(q => Math.hypot(p.x - q.x, p.y - q.y) < p.radius + q.radius + GAP))) throw new Error('place_map: labels overlap at rest near coincident places')
    const bends = new Map(rest.connections.map(id => {
      const [a, b] = id.split('>').map(end => dots.find(d => d.id === end)!)
      const up = b!.x >= a!.x ? -.18 : .18
      return [id, [up, -up, up / 2, -up / 2].find(bend => curve(a!, b!, bend).points.every(p => within(p, map))) ?? 0]
    }))
    const lines = [...bends].map(([id, bend]) => { const [a, b] = id.split('>').map(end => dots.find(d => d.id === end)!); return curve(a!, b!, bend).points })
    return { seen, bends, lines }
  })
  // One type size and arrangement for the whole shot, so no label changes shape when the camera moves.
  for (const style of styles) {
    const sides = new Map<string, number>()
    const found = scenes.map(s => {
      const places = placeLabels(s.seen, words, room, s.lines, style, measure, sides)
      places?.forEach((spot, id) => sides.set(id, spot.angle))
      return places
    })
    if (!found.every(Boolean)) continue
    const answer = { style, views: scenes.map((s, i) => ({ bends: s.bends, labels: new Map(s.seen.map(d => { const at = found[i]!.get(d.id)!; return [d.id, { dx: at.left - d.x, dy: at.top - d.y }] })) })) }
    if (kept.size > 40) kept.clear()
    kept.set(key, answer)
    return answer
  }
  throw new Error('place_map: labels overlap at rest: ' + scenes.flatMap(s => s.seen.map(d => d.id)).join(', '))
}
export function mapLayout(box: Box, state: ReturnType<typeof mapState>) {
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
  const maximum = Math.max(0, ...state.places.map(p => p.value ?? 0))
  const frameOf = (view: View) => {
    const project = projection(view, available)
    const map = { ...available, top: available.top + (available.height - project.height) / 2, height: project.height }
    return { project, map, dots: state.places.map(p => ({ id: p.id, ...project.point(p.lon, p.lat), radius: dotRadius(p.value, maximum, small) })) }
  }
  const rests = restingLabels(state, area, available, small, frameOf)
  const { project, map, dots } = frameOf(state.camera)
  const marks = state.places.filter(p => state.shown.has(p.id)).map(p => ({ ...p, ...dots.find(d => d.id === p.id)! }))
  const labels = marks.flatMap(p => {
    // Between two views a label glides from its place in one to its place in the other, and fades if only one has it.
    const parts = rests.views.map((v, i) => ({ at: v.labels.get(p.id), weight: state.weights[i]! })).filter(v => v.at && v.weight > 0)
    const alpha = parts.reduce((sum, v) => sum + v.weight, 0)
    if (alpha <= 0) return []
    const size = measure({ name: p.label, figure: p.figure }, rests.style)
    const at = { left: p.x + parts.reduce((sum, v) => sum + v.at!.dx * v.weight, 0) / alpha, top: p.y + parts.reduce((sum, v) => sum + v.at!.dy * v.weight, 0) / alpha, ...size }
    // The thin line runs to the letters, not to the empty edge of the label's box.
    const letters = { left: at.left + PAD, top: at.top + PAD + .3 * rests.style.nameSize, width: at.width - PAD * 2, height: at.height - PAD * 2 - .4 * rests.style.nameSize }
    const away = Math.hypot(Math.max(letters.left - p.x, 0, p.x - letters.left - letters.width), Math.max(letters.top - p.y, 0, p.y - letters.top - letters.height)) - p.radius
    return [{ ...at, id: p.id, text: p.label, figure: p.figure, ...rests.style, alpha, leader: away > 34 ? leader(p, letters) : null }]
  })
  const lines = state.connections.map(e => {
    const [a, b] = e.toState.split('>').map(id => dots.find(d => d.id === id)!)
    const known = rests.views.map((v, i) => ({ bend: v.bends.get(e.toState), weight: state.weights[i]! })).filter(v => v.bend !== undefined && v.weight > 0)
    const total = known.reduce((sum, v) => sum + v.weight, 0)
    return { event: e, a: a!, b: b!, ...curve(a!, b!, total ? known.reduce((sum, v) => sum + v.bend! * v.weight, 0) / total : 0) }
  })
  return { area, title, titleSize, map, project, marks, labels, lines, fontSize: rests.style.nameSize, small, unit, unitSize, sources }
}
export function Device(props: DeviceProps) {
  const { object, events, frame, tokens, box } = props
  if (isRegion(box)) return <RegionFit natural={{ width: box.width, height: box.height }} box={box}><Device {...props} box={{ left: 0, top: 0, width: box.width, height: box.height }} /></RegionFit>
  const s = mapState(object, events, frame), l = mapLayout(box, s)
  if (s.alpha <= 0) return null
  const emphasis = (id: string) => s.highlight && s.highlight.toState !== id ? 1 - .4 * progress(frame - s.highlight.atFrame, MOTION.slapFrames) : 1
  return <svg style={{ position: 'absolute', left: l.area.left, top: l.area.top, overflow: 'hidden', opacity: s.alpha }} width={l.area.width} height={l.area.height} viewBox={`${l.area.left} ${l.area.top} ${l.area.width} ${l.area.height}`}>
    {l.title.map((line, i) => <text key={i} x={l.area.left} y={l.area.top + l.titleSize * (i + 1) * 1.15} fontFamily={HOUSE_FONTS.display} fontSize={l.titleSize} fill={tokens.cream}>{line}</text>)}
    <svg style={{ borderRadius:12, overflow:'hidden' }} x={l.map.left} y={l.map.top} width={l.map.width} height={l.map.height} viewBox={`${l.map.left} ${l.map.top} ${l.map.width} ${l.map.height}`}>
      <path d={LAND} transform={`translate(${l.project.x} ${l.project.y}) scale(${l.project.scale})`} fill={`color-mix(in srgb, ${tokens.cream} 28%, ${tokens.ink})`} />
      {l.lines.map(({ event, a, b, path }) => <path key={event.id} d={path} fill="none" stroke={s.highlight && [a.id, b.id].includes(s.highlight.toState) ? tokens.mint : tokens.cream} strokeWidth={l.small ? 3 : 5} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - progress(frame - event.atFrame, 18)} opacity={Math.min(emphasis(a.id), emphasis(b.id))} />)}
      {l.marks.map(p => <circle stroke={tokens.ink} strokeWidth={4} key={p.id} cx={p.x} cy={p.y} r={p.radius} fill={s.highlight?.toState === p.id ? tokens.mint : tokens.cream} opacity={emphasis(p.id) * progress(frame - s.shown.get(p.id)!.atFrame, 8)} />)}
    </svg>
    {l.unit && <text x={l.area.left} y={l.area.top + l.title.length*l.titleSize*1.15 + 8 + l.unitSize} fill={tokens.cream} fontFamily={HOUSE_FONTS.structure} fontSize={l.unitSize}>{l.unit}</text>}
    {l.labels.map(p => {
      const nameBase = p.inline ? p.top + p.height / 2 + .343 * p.nameSize : p.top + PAD + p.nameSize
      const figureBase = p.inline ? p.top + p.height / 2 + .43 * p.figureSize : p.top + PAD + p.nameSize * 1.2 + p.figureSize * 1.05
      return <g key={p.id} fill={s.highlight?.toState === p.id ? tokens.mint : tokens.cream} opacity={p.alpha * emphasis(p.id) * progress(frame - s.shown.get(p.id)!.atFrame, 8)} stroke={tokens.ink} strokeWidth={6} paintOrder="stroke" strokeLinejoin="round">
        {p.leader && <line x1={p.leader.from.x} y1={p.leader.from.y} x2={p.leader.to.x} y2={p.leader.to.y} stroke={tokens.cream} strokeWidth={2} />}
        <text x={p.left + PAD} y={nameBase} fontFamily={HOUSE_FONTS.structure} fontWeight={600} fontSize={p.nameSize}>{p.text}</text>
        {p.figure && <text x={p.inline ? p.left + PAD + textWidth('archivo600', p.text, p.nameSize) + 12 : p.left + PAD} y={figureBase} fontFamily={HOUSE_FONTS.display} fontSize={p.figureSize}>{p.figure}</text>}
      </g>
    })}
    {l.sources.map((text, i) => <text key={i} x={l.area.left} y={l.area.top + l.area.height - (l.sources.length-1-i)*34 - 6} fill={tokens.cream} fontFamily={HOUSE_FONTS.data} fontSize={28}>{text}</text>)}
  </svg>
}
