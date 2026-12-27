import { MOTION, progress, stateAt } from '../../clock'
import type { EngineEvent, EngineObject } from '../../props'
import { ParamsSchema, type View } from './schema'
export function mapState(object: EngineObject, events: readonly EngineEvent[], frame: number) {
  const parsed = ParamsSchema.safeParse(object.params)
  if (!parsed.success) throw new Error('place_map: invalid coordinates or params: ' + parsed.error.message)
  const params = parsed.data
  if (new Set(params.places.map(p => p.id)).size !== params.places.length) throw new Error('place_map: duplicate id')
  const view = (id: string): View => { const v = params.views[id]; if (!v) throw new Error('place_map: unknown view ' + id); return v }
  const place = (id: string) => { const p = params.places.find(p => p.id === id); if (!p) throw new Error('place_map: unknown id ' + id); return p }
  const places = params.places.map(p => {
    const row = p.row === undefined ? undefined : object.dataset?.rows.find(r => r.label === p.row)
    if (p.row !== undefined && !object.dataset?.producerLabel.trim()) throw new Error('place_map: figure without a source')
    if (p.row !== undefined && !row) throw new Error('place_map: unknown row ' + p.row)
    if (row && (!Number.isFinite(row.value) || row.value < 0)) throw new Error('place_map: invalid figure')
    return { ...p, value: row?.value, figure: row ? `${row.value}` : '' }
  })
  const fired = stateAt(events, object.obj, frame).fired
  let camera = view(params.start), from = camera, target = camera, move: EngineEvent | undefined
  const sample = (at: number) => {
    const p = move ? progress(at - move.atFrame, 18) : 1
    return Object.fromEntries(Object.keys(target).map(k => [k, from[k as keyof View] + (target[k as keyof View] - from[k as keyof View]) * p])) as unknown as View
  }
  const shown = new Map<string, EngineEvent>(), connections: EngineEvent[] = []
  let highlight: EngineEvent | undefined, visibility: EngineEvent | undefined
  for (const e of fired) {
    if (e.verb === 'enter' || e.verb === 'exit') visibility = e
    if (e.verb === 'add') { place(e.toState); if (!shown.has(e.toState)) shown.set(e.toState, e) }
    if (e.verb === 'highlight') { place(e.toState); if (!shown.has(e.toState)) throw new Error('place_map: highlight before add'); highlight = e }
    if (e.verb === 'connect') {
      const ids = e.toState.split('>'); ids.forEach(place)
      if (ids.length !== 2 || ids.some(id => !shown.has(id) || shown.get(id)!.atFrame + 8 > e.atFrame)) throw new Error('place_map: connect requires two landed places')
      connections.push(e)
    }
    if (e.verb === 'move') { from = sample(e.atFrame); target = view(e.toState); move = e }
  }
  camera = sample(frame)
  const alpha = !visibility ? 0 : visibility.verb === 'exit' ? 1 - progress(frame - visibility.atFrame, MOTION.exitFrames) : progress(frame - visibility.atFrame, MOTION.enterFrames)
  return { params, places, unit: object.dataset?.unit, source: object.dataset?.producerLabel, camera, shown, connections, highlight, alpha: frame < object.fromFrame || frame >= object.toFrame ? 0 : alpha }
}
