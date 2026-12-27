import { MOTION, progress, stateAt } from '../../clock'
import type { DeviceProps } from '../types'
import { ParamsSchema } from './schema'

export function hubState({ object, events, frame }: Pick<DeviceProps, 'object' | 'events' | 'frame'>) {
  const params = ParamsSchema.parse(object.params)
  const ids = new Set(params.nodes.map(n => n.id))
  for (const e of events.filter(e => e.obj === object.obj)) {
    if ((e.verb === 'connect' || e.verb === 'highlight') && !ids.has(e.toState)) throw new Error(`Unknown node id: ${e.toState}`)
  }
  for (const item of [params.centre, ...params.nodes]) {
    if (item.row !== undefined && (!object.dataset?.producerLabel.trim() || !object.dataset.rows.some(r => r.label === item.row && Number.isFinite(r.value)))) {
      throw new Error(`Figure needs a sourced dataset row: ${item.row}`)
    }
  }
  const { fired } = stateAt(events, object.obj, frame)
  const enter = fired.findLast(e => e.verb === 'enter')
  const active = fired.filter(e => enter && e.atFrame >= enter.atFrame)
  const exit = active.findLast(e => e.verb === 'exit')
  const out = exit ? progress(frame - exit.atFrame, MOTION.exitFrames) : 0
  const highlight = active.findLast(e => e.verb === 'highlight')
  return { params, visible: !!enter && out < 1 && frame >= object.fromFrame && frame < object.toFrame,
    enter: enter ? progress(frame - enter.atFrame, MOTION.enterFrames) : 0, out,
    highlighted: highlight?.toState, highlight: highlight ? progress(frame - highlight.atFrame, MOTION.slapFrames) : 0,
    nodes: params.nodes.map(n => {
      const cue = active.find(e => e.verb === 'connect' && e.toState === n.id)
      const age = cue ? frame - cue.atFrame : -1
      return { id: n.id, line: cue ? progress(age, 6) * (1 - out) : 0,
        land: cue ? progress(age - 6, 6) : 0, visible: !!cue && age > 6 }
    }) }
}
