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
      const height = Math.min(170, (h / 2 - 75 - 48 - (rows - 1) * 16) / rows)
      const total = rows * height + (rows - 1) * 16
      nodes.push({ left: cols === 1 ? (w - (w - 32) / 2) / 2 : column * (w + 32) / 2,
        top: (first ? centre.top - 48 - total : centre.top + 150 + 48) + row * (height + 16), width: (w - 32) / 2, height })
    } else {
      const height = Math.min(170, (h - (n - 1) * 16) / n)
      const total = n * height + (n - 1) * 16
      nodes.push({ left: first ? 0 : w * .71, top: (h - total) / 2 + j * (height + 16), width: w * .29, height })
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
const LINE = 1.1
const CAP = { anton: .86, archivo600: .69 } as const
type Fitted = { lines: string[]; size: number; height: number }
export function fitLabel(label: string, face: HouseFace, max: number, width: number, height: number): Fitted {
  for (let size = max; size >= 28; size -= 2) {
    const lines = wrapWords(face, label, size, width).map(l => l.join(' '))
    if (lines.length <= 2 && lines.length * size * LINE <= height && lines.every(l => textWidth(face, l, size) <= width)) return { lines, size, height: lines.length * size * LINE }
  }
  throw new Error(`Label does not fit: ${label}`)
}
/** The nodes of one drawing share one arrangement and one type size: figure under the name, else beside it. */
type NodeText = { label: string; figure: string; unit: string; image: boolean }
export function fitNodes(nodes: NodeText[], boxes: Box[], small: boolean) {
  const icon = small ? 48 : 72, max = small ? 28 : 40, padX = small ? 24 : 32, padY = small ? 16 : 24
  let refused: unknown
  for (const beside of nodes.some(n => n.figure) ? [false, true] : [false]) {
    const number = beside ? Math.min(...boxes.map(b => b.height)) > 100 ? 44 : 30 : small ? 28 : 56
    const under = beside ? 0 : number * LINE + (small ? 4 : 8)
    const reading = (n: NodeText) => n.figure ? textWidth('anton', n.figure, number) + 8 + textWidth('archivo600', n.unit, 28) : 0
    const fit = (n: NodeText, i: number, size: number) => fitLabel(n.label, 'archivo600', size,
      boxes[i]!.width - padX - (n.image ? icon + 12 : 0) - (beside && n.figure ? reading(n) + 16 : 0), boxes[i]!.height - padY - (n.figure ? under : 0))
    try {
      if (nodes.some((n, i) => reading(n) > boxes[i]!.width - padX)) throw new Error('Figure and unit do not fit')
      const size = Math.min(...nodes.map((n, i) => fit(n, i, max).size))
      return nodes.map((n, i) => {
        const label = fit(n, i, size)
        const nameWidth = Math.max(...label.lines.map(l => textWidth('archivo600', l, label.size)))
        return { ...n, label, icon, number, beside, nameWidth, reading: reading(n), height: Math.max(n.image ? icon : 0, label.height, beside && n.figure ? number * LINE : 0) + (n.figure ? under : 0) }
      })
    } catch (error) { refused ??= error }
  }
  throw refused
}
export function Device(props: DeviceProps) {
  const { object, events, frame, box, tokens } = props
  const s = hubState(object, events, frame)
  const l = hubLayout(box, s.params.nodes.length, !!object.dataset)
  const items = [s.params.centre, ...s.params.nodes]
  const boxes = [l.centre, ...l.nodes]
  const texts = items.map(item => {
    const row = item.row === undefined ? undefined : object.dataset?.rows.find(r => r.label === item.row)
    if (item.row !== undefined && (!row || !object.dataset?.producerLabel)) throw new Error(`Figure needs a source row: ${item.row}`)
    return { label: item.label, figure: row ? String(row.value) : '', unit: row ? object.dataset!.unit : '', image: !!(item.logo || item.image) }
  })
  const middle = texts[0]!, icon = l.small ? 48 : 72, number = l.small ? 30 : 56, below = middle.figure ? number * LINE + 8 : 0
  const name = fitLabel(middle.label, 'anton', l.small ? 44 : 72, l.centre.width - 32 - (middle.image ? icon + 12 : 0), l.centre.height - 24 - below)
  if (middle.figure && textWidth('anton', middle.figure, number) + 8 + textWidth('archivo600', middle.unit, 28) > l.centre.width - 32) throw new Error('Figure and unit do not fit')
  const blocks = [{ ...middle, label: name, icon, number, beside: false, nameWidth: Math.max(...name.lines.map(t => textWidth('anton', t, name.size))), reading: 0, height: Math.max(middle.image ? icon : 0, name.height) + below }, ...fitNodes(texts.slice(1), l.nodes, l.small)]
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
        const labelH = Math.max(image ? block.icon : 0, block.label.height, block.beside && block.figure ? block.number * LINE : 0)
        const y = b.top + (b.height - block.height) / 2, mid = b.left + b.width / 2
        // Everything on the name's line stands centred as one: picture, name, and the figure when it is beside.
        const across = (image ? block.icon + 12 : 0) + block.nameWidth + (block.beside && block.figure ? 16 + block.reading : 0)
        const nameX = mid - across / 2 + (image ? block.icon + 12 : 0) + block.nameWidth / 2
        const cap = i === 0 ? CAP.anton : CAP.archivo600
        const figureX = block.beside ? nameX + block.nameWidth / 2 + 16 + block.reading / 2 : mid
        const figureY = block.beside ? y + labelH / 2 + CAP.anton / 2 * block.number : y + block.height - block.number * (LINE - CAP.anton) / 2
        return <g key={item.id} data-node={item.id} opacity={p}>
          <rect {...{ x: b.left, y: b.top, width: b.width, height: b.height }} rx={i === 0 ? 20 : 16} fill={i === 0 ? tokens.cream : chosen ? tokens.mint : tokens.inkSoft} stroke={i === 0 || chosen ? 'none' : tokens.cream} strokeOpacity={.5} strokeWidth={4} />
          <g fill={color} opacity={i && s.highlight && !chosen ? 1 - .35 * s.emphasis : 1}>
            {image && <image href={image} x={mid - across / 2} y={y + (labelH - block.icon) / 2} width={block.icon} height={block.icon} preserveAspectRatio="xMidYMid meet" />}
            {block.label.lines.map((line,j) => <text key={j} x={nameX} y={y + (labelH - block.label.height) / 2 + block.label.size * ((j + .5) * LINE + cap / 2)} textAnchor="middle" fontFamily={i === 0 ? HOUSE_FONTS.display : HOUSE_FONTS.structure} fontSize={block.label.size} fontWeight={i === 0 ? 400 : 600}>{line}</text>)}
            {block.figure && <text x={figureX} y={figureY} textAnchor="middle" fontFamily={HOUSE_FONTS.display} fontSize={block.number}>{block.figure}<tspan fontFamily={HOUSE_FONTS.structure} fontSize={28}> {block.unit}</tspan></text>}
          </g>
        </g>
      })}
    </g>
    {object.dataset && <text x={l.area.width / 2} y={l.area.height - 10} textAnchor="middle" fontFamily={HOUSE_FONTS.data} fontSize={28} fill={tokens.cream}>{object.dataset.producerLabel}</text>}
  </svg>
  return isRegion(box) ? <RegionFit box={box} natural={{ width: box.width, height: box.height }}><div style={{position:'relative'}}>{svg}</div></RegionFit>
    : l.small ? <div style={{ position: 'absolute', left: box.left, top: box.top }}>{svg}</div> : svg
}
