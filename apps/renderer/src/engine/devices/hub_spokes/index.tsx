// Idea: HyperFrames constellation-hub, commit 199c12c743425dcdbef7feecef6284c3b3998b9e (Apache-2.0). Independently drawn.
import React from 'react'
import { staticFile } from 'remotion'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords, type HouseFace } from '../../../house/metrics'
import { drift } from '../../clock'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { Box, DeviceProps } from '../types'
import { resolveLogo } from '../logo_card/schema'
import { hubState } from './state'

export function hubLayout(box: Box, count: number, provenance = false) {
  const tall = box.width === 1080 && box.height === 1920
  const wide = box.width === 1920 && box.height === 1080
  const area = tall ? { left: 60, top: 280, width: 800, height: 770 }
    : wide ? { left: 96, top: 96, width: 1728, height: 684 } : { ...box, left: 0, top: 0 }
  const w = area.width, h = area.height - (provenance ? 40 : 0)
  const centre = { left: tall ? 0 : w * .36, top: 0, width: tall ? 800 : w * .28, height: tall ? 150 : Math.max(120, Math.min(count === 2 ? h * .32 : 200, h * .45)) }
  centre.top = (h - centre.height) / 2
  const a = Math.ceil(count / 2), b = count - a
  const nodes: Box[] = []
  for (let i = 0; i < count; i++) {
    const first = i < a, j = first ? i : i - a, n = first ? a : b
    if (tall) {
      const rows = Math.ceil(n / 2)
      // Put the singleton at the outer end so the shared central trunk stays clear.
      const singletonFirst = first && n > 1 && n % 2 === 1
      const row = singletonFirst ? (j === 0 ? 0 : 1 + Math.floor((j - 1) / 2)) : Math.floor(j / 2)
      const cols = singletonFirst && row === 0 ? 1 : Math.min(2, n - (singletonFirst ? 1 + (row - 1) * 2 : row * 2))
      const column = singletonFirst ? (j === 0 ? 0 : (j - 1) - (row - 1) * 2) : j - row * 2
      const height = Math.min(170, (h / 2 - 75 - 48 - (rows - 1) * 32) / rows)
      const total = rows * height + (rows - 1) * 32
      nodes.push({ left: cols === 1 ? (w - (w - 32) / 2) / 2 : column * (w + 32) / 2,
        top: (first ? centre.top - 48 - total : centre.top + 150 + 48) + row * (height + 32), width: (w - 32) / 2, height })
    } else {
      const height = Math.min(170, (h - (n - 1) * 24) / n)
      const total = n * height + (n - 1) * 24
      nodes.push({ left: first ? 0 : w * .71, top: (h - total) / 2 + j * (height + 24), width: w * .29, height })
    }
  }
  const paths = nodes.map(n => {
    if (tall) {
      const up = n.top < centre.top, sy = up ? centre.top : centre.top + centre.height
      const singleton = Math.abs(n.left + n.width / 2 - w / 2) < 1
      if (singleton) return [[w / 2, sy], [w / 2, up ? n.top + n.height : n.top]]
      const ex = n.left < w / 2 ? n.left + n.width : n.left
      return [[w / 2, sy], [w / 2, n.top + n.height / 2], [ex, n.top + n.height / 2]]
    }
    const left = n.left < centre.left, sx = left ? centre.left : centre.left + centre.width
    const ex = left ? n.left + n.width : n.left, trunk = (sx + ex) / 2
    return [[sx, h / 2], [trunk, h / 2], [trunk, n.top + n.height / 2], [ex, n.top + n.height / 2]]
  })
  return { area, centre, nodes, paths, small: !tall && !wide }
}
export function fitLabel(label: string, face: HouseFace, max: number, width: number, height: number) {
  for (let size = max; size >= 28; size -= 2) {
    const lines = wrapWords(face, label, size, width).map(l => l.join(' '))
    if (lines.length <= 2 && lines.length * size * 1.16 <= height && lines.every(l => textWidth(face, l, size) <= width)) return { lines, size, height: lines.length * size * 1.16 }
  }
  throw new Error(`Label does not fit: ${label}`)
}
export function Device(props: DeviceProps) {
  const { object, events, frame, box, tokens } = props
  const s = hubState(object, events, frame)
  const l = hubLayout(box, s.params.nodes.length, !!object.dataset)
  const items = [s.params.centre, ...s.params.nodes]
  const boxes = [l.centre, ...l.nodes]
  const blocks = items.map((item, i) => {
    const row = item.row === undefined ? undefined : object.dataset?.rows.find(r => r.label === item.row)
    if (item.row !== undefined && (!row || !object.dataset?.producerLabel)) throw new Error(`Figure needs a source row: ${item.row}`)
    const b = boxes[i]!, image = item.logo || item.image
    const icon = l.small ? 48 : 72, number = l.small ? 30 : 56
    const figure = row ? String(row.value) : ''
    const unit = row ? object.dataset!.unit : ''
    if (row && textWidth('anton', figure, number) + 8 + textWidth('archivo600', unit, 28) > b.width - 32) throw new Error('Figure and unit do not fit')
    const label = fitLabel(item.label, i === 0 ? 'anton' : 'archivo600', i === 0 ? (l.small ? 44 : 72) : (l.small ? 28 : 40), b.width - 32 - (image ? icon + 12 : 0), b.height - 24 - (row ? number * 1.16 + 8 : 0))
    return { label, figure, unit, icon, number, height: Math.max(image ? icon : 0, label.height) + (row ? number * 1.16 + 8 : 0) }
  })
  if (!s.visible) return null
  const drawLine = (i: number) => {
    const n = s.nodes[i]!, points = l.paths[i]!, chosen = n.id === s.highlight
    if (!n.line) return null
    return <path key={n.id} data-line={n.id} d={points.map((p,j) => `${j ? 'L' : 'M'}${p.join(' ')}`).join(' ')} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - n.line} fill="none" stroke={chosen ? tokens.mint : tokens.cream} strokeOpacity={chosen ? 1 : .5} strokeWidth={l.small ? 3 : 5} />
  }
  const svg = <svg width={l.area.width} height={l.area.height} style={{ position: 'absolute', left: l.area.left, top: l.area.top }}>
    <g transform={`translate(${l.area.width / 2} ${l.area.height / 2}) scale(${1 - drift(frame, object.fromFrame, object.toFrame, .15)}) translate(${-l.area.width / 2} ${-l.area.height / 2})`}>
      {s.nodes.map((n,i) => n.id !== s.highlight ? drawLine(i) : null)}
      {s.nodes.map((n,i) => n.id === s.highlight ? drawLine(i) : null)}
      {items.map((item,i) => {
        const p = i === 0 ? s.enter * (1 - s.out) : s.nodes[i - 1]!.land * (1 - s.out)
        if (!p) return null
        const b = boxes[i]!, block = blocks[i]!, chosen = item.id === s.highlight
        const color = i === 0 || chosen ? tokens.ink : tokens.cream
        const image = item.logo ? staticFile(resolveLogo(item.logo)) : item.image?.src
        const labelH = Math.max(image ? block.icon : 0, block.label.height)
        const y = b.top + (b.height - block.height) / 2
        return <g key={item.id} data-node={item.id} opacity={p}>
          <rect {...{ x: b.left, y: b.top, width: b.width, height: b.height }} rx={i === 0 ? 20 : 16} fill={i === 0 ? tokens.cream : chosen ? tokens.mint : tokens.inkSoft} stroke={i === 0 || chosen ? 'none' : tokens.cream} strokeOpacity={.5} strokeWidth={4} />
          <g fill={color} opacity={i && s.highlight && !chosen ? 1 - .35 * s.emphasis : 1}>
            {image && <image href={image} x={b.left + 16} y={y + (labelH - block.icon) / 2} width={block.icon} height={block.icon} preserveAspectRatio="xMidYMid meet" />}
            {block.label.lines.map((line,j) => <text key={j} x={b.left + b.width / 2 + (image ? (block.icon + 12) / 2 : 0)} y={y + (labelH - block.label.height) / 2 + block.label.size * (j * 1.16 + .9)} textAnchor="middle" fontFamily={i === 0 ? HOUSE_FONTS.display : HOUSE_FONTS.structure} fontSize={block.label.size} fontWeight={i === 0 ? 400 : 600}>{line}</text>)}
            {block.figure && <text x={b.left + b.width / 2} y={y + labelH + 8 + block.number * .95} textAnchor="middle" fontFamily={HOUSE_FONTS.display} fontSize={block.number}>{block.figure}<tspan fontFamily={HOUSE_FONTS.structure} fontSize={28}> {block.unit}</tspan></text>}
          </g>
        </g>
      })}
    </g>
    {object.dataset && <text x={l.area.width / 2} y={l.area.height - 2} textAnchor="middle" fontFamily={HOUSE_FONTS.data} fontSize={28} fill={tokens.cream}>{object.dataset.producerLabel}</text>}
  </svg>
  return isRegion(box) ? <RegionFit box={box} natural={{ width: box.width, height: box.height }}><div style={{position:'relative'}}>{svg}</div></RegionFit> : svg
}
