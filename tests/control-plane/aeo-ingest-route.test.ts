import { beforeEach, describe, expect, it, vi } from 'vitest'

// AEO lane (14 Nov 2026): where a research week's recommendations go. One kit routes to kits and seeds no idea; an
// empty kits list is not kits; a held venture seeds nothing (Ruling, Krish, 2026-10-29); a verify packet writes no
// digest. The database is a fake that records every write; packet validation is stood in for.
type Row = Record<string, any>
const writes: Array<{ table: string; op: string; body: unknown }> = []
let engines: { data: Row[] | null; error: { message: string } | null } = { data: [], error: null }
// The week's stored digest (null when the week has not landed) and how many query rows the incoming run already has.
let digest: Row | null = null
let landedQueries = 0
let landedProbes = 0
// Before migration 20261231100000 the old unique key refuses a second landing's queries.
let queryConflict = false

function builder(table: string) {
  let op = 'select'
  let body: unknown = null
  const answer = () => {
    if (op !== 'select') writes.push({ table, op, body })
    if (table === 'growth_engines') return engines
    if (table === 'growth_aeo_subjects') return { data: { id: 'S', kind: 'venture', slug: 'ctrl', name: 'CTRL', product_slug: 'ctrl', active: true }, error: null }
    if (table === 'growth_aeo_digests' && op !== 'select') return { data: { id: 'D' }, error: null }
    if (table === 'content_ideas' && op === 'insert') return { data: { id: 'I' }, error: null }
    if (table === 'growth_geo_probes' && op === 'select') return { data: null, count: landedProbes, error: null }
    if (table === 'growth_aeo_queries' && op === 'insert' && queryConflict) return { data: null, error: { code: '23505', message: 'duplicate key' } }
    if (table === 'growth_aeo_digests' && op === 'select') return { data: digest, error: null }
    if (table === 'growth_aeo_queries' && op === 'select') return { data: null, count: landedQueries, error: null }
    return { data: op === 'select' ? null : [], error: null }
  }
  const b: any = new Proxy({}, {
    get(_t, prop: string) {
      if (prop === 'then') return (ok: (v: unknown) => unknown, bad: (e: unknown) => unknown) => Promise.resolve(answer()).then(ok, bad)
      if (prop === 'single' || prop === 'maybeSingle') return () => Promise.resolve(answer())
      if (['insert', 'upsert', 'update', 'delete'].includes(prop)) return (v: unknown) => { op = prop; body = v; return b }
      return () => b
    },
  })
  return b
}

vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: { from: (t: string) => builder(t), rpc: async () => ({ data: null, error: null }) } }))
vi.mock('../../apps/control-plane/api/_auth.js', async (orig) => ({ ...(await orig<object>()), guardBearerExport: () => false }))
vi.mock('../../apps/control-plane/api/_runs.js', () => ({ withContentRun: (_job: string, h: unknown) => h }))
vi.mock('../../apps/control-plane/api/_dedup.js', () => ({ checkDuplicate: async () => ({ is_duplicate: false, match_id: null, keys: { canonical_url: null, title_norm: 't', content_hash: 'h' } }) }))
vi.mock('../../apps/control-plane/api/_aeo.js', async (orig) => {
  const real = await orig<typeof import('../../apps/control-plane/api/_aeo.js')>()
  return { ...real, validatePacket: (body: unknown) => ({ ok: true, packet: body }) }
})

const { recommendationRoute } = await import('../../apps/control-plane/api/_aeo.js')
const handler = (await import('../../apps/control-plane/api/aeo/ingest.js')).default as (req: unknown, res: unknown) => Promise<unknown>

function packet(over: Row = {}): Row {
  return {
    schema_version: 1, run_id: 'R', command_id: null, subject: { id: 'S', kind: 'venture', slug: 'ctrl', product_slug: 'ctrl' },
    week_start: '2026-11-09', generated_at: '2026-11-14T00:00:00.000Z', engines: ['perplexity'], themes_status: 'ok', themes: [],
    calls: { considered: 0, attributed: 0 }, queries: [], strongest_signal: 's', watch_list: [], competitor_gap: null,
    playbook: null, approach_hook: null, stats: { cost_usd: 0 },
    recommendations: [{ n: 1, title: 'T', target_query: 'q', query_id: 'Q', angle: 'a', evidence: [], engines: [], demand: 1 }],
    ...over,
  }
}

async function ingest(body: Row) {
  let out: { status: number; body: Row } = { status: 0, body: {} }
  const res: any = { status: (n: number) => ({ json: (b: Row) => { out = { status: n, body: b }; return res } }), setHeader: () => res }
  await handler({ method: 'POST', body, headers: {}, query: {} }, res)
  return out
}
const ideaInserts = () => writes.filter(w => w.table === 'content_ideas' && w.op === 'insert')
const digestWrites = () => writes.filter(w => w.table === 'growth_aeo_digests')

beforeEach(() => { writes.length = 0; digest = null; landedQueries = 0; landedProbes = 0; queryConflict = false; engines = { data: [{ product_slug: 'ctrl', role: 'venture', activation_state: 'active' }], error: null } })

describe('AEO recommendations route', () => {
  it('the route: kits only when there is one, held and unknown seed nothing', () => {
    expect(recommendationRoute([{ id: 'k' }], 'held')).toBe('kits')
    expect(recommendationRoute([], 'active')).toBe('ideas')
    expect(recommendationRoute(undefined, 'active')).toBe('ideas')
    expect(recommendationRoute([], 'held')).toBe('held')
    expect(recommendationRoute(undefined, 'unknown')).toBe('unknown')
  })

  it('one kit routes to kits and inserts no idea', async () => {
    const r = await ingest(packet({ kits: [{ query_id: 'Q', product_slug: 'ctrl' }] }))
    expect(r.status).toBe(200)
    expect(r.body.ideas_kits).toBe(1)
    expect(ideaInserts()).toHaveLength(0)
  })

  it('an empty kits list for an active venture follows the ideas path', async () => {
    const r = await ingest(packet({ kits: [] }))
    expect(r.body.ideas_inserted).toBe(1)
    expect(ideaInserts()).toHaveLength(1)
  })

  it('a held venture seeds nothing, and its digest keeps the recommendation', async () => {
    engines = { data: [{ product_slug: 'ctrl', role: 'venture', activation_state: 'held' }], error: null }
    const r = await ingest(packet({ kits: [] }))
    expect(r.body.ideas_held).toBe(1)
    expect(ideaInserts()).toHaveLength(0)
    const digest = digestWrites().find(w => w.op === 'upsert')!.body as Row
    expect(digest.recommendations).toHaveLength(1)
  })

  it('a hold that cannot be read seeds nothing', async () => {
    engines = { data: null, error: { message: 'down' } }
    const r = await ingest(packet())
    expect(r.body.ideas_held).toBe(1)
    expect(ideaInserts()).toHaveLength(0)
  })

  it('a verify packet still writes no digest and no idea', async () => {
    const r = await ingest(packet({ run_kind: 'verify', kits: [] }))
    expect(r.body.run_kind).toBe('verify')
    expect(digestWrites()).toHaveLength(0)
    expect(ideaInserts()).toHaveLength(0)
  })
})

// A re-land appends (AI observatory plan, 2026-12-03). Until then a second run for the same subject-week deleted the
// first run's probes and the week's queries. This fails if the ingest issues a delete on any table again.
describe('AEO re-land', () => {
  const withQueries = () => packet({ run_id: 'NEW', kits: [], queries: [{ query_id: 'Q', query: 'who leads', source: 'seed', demand_score: 50,
    demand_basis: {}, call_evidence: [], gap: {}, trend: 'new', status: 'watch', touchpoint_id: null,
    probes: [{ question: 'who leads', engine: 'perplexity', answer_snapshot: 'an answer', we_cited: false, citations: [] }] }] })

  it('appends the newer landing beside the earlier one and deletes nothing', async () => {
    digest = { id: 'D', run_id: 'OLD', recommendations: [] }
    const r = await ingest(withQueries())
    expect(r.status).toBe(200)
    expect(r.body.replaced).toBe(true)
    expect(writes.filter(w => w.op === 'delete')).toEqual([])
    const probes = writes.find(w => w.table === 'growth_geo_probes' && w.op === 'insert')!.body as Row[]
    expect(probes).toHaveLength(1)
    // No new column: the probe row is what today's schema takes (the current landing is read by the digest's run id).
    expect(probes[0]).toMatchObject({ run_id: 'NEW' })
    expect(probes[0]).not.toHaveProperty('week_start')
    const queries = writes.find(w => w.table === 'growth_aeo_queries' && w.op === 'insert')!.body as Row[]
    expect(queries[0]).toMatchObject({ run_id: 'NEW', query_id: 'Q', week_start: '2026-11-09' })
    // Neither table's earlier landing is rewritten either.
    expect(writes.filter(w => ['growth_geo_probes', 'growth_aeo_queries'].includes(w.table) && w.op !== 'insert')).toEqual([])
  })

  it('a replay of a run that already landed, but is no longer the newest, writes nothing', async () => {
    digest = { id: 'D', run_id: 'OLD', recommendations: [] }
    landedQueries = 3
    landedProbes = 3
    const r = await ingest(withQueries())
    expect(r.body).toMatchObject({ ok: true, deduped: true })
    expect(writes).toEqual([])
  })

  it('a retry after its probes landed and its queries did not writes the queries only', async () => {
    digest = { id: 'D', run_id: 'OLD', recommendations: [] }
    landedProbes = 1
    const r = await ingest(withQueries())
    expect(r.status).toBe(200)
    expect(writes.filter(w => w.table === 'growth_geo_probes')).toEqual([])
    expect(writes.filter(w => w.table === 'growth_aeo_queries' && w.op === 'insert')).toHaveLength(1)
  })

  it('a retry after a part-written landing writes each table once', async () => {
    digest = { id: 'D', run_id: 'OLD', recommendations: [] }
    landedQueries = 1
    const r = await ingest(withQueries())
    expect(r.status).toBe(200)
    expect(writes.filter(w => w.table === 'growth_aeo_queries')).toEqual([])
    expect(writes.filter(w => w.table === 'growth_geo_probes' && w.op === 'insert')).toHaveLength(1)
  })

  it('before the migration, a re-land is refused and nothing is written or deleted', async () => {
    digest = { id: 'D', run_id: 'OLD', recommendations: [] }
    queryConflict = true
    const r = await ingest(withQueries())
    expect(r.status).toBe(503)
    expect(r.body).toMatchObject({ ok: false, error: 'aeo_reland_needs_migration' })
    expect(writes.filter(w => w.op !== 'insert')).toEqual([])
    expect(writes.filter(w => w.table === 'growth_geo_probes')).toEqual([])
  })
})

describe('currentLanding', () => {
  it('keeps only the run each subject-week digest points at, and every row it cannot place', async () => {
    const { currentLanding } = await import('../../apps/control-plane/api/_aeo.js')
    const rows = [
      { id: 1, subject_id: 'S', run_id: 'A' },
      { id: 2, subject_id: 'S', run_id: 'B' },
      { id: 3, subject_id: 'S', run_id: 'C' },
      { id: 4, subject_id: null, run_id: 'Z' },
      { id: 5, subject_id: 'T', run_id: 'X' },
    ]
    // Week 1 was re-landed (A then B, digest on B); week 2 is C; subject T has no digest in the read.
    const digests = [{ subject_id: 'S', week_start: '2026-11-09', run_id: 'B' }, { subject_id: 'S', week_start: '2026-11-16', run_id: 'C' }]
    expect(currentLanding(rows, digests).map(r => r.id)).toEqual([2, 3, 4, 5])
  })
})
