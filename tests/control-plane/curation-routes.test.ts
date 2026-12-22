import { afterEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { PREVIEW_SLOTS, ideaCuration, nextMonday, readWeekMix, stampOf, taxonomy, ventureOf } from '../../apps/control-plane/api/board/_mix.js'
import { BUCKET_IDS, CURATION, CURATION_REV, MixError } from '../../apps/control-plane/api/_curationMix.js'
import { poolOf } from '../../apps/control-plane/api/_weekSources.js'
import { mixVersionInForce, stampOption } from '../../apps/control-plane/api/_weekOptions.js'
vi.mock('../../packages/core/src/media-rollout.js', () => ({ mediaQualityEnforced: () => false, mediaQualityRollout: () => ({ status: 'candidate_pending_calibration' }) }))

// The curation mix on the board's routes (api/board/_mix.ts, ops mix, mix-versions and mix-preview) and the mix the week's
// view carries (contract 1.39.0). Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders
// broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage. Every row here is
// synthetic.

const previous = { ...process.env }
afterEach(() => { for (const key of ['ACCESS_CODE', 'ENGINE_OPERATOR_TOKEN']) { if (previous[key] === undefined) delete process.env[key]; else process.env[key] = previous[key] } })

type Row = Record<string, any>
const id = (i: number) => `00000000-0000-4000-8000-${String(i).padStart(12, '0')}`
const NOW = Date.parse('2026-12-04T12:00:00Z') // a Friday: the next Sunday board plans the week of 7 Dec
const WEEK = '2026-12-07'
const SHARES = { economics: 20, investors: 15, leaders: 20, practical: 15, capabilities: 10, trends: 10, creativity: 10, policy: 0 }

/** A PostgREST-shaped fake: eq on a column or a JSON path, gte, lt, order, limit, insert, single and maybeSingle; a table
 *  named in `broken` answers every read with an error. */
function fakeDb(tables: Record<string, Row[]>, broken: string[] = []) {
  const inserts: Array<{ table: string; row: Row }> = []
  const read = (r: Row, k: string) => k.split(/->>?/).reduce<any>((v, part) => (v == null ? undefined : v[part]), r)
  const from = (table: string) => {
    const filters: Array<(r: Row) => boolean> = []
    const sorts: Array<[string, boolean]> = []
    let cap = Infinity
    let inserted: Row | null = null
    const error = broken.includes(table) ? { message: 'synthetic outage' } : null
    const run = () => {
      if (error) return { data: null, error }
      if (inserted) return { data: inserted, error: null }
      let rows = (tables[table] || []).filter(r => filters.every(f => f(r)))
      for (const [col, asc] of [...sorts].reverse()) rows = [...rows].sort((a, b) => (read(a, col) > read(b, col) ? 1 : read(a, col) < read(b, col) ? -1 : 0) * (asc ? 1 : -1))
      return { data: rows.slice(0, cap), error: null }
    }
    const q: any = {
      select: () => q,
      eq: (k: string, v: unknown) => { filters.push(r => String(read(r, k)) === String(v)); return q },
      gte: (k: string, v: string) => { filters.push(r => String(read(r, k) ?? '') >= v); return q },
      lt: (k: string, v: string) => { filters.push(r => String(read(r, k) ?? '') < v); return q },
      order: (k: string, o: { ascending?: boolean } = {}) => { sorts.push([k, o.ascending !== false]); return q },
      limit: (n: number) => { cap = n; return q },
      insert: (row: Row) => {
        const taken = (tables[table] || []).some(r => r.venture === row.venture && r.version === row.version)
        if (taken) { const e = { data: null, error: { code: '23505', message: 'duplicate' } }; return { select: () => ({ single: async () => e }) } }
        inserted = { id: id(900 + inserts.length), decided_at: '2026-12-04T12:00:00Z', ...row }
        inserts.push({ table, row })
        return q
      },
      single: async () => run(),
      maybeSingle: async () => { const r = run(); return { data: Array.isArray(r.data) ? r.data[0] ?? null : r.data, error: r.error } },
      then: (ok: (v: unknown) => unknown, bad: (e: unknown) => unknown) => Promise.resolve(run()).then(ok, bad),
    }
    return q
  }
  return { db: { from }, inserts }
}

const saved = (version: number, shares: Row = SHARES, extra: Row = {}) => ({
  id: id(100 + version), venture: 'publication', version, shares, sectors: [], note: `synthetic save ${version}`, based_on: version - 1,
  rev: CURATION_REV, decided_at: `2026-11-${String(20 + version).padStart(2, '0')}T10:00:00Z`, ...extra,
})

async function call(who: 'krish' | 'operator' | null, method: string, query: Row, body?: unknown, tables: Record<string, Row[]> = {}, broken: string[] = []) {
  process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
  process.env.ACCESS_CODE = 'synthetic-curation-test'
  const fake = fakeDb(tables, broken)
  const handler = createBoardHandler(async () => fake.db as never, { now: () => new Date(NOW).toISOString() })
  const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
  const headers = who === 'krish' ? { cookie, origin: 'https://controlcenter.krishraja.com' } : who === 'operator' ? { authorization: 'Bearer synthetic-operator' } : {}
  let status = 0; let out: any
  const res = {
    headersSent: false, setHeader() { return res },
    status(code: number) { status = code; return res }, json(v: unknown) { out = v; return res }, send(v: unknown) { out = v; return res },
    redirect() { return res }, end() { return res },
  } as unknown as VercelResponse
  await handler({ method, headers, body, query } as unknown as VercelRequest, res)
  return { status, out, inserts: fake.inserts }
}

describe('GET /api/board/mix', () => {
  it('answers the defaults as version 0 before he saves, with the taxonomy his sliders draw', async () => {
    const { status, out } = await call('operator', 'GET', { op: 'mix' })
    expect(status).toBe(200)
    expect(out.mix).toMatchObject({ venture: 'publication', version: 0, decided_by: 'default', shares: SHARES, rev: CURATION_REV })
    expect(out.taxonomy.rev).toBe(CURATION_REV)
    expect(out.taxonomy.from).toBe(CURATION.from)
    expect(out.taxonomy.buckets.map((b: Row) => b.id)).toEqual([...BUCKET_IDS])
    for (const b of out.taxonomy.buckets) expect(Object.keys(b).sort()).toEqual(['about', 'id', 'label'])
    for (const s of out.taxonomy.sectors) expect(Object.keys(s).sort()).toEqual(['id', 'label'])
    // His sliders draw labels and descriptions only: the cue lists stay in the engine.
    expect(JSON.stringify(out.taxonomy)).not.toContain('"cues"')
  })

  it('answers his latest save, for his login too', async () => {
    const { status, out } = await call('krish', 'GET', { op: 'mix' }, undefined, { curation_mix_versions: [saved(1), saved(2, { ...SHARES, policy: 10, economics: 10 })] })
    expect(status).toBe(200)
    expect(out.mix).toMatchObject({ version: 2, decided_by: 'Krish', shares: { policy: 10, economics: 10 } })
  })

  it('refuses anyone who is neither his login nor the operator key, and a venture with no selection stage', async () => {
    expect((await call(null, 'GET', { op: 'mix' })).status).toBe(401)
    const other = await call('operator', 'GET', { op: 'mix', venture: 'mindmake' })
    expect(other).toMatchObject({ status: 400, out: { ok: false, error: 'unknown_venture' } })
  })

  it('says the mix is unavailable when the ledger cannot be read, never the defaults on a guess', async () => {
    const { status, out } = await call('operator', 'GET', { op: 'mix' }, undefined, {}, ['curation_mix_versions'])
    expect(status).toBe(503)
    expect(out).toEqual({ ok: false, error: 'mix_unavailable' })
  })

  it('reaches the same op through the week catch-alls, never as a week called "mix"', async () => {
    const plain = await call('operator', 'GET', { week: 'mix' })
    expect(plain.status).toBe(200)
    expect(plain.out.mix.version).toBe(0)
    const versions = await call('operator', 'GET', { week: 'mix', collection: 'versions' })
    expect(versions.status).toBe(200)
    expect(versions.out.versions.map((m: Row) => m.version)).toEqual([0])
  })
})

describe('POST /api/board/mix', () => {
  const body = { shares: { ...SHARES, policy: 5, trends: 5 }, sectors: ['music'], note: 'More on music this week', base_version: 0 }

  it('saves his mix as a new dated version, built on the one he was looking at', async () => {
    const { status, out, inserts } = await call('krish', 'POST', { op: 'mix' }, body)
    expect(status).toBe(200)
    expect(out.mix).toMatchObject({ version: 1, decided_by: 'Krish', shares: body.shares, sectors: ['music'], based_on: 0, rev: CURATION_REV })
    expect(inserts).toHaveLength(1)
    expect(inserts[0].row).toMatchObject({ venture: 'publication', version: 1, decided_by: 'Krish' })
  })

  it('refuses the operator key 403: only his login saves a mix', async () => {
    const { status, out, inserts } = await call('operator', 'POST', { op: 'mix' }, body)
    expect(status).toBe(403)
    expect(out).toEqual({ ok: false, error: 'his_decision' })
    expect(inserts).toHaveLength(0)
  })

  it('refuses shares that do not total 100, and an unknown bucket or sector', async () => {
    expect((await call('krish', 'POST', { op: 'mix' }, { ...body, shares: { ...SHARES, policy: 1 } })).out).toEqual({ ok: false, error: 'shares_must_total_100' })
    expect((await call('krish', 'POST', { op: 'mix' }, { ...body, shares: { ...SHARES, policy: 1 } })).status).toBe(400)
    expect((await call('krish', 'POST', { op: 'mix' }, { ...body, shares: { ...SHARES, gossip: 0 } })).out.error).toBe('unknown_bucket')
    expect((await call('krish', 'POST', { op: 'mix' }, { ...body, sectors: ['astrology'] })).out.error).toBe('unknown_sector')
  })

  it('refuses a save over an older version 409, so a second tab never undoes his last edit', async () => {
    const { status, out, inserts } = await call('krish', 'POST', { op: 'mix' }, { ...body, base_version: 1 }, { curation_mix_versions: [saved(1), saved(2)] })
    expect(status).toBe(409)
    expect(out).toEqual({ ok: false, error: 'stale_version' })
    expect(inserts).toHaveLength(0)
  })

  it('answers 503 when the ledger cannot be read', async () => {
    const { status, out } = await call('krish', 'POST', { op: 'mix' }, body, {}, ['curation_mix_versions'])
    expect(status).toBe(503)
    expect(out).toEqual({ ok: false, error: 'mix_unavailable' })
  })

  it('takes no PUT', async () => {
    expect((await call('krish', 'PUT', { op: 'mix' }, body)).status).toBe(405)
  })
})

describe('GET /api/board/mix/versions', () => {
  it('lists every version newest first, ending with the defaults, so going back is a new save of an old one', async () => {
    const { status, out } = await call('operator', 'GET', { op: 'mix-versions' }, undefined, { curation_mix_versions: [saved(1), saved(3), saved(2)] })
    expect(status).toBe(200)
    expect(out.versions.map((m: Row) => m.version)).toEqual([3, 2, 1, 0])
    expect(out.versions.at(-1)).toMatchObject({ decided_by: 'default', shares: SHARES })
  })
  it('answers 503 when the ledger cannot be read, and takes no POST', async () => {
    expect((await call('operator', 'GET', { op: 'mix-versions' }, undefined, {}, ['curation_mix_versions'])).status).toBe(503)
    expect((await call('krish', 'POST', { op: 'mix-versions' }, {})).status).toBe(405)
  })
})

// The Sunday pool, synthetic: two of his ideas, engine research in four buckets, one with no bucket, one buried and one he
// rejected on last week's board.
const ago = (days: number) => new Date(NOW - days * 86_400_000).toISOString()
const POOL: Row[] = [
  { id: id(1), idea: 'Interest rates and the economy after the AI boom', state: 'seeded', source_type: 'research', created_at: ago(2), meta: { ladder: { final: { score: 6 } } } },
  { id: id(2), idea: 'The AI economy: who pays for the power bill', state: 'seeded', source_type: 'research', created_at: ago(3), meta: { ladder: { final: { score: 8 } } } },
  { id: id(3), idea: 'A startup raised funding from investors for music rights', state: 'seeded', source_type: 'research', created_at: ago(1), meta: { ladder: { final: { score: 5 } } } },
  { id: id(4), idea: 'How to set up an AI tool for your team: five tips', state: 'seeded', source_type: 'manual', source_ref: 'said:synthetic', created_at: ago(4), meta: {} },
  { id: id(5), idea: 'Regulation and compliance for AI in banks', state: 'seeded', source_type: 'research', created_at: ago(2), meta: { ladder: { final: { score: 9 } } } },
  { id: id(6), idea: 'A walk in the park', state: 'seeded', source_type: 'research', created_at: ago(2), meta: {} },
  { id: id(7), idea: 'New model launch beats the benchmark', state: 'seeded', source_type: 'research', created_at: ago(2), buried_at: ago(1), meta: {} },
  { id: id(8), idea: 'Creators and artists in film use AI', state: 'seeded', source_type: 'research', created_at: ago(5), meta: {} },
  { id: id(9), idea: 'The economy of a rejected idea', state: 'seeded', source_type: 'research', created_at: ago(5), meta: {} },
]
const OUTCOMES: Row[] = [{ id: id(50), week: '2026-11-30', doc: 'ideas', idea_id: id(9), outcome: 'rejected', decided_at: ago(3) }]

describe('POST /api/board/mix/preview', () => {
  it('reads the Sunday pool, tags each idea and fills 12 slots by the shares, ranking within a bucket by the pool\'s order', async () => {
    const shares = { economics: 50, investors: 0, leaders: 0, practical: 0, capabilities: 0, trends: 0, creativity: 0, policy: 50 }
    const { status, out } = await call('operator', 'POST', { op: 'mix-preview' }, { shares, sectors: [] }, { content_ideas: POOL, idea_outcomes: OUTCOMES })
    expect(status).toBe(200)
    const p = out.preview
    expect(Object.keys(p).sort()).toEqual(['board', 'current', 'pool'])
    expect(p.pool).toMatchObject({ days: 14, week_start: WEEK, n: 7, untagged: 1 })
    // Buried and rejected ideas never reach the pool, as in the Sunday gather.
    expect(p.pool.by_bucket).toEqual({ economics: 2, investors: 1, leaders: 0, practical: 1, capabilities: 0, trends: 0, creativity: 1, policy: 1 })
    expect(p.board.slots).toBe(PREVIEW_SLOTS)
    expect(p.board.want).toMatchObject({ economics: 6, policy: 6, investors: 0 })
    // Economics: the higher ladder score first; policy holds one; a bucket at 0 fills nothing.
    expect(p.board.ideas.map((i: Row) => i.id)).toEqual(expect.arrayContaining([id(2), id(1), id(5)]))
    expect(p.board.ideas.findIndex((i: Row) => i.id === id(2))).toBeLessThan(p.board.ideas.findIndex((i: Row) => i.id === id(1)))
    expect(p.board.ideas.some((i: Row) => i.id === id(3) || i.id === id(4))).toBe(false)
    for (const i of p.board.ideas) expect(Object.keys(i).sort()).toEqual(['bucket', 'id', 'sectors', 'title'])
    expect(p.board.got.economics + p.board.got.policy).toBe(p.board.ideas.length)
    expect(p.current).toMatchObject({ version: 0, shares: SHARES })
    expect(Object.values(p.current.want as Row).reduce((a: number, b) => a + Number(b), 0)).toBe(12)
  })

  it('puts his own idea first in its bucket, and an emphasised sector inside its bucket only', async () => {
    const shares = { economics: 0, investors: 50, leaders: 0, practical: 50, capabilities: 0, trends: 0, creativity: 0, policy: 0 }
    const { out } = await call('krish', 'POST', { op: 'mix-preview' }, { shares, sectors: ['music'] }, { content_ideas: POOL, idea_outcomes: [] })
    expect(out.preview.board.ideas.map((i: Row) => i.id).sort()).toEqual([id(3), id(4)].sort())
    expect(out.preview.board.ideas.find((i: Row) => i.id === id(3))).toMatchObject({ bucket: 'investors', sectors: ['music', 'business'] })
  })

  it('refuses a bad mix 400, an operator-free caller 401, a GET 405 and an unreadable pool 503', async () => {
    expect((await call('operator', 'POST', { op: 'mix-preview' }, { shares: { economics: 99 } })).out).toEqual({ ok: false, error: 'shares_must_total_100' })
    expect((await call(null, 'POST', { op: 'mix-preview' }, { shares: SHARES })).status).toBe(401)
    expect((await call('operator', 'GET', { op: 'mix-preview' })).status).toBe(405)
    const down = await call('operator', 'POST', { op: 'mix-preview' }, { shares: SHARES }, {}, ['content_ideas'])
    expect(down).toMatchObject({ status: 503, out: { ok: false, error: 'pool_unavailable' } })
  })

  it('reaches the same op through /api/board/mix/preview when it falls into the week catch-all', async () => {
    const { status, out } = await call('operator', 'POST', { week: 'mix', collection: 'preview' }, { shares: SHARES }, { content_ideas: POOL })
    expect(status).toBe(200)
    expect(out.preview.board.slots).toBe(12)
  })

  it('writes nothing and names the Sunday it previews', async () => {
    const { inserts } = await call('operator', 'POST', { op: 'mix-preview' }, { shares: SHARES }, { content_ideas: POOL })
    expect(inserts).toHaveLength(0)
    expect(nextMonday(new Date('2026-12-04T12:00:00Z'))).toBe('2026-12-07')
    expect(nextMonday(new Date('2026-12-07T12:00:00Z'))).toBe('2026-12-14')
    expect(nextMonday(new Date('2026-12-06T23:00:00Z'))).toBe('2026-12-07')
  })
})

describe('the pool reader the preview shares with the Sunday gather', () => {
  it('keeps what buildSources would offer, in its order, and drops what he rejected', () => {
    const pool = poolOf(POOL, WEEK, new Set([id(9)]))
    expect(pool.map(p => p.row.id)).not.toContain(id(7))
    expect(pool.map(p => p.row.id)).not.toContain(id(9))
    expect(pool[0].candidate.source_kind).toBe('his')
    expect(pool[0].row.id).toBe(id(4))
  })
  it('the gather says the inspiration rows are mostly the Gmail newsletter sweep, not a Drive scan', () => {
    const src = readFileSync('apps/control-plane/api/_weekSources.ts', 'utf8')
    expect(src).toContain('Gmail newsletter sweep')
  })
})

describe('the view\'s mix and tags (contract 1.39.0)', () => {
  let n = 0
  const stamped = (v: number | undefined, at: string) => ({ id: id(700 + n++), meta: { week_option: { week_start: WEEK, at, ...(v === undefined ? {} : { curation_version: v }) } } })
  // readWeekMix selects meta->week_option as week_option.
  const rows = (...xs: Row[]) => xs.map(x => ({ id: x.id, week_option: x.meta.week_option, meta: x.meta }))

  it('carries the version stamped on the week\'s options, the newest stamp when they differ', async () => {
    const { db } = fakeDb({ content_ideas: rows(stamped(1, '2026-12-06T05:00:00Z'), stamped(2, '2026-12-06T06:00:00Z')), curation_mix_versions: [saved(1), saved(2), saved(3)] })
    const mix = await readWeekMix(db as never, WEEK)
    expect(mix).toMatchObject({ version: 2, decided_by: 'Krish', stamped: true })
    expect(Object.keys(mix!).sort()).toEqual(['decided_at', 'decided_by', 'note', 'rev', 'sectors', 'shares', 'stamped', 'version'])
  })

  it('carries the version in force when no option is stamped, and the defaults for a stamp of 0', async () => {
    expect(await readWeekMix(fakeDb({ content_ideas: rows(stamped(undefined, '2026-12-06T05:00:00Z')), curation_mix_versions: [saved(1)] }).db as never, WEEK))
      .toMatchObject({ version: 1, stamped: false })
    expect(await readWeekMix(fakeDb({ content_ideas: rows(stamped(0, '2026-12-06T05:00:00Z')), curation_mix_versions: [saved(1)] }).db as never, WEEK))
      .toMatchObject({ version: 0, decided_by: 'default', stamped: true })
  })

  it('is null, never the defaults, when the ledger or the options cannot be read or a stamped version is gone', async () => {
    expect(await readWeekMix(fakeDb({}, ['content_ideas']).db as never, WEEK)).toBeNull()
    expect(await readWeekMix(fakeDb({}, ['curation_mix_versions']).db as never, WEEK)).toBeNull()
    expect(await readWeekMix(fakeDb({ content_ideas: rows(stamped(7, '2026-12-06T05:00:00Z')), curation_mix_versions: [saved(1)] }).db as never, WEEK)).toBeNull()
  })

  it('stampOf ignores options with no stamp or a malformed one', () => {
    expect(stampOf([])).toBeUndefined()
    expect(stampOf([{ at: 'b' }, { curation_version: -1 }, { curation_version: 1.5 }, null, 'x'])).toBeUndefined()
    expect(stampOf([{ curation_version: 4, at: '2026-12-06T05:00:00Z' }, { curation_version: 3, at: '2026-12-06T04:00:00Z' }])).toBe(4)
  })

  it('tags an idea from its row, else a current kept tag, else its words; an older rev is read again', () => {
    expect(ideaCuration({ row: { title: 'Regulation and compliance for AI in banks' } })).toEqual({ bucket: 'policy', bucket_label: CURATION.buckets.find(b => b.id === 'policy')!.label, sectors: ['finance'] })
    expect(ideaCuration({ kept: { bucket: 'leaders', sectors: ['media'], rev: CURATION_REV }, title: 'Interest rates' })).toMatchObject({ bucket: 'leaders', sectors: ['media'] })
    expect(ideaCuration({ kept: { bucket: 'leaders', sectors: [], rev: 'curation-mix/0' }, title: 'Interest rates and the economy' })).toMatchObject({ bucket: 'economics' })
    expect(ideaCuration({ kept: { bucket: 'gossip', sectors: [], rev: CURATION_REV }, title: 'A walk in the park' })).toEqual({ bucket: null, bucket_label: null, sectors: [] })
  })

  it('every idea in the pinned week carries its bucket, its label and its sectors, and the view carries the mix key', () => {
    const view = JSON.parse(readFileSync('apps/control-plane/api/board/fixtures/week-2026-11-09.view.json', 'utf8'))
    // 1.40.0 adds the week's schedule (_weekSchedule.ts), absent while its switch is off; the mix stays. 1.41.0 adds each idea's research on file (_ideaResearch.ts).
    expect(view.contract_version).toBe('1.41.0')
    expect('mix' in view).toBe(true)
    expect(view.model.ideas.length).toBeGreaterThan(0)
    for (const i of view.model.ideas) {
      expect(i.bucket === null || BUCKET_IDS.includes(i.bucket)).toBe(true)
      expect(i.bucket_label).toBe(i.bucket ? CURATION.buckets.find(b => b.id === i.bucket)!.label : null)
      expect(Array.isArray(i.sectors)).toBe(true)
    }
    const schema = JSON.parse(readFileSync('apps/control-plane/api/board/view.schema.json', 'utf8'))
    expect(schema['x-contract-version']).toBe('1.41.0')
    expect(schema.properties.mix['x-since']).toBe('1.39.0')
    expect(Object.keys(schema.$defs.modelIdea.properties)).toEqual(expect.arrayContaining(['bucket', 'bucket_label', 'sectors']))
  })
})

describe('the stamp on the week\'s options', () => {
  it('stamps the version in force on an option, and nothing when it is unknown', async () => {
    const opt = { week_start: WEEK, series: 'follow_the_money', rank: 1 } as never
    expect(stampOption(opt, 3)).toMatchObject({ curation_version: 3, rank: 1 })
    expect(stampOption(opt, 0)).toMatchObject({ curation_version: 0 })
    expect('curation_version' in stampOption(opt, null)).toBe(false)
    expect(await mixVersionInForce(fakeDb({ curation_mix_versions: [saved(1), saved(2)] }).db as never)).toBe(2)
    expect(await mixVersionInForce(fakeDb({}).db as never)).toBe(0)
    expect(await mixVersionInForce(fakeDb({}, ['curation_mix_versions']).db as never)).toBeNull()
  })
})

describe('the venture and the taxonomy', () => {
  it('names publication by default and refuses any venture with no selection stage', () => {
    expect(ventureOf(undefined)).toBe('publication')
    expect(ventureOf(['publication'])).toBe('publication')
    expect(() => ventureOf('mindmake')).toThrow(MixError)
    expect(taxonomy().buckets).toHaveLength(BUCKET_IDS.length)
  })
})
