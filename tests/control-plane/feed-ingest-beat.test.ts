import { beforeEach, describe, expect, it, vi } from 'vitest'

// feed/ingest and the beat. Ruling (Krish, 2026-12-04): sliders replace the
// bans; the reader is business leaders broadly, and one curation mix of bucket
// shares, set by him and versioned, steers every stage.
//
// From 2026-11-24 this file proved that a story in the CTRL pool's governance
// or security lane, or with an avoid-list headline, was dropped at intake as
// off_beat. Those tests change meaning here on purpose: intake stays broad, so
// nothing is dropped for its topic, and every inserted row is tagged once with
// its curation bucket and sectors (meta.curation) for the board, the off days
// and the edition to fill to his shares. A policy story lands tagged policy;
// with policy at 0 it never takes a slot. What still drops at intake is a
// duplicate, and a story the relevance filter is confident has no AI angle.
// The database, the pool and the archive are fakes that record what they are
// handed. Every headline is invented.

type Row = Record<string, any>
const inserted: Row[] = []
const observed: Row[] = []
let pool: Row[] = []

function builder(table: string) {
  let op = 'select'
  let body: unknown = null
  const answer = () => {
    if (table === 'content_ideas' && op === 'insert') {
      inserted.push(...(body as Row[]))
      return { data: null, count: (body as Row[]).length, error: null }
    }
    return { data: [], error: null }
  }
  const b: any = new Proxy({}, {
    get(_t, prop: string) {
      if (prop === 'then') return (ok: (v: unknown) => unknown, bad: (e: unknown) => unknown) => Promise.resolve(answer()).then(ok, bad)
      if (prop === 'insert') return (v: unknown) => { op = 'insert'; body = v; return b }
      return () => b
    },
  })
  return b
}

vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: { from: (t: string) => builder(t) } }))
vi.mock('../../apps/control-plane/api/_auth.js', () => ({ guardCronRoute: () => false }))
vi.mock('../../apps/control-plane/api/_runs.js', () => ({ withContentRun: (_job: string, h: unknown) => h }))
vi.mock('../../apps/control-plane/api/_pool.js', () => ({
  poolConfigured: () => true,
  fetchPoolDays: async () => ({ days: 1, stories: pool }),
}))
vi.mock('../../apps/control-plane/api/_observations.js', () => ({
  recordObservations: async (rows: Row[]) => { observed.push(...rows); return { ok: true, attempted: rows.length, written: rows.length } },
}))

const handler = (await import('../../apps/control-plane/api/feed/ingest.js')).default as (req: unknown, res: unknown) => Promise<unknown>

function story(headline: string, category: string | null, n: number): Row {
  return {
    day: '2026-11-24', headline, say: null, truncated: false, source: 'example.com',
    url: `https://example.com/${n}`, sourceUrls: [], category, sourceCount: 2,
  }
}

async function run() {
  let out: { status: number; body: Row } = { status: 200, body: {} }
  const res: any = {
    setHeader: () => res,
    status: (n: number) => ({ json: (b: Row) => { out = { status: n, body: b }; return res } }),
    json: (b: Row) => { out = { status: 200, body: b }; return res },
  }
  await handler({ method: 'POST', headers: {}, query: {} }, res)
  return out
}

beforeEach(() => {
  inserted.length = 0
  observed.length = 0
  delete process.env.ANTHROPIC_API_KEY
})

describe('feed/ingest keeps every topic and tags it', () => {
  it('drops no governance, security, regulation or enterprise story for its topic', async () => {
    pool = [
      story('New AI oversight board formed', 'governance', 1),
      story('Banks weigh AI fraud costs per customer', 'security', 2),
      story('EU AI Act vote', 'model', 3),
      story('Regulators fine AI firm over privacy violations', null, 4),
      story('Enterprise rolls out Copilot to staff', 'org', 5),
      story('Artist releases AI album', 'product', 6),
    ]
    const r = await run()
    expect(r.status).toBe(200)
    expect(r.body.off_beat).toBeUndefined()
    expect(inserted.map(x => x.idea)).toEqual(pool.map(p => p.headline))
    expect(observed.every(o => o.surfaced && o.dropReason === null)).toBe(true)
  })

  it('tags every inserted row with its curation bucket, sectors and rev', async () => {
    const { CURATION_REV } = await import('../../apps/control-plane/api/_curationMix.js')
    pool = [
      story('Regulators fine AI firm over privacy violations', 'governance', 1),
      story('Record labels price AI licences per song', 'economics', 2),
      story('Mistral raises $640M Series C', 'economics', 3),
    ]
    const r = await run()
    const tags = inserted.map(x => x.meta.curation)
    expect(tags.map(t => t.bucket)).toEqual(['policy', 'investors', 'investors'])
    expect(tags[1].sectors).toContain('music')
    for (const t of tags) {
      expect(t.rev).toBe(CURATION_REV)
      expect(t.by).toBe('rules')
      expect(typeof t.classified_at).toBe('string')
    }
    // The pool's own reading stays beside the tag; the tag never replaces meta.
    expect(inserted[0].meta.pool.category).toBe('governance')
    expect(r.body.by_bucket).toEqual({ policy: 1, investors: 2 })
  })

  it('still drops a duplicate', async () => {
    pool = [story('Label partners with Suno', 'economics', 7), { ...story('Label partners with Suno', 'economics', 8), url: 'https://example.com/7' }]
    await run()
    expect(inserted).toHaveLength(1)
    expect(observed.filter(o => !o.surfaced).map(o => o.dropReason)).toEqual(['duplicate'])
  })
})
