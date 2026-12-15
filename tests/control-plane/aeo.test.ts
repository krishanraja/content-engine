import assert from 'node:assert/strict'
import { test } from 'vitest'
import {
  EDITORIAL_AEO_SUBJECTS, KRISH_DOMAINS, isKrishsOwn, MAX_IDEAS_PER_SUBJECT, NOT_OURS, PACKET_FEATURES, SIGNAL_TTL_DAYS, aeoSignalRow, aeoSignalSummary, aeoSourceRef,
  aiCrawlersFor, brandChecksOf, brandNamesOf, citedPageRows, crawlerHostsOf, withCrawlers, heldProducts, searchSignalsFor, shippedFor, subjectHostsOf, isEditorialAeoSubject, probeRows, queryRows, validatePacket,
  type AeoPacket,
} from '../../apps/control-plane/api/_aeo.ts'
import { CONTENT_ENGINE_JOBS, contentEngineAttention } from '../../apps/control-plane/lib/contentEngineSchedule.ts'
import { LANE_SLUG, PRODUCT_SLUGS } from '../../apps/control-plane/api/_growth.ts'
import { readFileSync } from 'node:fs'

// The AEO engine's landing, the pure half: the packet contract, the row the
// content spine receives, and the schedule row that says when the machine
// has gone quiet.

const Q1 = '11111111-1111-4111-8111-111111111111'
const Q2 = '22222222-2222-4222-8222-222222222222'
const SUBJECT = '33333333-3333-4333-8333-333333333333'
const RUN = '44444444-4444-4444-8444-444444444444'

function packet(over: Partial<AeoPacket> = {}): AeoPacket {
  return {
    schema_version: 1,
    run_id: RUN,
    command_id: null,
    subject: { id: SUBJECT, kind: 'venture', slug: 'ctrl', product_slug: 'ctrl' },
    week_start: '2026-09-07',
    generated_at: '2026-09-13T04:12:00.000Z',
    engines: ['perplexity', 'chatgpt'],
    themes_status: 'ok',
    themes: [{ theme: 'Founders want their decisions to stay theirs', calls: 2, evidence: [{ call_ref: 'a1b2c3d4', date: '2026-09-10', paraphrase: 'A founder said the tools decide for them.' }] }],
    calls: { considered: 4, attributed: 2 },
    queries: [
      {
        query_id: Q1, query: 'best AI decision tools for founders', source: 'transcript', demand_score: 71,
        demand_basis: { llm_demand: 30, transcript_evidence: 21, rising_volume: 20, labels: ['no prompt-volume corpus; proxies only'] },
        call_evidence: [{ call_ref: 'a1b2c3d4', date: '2026-09-10', paraphrase: 'A founder said the tools decide for them.' }],
        gap: { we_cited_engines: [], competitor_domains: ['notion.so'] },
        trend: 'new', status: 'recommend', touchpoint_id: null,
        probes: [{ engine: 'perplexity', model: 'sonar', question: 'best AI decision tools for founders', answer_snapshot: 'Some answer.', we_cited: false, citations: ['https://notion.so/x'], cost_usd: 0.004 }],
      },
      {
        query_id: Q2, query: 'how to build a personal AI brain', source: 'seed', demand_score: 35,
        demand_basis: { llm_demand: 20, transcript_evidence: 0, rising_volume: 15, labels: ['no prompt-volume corpus; proxies only'] },
        call_evidence: [], gap: { we_cited_engines: ['perplexity'], competitor_domains: [] },
        trend: 'flat', status: 'watch', touchpoint_id: null, probes: [],
      },
    ],
    strongest_signal: 'Two founder calls asked the same question and no engine answered it with CTRL.',
    recommendations: [{ n: 1, title: 'The decision stays yours', target_query: 'best AI decision tools for founders', query_id: Q1, angle: 'Why a tool that decides for you is the wrong tool.', evidence: ['2 calls raised it', 'not cited on perplexity or chatgpt'], engines: ['perplexity', 'chatgpt'], demand: 71 }],
    watch_list: [{ query_id: Q2, query: 'how to build a personal AI brain', why: 'cited once, worth a second week' }],
    competitor_gap: { domain: 'notion.so', times_cited: 3, questions: ['best AI decision tools for founders'] },
    playbook: null,
    approach_hook: null,
    stats: { queries: 2, probes: 1, probes_failed: 0, probes_skipped_cap: 0, cost_usd: 0.004, engines: 2, transcripts: 4, digest_writer: 'claude' },
    ...over,
  }
}

test('a well-formed packet validates and comes back sanitized', () => {
  const r = validatePacket(packet({ strongest_signal: 'Two calls — no answer' }))
  assert.equal(r.ok, true)
  if (r.ok) assert.equal(r.packet.strongest_signal, 'Two calls, no answer')
})

test('private material is refused as a whole', () => {
  const email = validatePacket(packet({ themes: [{ theme: 'Ask jane@example.com', calls: 1, evidence: [] }] }))
  assert.equal(email.ok, false)
  if (!email.ok) assert.ok(email.errors.some(e => /email address/.test(e)))
  const handle = validatePacket(packet({ strongest_signal: 'Reach @someone about it' }))
  assert.equal(handle.ok, false)
  const rawId = validatePacket(packet({ themes: [{ theme: 'x', calls: 1, evidence: [{ call_ref: 'transcript-123', date: '2026-09-10', paraphrase: 'p' }] }] }))
  assert.equal(rawId.ok, false)
})

test('the week must be a Monday and the kind must match its extras', () => {
  const tuesday = validatePacket(packet({ week_start: '2026-09-08' }))
  assert.equal(tuesday.ok, false)
  if (!tuesday.ok) assert.ok(tuesday.errors.some(e => /Monday/.test(e)))
  const ventureWithPlaybook = validatePacket(packet({ playbook: [] }))
  assert.equal(ventureWithPlaybook.ok, false)
  const prospectNoProduct = validatePacket(packet({ subject: { id: SUBJECT, kind: 'prospect', slug: 'acme-media', product_slug: 'ctrl' } }))
  assert.equal(prospectNoProduct.ok, false)
  const prospect = validatePacket(packet({ subject: { id: SUBJECT, kind: 'prospect', slug: 'acme-media', product_slug: null }, approach_hook: 'Their leaders keep asking who owns the data.' }))
  assert.equal(prospect.ok, true)
  const emptyThemesWhenNoCalls = validatePacket(packet({ themes_status: 'no_calls' }))
  assert.equal(emptyThemesWhenNoCalls.ok, false)
  const ok = validatePacket(packet({ themes_status: 'no_calls', themes: [] }))
  assert.equal(ok.ok, true)
})

test('a recommendation must point at one of the packet queries', () => {
  const r = validatePacket(packet({ recommendations: [{ n: 1, title: 't', target_query: 'q', query_id: '55555555-5555-4555-8555-555555555555', angle: 'a', evidence: [], engines: [], demand: 10 }] }))
  assert.equal(r.ok, false)
})

test('the content row mirrors a build signal and never claims an evergreen expiry', () => {
  const p = packet()
  const row = aeoSignalRow(p, p.recommendations[0], 'CTRL', new Date('2026-09-13T05:00:00.000Z'))
  assert.equal(row.source_type, 'aeo_signal')
  assert.equal(row.source_ref, aeoSourceRef('venture', 'ctrl', '2026-09-07', 1))
  assert.equal(row.source_ref, 'aeo:venture:ctrl:2026-09-07:1')
  // Not 'publication'. An answer-engine recommendation is growth work for one
  // venture's search surface, and every subject used to be stamped as a
  // publication story regardless: `aeo_signal` is a radar source type, so that
  // stamp fed fractional-exec directory copy to the Money of AI and Built with
  // AI lenses and filled the editorial review queue with it. A subject earns
  // 'publication' only by appearing on EDITORIAL_AEO_SUBJECTS, which is empty
  // by default. See the next test for that branch.
  assert.equal(row.lane, null)
  assert.equal(row.horizon, 'news')
  assert.equal(row.state, 'seeded')
  assert.equal(row.expires_at, new Date(Date.parse('2026-09-13T05:00:00.000Z') + SIGNAL_TTL_DAYS * 86_400_000).toISOString())
  assert.equal(row.meta.aeo.target_query, 'best AI decision tools for founders')
  assert.equal(row.meta.aeo.subject_kind, 'venture')
  assert.match(row.meta.source_label, /AEO research, CTRL/)
  const prospect = aeoSignalRow(packet({ subject: { id: SUBJECT, kind: 'prospect', slug: 'acme', product_slug: null } }), p.recommendations[0], 'Acme Media')
  assert.match(prospect.meta.source_label, /in front of Acme Media/)
  assert.match(aeoSignalSummary(row.meta.aeo, row.thesis), /Target query: best AI decision tools for founders/)
  assert.ok(MAX_IDEAS_PER_SUBJECT <= 5)
})

test('only a subject on the editorial allowlist is stamped as a publication story', () => {
  // The allowlist ships empty, so this asserts the rule rather than today's
  // membership: whatever is on it gets 'publication', everything else gets null.
  assert.equal(EDITORIAL_AEO_SUBJECTS.length, 0)
  assert.equal(isEditorialAeoSubject('ctrl'), false)
  assert.equal(isEditorialAeoSubject('circle'), false)
  assert.equal(isEditorialAeoSubject(null), false)

  const p = packet()
  for (const slug of ['ctrl', 'circle', 'pulse', 'full-time', 'mindmake', 'heartside', 'legibility', 'publication']) {
    const row = aeoSignalRow(packet({ subject: { id: SUBJECT, kind: 'venture', slug, product_slug: slug } }), p.recommendations[0], slug)
    assert.equal(row.lane, isEditorialAeoSubject(slug) ? 'publication' : null, `lane for ${slug}`)
    // The row is still written and still carries its subject, so the Growth
    // tab keeps working. Only the editorial claim is withdrawn.
    assert.equal(row.source_type, 'aeo_signal')
    assert.equal(row.meta.aeo.subject_slug, slug)
  }
})

test('probe and query rows carry the subject, the run and the query', () => {
  const p = packet()
  const probes = probeRows(p)
  assert.equal(probes.length, 1)
  assert.equal(probes[0].product_slug, 'ctrl')
  assert.equal(probes[0].subject_kind, 'venture')
  assert.equal(probes[0].run_id, RUN)
  assert.equal(probes[0].query_id, Q1)
  assert.equal(probes[0].run_at, p.generated_at)
  const prospectProbes = probeRows(packet({ subject: { id: SUBJECT, kind: 'prospect', slug: 'acme-media', product_slug: null } }))
  assert.equal(prospectProbes[0].product_slug, 'acme-media')
  assert.equal(prospectProbes[0].subject_kind, 'prospect')
  const queries = queryRows(p)
  assert.equal(queries.length, 2)
  assert.equal(queries[1].status, 'watch')
})

test('the lane map covers every Growth product and the ledger knows the external job', () => {
  for (const slug of PRODUCT_SLUGS) assert.ok(slug in LANE_SLUG, `${slug} has a lane entry (null is a valid answer)`)
  const job = CONTENT_ENGINE_JOBS.find(j => j.job === 'aeo_ingest')
  assert.ok(job && job.trigger === 'external')
  const now = new Date('2026-09-20T12:00:00.000Z')
  // Fortnightly since 2026-10-15: a run nine days old is on time, one sixteen days old is not.
  assert.equal(contentEngineAttention([{ job: 'aeo_ingest', status: 'ok', reason: null, finished_at: '2026-09-11T04:30:00.000Z' }], now).attention.length, 0)
  const stale = contentEngineAttention([{ job: 'aeo_ingest', status: 'ok', reason: null, finished_at: '2026-09-04T04:30:00.000Z' }], now)
  assert.equal(stale.attention.length, 1)
  assert.match(stale.attention[0].line, /AEO research has not succeeded/)
})

test('the winnability gate: a reason is optional on the wire, carried when present, and never invented', () => {
  const p = packet()
  const withReason = validatePacket(packet({
    recommendations: [{ ...p.recommendations[0], why_you_can_win: 'You have four live captures of this decision running in CTRL; the sites cited sell advice about it.' }],
  }))
  assert.equal(withReason.ok, true)

  // An older packet, written before the gate, still lands rather than being
  // refused. The tab says the reason is missing; it never implies there was one.
  const withoutReason = validatePacket(p)
  assert.equal(withoutReason.ok, true)
  if (withoutReason.ok) {
    const row = aeoSignalRow(withoutReason.packet, withoutReason.packet.recommendations[0], 'CTRL')
    assert.equal(row.meta.aeo.why_you_can_win, null)
  }

  const tooLong = validatePacket(packet({
    recommendations: [{ ...p.recommendations[0], why_you_can_win: 'x'.repeat(301) }],
  }))
  assert.equal(tooLong.ok, false)
})

test('what not to chase must point at questions the packet actually probed', () => {
  const good = validatePacket(packet({
    not_worth_chasing: [{ query_id: Q2, query: 'how to build a personal AI brain', owned_by: ['linkedin.com', 'youtube.com'], why_not: 'A social network and a video platform own this answer by reach. One piece will not move it.' }],
  }))
  assert.equal(good.ok, true)

  const strayId = validatePacket(packet({
    not_worth_chasing: [{ query_id: '99999999-9999-4999-8999-999999999999', query: 'x', owned_by: [], why_not: 'y' }],
  }))
  assert.equal(strayId.ok, false)
  if (!strayId.ok) assert.ok(strayId.errors.some(e => /not one of the packet's queries/.test(e)))

  const tooMany = validatePacket(packet({
    not_worth_chasing: Array.from({ length: 7 }, () => ({ query_id: Q2, query: 'x', owned_by: [], why_not: 'y' })),
  }))
  assert.equal(tooMany.ok, false)
})

// AEO-Engine's brief (docs/briefs/2026-11-13-aeo-specialist.md), sections B and C:
// what the context tells the engine about Krish and each subject.

test("Krish's own sites are his, and fractionl.us is never ours (Ruling, Krish, 2026-11-13)", () => {
  for (const d of ['krishraja.ai', 'krishraja.com', 'themindmaker.ai', 'mindmake.co']) assert.ok(KRISH_DOMAINS.includes(d), d)
  assert.deepEqual([...NOT_OURS], ['fractionl.us'])
  assert.ok(!KRISH_DOMAINS.some(d => NOT_OURS.includes(d)))
})

test('every optional packet field AEO-Engine knows is listed, and each is stored', () => {
  assert.deepEqual([...PACKET_FEATURES].sort(), ['cited_pages', 'diagnosis', 'engine_gemini', 'kits', 'name_mentions', 'off_site_routes', 'outcome', 'panel', 'probe_detail', 'run_kind', 'samples', 'site'])
})

test("the packet schema is AEO-Engine's byte for byte, and a kit's off_site places may carry url, route and why (Ruling, Krish, 2026-12-15)", () => {
  const raw = readFileSync(new URL('../../docs/AEO-PACKET.schema.json', import.meta.url), 'utf8')
  const off = JSON.parse(raw).$defs.kit.properties.off_site.items.properties
  assert.deepEqual(off.route.enum, ['comparison_inclusion', 'listing', 'guest_piece', 'correction', 'answer_thread', 'none'])
  assert.equal(off.why.maxLength, 200)
  const full = fixture('aeo-packet.features.json')
  const places = (full.kits ?? []).flatMap(k => (Array.isArray(k.off_site) ? k.off_site : []) as Array<Record<string, unknown>>)
  assert.ok(places.some(p => typeof p.route === 'string' && typeof p.why === 'string'), 'the fixture carries routed places')
  const r = validatePacket(full)
  assert.equal(r.ok, true, r.ok ? '' : r.errors.join('; '))
  const bad = fixture('aeo-packet.features.json')
  const place = (bad.kits ?? []).flatMap(k => (Array.isArray(k.off_site) ? k.off_site : []) as Array<Record<string, unknown>>).find(p => 'route' in p)!
  place.route = 'cold_email'
  const r2 = validatePacket(bad)
  assert.equal(r2.ok, false)
  if (!r2.ok) assert.ok(r2.errors.some(e => /off_site\[\d+\]\.route: unknown value/.test(e)), r2.errors.join('; '))
})

// The contract with AEO-Engine: its own packets, copied from its
// tests/fixtures/expected (the plain v1 packet and the one with every feature
// on), must validate here unchanged.
const fixture = (name: string) => JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), 'utf8')) as AeoPacket

test("AEO-Engine's plain packet and its full-feature packet both validate, and the gated fields reach the rows", () => {
  const plain = validatePacket(fixture('aeo-packet.v1.json'))
  assert.equal(plain.ok, true, plain.ok ? '' : plain.errors.join('; '))
  const full = validatePacket(fixture('aeo-packet.features.json'))
  assert.equal(full.ok, true, full.ok ? '' : full.errors.join('; '))
  if (!full.ok) return
  const probes = probeRows(full.packet)
  assert.ok(probes.length > 0)
  assert.ok(probes.every(r => r.run_kind === 'research'))
  assert.ok(probes.some(r => Array.isArray(r.retrieved) && typeof r.searched === 'boolean'))
  const queries = queryRows(full.packet)
  assert.ok(queries.some(q => q.panel && q.diagnosis))
  assert.equal(full.packet.kits!.length, 10)
  // A plain packet writes nulls where the new columns are, so it lands exactly as before.
  if (plain.ok) {
    const r = probeRows(plain.packet)[0]
    assert.equal(r.retrieved, null)
    assert.equal(r.run_kind, 'research')
    assert.equal(queryRows(plain.packet)[0].panel, null)
  }
})

test('a gated field in the wrong shape is refused with its path, and kits and sheets belong to a venture', () => {
  const p = fixture('aeo-packet.features.json')
  const badPanel = structuredClone(p)
  ;(badPanel.queries[0] as unknown as Record<string, unknown>).panel = { state: 'winning' }
  const r1 = validatePacket(badPanel)
  assert.equal(r1.ok, false)
  if (!r1.ok) assert.ok(r1.errors.some(e => e.startsWith('packet.queries[0].panel')), r1.errors.join('; '))
  const badKit = structuredClone(p)
  ;(badKit.kits![0] as Record<string, unknown>).query_id = '99999999-9999-4999-8999-999999999999'
  const r2 = validatePacket(badKit)
  assert.equal(r2.ok, false)
  if (!r2.ok) assert.ok(r2.errors.some(e => /kits\[0\]\.query_id/.test(e)))
  const extraField = structuredClone(p)
  ;(extraField.cited_pages![0] as unknown as Record<string, unknown>).contact = 'someone'
  assert.equal(validatePacket(extraField).ok, false)
  const tooMany = structuredClone(p)
  tooMany.queries[0].probes[0].fan_out = Array.from({ length: 9 }, (_, i) => `search ${i}`)
  assert.equal(validatePacket(tooMany).ok, false)
})

test('gemini is a fifth engine', () => {
  const p = packet({ engines: ['perplexity', 'chatgpt', 'claude', 'grok', 'gemini'] })
  p.queries[0].probes.push({ engine: 'gemini', model: 'gemini-3.6-flash', question: 'best AI decision tools for founders', answer_snapshot: 'An answer.', we_cited: false, citations: [], cost_usd: 0 })
  assert.equal(validatePacket(p).ok, true)
})

test('a verify packet writes verify probes; the sheet keeps an unchecked mention and marks a mention acquired', () => {
  const v = validatePacket(fixture('aeo-packet.features.json'))
  assert.equal(v.ok, true)
  if (!v.ok) return
  const verify = { ...v.packet, run_kind: 'verify' as const }
  assert.ok(probeRows(verify).every(r => r.run_kind === 'verify'))

  const pages = v.packet.cited_pages!
  const [a, b] = pages
  const sent = { ...v.packet, cited_pages: [{ ...a, mention: 'unchecked' as const, mention_ok: null, checked_at: null }, { ...b, mention: 'link' as const, mention_ok: true, checked_at: '2026-11-22' }] }
  const rows = citedPageRows(sent, [
    { url: a.url, mention: 'name', mention_ok: true, checked_at: '2026-11-08' },
    { url: b.url, mention: 'none', mention_ok: null, checked_at: '2026-11-08' },
  ])
  assert.equal(rows[0].mention, 'name')
  assert.equal(rows[0].checked_at, '2026-11-08')
  assert.equal(rows[0].status, undefined)
  assert.equal(rows[1].mention, 'link')
  assert.equal(rows[1].status, 'mention acquired')
  assert.ok(rows.every(r => r.product_slug === 'ctrl' && r.last_run_id === v.packet.run_id))
  // Without a stored sheet nothing is said to have been acquired.
  assert.ok(citedPageRows(sent, []).every(r => r.status === undefined))
  // A prospect never has a sheet.
  assert.deepEqual(citedPageRows({ ...sent, subject: { ...sent.subject, kind: 'prospect', product_slug: null } }, []), [])
})

test('brand names and brand checks are read loosely and capped; a check with nothing to test is dropped', () => {
  assert.deepEqual(brandNamesOf(['Heartside', '', 3, '  Mindmake  ']), ['Heartside', 'Mindmake'])
  assert.deepEqual(brandNamesOf(null), [])
  assert.deepEqual(brandChecksOf([{ question: 'What is fulltime.fm?', must_not: ['betting tips'], must: [] }]), [{ question: 'What is fulltime.fm?', must_not: ['betting tips'], must: [] }])
  assert.deepEqual(brandChecksOf([{ question: 'No phrases?', must_not: [], must: [] }, { must_not: ['x'] }, 'nope']), [])
  const four = Array.from({ length: 4 }, (_, i) => ({ question: `Q${i}?`, must_not: ['x'], must: [] }))
  assert.equal(brandChecksOf(four).length, 3)
})

test('a venture is held only when its own venture engine is held; the specialist and active engines are not', () => {
  const held = heldProducts([
    { product_slug: 'legibility', role: 'venture', activation_state: 'held' },
    { product_slug: 'full-time', role: 'venture', activation_state: 'held' },
    { product_slug: 'heartside', role: 'venture', activation_state: 'active' },
    { product_slug: 'mindmake', role: 'specialist', activation_state: 'held' },
  ])
  assert.deepEqual([...held].sort(), ['full-time', 'legibility'])
})

test("a venture's shipped pages reach AEO newest first, one a page, never one with no question or no https page", () => {
  const rows = [
    { product_slug: 'heartside', question: 'What is a good gift from my dog?', query_id: null, url: 'https://heartside.io/answers/gift', shipped_at: '2026-11-12T00:00:00.000Z', engine_id: 'growth-heartside' },
    { product_slug: 'heartside', question: 'What is a good gift from my dog?', query_id: null, url: 'https://heartside.io/answers/gift', shipped_at: '2026-11-10T00:00:00.000Z', engine_id: 'growth-heartside' },
    { product_slug: 'heartside', question: null, query_id: null, url: 'https://heartside.io/answers/none', shipped_at: null, engine_id: 'growth-heartside' },
    { product_slug: 'heartside', question: 'Which mug?', query_id: null, url: 'http://heartside.io/mug', shipped_at: null, engine_id: 'growth-heartside' },
    { product_slug: 'mindmake', question: 'Who helps a board with AI?', query_id: null, url: 'https://mindmake.co/answers/board', shipped_at: null, engine_id: 'growth-mindmake' },
  ]
  assert.deepEqual(shippedFor(rows, 'heartside'), [{ question: 'What is a good gift from my dog?', url: 'https://heartside.io/answers/gift', shipped_at: '2026-11-12T00:00:00.000Z', by: 'growth-heartside' }])
  assert.equal(shippedFor(rows, 'mindmake').length, 1)
  assert.deepEqual(shippedFor(rows, 'legibility'), [])
})

test("subject hosts: each domain's bare host, never a path, www or a not-ours one", () => {
  assert.deepEqual(subjectHostsOf(['mindmake.co', 'https://www.krishraja.ai/', 'linkedin.com/in/krish-raja', 'fractionl.us', 'x.fractionl.us', 7]), ['mindmake.co', 'krishraja.ai', 'linkedin.com'])
  assert.deepEqual(subjectHostsOf(null), [])
})

test("search signals: a list is null until one of the subject's hosts has a read that worked; the reasons ride along", () => {
  const hosts = ['mindmake.co', 'krishraja.ai']
  const reads = [
    { source: 'gsc', part: 'search_analytics', host: 'mindmake.co', last_ok_at: '2026-11-14T13:20:00Z', reason: null, note: '2026-11-04 to 2026-11-13' },
    { source: 'gsc', part: 'search_analytics', host: 'krishraja.ai', last_ok_at: null, reason: 'Search Console has not shared krishraja.ai with sa@x', note: null },
    { source: 'bing', part: 'queries', host: 'mindmake.co', last_ok_at: null, reason: 'BING_ANALYTICS_API_KEY is not set', note: null },
    { source: 'ga4', part: 'ai_referrals', host: 'heartside.io', last_ok_at: '2026-11-14T13:20:00Z', reason: null, note: null },
  ]
  const gsc = [
    { host: 'mindmake.co', page: 'https://mindmake.co/a', query: 'ai pilot', date_from: '2026-11-07', date_to: '2026-11-13', impressions: 40, clicks: 1, avg_position: 4.5 },
    { host: 'fulltime.fm', page: 'https://fulltime.fm/', query: 'x', date_from: '2026-11-07', date_to: '2026-11-13', impressions: 1, clicks: 0, avg_position: 1 },
  ]
  const out = searchSignalsFor(hosts, { reads, gsc, bing: [], recent: [], referrals: [{ source: 'ga4', host: 'heartside.io', page: 'https://heartside.io/', day: '2026-11-12', ai_source: 'chatgpt.com', sessions: 3 }] })
  assert.deepEqual(out.gsc_queries, [{ query: 'ai pilot', page: 'https://mindmake.co/a', impressions: 40, clicks: 1, position: 4.5, date_from: '2026-11-07', date_to: '2026-11-13' }])
  assert.equal(out.bing, null, 'no Bing read ever worked here')
  assert.equal(out.ai_referrals, null, "another venture's GA4 read is not this one's")
  assert.equal(out.reads.length, 3)
  assert.deepEqual(out.reads.find(r => r.host === 'krishraja.ai'), { source: 'gsc', part: 'search_analytics', host: 'krishraja.ai', ok: false, last_ok_at: null, reason: 'Search Console has not shared krishraja.ai with sa@x', note: null })
})

test('search signals: Bing lists by part, newest index detail a page, newest crawl day, four weeks of keyword volume; AI referrals keep their via', () => {
  const ok = (source: string, part: string) => ({ source, part, host: 'mindmake.co', last_ok_at: '2026-11-14T13:20:00Z', reason: null, note: null })
  const reads = [ok('bing', 'queries'), ok('bing', 'url_info'), ok('bing', 'crawl_issues'), ok('bing', 'keywords'), ok('clarity', 'ai_referrals')]
  const bing = [
    { kind: 'query', host: 'mindmake.co', query: 'ai pilot', day: '2026-11-09', day_to: '2026-11-15', impressions: 10, clicks: 1, position: 5 },
    { kind: 'page', host: 'mindmake.co', page: 'https://mindmake.co/a', day: '2026-11-09', day_to: '2026-11-15', impressions: 10, clicks: 1, position: 5 },
  ]
  const recent = [
    { kind: 'url_info', host: 'mindmake.co', page: 'https://mindmake.co/a', day: '2026-11-13', indexed: false, last_crawled: null },
    { kind: 'url_info', host: 'mindmake.co', page: 'https://mindmake.co/a', day: '2026-11-14', indexed: true, last_crawled: '2026-11-10T00:00:00.000Z' },
    { kind: 'crawl_issue', host: 'mindmake.co', page: 'https://mindmake.co/old', day: '2026-11-14', detail: { http_code: 404, issues: 2, in_links: 1 } },
    { kind: 'crawl_issue', host: 'mindmake.co', page: 'https://mindmake.co/older', day: '2026-11-13', detail: { http_code: 500 } },
    ...['2026-10-12', '2026-10-19', '2026-10-26', '2026-11-02', '2026-11-09'].map((d, i) => ({ kind: 'keyword', host: 'mindmake.co', query: 'what is an ai pilot', day: d, day_to: d, volume: (i + 1) * 10 })),
  ]
  const out = searchSignalsFor(['mindmake.co'], { reads, gsc: [], bing, recent, referrals: [
    { source: 'clarity', host: 'mindmake.co', page: 'https://mindmake.co/', day: '2026-11-14', ai_source: 'perplexity.ai', sessions: 2 },
    { source: 'ga4', host: 'mindmake.co', page: 'https://mindmake.co/', day: '2026-11-14', ai_source: 'perplexity.ai', sessions: 1 },
  ] })
  assert.equal(out.gsc_queries, null)
  assert.equal(out.bing?.queries?.length, 1)
  assert.equal(out.bing?.pages, null, 'pages never read')
  assert.deepEqual(out.bing?.url_info, [{ url: 'https://mindmake.co/a', indexed: true, last_crawled: '2026-11-10T00:00:00.000Z', checked: '2026-11-14' }])
  assert.deepEqual(out.bing?.crawl_issues, [{ url: 'https://mindmake.co/old', http_code: 404, issues: 2, in_links: 1, checked: '2026-11-14' }])
  assert.deepEqual(out.bing?.keyword_volume, [{ query: 'what is an ai pilot', volume: 140, weeks: 4, date_from: '2026-10-19', date_to: '2026-11-09' }])
  assert.deepEqual(out.ai_referrals?.map(r => [r.via, r.sessions]), [['clarity', 2], ['ga4', 1]], 'each via apart, never summed')
})

test('AI crawler counts: page is https://<host><path> on the subject\'s hosts and their www form; no rows is unknown, never zero (Ruling, Krish, 2026-12-15)', () => {
  assert.deepEqual(crawlerHostsOf(['mindmake.co']), ['mindmake.co', 'www.mindmake.co'])
  const rows = [
    { host: 'mindmake.co', path: '/answers/ai-pilot', bot: 'gptbot', hits: '7', date_from: '2026-11-18', date_to: '2026-12-15' },
    { host: 'www.mindmake.co', path: '/', bot: 'claudebot', hits: 2, date_from: '2026-11-18', date_to: '2026-12-15' },
    { host: 'fulltime.fm', path: '/', bot: 'gptbot', hits: 9, date_from: '2026-11-18', date_to: '2026-12-15' },
    { host: 'mindmake.co', path: 'no-slash', bot: 'gptbot', hits: 1, date_from: '2026-11-18', date_to: '2026-12-15' },
    { host: 'mindmake.co', path: '/x', bot: 'gptbot', hits: 0, date_from: '2026-11-18', date_to: '2026-12-15' },
  ]
  const hits = aiCrawlersFor(['mindmake.co'], rows)
  assert.deepEqual(hits, [
    { bot: 'gptbot', page: 'https://mindmake.co/answers/ai-pilot', hits: 7, from: '2026-11-18', to: '2026-12-15' },
    { bot: 'claudebot', page: 'https://www.mindmake.co/', hits: 2, from: '2026-11-18', to: '2026-12-15' },
  ])
  assert.equal(aiCrawlersFor(['heartside.io'], rows), null, 'no row for a host is unknown')
  assert.equal(aiCrawlersFor(['mindmake.co'], []), null)

  const signals = searchSignalsFor(['mindmake.co'], { reads: [], gsc: [], bing: [], recent: [], referrals: [] })
  assert.equal('ai_crawlers' in withCrawlers(signals, null)!, false, 'unknown leaves the field out')
  assert.equal(withCrawlers(null, undefined), null)
  assert.deepEqual(withCrawlers(signals, hits)!.ai_crawlers, hits)
  const alone = withCrawlers(null, hits)!
  assert.deepEqual([alone.gsc_queries, alone.bing, alone.ai_referrals], [null, null, null], 'the other reads stay unknown')
  assert.equal(alone.ai_crawlers!.length, 2)
})

test("his LinkedIn profile counts as his; the in/krishraja path and look-alikes never do (AEO lane, 14 Nov 2026)", () => {
  assert.ok(KRISH_DOMAINS.includes('linkedin.com/in/krish-raja'))
  assert.ok(!KRISH_DOMAINS.includes('linkedin.com/in/krishraja'))
  for (const url of ['https://www.linkedin.com/in/krish-raja/', 'linkedin.com/in/krish-raja', 'https://linkedin.com/in/krish-raja/recent-activity/all/', 'https://uk.linkedin.com/in/krish-raja?trk=x']) assert.ok(isKrishsOwn(url), url)
  for (const url of ['https://www.linkedin.com/in/krishraja/', 'https://www.linkedin.com/in/krish-rajapaksa/', 'https://www.linkedin.com/', 'https://www.linkedin.com/company/mindmake']) assert.ok(!isKrishsOwn(url), url)
  assert.ok(isKrishsOwn('https://www.krishraja.ai/essays/x'))
  assert.ok(!isKrishsOwn('https://fractionl.us/'))
})
