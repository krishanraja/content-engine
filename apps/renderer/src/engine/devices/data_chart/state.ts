import { MOTION, progress } from '../../clock'
import { overlayState } from '../../kit/overlay'
import type { EngineObject, EngineEvent } from '../../props'
import { ParamsSchema } from './schema'

export function chartState(object: EngineObject, events: readonly EngineEvent[], frame: number) {
  const p = ParamsSchema.parse(object.params)
  const d = object.dataset
  if (!d || !d.rows.length) throw new Error('data_chart needs a dataset')
  if (!d.producerLabel.trim()) throw new Error('data_chart needs a source')
  if (new Set(d.rows.map(r => r.label)).size !== d.rows.length || d.rows.some(r => !Number.isFinite(r.value)))
    throw new Error('data_chart needs unique rows with finite values')
  const rows = p.order.map(label => {
    const row = d.rows.find(r => r.label === label)
    if (!row) throw new Error(`Unknown row: ${label}`)
    return row
  })
  if (!p.order.includes(p.callout.row)) throw new Error(`Unknown row: ${p.callout.row}`)
  const numbers = p.callout.text.match(/[-+]?\d[\d,]*(?:\.\d+)?/g) ?? []
  if (numbers.some(n => !d.rows.some(r => r.value === Number(n.replaceAll(',', '')))))
    throw new Error('Callout number is not in the dataset')
  for (const e of events.filter(e => e.obj === object.obj)) {
    if (e.verb === 'highlight' && !p.order.includes(e.toState)) throw new Error(`Unknown row: ${e.toState}`)
    if (e.verb === 'mark' && e.toState !== 'callout') throw new Error('data_chart mark expects callout')
  }
  const visibility = overlayState(object, events, frame)
  const cues = visibility.fired.filter(e => e.atFrame >= (visibility.entrance?.atFrame ?? Infinity))
  const last = (verb: string) => cues.findLast(e => e.verb === verb)
  const fill = last('fill'), highlight = last('highlight'), mark = last('mark')
  return { ...visibility, ...p, dataset: d, rows,
    fills: rows.map((_, i) => fill ? progress(frame - fill.atFrame - i * MOTION.staggerFrames, MOTION.countFrames) : 0),
    selected: highlight?.toState,
    emphasis: highlight ? progress(frame - highlight.atFrame, MOTION.slapFrames) : 0,
    // Spoken-word cues are authored ten frames before the landing, independent of motion style.
    mark: mark ? progress(frame - mark.atFrame, 10) : 0,
    marked: !!mark,
  }
}
