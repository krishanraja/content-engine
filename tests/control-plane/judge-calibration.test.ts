import { beforeEach, describe, expect, it, vi } from 'vitest'

// The judges' report card reads both places his decisions are kept (2026-12-30). It read only content_edit_events, so
// 29,609 verdicts had 26 decisions to be compared with while his board approvals sat unread in idea_outcomes. This
// fails if a board decision is not compared, or if one is compared dishonestly: with another piece, with a verdict
// given after it, twice, or when he said neither yes nor no.

const io = vi.hoisted(() => ({ tables: {} as Record<string, any[]>, reads: [] as string[], fail: '', inserted: [] as any[] }))
/** A small stand-in for the database client: it applies the filters asked for, and serves at most a thousand rows. */
function table(name: string): any {
  let rows = [...(io.tables[name] ?? [])]
  let from = 0, to = 999
  const q: any = {
    select: () => q, eq: (k: string, v: unknown) => { rows = rows.filter(r => r[k] === v); return q },
    neq: (k: string, v: unknown) => { rows = rows.filter(r => r[k] !== v); return q },
    in: (k: string, v: unknown[]) => { rows = rows.filter(r => v.includes(r[k])); return q },
    order: (k: string) => { rows.sort((a, b) => a[k] < b[k] ? -1 : 1); return q },
    range: (a: number, b: number) => { from = a; to = Math.min(b, a + 999); return q },
    gte: () => q, not: () => q, like: () => q, limit: () => q,
    insert: (r: any[]) => { io.inserted.push(...r); return Promise.resolve({ error: null }) },
    then: (ok: any, no: any) => { io.reads.push(name); return Promise.resolve(io.fail === name ? { data: null, error: { message: 'down' } } : { data: rows.slice(from, to + 1), error: null }).then(ok, no) },
  }
  return q
}
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: { from: (n: string) => table(n) } }))
vi.mock('../../apps/control-plane/api/_auth.js', () => ({ guardCronRoute: () => false }))
vi.mock('../../apps/control-plane/api/_runs.js', () => ({ withContentRun: (_: string, h: unknown) => h }))

import compile from '../../apps/control-plane/api/learning/compile.js'
import { pieceDecisions, readCalibration, settledRun } from '../../apps/control-plane/api/learning/_calibration.js'

const day = (n: number) => new Date(Date.UTC(2026, 11, n)).toISOString()
const uuid = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`
let seq = 0
const board = (piece: string, outcome: string, at: number, doc = `queue/${piece}`) =>
  io.tables.idea_outcomes!.push({ id: ++seq, week: '2026-12-07', doc, idea_id: piece, outcome, decided_at: day(at) })
const ledger = (piece: string, action: string, at: number, run: string | null = null, over = {}) =>
  io.tables.content_edit_events!.push({ sequence_id: ++seq, subject_table: 'content_ideas', subject_id: piece, action, panel_run_id: run,
    occurred_at: day(at), actor: 'Krish', confirmation_state: 'not_applicable', ...over })
const run = (id: string, piece: string, at: number, verdicts: Record<string, string> = { buyer: 'pass' }, gate = 'idea') => {
  io.tables.panel_runs!.push({ id, gate, subject_table: 'content_ideas', subject_id: piece, finished_at: day(at) })
  for (const [judge, verdict] of Object.entries(verdicts)) io.tables.judge_verdicts!.push({ sequence_id: ++seq, panel_run_id: id, judge, verdict })
}
const card = () => readCalibration({ from: table } as any)

beforeEach(() => { io.tables = { idea_outcomes: [], content_edit_events: [], panel_runs: [], judge_verdicts: [] }; io.reads = []; io.fail = ''; io.inserted = [] })

describe('the report card', () => {
  it('compares his board approvals and declines with the verdicts given before them', async () => {
    run('r1', 'a', 1, { buyer: 'pass', novelty: 'kill', craft: 'revise', evidence: 'abstain' }); board('a', 'approved', 2)
    run('r2', 'b', 1, { buyer: 'pass', novelty: 'kill' }); board('b', 'rejected', 2)
    const { rows, compared } = await card()
    expect(compared).toBe(2)
    expect(Object.fromEntries(rows.map(r => [r.panel_run_id + r.judge, r.agreed]))).toEqual({
      r1buyer: true, r1novelty: false, r1craft: null, r1evidence: null, r2buyer: false, r2novelty: true })
  })

  it('never uses a verdict given after the decision, on another piece, or by a gate the board does not answer', async () => {
    run('late', 'a', 3); board('a', 'approved', 2)
    run('same-moment', 'b', 2); board('b', 'approved', 2)
    run('draft', 'c', 1, { buyer: 'pass' }, 'draft'); board('c', 'approved', 2)
    run('other', 'x', 1); ledger('d', 'approved', 2, 'other')
    expect(await card()).toMatchObject({ rows: [], compared: 0 })
    const [decision] = pieceDecisions([], io.tables.content_edit_events!)
    expect(settledRun(decision!, io.tables.panel_runs!)).toBeNull()
  })

  it('dates a decision from when he first gave it, so a second approval settles nothing new', async () => {
    board('a', 'approved', 2, 'picks/mon'); run('between', 'a', 3); board('a', 'approved', 4, 'picks/mon-publish')
    expect((await card()).rows).toEqual([])
  })

  it('counts silence, filed, trend, improved and withdrawn as neither', async () => {
    for (const [i, outcome] of ['filed', 'trend', 'improved', 'withdrawn'].entries()) { run('n' + i, 'p' + i, 1); board('p' + i, outcome, 2) }
    run('silent', 'q', 1)
    run('taken-back', 'r', 1); board('r', 'rejected', 2); board('r', 'withdrawn', 3)
    // Another idea picked for the same day ends the first pick, and is no decline of it.
    run('replaced', 's', 1); board('s', 'approved', 2, 'picks/wed'); board('t', 'approved', 3, 'picks/wed')
    expect((await card()).rows).toEqual([])
  })

  it('counts one decision a piece across both records, the latest answer standing', async () => {
    run('r1', 'a', 1); run('r2', 'a', 2)
    board('a', 'approved', 3, 'picks/mon'); board('a', 'approved', 3, 'picks/mon-publish'); ledger('a', 'approved', 4, 'r2')
    run('r3', 'b', 1); board('b', 'approved', 2); ledger('b', 'binned', 3)
    const { rows, decisions } = await card()
    expect(rows).toEqual([{ panel_run_id: 'r2', judge: 'buyer', verdict: 'pass', agreed: true }])
    expect(decisions).toBe(1) // b's last word is a ledger press that names no run: it settles nothing, and ends the approval.
  })

  it('still reads the decisions the ledger binds to a run, his own only', async () => {
    run('r1', 'a', 1, { buyer: 'pass' }, 'draft'); ledger('a', 'published', 2, 'r1')
    run('r2', 'b', 1); ledger('b', 'binned', 2, 'r2', { actor: 'claude_code', confirmation_state: 'observation_only' })
    expect((await card()).rows).toEqual([{ panel_run_id: 'r1', judge: 'buyer', verdict: 'pass', agreed: true }])
  })

  it('matches a piece whatever the case of its id, and reads past the first thousand rows', async () => {
    for (let i = 0; i < 1500; i++) board(uuid(i), 'filed', 2)
    run('r1', uuid(2000), 1); board(uuid(2000), 'approved', 2)
    expect((await card()).compared).toBe(1)
    expect(pieceDecisions([{ id: 1, week: 'w', doc: 'd', idea_id: 'AB', outcome: 'approved', decided_at: day(1) }], [])[0]!.piece).toBe('content_ideas:ab')
  })

  it('a failed read is an error, never a shorter card', async () => {
    io.fail = 'idea_outcomes'
    await expect(card()).rejects.toThrow(/calibration_read_failed/)
  })
})

it('the weekly compiler proposes from board decisions alone, and says how many the card rests on', async () => {
  for (let i = 0; i < 4; i++) { run(uuid(i), uuid(100 + i), 1, { buyer: 'kill' }); board(uuid(100 + i), 'approved', 2) }
  let out: any
  const res: any = { status: () => res, json: (b: unknown) => { out = b; return res } }
  await (compile as any)({ method: 'GET', headers: {} }, res)
  expect(out).toMatchObject({ ok: true, proposals: 1, judge_decisions: 4, judge_decisions_compared: 4, judge_calls_settled: 4 })
  expect(io.inserted[0].assertion).toMatch(/"buyer" judge predicted Krish's call 0 of 4 times/)
})
