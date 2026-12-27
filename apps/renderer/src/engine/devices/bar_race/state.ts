import { progress, stateAt } from '../../clock'
import { overlayState } from '../../kit/overlay'
import type { EngineEvent, EngineObject } from '../../props'
import { ParamsSchema } from './schema'

export const MOVE_FRAMES = 18
interface Mark { name: string; position: number; length: number; opacity: number }
export function barRaceState(object: EngineObject, events: readonly EngineEvent[], frame: number) {
  const params = ParamsSchema.parse(object.params)
  const data = object.dataset
  if (!data?.producerLabel.trim() || !data.unit.trim()) throw new Error('bar_race requires a source and unit')
  const periods = new Map(params.periods.map(p => [p, new Map<string, number>()]))
  for (const row of data.rows) {
    const [period, name, extra] = row.label.split('|')
    const rows = periods.get(period!)
    if (!rows || !params.names.includes(name!) || extra !== undefined) throw new Error(`Unknown bar_race row: ${row.label}`)
    if (rows.has(name!)) throw new Error(`Repeated bar_race row: ${row.label}`)
    if (!Number.isFinite(row.value) || row.value < 0) throw new Error('bar_race values must be finite and nonnegative')
    rows.set(name!, row.value)
  }
  for (const [period, rows] of periods) if (!rows.size) throw new Error(`Period has no rows: ${period}`)
  for (const cue of events.filter(e => e.obj === object.obj)) {
    if (cue.verb === 'move' && !periods.has(cue.toState)) throw new Error(`Unknown bar_race period: ${cue.toState}`)
    if (cue.verb === 'highlight' && !params.names.includes(cue.toState)) throw new Error(`Unknown bar_race name: ${cue.toState}`)
  }
  const maximum = Math.max(...data.rows.map(r => r.value), 1)
  const target = (period: string): Mark[] => {
    const rows = periods.get(period)!
    const ranked = params.names.filter(n => rows.has(n)).sort((a, b) => rows.get(b)! - rows.get(a)!).slice(0, params.show)
    return params.names.map(name => ({ name, position: ranked.includes(name) ? ranked.indexOf(name) : params.show,
      length: rows.has(name) ? rows.get(name)! / maximum : 0, opacity: ranked.includes(name) ? 1 : 0 }))
  }
  let period = params.periods[0]!
  let marks = target(period)
  let transition: { from: Mark[]; to: Mark[]; period: string; at: number } | undefined
  const advance = (at: number) => {
    if (!transition) return
    const t = progress(at - transition.at, MOVE_FRAMES, x => x)
    marks = transition.from.map((m, i) => {
      const dest = transition!.to[i]!
      return { name: m.name, position: m.position + (dest.position - m.position) * t,
        length: m.length + (dest.length - m.length) * t, opacity: m.opacity + (dest.opacity - m.opacity) * t }
    })
    if (t === 1) { period = transition.period; transition = undefined }
  }
  let selected: string | undefined
  for (const cue of stateAt(events, object.obj, frame).fired) {
    advance(cue.atFrame)
    if (cue.verb === 'enter') { period = params.periods[0]!; marks = target(period); transition = undefined; selected = undefined }
    if (cue.verb === 'move') transition = { from: marks.map(m => ({ ...m })), to: target(cue.toState), period: cue.toState, at: cue.atFrame }
    if (cue.verb === 'highlight') selected = cue.toState
  }
  advance(frame)
  return { ...overlayState(object, events, frame), ...params, period, maximum, selected,
    rows: marks.map(m => ({ ...m, value: periods.get(period)!.get(m.name) })), unit: data.unit, producerLabel: data.producerLabel }
}
