import { beforeEach, expect, it, vi } from 'vitest'
import { bodyHash } from '../../apps/control-plane/api/_factGate.js'

// The edition keeps every ranked candidate (AI observatory plan, 2026-12-03). Until then the hub printed its dozen
// and its rejects lived only in a log line. This fails if any ranked candidate, printed or turned down, reaches the
// end of an edition without a row in trend_observations, or if a failed record fails the edition.

const io = vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
  return { readArticle: vi.fn(), model: vi.fn(), facts: vi.fn(), panel: vi.fn(), record: vi.fn() }
})
vi.mock('../../apps/control-plane/lib/hub/articles.js', () => ({ readPage: vi.fn(), readArticle: io.readArticle }))
vi.mock('../../apps/control-plane/api/_content.js', async load => ({ ...await load<object>(), callClaude: io.model }))
vi.mock('../../apps/control-plane/api/content-ideas/[id]/fact-check.js', () => ({ checkSourcedBody: io.facts }))
vi.mock('../../apps/control-plane/api/_judges/panel.js', async load => ({ ...await load<object>(), runPanel: io.panel }))
vi.mock('../../apps/control-plane/api/_claimReader.js', () => ({ readPageClaims: async () => ({ claims: [] }) }))
vi.mock('../../apps/control-plane/api/_meter.js', async load => ({ ...await load<object>(), runSpend: async () => 0 }))
vi.mock('../../apps/control-plane/api/_observations.js', async load => ({ ...await load<object>(), recordObservations: io.record }))

import { writeEdition } from '../../apps/control-plane/lib/hub/editorial.js'
import type { Candidate } from '../../apps/control-plane/lib/hub/feeds.js'

const now = Date.parse('2026-12-03T06:00Z')
const sector = (i: number): Candidate => ({ title: 'AI music licensing event ' + i, url: 'https://www.billboard.com/story/' + i,
  summary: 'A label and an AI firm agreed terms ' + i, date: '2026-12-02T16:00:00.000Z', outlet: 'Billboard', domain: 'billboard.com', sector: 'music' })
const trend: Candidate = { title: 'AI spending figures rise at a studio', url: 'https://musically.com/trend/1', summary: 'Company results show AI spend',
  date: '2026-12-02T12:00:00.000Z', outlet: 'Music Ally', domain: 'musically.com', sector: '', trend: 'money' }
const rows = () => [...Array.from({ length: 7 }, (_, i) => sector(i)), trend]

beforeEach(() => {
  vi.clearAllMocks()
  io.readArticle.mockImplementation(async (url: string) => url.endsWith('/6') ? null : ({ url, text: 'Published account ' + url.split('/').at(-1) }))
  io.model.mockImplementation(async (opts: { agent: string; user: string }) => {
    const input = JSON.parse(opts.user)
    // The relevance call leaves event 5 out; everything else is ranked in.
    if (opts.agent === 'hub-relevance') return JSON.stringify({ stories: input.filter((r: any) => !r.title.endsWith(' 5')).map((r: any) => ({ ids: [r.id], subsector: 'music' })) })
    if (opts.agent === 'hub-trends') return JSON.stringify({ stories: input.map((r: any) => ({ ids: [r.id], trend: 'money' })) })
    if (opts.agent === 'hub-trend-line') return JSON.stringify({ moving: null, why: null })
    return JSON.stringify({ headline: input.title, dek: 'The publisher documented the offer.', why: 'The licence covers studios.',
      question: 'Who decides what counts as the song once a machine has heard it?', companies: [], people: [], accusation: false, subject: 'a desk' })
  })
  // Event 3 fails the fact gate; event 4 is plain news the curation prosecutor kills.
  io.facts.mockImplementation(async (body: string) => ({ version: 1, body_hash: bodyHash(body), passed: !body.includes('event 3'),
    independent_checker: 'fixture', blocking: 0, claims: [{ on_file: { verdict: body.includes('event 3') ? 'contradicted' : 'supported' }, verdict: 'supported' }] }))
  io.panel.mockImplementation(async (input: { artifact: string }) => {
    const plain = input.artifact.includes('event 4')
    return { verdicts: [{ judge: 'idea', score: 8, verdict: 'pass' }, { judge: 'angle', score: plain ? 4 : 7, verdict: plain ? 'revise' : 'pass' },
      { judge: 'question', score: plain ? 3 : 9, verdict: plain ? 'revise' : 'pass' }, { judge: 'prosecutor', score: plain ? 9 : 2, verdict: plain ? 'kill' : 'pass', adversarial: true }] }
  })
})

it('records every ranked candidate: the printed ones surfaced, every reject with its stage and reason', async () => {
  const written: any[] = []
  io.record.mockImplementation(async (r: any[]) => { written.push(...r); return { ok: true, attempted: r.length, written: r.length } })
  const edition = await writeEdition(rows(), now)

  // Every candidate the hub ranked has exactly one row: none is dropped without being written down.
  expect(written.map(r => r.url).sort()).toEqual(rows().map(r => r.url).sort())
  for (const r of written) {
    expect(r.origin).toBe('hub')
    expect(r.collector).toMatch(/^hub\/[a-z]+$/)
    expect(r.observedOn).toBe('2026-12-03')
    if (r.surfaced) expect(r.dropReason ?? null).toBeNull()
    else expect(r.dropReason).toBeTruthy()
  }
  const by = (i: number) => written.find(r => r.url.endsWith('/story/' + i))
  const printed = edition.drafts.map(d => d.item.url)
  expect(written.filter(r => r.surfaced && !r.category?.startsWith('money')).map(r => r.url).sort()).toEqual(printed.sort())
  expect(by(3)).toMatchObject({ surfaced: false, dropReason: 'fact_failed', collector: 'hub/fact' })
  expect(by(4)).toMatchObject({ surfaced: false, dropReason: 'curation_vetoed', collector: 'hub/curation' })
  expect(by(5)).toMatchObject({ surfaced: false, dropReason: 'not_relevant', collector: 'hub/relevance' })
  expect(by(6)).toMatchObject({ surfaced: false, dropReason: 'unreadable', collector: 'hub/write' })
  expect(by(0)).toMatchObject({ surfaced: true, collector: 'hub/curation' })
  expect(written.find(r => r.url === trend.url)).toMatchObject({ surfaced: true, collector: 'hub/trend', category: 'money' })
  // The record's own counts ride on the funnel, which the run ledger keeps.
  expect(edition.funnel).toMatchObject({ ranked: 8, observations_written: 8, observations_failed: 0 })
  // No extra paid call: one relevance call, one trend call, one write per group that reached the writer.
  expect(io.model.mock.calls.filter(([o]) => o.agent === 'hub-relevance')).toHaveLength(1)
})

it('never fails the edition when the record cannot be written, and counts the failure', async () => {
  io.record.mockImplementation(async () => { throw Error('database down') })
  const edition = await writeEdition(rows(), now)
  expect(edition.drafts.length).toBeGreaterThan(0)
  expect(edition.funnel?.observations_written).toBe(0)
  expect(edition.funnel?.observations_failed).toBe(8)

  io.record.mockImplementation(async (r: any[]) => ({ ok: false, attempted: r.length, written: 0, reason: 'refused' }))
  const again = await writeEdition(rows(), now)
  expect(again.funnel).toMatchObject({ observations_written: 0, observations_failed: 8 })
})
