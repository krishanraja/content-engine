import { afterEach, describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { SWEEP_DAYS, createCurationSweep, sweepCuration, tagIsCurrent } from '../../apps/control-plane/api/curation/sweep.js'
import { CURATION_REV } from '../../apps/control-plane/api/_curationMix.js'
import { CONTENT_ENGINE_JOBS } from '../../apps/control-plane/lib/contentEngineSchedule.js'

// The daily curation tag sweep (api/curation/sweep.ts) and the one write it makes (content_ideas_tag_curation, migration
// 20270101090100_curation_tag.sql). Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders
// broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage. Intake stays broad: every
// idea is tagged, nothing is dropped for its topic. Every row here is synthetic.

const previous = { ...process.env }
afterEach(() => { for (const key of ['CRON_SECRET', 'ENGINE_OPERATOR_TOKEN']) { if (previous[key] === undefined) delete process.env[key]; else process.env[key] = previous[key] } })

type Row = Record<string, any>
const id = (i: number) => `00000000-0000-4000-8000-${String(i).padStart(12, '0')}`
const NOW = new Date('2026-12-04T13:20:00Z')
const ROWS: Row[] = [
  { id: id(1), idea: 'Interest rates and the economy after the AI boom', title: null, thesis: null, curation: null },
  { id: id(2), idea: 'Regulation and compliance for AI in banks', title: null, thesis: null, curation: { bucket: 'policy', sectors: ['finance'], rev: CURATION_REV } },
  { id: id(3), idea: 'Creators and artists in film use AI', title: null, thesis: null, curation: { bucket: 'leaders', sectors: [], rev: 'curation-mix/0' } },
  { id: id(4), idea: 'A walk in the park', title: null, thesis: null },
]

function fakeDb(rows: Row[], opts: { readError?: boolean; rpcError?: boolean } = {}) {
  const calls: { select: string[]; gte: Array<[string, string]>; rpc: Array<{ fn: string; args: any }>; writes: number } = { select: [], gte: [], rpc: [], writes: 0 }
  const db = {
    from: (table: string) => {
      expect(table).toBe('content_ideas')
      let lo = 0, hi = Infinity
      const q: any = {
        select: (cols: string) => { calls.select.push(cols); return q },
        gte: (k: string, v: string) => { calls.gte.push([k, v]); return q },
        order: () => q,
        range: (a: number, b: number) => { lo = a; hi = b; return q },
        update: () => { calls.writes++; return q },
        upsert: () => { calls.writes++; return q },
        then: (ok: (v: unknown) => unknown, bad: (e: unknown) => unknown) =>
          Promise.resolve(opts.readError ? { data: null, error: { message: 'synthetic outage' } } : { data: rows.slice(lo, hi + 1), error: null }).then(ok, bad),
      }
      return q
    },
    rpc: async (fn: string, args: any) => {
      calls.rpc.push({ fn, args })
      return opts.rpcError ? { data: null, error: { message: 'function does not exist' } } : { data: args.p.length, error: null }
    },
  }
  return { db, calls }
}

describe('the curation tag sweep', () => {
  it('tags only the rows whose tag is missing or of an older rev, through the one merge write', async () => {
    const { db, calls } = fakeDb(ROWS)
    const report = await sweepCuration(db as never, { now: NOW })
    expect(report).toMatchObject({ ok: true, days: SWEEP_DAYS, read: 4, current: 1, needed: 3, tagged: 3, untagged: 1, batches_failed: 0 })
    expect(report.by_bucket).toMatchObject({ economics: 1, creativity: 1, policy: 0 })
    expect(calls.writes).toBe(0)
    expect(calls.rpc).toHaveLength(1)
    expect(calls.rpc[0].fn).toBe('content_ideas_tag_curation')
    const p = calls.rpc[0].args.p as Array<{ id: string; curation: Row }>
    expect(p.map(e => e.id)).toEqual([id(1), id(3), id(4)])
    expect(p[0].curation).toEqual({ bucket: 'economics', sectors: [], rev: CURATION_REV, by: 'rules', classified_at: NOW.toISOString() })
    expect(p[1].curation).toMatchObject({ bucket: 'creativity', sectors: ['film_tv', 'creator'], rev: CURATION_REV })
    // An idea with no bucket's cue is still tagged, bucket null: intake never drops it.
    expect(p[2].curation).toMatchObject({ bucket: null, sectors: [], by: 'none' })
    // The payload is only ids and tags: no title or other words leave the row.
    expect(JSON.stringify(p)).not.toContain('Interest rates')
  })

  it('reads only the words the classifier reads and the tag, never the whole meta, over the window', async () => {
    const { db, calls } = fakeDb(ROWS)
    await sweepCuration(db as never, { now: NOW, days: 7 })
    expect(calls.select[0]).toBe('id, idea, title, thesis, curation:meta->curation, summary:meta->summary')
    expect(calls.gte[0]).toEqual(['created_at', '2026-11-27T13:20:00.000Z'])
  })

  it('a dry run counts what it would tag and writes nothing', async () => {
    const { db, calls } = fakeDb(ROWS)
    const report = await sweepCuration(db as never, { now: NOW, dryRun: true })
    expect(report).toMatchObject({ ok: true, dry_run: true, needed: 3, tagged: 0 })
    expect(calls.rpc).toHaveLength(0)
  })

  it('writes in batches of 200 and pages its read', async () => {
    const many = Array.from({ length: 1450 }, (_, i) => ({ id: id(1000 + i), idea: 'Interest rates and the economy', title: null, thesis: null }))
    const { db, calls } = fakeDb(many)
    const report = await sweepCuration(db as never, { now: NOW })
    expect(report).toMatchObject({ ok: true, read: 1450, needed: 1450, tagged: 1450 })
    expect(calls.rpc.map(c => c.args.p.length)).toEqual([200, 200, 200, 200, 200, 200, 200, 50])
  })

  it('fails the run when the ideas cannot be read or a batch cannot be written, so Control Center shows it', async () => {
    expect(await sweepCuration(fakeDb(ROWS, { readError: true }).db as never, { now: NOW })).toMatchObject({ ok: false, error: 'ideas_unreadable' })
    const failed = await sweepCuration(fakeDb(ROWS, { rpcError: true }).db as never, { now: NOW })
    expect(failed).toMatchObject({ ok: false, error: 'tag_write_unavailable', batches_failed: 1, tagged: 0 })
  })

  it('knows a current tag by its rev only', () => {
    expect(tagIsCurrent({ rev: CURATION_REV, bucket: null })).toBe(true)
    expect(tagIsCurrent({ rev: 'curation-mix/0' })).toBe(false)
    expect(tagIsCurrent(null)).toBe(false)
    expect(tagIsCurrent('curation-mix/1')).toBe(false)
  })
})

describe('the sweep route', () => {
  async function call(method: string, headers: Row, body?: unknown, rows = ROWS, opts = {}) {
    const fake = fakeDb(rows, opts)
    const handler = createCurationSweep(async () => fake.db as never)
    let status = 0; let out: any
    const res = { setHeader() { return res }, status(c: number) { status = c; return res }, json(v: unknown) { out = v; return res }, end() { return res }, send(v: unknown) { out = v; return res } } as unknown as VercelResponse
    await handler({ method, headers, body, query: {} } as unknown as VercelRequest, res)
    return { status, out, calls: fake.calls }
  }

  it('runs on the cron secret and refuses anyone else', async () => {
    process.env.CRON_SECRET = 'synthetic-cron'
    const ok = await call('GET', { authorization: 'Bearer synthetic-cron' })
    expect(ok.status).toBe(200)
    expect(ok.out).toMatchObject({ ok: true, needed: 3 })
    const nobody = await call('GET', {})
    expect(nobody.status).toBeGreaterThanOrEqual(401)
    expect(nobody.calls.rpc).toHaveLength(0)
  })

  it('takes a dry run or a window from the engine key, and refuses a bad window', async () => {
    process.env.CRON_SECRET = 'synthetic-cron'
    process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
    const dry = await call('POST', { authorization: 'Bearer synthetic-operator' }, { dry_run: true, days: 10 })
    expect(dry.status).toBe(200)
    expect(dry.out).toMatchObject({ dry_run: true, days: 10, tagged: 0 })
    expect(dry.calls.rpc).toHaveLength(0)
    expect((await call('POST', { authorization: 'Bearer synthetic-operator' }, { days: 400 })).out).toEqual({ ok: false, error: 'invalid_days' })
  })

  it('answers 503 with counts only when the write is not there yet', async () => {
    process.env.CRON_SECRET = 'synthetic-cron'
    const down = await call('GET', { authorization: 'Bearer synthetic-cron' }, undefined, ROWS, { rpcError: true })
    expect(down.status).toBe(503)
    expect(down.out.error).toBe('tag_write_unavailable')
    expect(JSON.stringify(down.out)).not.toMatch(/Interest|Regulation|Creators/)
  })

  it('is a scheduled job of the engine, daily, with its cron in vercel.json', () => {
    expect(CONTENT_ENGINE_JOBS.find(j => j.job === 'curation_tag')).toMatchObject({ path: '/api/curation/sweep' })
    const vercel = JSON.parse(readFileSync('apps/control-plane/vercel.json', 'utf8'))
    expect(vercel.crons).toEqual(expect.arrayContaining([{ path: '/api/curation/sweep', schedule: '20 13 * * *' }]))
  })
})

describe('the tag write (migration 20270101090100_curation_tag.sql)', () => {
  const sql = readFileSync('supabase/migrations/20270101090100_curation_tag.sql', 'utf8')
  const body = sql.replace(/--.*$/gm, '')
  it('merges meta.curation into meta and touches nothing else', () => {
    expect(body).toMatch(/set meta = coalesce\(.*\) \|\| jsonb_build_object\('curation', tag\)/)
    expect(body).not.toMatch(/updated_at/)
    expect(body).not.toMatch(/scheduled_for|buried_at|state\s*=/)
    expect(body).toMatch(/\(meta -> 'curation'\) is distinct from tag/)
  })
  it('checks every tag against the bucket list and is the service role\'s only', () => {
    expect(body).toContain('public.curation_mix_bucket_ids()')
    expect(body).toMatch(/revoke all on function public\.content_ideas_tag_curation\(jsonb\) from public, anon, authenticated/)
    expect(body).toMatch(/grant execute on function public\.content_ideas_tag_curation\(jsonb\) to service_role/)
    expect(body).toMatch(/security definer/)
    expect(body).toMatch(/set search_path = public, pg_temp/)
  })
  it('carries no word the taste guard reserves for a migration Krish signs in person', () => {
    expect(sql.toLowerCase()).not.toContain('mandate')
  })
})
