/** Idea: HyperFrames registry/blocks/bar-chart-race, commit 199c12c743425dcdbef7feecef6284c3b3998b9e,
 * Apache-2.0. Independently implemented sourced ranks; no upstream code or demo data. */
import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth } from '../../../house/metrics'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { Box, DeviceProps } from '../types'
import { barRaceState } from './state'

export function drawingBox(box: Box): Box {
  if (isRegion(box)) return box
  if (box.width === 1080 && box.height === 1920) return { left: box.left + 60, top: box.top + 280, width: 800, height: 770 }
  if (box.width === 1920 && box.height === 1080) return { left: box.left + 96, top: box.top + 96, width: 1728, height: 684 }
  return box
}
export function geometry(box: Box, names: string[], title: string, show: number, figures: string[]) {
  const area = drawingBox(box)
  const size = (face: 'anton' | 'archivo600' | 'mono', text: string, max: number, width: number) => Math.max(28, Math.min(max, width / Math.max(textWidth(face, text, 1), 1)))
  const titleSize = size('anton', title, area.width > 1000 ? 64 : 44, area.width)
  const labelSize = Math.min(32, ...names.map(n => size('archivo600', n, 32, area.width * .34)))
  const labelWidth = Math.max(...names.map(n => textWidth('archivo600', n, labelSize)))
  const figureSize = 28
  const figureWidth = Math.max(...figures.map(n => textWidth('mono', n, figureSize)), 28)
  const chartTop = 128, chartHeight = area.height - chartTop - 48
  const barLeft = labelWidth + 16, barWidth = area.width - barLeft - figureWidth - 24
  return { area, titleSize, labelSize, labelWidth, figureSize, figureWidth, chartTop, chartHeight, barLeft, barWidth, rowHeight: chartHeight / show }
}
export function Device({ object, events, box, tokens, frame }: DeviceProps) {
  const s = barRaceState(object, events, frame)
  if (!s.visible) return null
  const g = geometry(box, s.names, s.title, s.show, object.dataset!.rows.map(r => String(r.value)))
  const { area } = g
  const content = <div data-device="bar_race" style={{ position: 'absolute', left: isRegion(box) ? 0 : area.left, top: isRegion(box) ? 0 : area.top, width: area.width, height: area.height, opacity: s.opacity, color: tokens.cream }}>
    <div style={{ fontFamily: HOUSE_FONTS.display, fontSize: g.titleSize, lineHeight: 1.1 }}>{s.title}</div>
    <div data-period={s.period} style={{ position: 'absolute', top: 56, fontFamily: HOUSE_FONTS.data, fontSize: 48, lineHeight: 1 }}>{s.period}</div>
    <div style={{ position: 'absolute', top: g.chartTop, width: area.width, height: g.chartHeight, overflow: 'hidden' }}>
      {s.rows.filter(r => r.opacity > 0).map(row => <div key={row.name} data-name={row.name} style={{ position: 'absolute', top: row.position * g.rowHeight, height: g.rowHeight - 8, width: area.width, opacity: row.opacity }}>
        <span style={{ position: 'absolute', top: 0, fontFamily: HOUSE_FONTS.dek, fontSize: g.labelSize, lineHeight: 1 }}>{row.name}</span>
        <div data-bar={row.name} style={{ position: 'absolute', left: g.barLeft, top: 0, width: row.length * g.barWidth, height: Math.max(12, g.rowHeight - 16), background: row.name === s.selected ? tokens.mint : tokens.cream }} />
        {row.value !== undefined && <span data-value={row.value} style={{ position: 'absolute', left: g.barLeft + g.barWidth + 16, top: 0, fontFamily: HOUSE_FONTS.data, fontSize: g.figureSize, lineHeight: 1 }}>{row.value}</span>}
      </div>)}
    </div>
    <div style={{ position: 'absolute', bottom: 0, fontFamily: HOUSE_FONTS.data, fontSize: 28, lineHeight: 1 }}>{s.unit} · {s.producerLabel}</div>
  </div>
  return isRegion(box) ? <RegionFit box={box} natural={{ width: area.width, height: area.height }}>{content}</RegionFit> : content
}
