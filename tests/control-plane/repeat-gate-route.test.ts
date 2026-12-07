import { afterEach, describe, expect, it } from 'vitest'
import { createRepeatGateHandler, latestWholeWeek, repeatView, validRuns, MAX_RUNS, type RepeatRow } from '../../apps/control-plane/api/repeat-gate/index.js'

// The repeat gate's routes (scripts/repeat_gate.py reads the first and writes the second), on the engine operator's key.
// Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction
// traced to his own words; everything else is flagged, never stopped.

const TOKEN = 'synthetic-repeat-gate-token'
const previous = process.env.ENGINE_OPERATOR_TOKEN
afterEach(() => { if (previous === undefined) delete process.env.ENGINE_OPERATOR_TOKEN; else process.env.ENGINE_OPERATOR_TOKEN = previous })

const row = (slug: string, week_start: string, evidence_count = 3, linked_by: RepeatRow['linked_by'] = 'evidence'): RepeatRow =>
  ({ venture: 'publication', slug, week_start, evidence_count, standard_ids: [], linked_by, how_to_check: null })
const ROWS = [
  row('graphics.clarity', '2026-11-30', 7), row('tone.no_hype', '2026-11-30', 2, 'none'),
  row('graphics.clarity', '2026-11-23', 4), row('graphics.clarity', '2026-11-16', 2), row('editing.pace', '2026-11-02', 2),
  row('graphics.clarity', '2026-12-07', 9), // the week still running: never read as whole
]
const run = { venture: 'publication', piece: 'p1', format: 'carousel', asset_sha256: 'a'.repeat(64), slug: 'graphics.clarity',
  mode: 'deterministic', verdict: 'fail', blocked: true, detail: 'sharpness 12' }

/** A Supabase stand-in for the two calls the route makes; it records what it was asked. */
function fakeDb(rows: RepeatRow[], opts: { readError?: boolean, writeError?: boolean } = {}) {
  const asked: Record<string, unknown>[] = []
  const inserted: unknown[] = []
  const db = { from(table: string) {
    const q: Record<string, unknown> = { table }
    const chain = {
      select(cols: string) { q.select = cols; return chain },
      eq(col: string, v: unknown) { q[`eq:${col}`] = v; return chain },
      gte(col: string, v: string) { q[`gte:${col}`] = v; return chain },
      order() { return chain },
      limit() { asked.push(q); return Promise.resolve(opts.readError ? { data: null, error: { message: 'x' } }
        : { data: rows.filter(r => r.venture === q['eq:venture'] && r.week_start >= String(q['gte:week_start'])), error: null }) },
      insert(v: unknown) { inserted.push(...(v as unknown[])); asked.push({ table, insert: true }); return Promise.resolve(opts.writeError ? { error: { message: 'x' } } : { error: null }) },
    }
    return chain
  } }
  return { db, asked, inserted }
}

function call(handler: ReturnType<typeof createRepeatGateHandler>, method: string, opts: { auth?: boolean, query?: Record<string, string>, body?: unknown } = {}) {
  const headers: Record<string, string> = {}
  if (opts.auth !== false) headers.authorization = `Bearer ${TOKEN}`
  const res: { statusCode: number, body: unknown, headers: Record<string, string> } = { statusCode: 0, body: undefined, headers: {} }
  const response = {
    setHeader(k: string, v: string) { res.headers[k] = v; return response },
    status(code: number) { res.statusCode = code; return response },
    json(data: unknown) { res.body = data; return response },
    end() { return response },
  }
  return handler({ method, headers, query: opts.query ?? {}, body: opts.body } as never, response as never).then(() => res)
}

describe('the repeat list', () => {
  it('reads the latest whole week, never the week still running', () => {
    expect(latestWholeWeek(ROWS, '2026-12-07')).toBe('2026-11-30')
    expect(latestWholeWeek(ROWS, '2026-12-14')).toBe('2026-12-07')
    expect(latestWholeWeek([row('x.y', '2026-12-07')], '2026-12-10')).toBeNull()
  })

  it('gives the week\'s rows and each slug of the last four whole weeks with its counts', () => {
    const view = repeatView(ROWS, '2026-12-07')
    expect(view.week_start).toBe('2026-11-30')
    expect(view.rows.map(r => r.slug)).toEqual(['graphics.clarity', 'tone.no_hype'])
    const clarity = view.history.find(h => h.slug === 'graphics.clarity')!
    expect(clarity.weeks).toBe(3)
    expect(clarity.counts).toEqual([{ week_start: '2026-11-16', evidence_count: 2 }, { week_start: '2026-11-23', evidence_count: 4 },
      { week_start: '2026-11-30', evidence_count: 7 }])
    expect(view.history.find(h => h.slug === 'editing.pace')).toBeUndefined() // five weeks back: outside the four
  })
})

describe('GET /api/repeat-gate', () => {
  it('refuses without the operator key', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const { db } = fakeDb(ROWS)
    const res = await call(createRepeatGateHandler(async () => db as never), 'GET', { auth: false, query: { venture: 'publication' } })
    expect(res.statusCode).toBe(401)
  })

  it('answers the venture\'s latest whole week and its history', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const { db, asked } = fakeDb(ROWS)
    const res = await call(createRepeatGateHandler(async () => db as never, () => new Date('2026-12-07T10:00:00Z')), 'GET', { query: { venture: 'publication' } })
    expect(res.statusCode).toBe(200)
    expect(res.body).toMatchObject({ ok: true, venture: 'publication', week_start: '2026-11-30' })
    expect((res.body as { rows: RepeatRow[] }).rows).toHaveLength(2)
    expect(asked[0]).toMatchObject({ table: 'taste_repeat_checks', 'eq:venture': 'publication' })
  })

  it('refuses a bad venture and says an unreadable table plainly', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const bad = await call(createRepeatGateHandler(async () => fakeDb(ROWS).db as never), 'GET', { query: { venture: 'Pub lication' } })
    expect(bad.statusCode).toBe(400)
    const down = await call(createRepeatGateHandler(async () => fakeDb(ROWS, { readError: true }).db as never), 'GET', { query: { venture: 'publication' } })
    expect(down.statusCode).toBe(503)
    expect(down.body).toEqual({ ok: false, error: 'repeat_checks_unreadable' })
  })
})

describe('POST /api/repeat-gate', () => {
  it('writes each run it can check, and nothing else', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const { db, inserted } = fakeDb([])
    const res = await call(createRepeatGateHandler(async () => db as never), 'POST', { body: { runs: [run, { ...run, verdict: 'flagged', blocked: false, extra: 'dropped' }] } })
    expect(res.statusCode).toBe(200)
    expect(res.body).toEqual({ ok: true, written: 2 })
    expect(inserted).toHaveLength(2)
    expect(Object.keys(inserted[1] as object)).not.toContain('extra')
  })

  it('refuses a run without the key, a malformed run, a blocked run that did not fail, and too many', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const handler = createRepeatGateHandler(async () => fakeDb([]).db as never)
    expect((await call(handler, 'POST', { auth: false, body: { runs: [run] } })).statusCode).toBe(401)
    expect(validRuns({ runs: [{ ...run, asset_sha256: 'short' }] })).toEqual({ error: 'asset_sha256_invalid' })
    expect(validRuns({ runs: [{ ...run, mode: 'vibes' }] })).toEqual({ error: 'mode_invalid' })
    expect(validRuns({ runs: [{ ...run, verdict: 'pass', blocked: true }] })).toEqual({ error: 'blocked_without_fail' })
    expect(validRuns({ runs: Array(MAX_RUNS + 1).fill(run) })).toEqual({ error: 'too_many_runs' })
    expect(validRuns({ runs: [] })).toEqual({ error: 'runs_missing' })
    expect((await call(handler, 'POST', { body: { runs: [{ ...run, slug: 'Not A Slug' }] } })).statusCode).toBe(400)
  })

  it('says a write that failed, so the gate can say it was not logged', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const res = await call(createRepeatGateHandler(async () => fakeDb([], { writeError: true }).db as never), 'POST', { body: { runs: [run] } })
    expect(res.statusCode).toBe(503)
    expect(res.body).toEqual({ ok: false, error: 'repeat_gate_runs_unwritable' })
  })
})
