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
  // Every view the camera rests in, with all that will be shown before it leaves, whatever the frame.
  const every = stateAt(events, object.obj, Number.POSITIVE_INFINITY).fired
  const leaves = [...every.filter(e => e.verb === 'move'), undefined]
  const rests = leaves.map((leave, i) => {
    const before = leave ? every.slice(0, every.indexOf(leave)) : every
    return { view: view(i ? leaves[i - 1]!.toState : params.start),
      shown: new Set(before.filter(e => e.verb === 'add').map(e => e.toState)),
      connections: [...new Set(before.filter(e => e.verb === 'connect').map(e => e.toState))] }
  })
  // How much of each resting view the camera stands in now. The shares add to one.
  let weights: number[] = rests.map((_, i) => i === 0 ? 1 : 0), left: EngineEvent | undefined, leg = 0
  const stand = (at: number) => { const p = left ? progress(at - left.atFrame, 18) : 1; return weights.map((w, i) => w * (1 - p) + (i === leg ? p : 0)) }
  for (const e of fired) if (e.verb === 'move') { weights = stand(e.atFrame); left = e; leg += 1 }
  weights = stand(frame)
  const alpha = !visibility ? 0 : visibility.verb === 'exit' ? 1 - progress(frame - visibility.atFrame, MOTION.exitFrames) : progress(frame - visibility.atFrame, MOTION.enterFrames)
  return { params, places, unit: object.dataset?.unit, source: object.dataset?.producerLabel, camera, rests, weights, shown, connections, highlight, alpha: frame < object.fromFrame || frame >= object.toFrame ? 0 : alpha }
}
