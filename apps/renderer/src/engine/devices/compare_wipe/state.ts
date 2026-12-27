import { EXIT, MOTION, progress, stateAt } from '../../clock'
import type { EngineObject, EngineEvent } from '../../props'
import { ParamsSchema } from './schema'

// Cues precede their spoken landing by exactly 18 frames in every motion profile.
export const MOVE_FRAMES = 18
const targets = { before: 0, half: 0.5, after: 1 } as const
export function compareState(object: EngineObject, events: readonly EngineEvent[], frame: number) {
  const parsed = ParamsSchema.safeParse(object.params)
  if (!parsed.success) throw new Error(`compare_wipe: ${parsed.error.issues.map(i => `${i.path.join('.')}: ${i.message}`).join('; ')}`)
  const { fired } = stateAt(events, object.obj, frame)
  let from = 0, to = 0, start = 0
  let enter: EngineEvent | undefined, exit: EngineEvent | undefined
  const valueAt = (at: number) => from + (to - from) * progress(at - start, MOVE_FRAMES, t => t)
  for (const event of fired) {
    if (event.verb === 'enter') {
      if (event.toState !== 'before') throw new Error('compare_wipe: unknown enter state; use before')
      enter = event; exit = undefined; from = 0; to = 0; start = event.atFrame
    } else if (event.verb === 'move') {
      if (!Object.hasOwn(targets, event.toState)) throw new Error('compare_wipe: unknown move state; use before, half or after')
      from = valueAt(event.atFrame); to = targets[event.toState as keyof typeof targets]; start = event.atFrame
    } else if (event.verb === 'exit') {
      if (event.toState !== 'hidden') throw new Error('compare_wipe: unknown exit state; use hidden')
      exit = event
    } else throw new Error(`compare_wipe: unsupported verb ${event.verb}`)
  }
  const amount = valueAt(exit ? Math.min(frame, exit.atFrame) : frame)
  const opacity = (enter ? Math.min(1, Math.max(0, progress(frame - enter.atFrame, MOTION.enterFrames))) : 0) * (exit ? 1 - progress(frame - exit.atFrame, MOTION.exitFrames, EXIT) : 1)
  return { params: parsed.data, amount, edge: 1 - amount, line: 1 - amount,
    beforeVisible: 1 - amount >= 1 / 3 - 1e-10, afterVisible: amount >= 1 / 3 - 1e-10,
    opacity, visible: !!enter && opacity > 0 && frame >= object.fromFrame && frame < object.toFrame }
}
