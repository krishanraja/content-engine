import { expect, it, vi } from 'vitest'
import { NUMBERS, numbersOf, readNumbers } from '../../apps/control-plane/lib/hub/numbers.js'

// The public numbers: what may be served, which reading of a date wins, and what a failed read answers.
const database = vi.hoisted(() => ({ supabase: {} as any }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ get supabase() { return database.supabase } }))

const row = (series_key: string, observed_on: string, value: unknown, retrieved_at = '2026-12-21T07:41:00Z', extra = {}) => ({ series_key, observed_on, retrieved_at, value, unit: 'percent', dims: {}, ...extra })
/** A stand-in for the table: it answers a range at a time and remembers what it was asked. */
const table = (rows: any[], fail?: number) => {
  const asked: Record<string, unknown>[] = []
  return { asked, from(name: string) {
    const q: Record<string, unknown> = { name }; asked.push(q)
    const chain: any = { select: () => chain, eq: (k: string, v: unknown) => { q[k] = v; return chain }, in: (k: string, v: unknown) => { q[k] = v; return chain }, order: () => chain,
      range: async (a: number, b: number) => fail === asked.length ? { data: null, error: { message: 'down' } } : { data: rows.slice(a, b + 1), error: null } }
    return chain
  } }
}
async function call(method = 'GET') {
  const { default: handler } = await import('../../apps/control-plane/api/hub/numbers.js')
  const result = { code: 0, body: null as any, headers: {} as Record<string, string> }
  const res = { setHeader: (k: string, v: string) => { result.headers[k] = v }, status: (n: number) => { result.code = n; return res }, json: (data: unknown) => { result.body = data } }
  await handler({ method, query: {} } as any, res as any)
  return result
}

it('serves the newest reading of each date, oldest date first, in the order of the list', () => {
  const got = numbersOf([
    row('indeed.ai_share.gb', '2026-11-30', 10.7), row('indeed.ai_share.gb', '2026-11-23', 10.5),
    row('indeed.ai_share.gb', '2026-11-23', 10.4, '2026-12-22T07:41:00+00:00'), row('indeed.ai_share.gb', '2026-11-23', 9, '2026-12-01T07:41:00Z'),
    row('census.btos.ai_use', '2026-11-30', '24.7'),
  ])
  expect(got.map(s => [s.key, s.producer, s.points])).toEqual([
    ['census.btos.ai_use', 'US Census Bureau', [['2026-11-30', 24.7]]],
    ['indeed.ai_share.gb', 'Indeed Hiring Lab', [['2026-11-23', 10.4], ['2026-11-30', 10.7]]],
  ])
})

it('leaves out what is not a plain number for the whole population on a real date, and every series not named', () => {
  expect(numbersOf([
    row('indeed.ai_share.gb', '2026-11-30', null), row('indeed.ai_share.gb', '2026-11-30', ''), row('indeed.ai_share.gb', 'soon', 4), row('indeed.ai_share.gb', '2026-11-30', 4, 'never'),
    row('indeed.ai_share.gb', '2026-11-30', 4, undefined, { dims: { model: 'x' } }), row('fleet.meter.claude', '2026-11-30', 4),
  ])).toEqual([])
})

it('names only public series: no private meter, no call, no Pulse, and a producer and an address for each', () => {
  for (const s of NUMBERS.series) {
    expect(s.key).toMatch(/^(census\.btos|indeed|companies_house|npm|arxiv)\./)
    expect(s.producer.length && s.terms.length).toBeTruthy()
    expect(s.url).toMatch(/^https:\/\//)
  }
  expect(new Set(NUMBERS.series.map(s => s.key)).size).toBe(NUMBERS.series.length)
})

it('reads past the first thousand rows, asks only for the named series, and never serves a cut-short read', async () => {
  const day = (i: number) => new Date(Date.UTC(2020, 0, 1 + i)).toISOString().slice(0, 10)
  const many = Array.from({ length: 1500 }, (_, i) => row('indeed.ai_share.us', day(i), i))
  const db = table(many)
  expect((await readNumbers(db as any))[0].points).toHaveLength(1500)
  expect(db.asked).toHaveLength(2)
  expect(db.asked[0]).toEqual({ name: 'trend_measurements', collector: 'ai-observatory/weekly', series_key: NUMBERS.series.map(s => s.key) })
  await expect(readNumbers(table(many, 2) as any)).rejects.toThrow('numbers_unavailable')
  await expect(readNumbers(table([]) as any)).rejects.toThrow('numbers_unavailable')
})

it('answers the public route, and a failure is a 503 that nobody keeps', async () => {
  database.supabase = table([row('indeed.ai_share.gb', '2026-11-30', 10.7)])
  expect(await call()).toMatchObject({ code: 200, body: { ok: true, version: 1, series: [{ key: 'indeed.ai_share.gb', points: [['2026-11-30', 10.7]] }] },
    headers: { 'Access-Control-Allow-Origin': '*', 'Cache-Control': expect.stringContaining('s-maxage=1800') } })
  expect((await call('POST')).code).toBe(405)
  database.supabase = table([], 1)
  expect(await call()).toMatchObject({ code: 503, body: { ok: false }, headers: { 'Cache-Control': 'no-store' } })
})
