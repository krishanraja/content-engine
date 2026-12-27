import { MOTION, progress, stateAt } from '../../clock'
import type { EngineEvent, EngineObject } from '../../props'
import { ParamsSchema } from './schema'
export function hubState(object: EngineObject, events: readonly EngineEvent[], frame: number) {
  const params = ParamsSchema.parse(object.params)
  const ids = params.nodes.map(n => n.id)
  const fired = stateAt(events, object.obj, frame).fired
  const enter = fired.filter(e => e.verb === 'enter').at(-1)
  const active = enter ? fired.filter(e => e.atFrame >= enter.atFrame) : []
  const connected = new Set<string>()
  for (const e of active) {
    if (e.verb === 'connect' || e.verb === 'highlight') {
      if (!ids.includes(e.toState)) throw new Error(`Unknown node id: ${e.toState}`)
      if (e.verb === 'connect') {
        if (connected.has(e.toState)) throw new Error(`Repeated connection id: ${e.toState}`)
        connected.add(e.toState)
      } else if (!connected.has(e.toState)) throw new Error(`Node not connected: ${e.toState}`)
    }
  }
  const exit = active.filter(e => e.verb === 'exit').at(-1)
  const out = exit ? progress(frame - exit.atFrame, MOTION.exitFrames) : 0
  const highlight = active.filter(e => e.verb === 'highlight').at(-1)
  return { params, visible: !!enter && out < 1 && frame < object.toFrame, out,
    enter: enter ? progress(frame - enter.atFrame, MOTION.enterFrames) : 0,
    highlight: highlight?.toState, emphasis: highlight ? progress(frame - highlight.atFrame, MOTION.slapFrames) : 0,
    nodes: ids.map(id => {
      const cue = active.find(e => e.verb === 'connect' && e.toState === id)
      return { id, line: cue ? progress(frame - cue.atFrame, 6) * (1 - out) : 0,
        land: cue ? progress(frame - cue.atFrame - 6, 6) : 0 }
    }) }
}
