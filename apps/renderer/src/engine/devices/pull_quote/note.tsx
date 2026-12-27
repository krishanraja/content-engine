import React from 'react'
import { HOUSE_FONTS } from '../../../house/geometry'
import { textWidth, wrapWords } from '../../../house/metrics'
import { isRegion } from '../../kit/layout'
import { RegionFit } from '../../kit/regionFit'
import type { DeviceProps } from '../types'
import { pullQuoteState } from './state'

// Measure each word once; phrase segments include spaces and never influence wrapping.
export function noteLayout(quote: string, attribution: string, date: string, note: { from: number; to: number; text: string }, box: DeviceProps['box'], aspect: DeviceProps['aspect'], producer?: string) {
  const full = box.left === 0 && box.top === 0 && ((box.width === 1080 && box.height === 1920) || (box.width === 1920 && box.height === 1080))
  const area = full ? aspect === '9:16' ? { left: 60, top: 280, width: 800, height: 770 } : { left: 96, top: 96, width: 1728, height: 684 } : box
  const large = full || area.width > 1000
  const noteSize = large ? 48 : 30
  const creditSize = 28
  const max = full ? aspect === '9:16' ? 84 : 104 : 48
  for (let size = max; size >= 28; size--) {
    const width = area.width - 56
    const lines = wrapWords('archivo600', quote, size, width)
    const lh = size * 1.4
    const words: { text: string; index: number; row: number; x: number; y: number; width: number }[] = []
    lines.forEach((line, row) => { let x = 8; line.forEach(text => {
      const w = textWidth('archivo600', text, size)
      words.push({ text, index: words.length, row, x, y: row * lh, width: w })
      x += w + textWidth('archivo600', ' ', size)
    }) })
    if (words.some(w => w.x + w.width > area.width - 48)) continue
    const bars = lines.flatMap((_, row) => {
      const marked = words.filter(w => w.row === row && w.index >= note.from && w.index <= note.to)
      if (!marked.length) return []
      const first = marked[0]!, last = marked[marked.length - 1]!
      // Deep enough to hold the tails of letters such as p and g.
      return [{ x: first.x - 8, y: first.y, width: last.x + last.width - first.x + 16, height: size * 1.1 }]
    })
    const end = bars[bars.length - 1]!
    const finalRow = words[note.to]!.row === lines.length - 1
    const noteWidth = textWidth('archivo600', note.text, noteSize)
    const noteY = lines.length * lh + 28
    const routeX = area.width - 40
    // On the last row the line drops from the bar; the note starts under it, or slides left until it fits.
    const drop = end.x + end.width / 2
    const noteX = finalRow ? Math.min(drop, area.width - noteWidth) : routeX - noteWidth
    if (noteX < 0 || noteX + noteWidth > area.width) continue
    const credits = textWidth('mono', `${attribution} · ${date}`, creditSize) <= area.width - 8
      ? [`${attribution} · ${date}`] : [...wrapWords('mono', attribution, creditSize, area.width - 8).map(l => l.join(' ')), date]
    if (producer) credits.push(...wrapWords('mono', producer, creditSize, area.width - 8).map(l => l.join(' ')))
    if (credits.some(t => textWidth('mono', t, creditSize) > area.width - 8)) continue
    const creditY = noteY + noteSize * 1.4 + 28
    const height = creditY + credits.length * 39
    if (height > area.height) continue
    const startX = finalRow ? drop : end.x + end.width - 8
    const startY = end.y + end.height
    const gapY = end.y + size * 1.28
    const points = finalRow ? [[startX, startY], [startX, noteY]]
      : [[startX, startY], [startX, gapY], [routeX, gapY], [routeX, noteY]]
    return { area, size, lh, words, bars, noteSize, noteX, noteY, noteWidth, creditY, credits, height, points, region: isRegion(box) }
  }
  throw new Error('pull_quote note does not fit')
}

export function NoteQuote(props: DeviceProps) {
  const s = pullQuoteState(props.object, props.events, props.frame)
  const l = noteLayout(s.quote, s.attribution, s.date, s.note!, props.box, props.aspect, s.producerLabel)
  const total = l.bars.reduce((sum, b) => sum + b.width, 0)
  let used = 0
  const content = <div data-device="pull_quote" data-note-mode="" style={{ position: 'absolute', left: l.region ? 0 : l.area.left, top: (l.region ? 0 : l.area.top) + (l.area.height - l.height) / 2, width: l.area.width, height: l.height, opacity: s.opacity }}>
    {l.bars.map((bar, i) => {
      const fraction = Math.max(0, Math.min(1, (s.phraseProgress * total - used) / bar.width)); used += bar.width
      return <div key={i} data-phrase-row={i} data-sweep={fraction} style={{ position: 'absolute', left: bar.x, top: bar.y, width: bar.width, height: bar.height, background: props.tokens.mint, clipPath: `inset(0 ${(1 - fraction) * 100}% 0 0)` }} />
    })}
    {l.words.map(w => <span key={w.index} data-word={w.index} style={{ position: 'absolute', left: w.x, top: w.y, fontFamily: HOUSE_FONTS.structure, fontWeight: 600, fontSize: l.size, lineHeight: `${l.size}px`, color: w.index >= s.note!.from && w.index <= s.note!.to && s.phraseProgress === 1 ? props.tokens.ink : props.tokens.inkSoft }}>{w.text}<span aria-hidden="true" data-reveal={s.words[w.index]!.reveal} style={{ position: 'absolute', inset: 0, color: w.index >= s.note!.from && w.index <= s.note!.to && s.phraseProgress === 1 ? props.tokens.ink : props.tokens.cream, opacity: s.words[w.index]!.reveal }}>{w.text}</span><span aria-hidden="true" data-highlight={s.words[w.index]!.highlight} style={{ position: 'absolute', inset: 0, background: props.tokens.mint, color: props.tokens.ink, clipPath: `inset(0 ${(1 - s.words[w.index]!.highlight) * 100}% 0 0)` }}>{w.text}</span></span>)}
    {s.lineProgress > 0 && <svg style={{ position: 'absolute', inset: 0 }} width={l.area.width} height={l.height}>
      <polyline data-connector="" points={l.points.map(p => p.join(',')).join(' ')} fill="none" stroke={props.tokens.cream} strokeWidth={l.noteSize === 48 ? 5 : 3} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - s.lineProgress} />
    </svg>}
    <div data-note="" style={{ position: 'absolute', left: l.noteX, top: l.noteY, fontFamily: HOUSE_FONTS.structure, fontWeight: 600, fontSize: l.noteSize, lineHeight: 1.4, color: props.tokens.cream, opacity: s.noteProgress }}>{s.note!.text}</div>
    <div data-attribution="" style={{ position: 'absolute', left: 8, top: l.creditY, fontFamily: HOUSE_FONTS.data, fontSize: 28, lineHeight: '39px', color: props.tokens.cream, opacity: s.attributionProgress }}>{l.credits.map((text, i) => <div key={i}>{text}</div>)}</div>
  </div>
  return l.region ? <RegionFit natural={{ width: l.area.width, height: l.area.height }} box={props.box}>{content}</RegionFit> : content
}
