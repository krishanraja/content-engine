/** Idea: HyperFrames chart-story and data-chart, commit 199c12c743425dcdbef7feecef6284c3b3998b9e,
 * Apache-2.0. Independently rebuilt as a dataset-driven ve device; no upstream code or demo data. */
import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { DeviceProps } from '../types'
import { chartState } from './state'

export function chartLayout(w: number, h: number, tall: boolean) {
  return { x: w * (tall ? .19 : .16), y: h * (tall ? .25 : .26), width: w * (tall ? .65 : .74),
    height: h * (tall ? .44 : .42), callY: h * .83 }
}
export function Device(props: DeviceProps) {
  const { object, events, frame, tokens, aspect, box } = props
  const s = chartState(object, events, frame)
  if (!s.visible) return null
  const tall = aspect === '9:16'
  const w = box.width, h = box.height
  const l = chartLayout(w, h, tall)
  const values = s.rows.map(r => r.value)
  const low = s.kind === 'line' ? Math.min(...values) : Math.min(0, ...values)
  const high = s.kind === 'line' ? Math.max(...values) : Math.max(0, ...values)
  const span = high - low || 1
  const y = (v: number) => l.y + l.height * (1 - (v - low) / span)
  const x = (v: number) => l.x + l.width * (v - low) / span
  const zeroY = y(0), zeroX = x(0)
  const step = (s.kind === 'bars' ? l.height : l.width) / s.rows.length
  const points = s.rows.map((r, i) => ({
    x: s.kind === 'bars' ? x(r.value * s.fills[i]!) : l.x + step * (i + .5),
    y: s.kind === 'bars' ? l.y + step * (i + .5) : y(s.kind === 'line' ? low + (r.value - low) * s.fills[i]! : r.value * s.fills[i]!),
  }))
  const called = points[s.order.indexOf(s.callout.row)]!
  const drawing = <svg data-device="data_chart" width={w} height={h} style={{ position: 'absolute', left: isRegion(box) ? 0 : box.left,
    top: isRegion(box) ? 0 : box.top, opacity: s.opacity, overflow: 'hidden' }}>
    <rect width={w} height={h} fill={tokens.ink}/>
    <g fill={tokens.cream} fontFamily={HOUSE_FONTS.data} transform={`translate(0 ${(1-s.enter)*24})`}>
      <text x={w*.07} y={h*.1} fontSize={tall ? 54 : 64} fontFamily={HOUSE_FONTS.display} textLength={w*.86} lengthAdjust="spacingAndGlyphs">{s.title}</text>
      <text x={w*.07} y={h*.16} fontSize={30}>{s.dataset.unit}</text>
      <path d={s.kind === 'bars' ? `M${zeroX} ${l.y}V${l.y+l.height}` : `M${l.x} ${s.kind === 'line' ? l.y+l.height : zeroY}H${l.x+l.width}`} stroke={tokens.cream} strokeWidth={2}/>
      {s.kind === 'line' && <g fontSize={40} textAnchor="end">
        <text x={l.x-16} y={l.y+14}>{high}</text><text x={l.x-16} y={l.y+l.height+14}>{low}</text>
      </g>}
      {s.rows.map((r, i) => {
        const pt = points[i]!, complete = s.fills[i] === 1
        const selected = s.selected === r.label
        const colour = selected && s.emphasis > 0 ? tokens.mint : tokens.cream
        return <g key={r.label} data-row={r.label} opacity={s.selected && !selected ? 1-s.emphasis*.72 : 1} fill={colour}>
          {s.kind === 'bars' ? <rect data-mark="" x={Math.min(zeroX,pt.x)} y={pt.y-step*.19} width={Math.abs(pt.x-zeroX)} height={step*.38}/>
            : s.kind === 'columns' ? <rect data-mark="" x={pt.x-step*.23} y={Math.min(zeroY,pt.y)} width={step*.46} height={Math.abs(pt.y-zeroY)}/>
            : <>
              {i > 0 && <path d={`M${points[i-1]!.x} ${points[i-1]!.y}L${pt.x} ${pt.y}`} fill="none" stroke={colour} strokeWidth={5} opacity={s.fills[i]}/>} 
              <circle data-mark="" cx={pt.x} cy={pt.y} r={8*s.fills[i]!}/>
            </>}
          <text x={s.kind === 'bars' ? l.x-20 : pt.x} y={s.kind === 'bars' ? pt.y+10 : l.y+l.height+55}
            textAnchor={s.kind === 'bars' ? 'end' : 'middle'} fontSize={28}
            textLength={s.kind === 'bars' ? l.x-35 : Math.min(step-8,r.label.length*17)} lengthAdjust="spacingAndGlyphs">{r.label}</text>
          {complete && <text data-figure={r.label} x={s.kind === 'bars' ? pt.x : pt.x} y={s.kind === 'bars' ? pt.y-28 : pt.y-24}
            fontSize={40} textAnchor="middle" fontFamily={HOUSE_FONTS.display}>{String(r.value)}</text>}
        </g>
      })}
      {s.marked && <g data-callout-row={s.callout.row} data-landed={s.mark === 1} fill={tokens.mint}>
        <path d={`M${called.x} ${called.y-18}L${called.x} ${l.callY-44}L${w*.5} ${l.callY-44}`}
          pathLength={1} stroke={tokens.mint} strokeWidth={3} fill="none" strokeDasharray={1} strokeDashoffset={1-s.mark}/>
        <text x={w*.5} y={l.callY} textAnchor="middle" fontSize={40} opacity={s.mark}
          textLength={Math.min(w*.85,s.callout.text.length*22)} lengthAdjust="spacingAndGlyphs">{s.callout.text}</text>
      </g>}
      <text x={w*.07} y={h*.95} fontSize={28} textLength={Math.min(w*.86,s.dataset.producerLabel.length*17)} lengthAdjust="spacingAndGlyphs">{s.dataset.producerLabel}</text>
    </g>
  </svg>
  return isRegion(box) ? <RegionFit natural={{width:w,height:h}} box={box}>{drawing}</RegionFit> : drawing
}
