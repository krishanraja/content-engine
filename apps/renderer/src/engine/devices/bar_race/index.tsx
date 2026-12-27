/** Idea: HyperFrames registry/blocks/bar-chart-race, commit 199c12c743425dcdbef7feecef6284c3b3998b9e,
 * Apache-2.0. Independently implemented sourced ranks; no upstream code or demo data. */
import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords } from '../../../house/metrics'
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
export function geometry(box: Box, names: string[], title: string, show: number, figures: string[], periods = ['2024'], unit = '', source = '') {
  const area = drawingBox(box)
  const whole = box.width === 1080 && box.height === 1920 || box.width === 1920 && box.height === 1080
  let titleSize = whole ? 80 : 44
  const periodUnits = Math.max(...periods.map(p => textWidth('anton', p, 1)))
  let titleWidth = 0
  let titleLines: string[] = []
  for (;;) {
    titleWidth = area.width - periodUnits * titleSize - 32
    titleLines = wrapWords('anton', title, titleSize, titleWidth).map(line => line.join(' '))
    if (titleLines.length <= 2 && titleLines.every(line => textWidth('anton', line, titleSize) <= titleWidth) || titleSize <= 28) break
    titleSize -= 2
  }
  const titleHeight = titleLines.length * titleSize * 1.1
  const unitSize = Math.min(whole ? 34 : 28, area.width / Math.max(1, textWidth('archivo600', unit, 1)))
  const unitTop = titleHeight + 8
  const sourceSize = Math.min(28, area.width / Math.max(1, textWidth('mono', source, 1)))
  const sourceTop = area.height - sourceSize
  const chartTop = unitTop + unitSize + 16
  const chartHeight = sourceTop - 8 - chartTop
  const rowHeight = chartHeight / show
  const barHeight = Math.min(110, rowHeight * .72)
  const labelSize = Math.max(28, Math.min(whole ? 34 : 28, ...names.map(n => area.width * .34 / textWidth('archivo600', n, 1))))
  const labelWidth = Math.max(...names.map(n => textWidth('archivo600', n, labelSize)))
  const figureSize = Math.min(whole ? 56 : 30, rowHeight - 8)
  const answerSize = Math.min(whole ? 88 : 44, rowHeight - 8)
  const figureWidth = Math.max(...figures.map(n => textWidth('anton', n, answerSize)), 28)
  const barLeft = labelWidth + 12
  const barWidth = area.width - barLeft - figureWidth - 12
  return { area, titleSize, titleWidth, titleLines, titleHeight, unitSize, unitTop, sourceSize, sourceTop,
    labelSize, labelWidth, figureSize, answerSize, figureWidth, chartTop, chartHeight, barLeft, barWidth, rowHeight, barHeight }
}
export function Device({ object, events, box, tokens, frame }: DeviceProps) {
  const s = barRaceState(object, events, frame)
  if (!s.visible) return null
  const g = geometry(box, s.names, s.title, s.show, object.dataset!.rows.map(r => String(r.value)), s.periods, s.unit, s.producerLabel)
  const { area } = g
  const grey = `color-mix(in srgb, ${tokens.cream} 50%, ${tokens.ink})`
  const content = <div data-device="bar_race" style={{ position: 'absolute', left: isRegion(box) ? 0 : area.left, top: isRegion(box) ? 0 : area.top, width: area.width, height: area.height, opacity: s.opacity, color: tokens.cream }}>
    <div data-title="" style={{ width: g.titleWidth, fontFamily: HOUSE_FONTS.display, fontSize: g.titleSize, lineHeight: 1.1 }}>{g.titleLines.map((line, i) => <div key={i}>{line}</div>)}</div>
    <div data-period={s.period} style={{ position: 'absolute', right: 0, top: 0, fontFamily: HOUSE_FONTS.display, fontSize: g.titleSize, lineHeight: 1.1 }}>{s.period}</div>
    <div data-unit="" style={{ position: 'absolute', top: g.unitTop, fontFamily: HOUSE_FONTS.structure, fontSize: g.unitSize, lineHeight: 1, whiteSpace: 'nowrap' }}>{s.unit}</div>
    <div style={{ position: 'absolute', top: g.chartTop, width: area.width, height: g.chartHeight, overflow: 'hidden' }}>
      {s.rows.filter(r => r.opacity > 0).sort((a, b) => Number(a.name === s.selected) - Number(b.name === s.selected)).map(row => {
        const selected = row.name === s.selected
        const figureSize = selected ? g.answerSize : g.figureSize
        return <div key={row.name} data-name={row.name} style={{ position: 'absolute', top: row.position * g.rowHeight, height: g.rowHeight, width: area.width, opacity: row.opacity }}>
          <span style={{ position: 'absolute', right: area.width - g.labelWidth, top: g.rowHeight / 2 - g.labelSize / 2, fontFamily: HOUSE_FONTS.structure, fontSize: g.labelSize, lineHeight: 1, whiteSpace: 'nowrap', background: selected ? tokens.ink : undefined }}>{row.name}</span>
          <div data-bar={row.name} style={{ position: 'absolute', left: g.barLeft, top: (g.rowHeight - g.barHeight) / 2, width: row.length * g.barWidth, height: g.barHeight, background: selected ? tokens.mint : grey }} />
          {row.value !== undefined && <span data-value={row.value} style={{ position: 'absolute', left: g.barLeft + row.length * g.barWidth + 12, top: g.rowHeight / 2 - figureSize / 2, fontFamily: HOUSE_FONTS.display, fontSize: figureSize, lineHeight: 1, color: selected ? tokens.mint : tokens.cream, background: selected ? tokens.ink : undefined }}>{row.value}</span>}
        </div>
      })}
    </div>
    <div data-source="" style={{ position: 'absolute', top: g.sourceTop, fontFamily: HOUSE_FONTS.data, fontSize: g.sourceSize, lineHeight: 1, whiteSpace: 'nowrap' }}>{s.producerLabel}</div>
  </div>
  return isRegion(box) ? <RegionFit box={box} natural={{ width: area.width, height: area.height }}>{content}</RegionFit> : content
}
