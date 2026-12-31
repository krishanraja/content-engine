import { readFileSync, readdirSync } from 'node:fs'
import { beforeEach, expect, it, vi } from 'vitest'
import { hubCheck, hubClaim } from '../helpers/hub-facts.js'

// A story the fact gate refuses says why (2026-12-30). About half the stories the edition wrote were refused there for
// five weeks and the record said only `fact_failed`. This fails if a refused story loses its words, its failed claims
// or its cause, if a check that never finished reads as anything else, or if a public reader could return them.

const io = vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
  return { model: vi.fn(), facts: vi.fn() }
})
vi.mock('../../apps/control-plane/lib/hub/articles.js', () => ({ readPage: vi.fn(), readArticle: async (url: string) => ({ url, text: 'Published account' }) }))
vi.mock('../../apps/control-plane/api/_content.js', async load => ({ ...await load<object>(), callClaude: io.model }))
vi.mock('../../apps/control-plane/api/content-ideas/[id]/fact-check.js', () => ({ checkSourcedBody: io.facts }))
vi.mock('../../apps/control-plane/api/_judges/panel.js', async load => ({ ...await load<object>(), runPanel: async () => ({ verdicts: [
  { judge: 'idea', score: 8, verdict: 'pass' }, { judge: 'angle', score: 8, verdict: 'pass' }, { judge: 'question', score: 8, verdict: 'pass' },
  { judge: 'prosecutor', score: 2, verdict: 'pass', adversarial: true }] }) }))
vi.mock('../../apps/control-plane/api/_claimReader.js', () => ({ readPageClaims: async () => ({ claims: [] }) }))
vi.mock('../../apps/control-plane/api/_meter.js', async load => ({ ...await load<object>(), runSpend: async () => 0 }))

import { quotesFail, type CheckedClaim, type FactCheck } from '../../apps/control-plane/api/_factGate.js'
import { ModelUnavailableError } from '../../apps/control-plane/api/_modelProvider.js'
import { countsFrom } from '../../apps/control-plane/api/_runs.js'
import { hubFactOk, writeEdition } from '../../apps/control-plane/lib/hub/editorial.js'
import { MAX_CLAIMS, REFUSAL_CAUSES, factRefusal, refusalCause } from '../../apps/control-plane/lib/hub/factRefusal.js'
import type { Candidate } from '../../apps/control-plane/lib/hub/feeds.js'

const item = { headline: 'A label licensed its catalogue', dek: 'The firm paid for the rights.', why: 'It gives studios a price to point at.' }
const body = [item.headline, item.dek, item.why].join('\n\n')
const good = hubClaim(item.headline)
const claim = (over: { on?: Partial<CheckedClaim['on_file']>; web?: Partial<CheckedClaim['independent']>; verdict?: CheckedClaim['verdict'] }, sentence = item.dek): CheckedClaim => {
  const c = hubClaim(sentence)
  return { ...c, on_file: { ...c.on_file, ...over.on }, independent: { ...c.independent, ...over.web }, verdict: over.verdict ?? 'unverified' }
}
const missing = (note: string | null, sentence?: string) => claim({ on: { verdict: 'not_found', quote: null, note } }, sentence)
const cause = (fact: FactCheck) => {
  expect(hubFactOk(fact, body, item.why)).toBe(false)
  return refusalCause(fact, body, item.why)
}

it('gives each refusal its one cause', () => {
  expect(cause(hubCheck(body, [good, hubClaim(item.dek, 'contradicted')]))).toBe('contradicted_by_source')
  expect(cause(hubCheck(body, [good, claim({ web: { verdict: 'contradicted' }, verdict: 'contradicted' })]))).toBe('contradicted_by_web')
  expect(cause(hubCheck(body, [good, missing(null)]))).toBe('not_in_source')
  // The web alone is not enough for a headline or a dek, so a claim it verified can still refuse the story.
  expect(cause(hubCheck(body, [good, claim({ on: { verdict: 'not_found', quote: null },
    web: { verdict: 'supported', evidence: item.dek, url: 'https://example.com/a' }, verdict: 'verified_web' })]))).toBe('not_in_source')
  expect(cause(hubCheck(body, [good, missing('check failed: timeout')]))).toBe('check_unfinished')
  expect(cause(hubCheck(body, [good, claim({ on: { primary: false }, web: { evidence: 'check failed: perplexity_429' } })]))).toBe('check_unfinished')
  expect(cause({ ...hubCheck(body, [good]), unchecked: 2, passed: false, blocking: 2 })).toBe('check_unfinished')
  expect(cause({ ...hubCheck(body, [good]), independent_checker: null, passed: false })).toBe('check_unfinished')
  expect(refusalCause(null, body, item.why)).toBe('check_unfinished')
})

it('reads a quote or figure that did not hold from the words the check itself writes', () => {
  const source = 'The firm paid $900 million a year for the rights to the whole catalogue.'
  const notes = [quotesFail(['short'], source, 'x'), quotesFail(['The firm paid nothing at all for it.'], source, 'x'),
    quotesFail(['for the rights to the whole catalogue'], source, 'It paid $400 million.')]
  expect(new Set(notes.map(n => n!.slice(0, 12))).size).toBe(3)
  for (const note of notes) expect(cause(hubCheck(body, [good, missing(note + '; model said: yes')]))).toBe('quote_mismatch')
})

it('names the gate rule when every claim held', () => {
  const text = body.replace('The firm paid', 'The firm paid $9 million')
  const fact = hubCheck(text, [good, hubClaim('The firm paid $9 million for the rights.', 'supported', 'The firm paid for the rights.')])
  fact.claims[1]!.on_file.quote = 'The firm paid for the rights.'
  expect(hubFactOk(fact, text, item.why)).toBe(false)
  expect(refusalCause(fact, text, item.why)).toBe('gate_rule')
})

it('takes the strongest finding, and never blames interpretation the gate allows', () => {
  expect(cause(hubCheck(body, [missing('check failed: x', item.headline), hubClaim(item.dek, 'contradicted')]))).toBe('contradicted_by_source')
  const record = factRefusal(hubCheck(body, [good, missing(null), missing(null, item.why)]), item, body)
  expect(record.claims.map(c => c.claim)).toEqual([item.dek])
})

it('keeps the record bounded and storable', () => {
  const long = 'x'.repeat(5000)
  const bad = claim({ on: { verdict: 'not_found', quote: long, note: 'a\u0000b\ud800c' }, web: { evidence: '\u{1F600}'.repeat(500) } })
  const record = factRefusal(hubCheck(body, Array.from({ length: 40 }, () => bad)), item, body)
  expect(record).toMatchObject({ failed: 40, headline: item.headline, dek: item.dek, why: item.why })
  expect(record.claims).toHaveLength(MAX_CLAIMS)
  expect(record.claims[0]!.on_file.quote!.length).toBeLessThanOrEqual(400)
  expect(record.claims[0]!.on_file.note).toBe('a b c')
  expect(JSON.stringify(record)).not.toMatch(/\\u0000|\\ud[89a-f]/i)
  expect(JSON.stringify(record).length).toBeLessThan(32_000)
  // A malformed check is recorded, never thrown on.
  expect(factRefusal({ claims: [null, {}] } as unknown as FactCheck, item, body)).toMatchObject({ failed: 2, claims: [{ claim: '' }, { claim: '' }] })
})

const story = (i: number): Candidate => ({ title: 'AI music licensing event ' + i, url: 'https://www.billboard.com/story/' + i,
  summary: 'A label and an AI firm agreed terms ' + i, date: '2026-12-02T16:00:00.000Z', outlet: 'Billboard', domain: 'billboard.com', sector: 'music' })
const trend: Candidate = { ...story(9), url: 'https://musically.com/trend/9', domain: 'musically.com', sector: '', trend: 'money' }

beforeEach(() => {
  io.model.mockImplementation(async (opts: { agent: string; user: string }) => {
    const input = JSON.parse(opts.user)
    // Events 0 and 1 are one story from two pages.
    if (opts.agent === 'hub-relevance') {
      const id = (n: number) => input.find((r: any) => r.title.endsWith(' ' + n)).id
      return JSON.stringify({ stories: [[id(0), id(1)], [id(2)], [id(3)]].map(ids => ({ ids, subsector: 'music' })) })
    }
    if (opts.agent === 'hub-trends') return JSON.stringify({ stories: [{ ids: [0], trend: 'money' }] })
    if (opts.agent === 'hub-trend-line') return JSON.stringify({ moving: null, why: null })
    return JSON.stringify({ headline: input.title, dek: 'The publisher documented the offer.', why: 'The licence covers studios.',
      question: null, companies: [], people: [], accusation: false, subject: 'a desk' })
  })
  io.facts.mockImplementation(async (text: string) => {
    if (text.includes('event 2')) throw new ModelUnavailableError({ class: 'timeout', message: 'secret provider words' } as any, 'fact_check')
    return hubCheck(text, [hubClaim(text, /event [09]/.test(text) ? 'contradicted' : 'supported')])
  })
})

it('writes the refusal on the read page alone, counts it by cause, and logs none of its new words', async () => {
  const logs: string[] = []
  for (const level of ['info', 'warn', 'error', 'log'] as const) vi.spyOn(console, level).mockImplementation((...a) => { logs.push(a.join(' ')) })
  const edition = await writeEdition([0, 1, 2, 3].map(story).concat(trend), Date.parse('2026-12-03T06:00Z'))
  const rows = edition.ledger!.observations('2026-12-03')
  const by = (n: number) => rows.find(r => r.url!.endsWith('/' + n))!
  const kept = rows.filter(r => r.raw!.fact_refusal)
  expect(kept.map(r => r.url!.split('/').at(-1)).sort()).toEqual(['0', '2', '9'])
  expect(by(0)).toMatchObject({ surfaced: false, dropReason: 'fact_failed', collector: 'hub/fact', raw: { fact_refusal: {
    cause: 'contradicted_by_source', headline: 'AI music licensing event 0', dek: 'The publisher documented the offer.', why: 'The licence covers studios.',
    failed: 1, claims: [{ cause: 'contradicted_by_source', on_file: { verdict: 'contradicted' }, independent: { verdict: 'unclear', checker: 'fixture' } }] } } })
  expect(by(1)).toMatchObject({ dropReason: 'fact_failed' })
  // The check threw: the story is still held, and the record says the check did not finish.
  expect(by(2)).toMatchObject({ dropReason: 'fact_failed', collector: 'hub/fact', raw: { fact_refusal: { cause: 'check_unfinished', stopped: 'timeout', claims: [] } } })
  expect(JSON.stringify(by(2))).not.toContain('secret provider words')
  expect(edition.drafts.map(d => d.item.headline)).toEqual(['AI music licensing event 3'])
  // The run record keeps every cause, noughts included (_runs.ts countsFrom takes flat numbers only).
  expect(countsFrom({ ok: true, ...edition.funnel })).toMatchObject(Object.fromEntries(REFUSAL_CAUSES.map(c => ['fact_refused_' + c,
    c === 'contradicted_by_source' ? 2 : c === 'check_unfinished' ? 1 : 0])))
  expect(logs.join('\n')).not.toMatch(/documented the offer|licence covers studios/)
  vi.restoreAllMocks()
})

it('no reader of trend_observations takes raw without naming a collector that is not the hub', () => {
  const root = new URL('../../apps/control-plane/', import.meta.url)
  let read = 0
  for (const dir of ['api/', 'lib/']) for (const name of readdirSync(new URL(dir, root), { recursive: true }) as string[]) {
    if (!name.endsWith('.ts')) continue
    const src = readFileSync(new URL(dir + name, root), 'utf8')
    for (const m of src.matchAll(/from\('trend_observations'\)\s*\.select\(\s*'([^']*)'\s*\)([\s\S]{0,60})/g)) {
      read++
      if (/\*|\braw\b/.test(m[1]!)) expect(m[2], name).toMatch(/^\s*\.eq\('collector', (config|RADAR_LANE)\.collector\)/)
    }
  }
  expect(read).toBeGreaterThanOrEqual(4)
  for (const file of ['hub-tools.json']) expect(JSON.parse(readFileSync(new URL('../../config/' + file, import.meta.url), 'utf8')).collector).not.toMatch(/^hub/)
  expect(JSON.parse(readFileSync(new URL('../../config/hub-sources.json', import.meta.url), 'utf8')).radar_lane.collector).not.toMatch(/^hub/)
})
