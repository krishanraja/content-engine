import { beforeEach, expect, it, vi } from 'vitest'

// The hub's record says surfaced only for a story that went out (AI observatory plan, 2026-12-03). The ledger is
// written once the snapshot is saved; a day too thin to print is recorded with nothing surfaced; a failed save or an
// invalid snapshot records nothing, so a same-day retry is not blocked by rows that claimed a print. This fails if
// the record is written before the save again, or with a surfaced row on a day that printed nothing.

const io = vi.hoisted(() => ({ order: [] as string[], record: vi.fn(), save: vi.fn(), edition: vi.fn(), valid: vi.fn() }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => {
  const chain: any = new Proxy({}, { get: (_t, p: string) => p === 'then'
    ? (ok: (v: unknown) => unknown) => Promise.resolve({ data: { complete: true }, error: null }).then(ok)
    : p === 'single' ? async () => ({ data: { complete: false, lease_until: '2026-12-03T07:00Z' }, error: null }) : () => chain })
  return { supabase: { rpc: async () => ({ data: true, error: null }), from: () => chain } }
})
vi.mock('../../apps/control-plane/api/_auth.js', () => ({ guardOperatorOrCron: () => false }))
vi.mock('../../apps/control-plane/api/_meter.js', () => ({ meterScope: (_s: unknown, f: () => unknown) => f(), OWN_ALLOWANCES: {} }))
vi.mock('../../apps/control-plane/api/_observations.js', () => ({ recordObservations: io.record }))
vi.mock('../../apps/control-plane/lib/hub/store.js', () => ({
  latest: async () => null, discover: async () => [], markets: async () => null, pieces: async () => [],
  save: io.save,
}))
vi.mock('../../apps/control-plane/lib/hub/editorial.js', () => ({ MIN_ITEMS: 3, MAX_ITEMS: 12, writeEdition: io.edition }))
vi.mock('../../apps/control-plane/lib/hub/snapshot.js', () => ({ snapshotFaults: () => io.valid() ? '' : 'items.0.url', salvage: (s: unknown) => s }))
vi.mock('../../apps/control-plane/lib/hub/announce.js', () => ({ announceEdition: async () => 'skipped' }))
vi.mock('../../apps/control-plane/lib/hub/wiki.js', () => ({ wikiClient: () => ({ image: async () => null, attention: async () => null }), chooseImage: async () => null }))
vi.mock('../../apps/control-plane/lib/hub/pieceQuestions.js', () => ({ pieceQuestions: async () => ({}) }))
vi.mock('../../apps/control-plane/lib/hub/weekCards.js', () => ({ weekCards: async () => [] }))

import { HubLedger } from '../../apps/control-plane/lib/hub/observe.js'
import { cron, refresh } from '../../apps/control-plane/lib/hub/pipeline.js'
import type { Candidate } from '../../apps/control-plane/lib/hub/feeds.js'

const now = Date.parse('2026-12-03T06:00Z')
const story = (i: number): Candidate => ({ title: 'Story ' + i, url: 'https://www.billboard.com/story/' + i, summary: 'Summary ' + i,
  date: '2026-12-02T16:00:00.000Z', outlet: 'Billboard', domain: 'billboard.com', sector: 'music' })
const draft = (c: Candidate) => ({ item: { id: c.url, url: c.url, subsector: 'music' }, people: [], organisations: [] })

function edition(printed: number) {
  const cands = Array.from({ length: 5 }, (_, i) => story(i))
  const ledger = new HubLedger()
  ledger.rank(cands.map(c => [c]), 'music', () => ({ stage: 'relevance', surfaced: false, reason: 'not_relevant' }))
  for (const c of cands.slice(0, printed)) ledger.note([c], { stage: 'curation', surfaced: true, reason: null, read: c })
  return { drafts: cands.slice(0, printed).map(draft), trends: [], funnel: { candidates: 5, ranked: 5 }, ledger }
}

beforeEach(() => {
  vi.clearAllMocks()
  io.order.length = 0
  io.record.mockImplementation(async (rows: any[]) => { io.order.push('record'); return { ok: true, attempted: rows.length, written: rows.length } })
  io.save.mockImplementation(async () => { io.order.push('save') })
  io.valid.mockReturnValue(true)
})

it('records the edition after it is saved, with the printed stories surfaced', async () => {
  io.edition.mockResolvedValue(edition(3))
  const out: any = await refresh('daily', now)
  expect(io.order).toEqual(['save', 'record'])
  const rows = io.record.mock.calls[0][0] as any[]
  expect(rows.filter(r => r.surfaced)).toHaveLength(3)
  expect(out).toMatchObject({ ranked: 5, observations_written: 5, observations_failed: 0 })
})

it('a day too thin to print records every candidate with nothing surfaced, and the counts ride on the failure', async () => {
  io.edition.mockResolvedValue(edition(2))
  const err: any = await refresh('daily', now).catch(e => e)
  expect(err.message).toBe('insufficient_verified_stories')
  expect(io.save).not.toHaveBeenCalled()
  const rows = io.record.mock.calls[0][0] as any[]
  expect(rows).toHaveLength(5)
  expect(rows.some(r => r.surfaced)).toBe(false)
  expect(rows.filter(r => r.dropReason === 'edition_thin')).toHaveLength(2)
  expect(err.funnel).toMatchObject({ ranked: 5, observations_written: 5, observations_failed: 0 })
})

it('records nothing when the save fails or the snapshot is invalid', async () => {
  io.edition.mockResolvedValue(edition(3))
  io.save.mockRejectedValueOnce(Error('save_failed'))
  await expect(refresh('daily', now)).rejects.toThrow('save_failed')
  io.valid.mockReturnValueOnce(false)
  await expect(refresh('daily', now)).rejects.toThrow('invalid_snapshot')
  expect(io.record).not.toHaveBeenCalled()
})

it('an invalid edition says which field in the run ledger, never the words', async () => {
  io.edition.mockResolvedValue(edition(3))
  io.valid.mockReturnValueOnce(false)
  let body: any
  const res: any = { status: () => res, json: (b: unknown) => { body = b } }
  await cron('daily')({} as any, res)
  expect(body).toMatchObject({ ok: false, error: 'invalid_snapshot at items.0.url' })
})
