import { afterEach, describe, expect, it } from 'vitest'
import { createRepeatGateHandler, inForceView, latestWholeWeek, repeatView, validRuns, IN_FORCE_MAX, MAX_RUNS, type InForceRow, type RepeatRow, FIRM_SUBJECT_ORIGINS } from '../../apps/control-plane/api/repeat-gate/index.js'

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

// His in-force instructions ride on the same GET (Ruling, Krish, 2026-12-30: an instruction he types is in force for
// that venture the same day, in his exact words). Every instruction below is invented.
const said = (id: string, venture: string, instruction: string, said_at: string, extra: Partial<InForceRow> = {}): InForceRow =>
  ({ id, venture, instruction, about_kind: 'asset', about_label: 'An invented carousel', about_part: 'the cover', reader: null,
    scope: {}, why: null, why_origin: 'none', lane: 'production', said_at, said_where: 'an invented session', about_origin: 'session', ...extra })
const SAID = [
  said('1', 'publication', 'Invented: keep one idea on a slide.', '2026-12-28T09:00:00Z', { why: 'Invented reason of his.', why_origin: 'krish' }),
  said('2', 'publication', 'Invented: never crop the face.', '2026-12-30T09:00:00Z', { why: 'A guess.', why_origin: 'model_guess' }),
  said('3', 'mindmake', 'Invented: another venture\'s instruction.', '2026-12-29T09:00:00Z'),
  said('4', 'mindmake', 'Invented: for every venture.', '2026-12-29T10:00:00Z', { scope: { venture: 'shared' } }),
]

/** The repeat rows as fakeDb serves them, and taste_in_force: its rows, a Postgres error code, or a thrown fault. */
function withInForce(rows: InForceRow[] | { code: string } | 'throws') {
  const { db } = fakeDb(ROWS)
  const asked: Record<string, unknown>[] = []
  return { asked, db: { from(table: string) {
    if (table !== 'taste_in_force') return db.from(table)
    if (rows === 'throws') throw new Error('synthetic fault')
    const q: Record<string, unknown> = { table }
    const chain = {
      select(columns?: string) { q.columns = columns; return chain },
      in(col: string, v: string[]) { q[`in:${col}`] = v; return chain },
      eq(col: string, v: string) { q[`eq:${col}`] = v; return chain },
      order() { return chain },
      limit() {
        asked.push(q)
        if (!Array.isArray(rows)) return Promise.resolve({ data: null, error: rows })
        const wanted = q['in:venture'] as string[] | undefined
        return Promise.resolve({ error: null, data: rows.filter(r => wanted ? wanted.includes(r.venture) : r.scope?.venture === q['eq:scope->>venture']) })
      },
    }
    return chain
  } } }
}
const get = (db: unknown) => call(createRepeatGateHandler(async () => db as never, () => new Date('2026-12-07T10:00:00Z')), 'GET', { query: { venture: 'publication' } })

describe('GET /api/repeat-gate, his in-force instructions', () => {
  it('serves the venture\'s own and those for every venture, newest first, never another venture\'s', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const { db, asked } = withInForce(SAID)
    const res = await get(db)
    expect(res.statusCode).toBe(200)
    const body = res.body as { in_force: { instruction: string, applies_to: string, his_reason: string | null, said_at: string }[], in_force_more: number, in_force_note?: string }
    expect(body.in_force.map(i => i.instruction)).toEqual(['Invented: never crop the face.', 'Invented: for every venture.', 'Invented: keep one idea on a slide.'])
    expect(body.in_force.map(i => i.applies_to)).toEqual(['this venture', 'every venture', 'this venture'])
    expect(body.in_force_more).toBe(0)
    expect(body.in_force_note).toBeUndefined()
    expect(asked[0]).toMatchObject({ 'in:venture': ['publication', 'shared'] })
  })

  it('serves his reason only when it is his, never a guessed one', async () => {
    const view = inForceView(SAID, 'publication')
    expect(view.in_force.find(i => i.instruction.includes('one idea'))!.his_reason).toBe('Invented reason of his.')
    expect(view.in_force.find(i => i.instruction.includes('crop'))!.his_reason).toBeNull()
  })

  it('says where each subject came from, and marks every subject that is not firm as a guess', () => {
    const rows = [
      said('s', 'publication', 'Invented: from the session.', '2026-12-30T09:00:00Z', { about_origin: 'session' }),
      said('o', 'publication', 'Invented: from the source.', '2026-12-29T09:00:00Z', { about_origin: 'source' }),
      said('t', 'publication', 'Invented: from the conversation.', '2026-12-28T09:00:00Z', { about_origin: 'transcript' }),
      said('g', 'publication', 'Invented: guessed.', '2026-12-27T09:00:00Z', { about_origin: 'model_guess' }),
      said('u', 'publication', 'Invented: origin not read.', '2026-12-26T09:00:00Z', { about_origin: undefined }),
      said('n', 'publication', 'Invented: no subject.', '2026-12-25T09:00:00Z', { about_label: null, about_part: null, about_origin: 'none' }),
    ]
    const view = inForceView(rows, 'publication').in_force
    expect(view.map(i => i.about_is_guess)).toEqual([false, false, false, true, true, false])
    expect(view.map(i => i.about_origin)).toEqual(['session', 'source', 'transcript', 'model_guess', null, 'none'])
    expect(FIRM_SUBJECT_ORIGINS).toEqual(['session', 'source', 'transcript'])
  })

  it('still serves his instructions from a view that has no subject origin yet, each subject as a guess', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    const { db } = fakeDb(ROWS)
    const selected: string[] = []
    const older = { from(table: string) {
      if (table !== 'taste_in_force') return db.from(table)
      let columns = ''
      const chain = {
        select(c: string) { columns = c; selected.push(c); return chain },
        in() { return chain }, eq() { return chain }, order() { return chain },
        limit() {
          if (columns.includes('about_origin')) return Promise.resolve({ data: null, error: { code: '42703' } })
          return Promise.resolve({ error: null, data: SAID.filter(r => r.venture === 'publication').map(({ about_origin: _gone, ...r }) => r) })
        },
      }
      return chain
    } }
    const res = await get(older)
    expect(res.statusCode).toBe(200)
    const body = res.body as { in_force: { instruction: string, about_is_guess: boolean, about_origin: string | null }[], in_force_note?: string }
    expect(body.in_force.length).toBeGreaterThan(0)
    expect(body.in_force.every(i => i.about_is_guess && i.about_origin === null)).toBe(true)
    expect(selected.some(c => c.includes('about_origin'))).toBe(true)
    expect(selected.some(c => !c.includes('about_origin'))).toBe(true)
  })

  it('caps the list and counts the rest', () => {
    const many = Array.from({ length: IN_FORCE_MAX + 5 }, (_, i) => said(`m${i}`, 'publication', `Invented instruction ${i}.`, `2026-12-${String(1 + (i % 28)).padStart(2, '0')}T09:00:00Z`))
    const view = inForceView(many, 'publication')
    expect(view.in_force).toHaveLength(IN_FORCE_MAX)
    expect(view.in_force_more).toBe(5)
  })

  it('answers the repeat list with an empty list and a plain note while the view is not there yet', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = TOKEN
    for (const [state, note] of [[{ code: 'PGRST205' }, 'taste_in_force is not there yet'], [{ code: '42P01' }, 'taste_in_force is not there yet'],
      [{ code: 'XX000' }, 'taste_in_force could not be read'], ['throws', 'taste_in_force could not be read']] as const) {
      const res = await get(withInForce(state as never).db)
      expect(res.statusCode).toBe(200)
      expect(res.body).toMatchObject({ ok: true, week_start: '2026-11-30', in_force: [], in_force_more: 0, in_force_note: note })
      expect((res.body as { rows: RepeatRow[] }).rows).toHaveLength(2)
    }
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
