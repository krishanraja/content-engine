// The editorial radar keeps what it has paid for. From 6 to 21 Dec 2026 nine of its daily runs were killed at 300
// seconds with every reading unsaved.
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { inBatches, RADAR_ANSWER_BY_S, RADAR_LAST_START_S, RADAR_MAX_S } from '../../apps/control-plane/api/content-opportunities/_batches'

const items = Array.from({ length: 20 }, (_, i) => i)

function run(secondsPerBatch: number, failSaveAt = -1) {
  let now = 0
  const saved: number[] = []
  const timeouts: number[] = []
  const result = inBatches(items, {
    size: 5, startedAt: 0, clock: () => now,
    judge: async (batch, timeoutMs) => { timeouts.push(timeoutMs); now += secondsPerBatch * 1000; return batch.map(n => n * 10) },
    save: async (batch, answer) => {
      if (saved.length === failSaveAt) throw new Error('write failed')
      expect(answer).toEqual(batch.map(n => n * 10))
      saved.push(...batch)
    },
  })
  return { result, saved, timeouts, elapsed: () => now }
}

describe('the radar judges and saves one batch at a time', () => {
  it('finishes a normal day', async () => {
    const r = run(75)
    expect(await r.result).toEqual({ done: items, deferred: [] })
    expect(r.saved).toEqual(items)
  })

  it('on a slow day saves what came back, defers the rest and never reaches the limit', async () => {
    const r = run(230)
    expect(await r.result).toEqual({ done: items.slice(0, 10), deferred: items.slice(10) })
    expect(r.saved).toEqual(items.slice(0, 10))
    expect(r.timeouts.map(t => t / 1000)).toEqual([RADAR_ANSWER_BY_S, RADAR_ANSWER_BY_S - 230])
    expect(r.elapsed()).toBeLessThan(RADAR_ANSWER_BY_S * 1000)
  })

  it('a failed write keeps the batches saved before it', async () => {
    const r = run(75, 10)
    await expect(r.result).rejects.toThrow('write failed')
    expect(r.saved).toEqual(items.slice(0, 10))
  })

  it('the clock is inside the time vercel.json gives the route', () => {
    const vercel = JSON.parse(readFileSync('apps/control-plane/vercel.json', 'utf8'))
    expect(vercel.functions['api/content-opportunities/refresh.ts'].maxDuration).toBe(RADAR_MAX_S)
    expect(RADAR_LAST_START_S).toBeLessThan(RADAR_ANSWER_BY_S)
    expect(RADAR_ANSWER_BY_S).toBeLessThanOrEqual(RADAR_MAX_S - 30)
  })
})
