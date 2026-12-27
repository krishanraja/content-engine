/** Idea rebuilt from HyperFrames registry/components/before-after-wipe,
 * commit 199c12c743425dcdbef7feecef6284c3b3998b9e, Apache-2.0. No code reused. */
import React from 'react'
import { Img } from 'remotion'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords } from '../../../house/metrics'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { Box, DeviceProps } from '../types'
import type { Params } from './schema'
import { compareState } from './state'

export function printedDate(date: string): string {
  const [year, month, day] = date.split('-').map(Number)
  return `${day} ${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][month! - 1]} ${year}`
}
function labelPlan(side: Params['before'], width: number, size: number) {
  while (size > 28 && (wrapWords('archivo700', side.label, size, width).length > 2 || side.label.split(/\s+/).some(w => textWidth('archivo700', w, size) > width))) size--
  const words = wrapWords('archivo700', side.label, size, width).map(l => l.join(' '))
  const provenance = `${side.source} · ${printedDate(side.date)}`
  const source = textWidth('mono', provenance, 28) <= width ? [provenance] : [...wrapWords('mono', side.source, 28, width).map(l => l.join(' ')), printedDate(side.date)]
  return { words, source, size, height: words.length * size * 1.2 + 8 + source.length * 34 }
}
export function compareLayout(box: Box, params: Params) {
  const wide = box.width === 1920 && box.height === 1080
  const tall = box.width === 1080 && box.height === 1920
  const area = wide ? { left: 96, top: 96, width: 1728, height: 684 } : tall ? { left: 60, top: 280, width: 800, height: 770 } : { ...box }
  const ratio = params.before.image.pixelWidth / params.before.image.pixelHeight
  let width = Math.min(wide ? area.width - 584 : area.width, area.height * ratio)
  let height = width / ratio
  // Beside a narrow picture the labels may run wider than its halves, so long words do not shrink it.
  const under = () => Math.min(area.width / 2 - 16, Math.max(width / 2 - 16, 300))
  let labelWidth = wide ? (area.width - width) / 2 - 32 : under()
  let before = labelPlan(params.before, labelWidth, wide || tall ? 44 : 30)
  let after = labelPlan(params.after, labelWidth, wide || tall ? 44 : 30)
  if (!wide) {
    // Re-measure labels whenever the contained screenshot loses width.
    for (let i = 0; i < 20; i++) {
      const available = area.height - 20 - Math.max(before.height, after.height)
      if (height <= available) break
      height = Math.max(1, available); width = Math.min(area.width, height * ratio); height = width / ratio
      labelWidth = under()
      before = labelPlan(params.before, labelWidth, tall ? 44 : 30)
      after = labelPlan(params.after, labelWidth, tall ? 44 : 30)
    }
  }
  const blockHeight = wide ? height : height + 20 + Math.max(before.height, after.height)
  const picture = { left: area.left + (area.width - width) / 2, top: area.top + (area.height - blockHeight) / 2, width, height }
  return { area, picture, before, after, labelWidth, wide,
    beforeBox: { left: wide ? area.left : Math.min(picture.left, picture.left + width / 2 - 16 - labelWidth), top: wide ? picture.top + (height - before.height) / 2 : picture.top + height + 20 },
    afterBox: { left: wide ? picture.left + width + 32 : picture.left + width / 2, top: wide ? picture.top + (height - after.height) / 2 : picture.top + height + 20 } }
}
export function Device({ object, events, box, tokens, frame }: DeviceProps) {
  const state = compareState(object, events, frame)
  if (!state.visible) return null
  const layout = compareLayout(box, state.params)
  const { picture, wide } = layout
  const horizontal = state.params.direction === 'x'
  const edge = state.edge * (horizontal ? picture.width : picture.height)
  const label = (key: 'before' | 'after') => {
    if (!(key === 'before' ? state.beforeVisible : state.afterVisible)) return null
    const plan = layout[key], at = key === 'before' ? layout.beforeBox : layout.afterBox
    return <div data-label={key} style={{ position: 'absolute', ...at, width: layout.labelWidth, textAlign: wide && key === 'before' ? 'right' : 'left', color: key === 'after' ? tokens.mint : tokens.cream }}>
      <div style={{ fontFamily: HOUSE_FONTS.structure, fontWeight: 700, fontSize: plan.size, lineHeight: '1.2' }}>{plan.words.map((s, i) => <div key={i}>{s}</div>)}</div>
      <div style={{ marginTop: 8, fontFamily: HOUSE_FONTS.data, fontSize: 28, lineHeight: '34px' }}>{plan.source.map((s, i) => <div key={i}>{s}</div>)}</div>
    </div>
  }
  const content = <div data-device="compare_wipe" style={{ opacity: state.opacity }}>
    <div data-picture="" style={{ position: 'absolute', ...picture, overflow: 'hidden', borderRadius: 12 }}>
      <Img src={state.params.before.image.src} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'contain' }} />
      <div data-after-edge={edge} style={{ position: 'absolute', inset: 0, clipPath: horizontal ? `inset(0 0 0 ${edge}px)` : `inset(${edge}px 0 0 0)` }}>
        <Img src={state.params.after.image.src} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'contain' }} />
      </div>
      {state.amount > 0 && state.amount < 1 && <div data-line={edge} style={{ position: 'absolute', backgroundColor: tokens.cream, boxSizing: 'content-box',
        ...(horizontal ? { left: edge - 8, top: 0, width: 8, height: '100%', borderLeft: `4px solid ${tokens.ink}`, borderRight: `4px solid ${tokens.ink}` } : { top: edge - 8, left: 0, height: 8, width: '100%', borderTop: `4px solid ${tokens.ink}`, borderBottom: `4px solid ${tokens.ink}` }) }} />}
    </div>{label('before')}{label('after')}
  </div>
  if (isRegion(box)) {
    const local = { ...box, left: 0, top: 0 }
    return <RegionFit natural={local} box={local}>{content}</RegionFit>
  }
  return content
}
