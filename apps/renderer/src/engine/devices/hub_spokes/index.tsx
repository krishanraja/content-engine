/** Constellation hub idea: HyperFrames registry/components/constellation-hub,
 * commit 199c12c743425dcdbef7feecef6284c3b3998b9e (Apache-2.0). Independently rebuilt. */
import React from 'react'
import { staticFile } from 'remotion'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords } from '../../../house/metrics'
import { drift } from '../../clock'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { Box, DeviceProps } from '../types'
import { resolveLogo } from '../logo_card/schema'
import { hubState } from './state'
import type { Item } from './schema'

export function drawingArea(box: Box): Box {
  if (isRegion(box)) return { left: 0, top: 0, width: box.width, height: box.height }
  if (box.width === 1080 && box.height === 1920) return { left: 60, top: 280, width: 800, height: 770 }
  if (box.width === 1920 && box.height === 1080) return { left: 96, top: 96, width: 1728, height: 684 }
  return { left: 0, top: 0, width: box.width, height: box.height }
}
export function hubLayout(area: Box, count: number, source: boolean, tall: boolean) {
  const rows = Math.ceil(count / 2), gutter = tall ? 32 : 48
  const hubH = area.height > 600 ? 100 : 70
  const bottom = area.height - (source ? 48 : 0) - 6
  const start = hubH + 24
  const h = (bottom - start - (rows - 1) * 16) / rows
  const w = (area.width - gutter - 12) / 2
  return { centre: { left: area.width * .2, top: 6, width: area.width * .6, height: hubH },
    nodes: Array.from({ length: count }, (_, i) => ({ left: 6 + (i % 2) * (w + gutter), top: start + Math.floor(i / 2) * (h + 16), width: w, height: h })),
    sourceBaseline: area.height - 10 }
}
export function fitItems(items: Item[], boxes: Box[], object: DeviceProps['object']) {
  const figure = (item: Item) => item.row === undefined ? undefined : String(object.dataset!.rows.find(r => r.label === item.row)!.value)
  for (const inline of [false, true]) for (let font = 34; font >= 28; font -= 2) {
    const figureSize = Math.min(...boxes.map(b => b.height > 100 ? 44 : 30))
    const fits = items.map((item, i) => {
      const b = boxes[i]!, value = figure(item), media = item.logo || item.picture ? 48 : 0
      const available = b.width - 24 - (media ? media + 16 : 0)
      const lines = inline ? [item.label] : wrapWords('archivo600', item.label, font, available).map(l => l.join(' '))
      const nameW = Math.max(...lines.map(l => textWidth('archivo600', l, font)))
      const figureW = value === undefined ? 0 : textWidth('anton', value, figureSize) + (object.dataset!.unit ? 8 + textWidth('archivo600', object.dataset!.unit, 28) : 0)
      const width = inline && value !== undefined ? nameW + 16 + figureW : Math.max(nameW, figureW)
      const height = inline ? Math.max(font * 1.2, value === undefined ? 0 : figureSize * 1.2, media) : Math.max(media, lines.length * font * 1.2 + (value === undefined ? 0 : 8 + figureSize * 1.2))
      return { lines, width, height, value, nameW, figureW, media, available, fits: lines.length <= 2 && width <= available && height <= b.height - 24 }
    })
    if (fits.every(f => f.fits)) return { inline, font, figureSize, items: fits }
  }
  throw new Error('hub_spokes label or figure does not fit')
}
export function Device(props: DeviceProps) {
  const s = hubState(props), { box, object, tokens, frame, aspect } = props
  const area = drawingArea(box), source = object.dataset?.producerLabel
  const layout = hubLayout(area, s.params.nodes.length, !!source, aspect === '9:16')
  const fit = fitItems(s.params.nodes, layout.nodes, object)
  const centreFit = fitItems([s.params.centre], [layout.centre], object)
  if (source && textWidth('mono', source, 28) > area.width - 12) throw new Error('hub_spokes source does not fit')
  if (!s.visible) return null
  const grey = `color-mix(in srgb, ${tokens.cream} 50%, ${tokens.ink})`
  const drawItem = (item: Item, b: Box, f: ReturnType<typeof fitItems>, i: number, opacity: number, answer: boolean) => {
    const m = f.items[i]!, cy = b.top + b.height / 2
    const groupW = m.width + (m.media ? m.media + 16 : 0), x = b.left + (b.width - groupW) / 2
    const tx = x + (m.media ? m.media + 16 : 0)
    const nameX = f.inline ? tx + m.nameW / 2 : tx + m.width / 2
    const top = cy - m.height / 2
    const text = answer ? tokens.mint : tokens.cream
    return <g key={item.id} data-node={item.id} opacity={opacity}>
      <rect {...{ x: b.left, y: b.top, width: b.width, height: b.height }} rx={12} fill={tokens.ink} stroke={answer ? tokens.mint : grey} strokeWidth={3} />
      {m.media > 0 && <image href={staticFile(item.logo ? resolveLogo(item.logo) : item.picture!.src)} x={x} y={cy - 24} width={48} height={48} preserveAspectRatio="xMidYMid meet" />}
      {m.lines.map((line, j) => <text key={j} x={nameX} y={f.inline || m.value === undefined ? cy - (m.lines.length - 1) * f.font * .6 + j * f.font * 1.2 + f.font * .36 : top + f.font * .9 + j * f.font * 1.2} textAnchor="middle" fontFamily={HOUSE_FONTS.structure} fontWeight={600} fontSize={f.font} fill={text}>{line}</text>)}
      {m.value !== undefined && <g transform={`translate(${f.inline ? tx + m.nameW + 16 : tx + (m.width - m.figureW) / 2} ${f.inline ? cy + f.figureSize * .36 : top + m.height - f.figureSize * .2})`}>
        <text fontFamily={HOUSE_FONTS.display} fontSize={f.figureSize} fill={text}>{m.value}</text>
        <text x={textWidth('anton', m.value, f.figureSize) + 8} fontFamily={HOUSE_FONTS.structure} fontSize={28} fill={text}>{object.dataset!.unit}</text>
      </g>}
    </g>
  }
  const cx = layout.centre.left + layout.centre.width / 2, sy = layout.centre.top + layout.centre.height
  const picture = <svg width={box.width} height={box.height} style={{ position: 'absolute', left: isRegion(box) ? 0 : box.left, top: isRegion(box) ? 0 : box.top }}>
    <g transform={`translate(${area.left} ${area.top})`}>
      <g transform={`translate(0 ${-drift(frame, object.fromFrame, object.toFrame) * 4})`}>
        {s.nodes.map((n, i) => {
          if (!n.line) return null
          const b = layout.nodes[i]!, endX = i % 2 ? b.left : b.left + b.width, endY = b.top + b.height / 2
          return <path key={n.id} data-line={n.id} d={`M ${cx} ${sy} V ${endY} H ${endX}`} fill="none" stroke={s.highlighted === n.id ? tokens.mint : grey} strokeWidth={box.width > 1000 ? 5 : 3} opacity={s.highlighted && s.highlighted !== n.id ? 1 - .4 * s.highlight : 1} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - n.line} />
        })}
        {drawItem(s.params.centre, layout.centre, centreFit, 0, s.enter * (1 - s.out), false)}
        {s.nodes.map((n, i) => n.visible && drawItem(s.params.nodes[i]!, layout.nodes[i]!, fit, i, n.land * (1 - s.out) * (s.highlighted && s.highlighted !== n.id ? 1 - .4 * s.highlight : 1), s.highlighted === n.id))}
      </g>
      {source && <text x={6} y={layout.sourceBaseline} fontFamily={HOUSE_FONTS.data} fontSize={28} fill={tokens.cream} opacity={s.enter * (1 - s.out)}>{source}</text>}
    </g>
  </svg>
  return isRegion(box) ? <RegionFit natural={{ width: box.width, height: box.height }} box={box}>{picture}</RegionFit> : picture
}
