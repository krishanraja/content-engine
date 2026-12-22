// The radar's clock. Until 2026-12-21 the route judged up to 20 signals and wrote nothing until the last batch was
// back. Its runs took 250 to 299 of the 300 seconds it had, so on nine of the sixteen days from 6 December the platform
// killed it: the readings were paid for, none was saved, and no run was recorded. Now each batch is saved as it comes
// back, no batch starts that could not finish, and what is left is counted as deferred for the next run.

/** What vercel.json gives api/content-opportunities/refresh.ts (tests/control-plane/radar-batches.test.ts holds both). */
export const RADAR_MAX_S = 600
/** A lens call that has not answered by now is dropped, which leaves time to save, answer and record the run. */
export const RADAR_ANSWER_BY_S = 560
/** No batch starts later than this: the slowest whole run seen judged four batches in 299 seconds. */
export const RADAR_LAST_START_S = 420

export interface BatchResult<T> { done: T[]; deferred: T[] }

/** Judge and save `items` one batch at a time, starting none after `lastStartS`. `judge` is told how long it may take. */
export async function inBatches<T, R>(items: T[], opts: {
  size: number
  startedAt: number
  judge: (batch: T[], timeoutMs: number) => Promise<R>
  save: (batch: T[], result: R) => Promise<void>
  clock?: () => number
}): Promise<BatchResult<T>> {
  const clock = opts.clock ?? Date.now
  const done: T[] = []
  for (let i = 0; i < items.length; i += opts.size) {
    const elapsed = clock() - opts.startedAt
    if (elapsed > RADAR_LAST_START_S * 1000) return { done, deferred: items.slice(i) }
    const batch = items.slice(i, i + opts.size)
    await opts.save(batch, await opts.judge(batch, RADAR_ANSWER_BY_S * 1000 - elapsed))
    done.push(...batch)
  }
  return { done, deferred: [] }
}
