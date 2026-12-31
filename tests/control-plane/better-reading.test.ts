import { afterEach, describe, expect, it, vi } from 'vitest'

// Better reading (2026-12-03): the harness reads a page to its end (streamed to about 400 KB, html, text and json only,
// the page's own article or main block), a cheap quote-anchored claim reader on Control Center's fleet route reads the
// whole page before the Opus ladder and keeps a claim only when its quote is in the page word for word, the hub's trend
// lane stories carry those quoted facts, and the research library embeds whole documents in chunks. Every model and
// page here is a fake: no network, no model call, no database.

vi.hoisted(() => {
  process.env.SUPABASE_URL = 'http://127.0.0.1:9'
  process.env.SUPABASE_SERVICE_ROLE_KEY = 'not-a-key'
})

const { fetchPage, newBudget, extractPageText, readableType } = await import('../../apps/control-plane/api/_harness.js')
const { FETCH_BYTES } = await import('../../apps/control-plane/api/_gates.js')
const { anchorClaims, readPageClaims, buildClaimReadPrompt, CLAIM_READ_MAX_CHARS } = await import('../../apps/control-plane/api/_claimReader.js')
const { fleetChat, fleetEmbed, fleetUrl } = await import('../../apps/control-plane/api/_fleet.js')
const { buildDescentPrompt } = await import('../../apps/control-plane/api/_ladder.js')
const { anchorDescentEvidence, rungSourceText, CLAIM_READ_MAX_PAGES } = await import('../../apps/control-plane/api/_investigation.js')
const { chunkText, embedPending, CHUNK_CHARS, EMBED_BATCH, EMBED_MAX_CHUNKS_PER_RUN } = await import('../../apps/control-plane/api/_researchChunks.js')
const { readSnapshot } = await import('../../apps/control-plane/lib/hub/snapshot.js')
const { sectors, stocks, trendLanes } = await import('../../apps/control-plane/lib/hub/types.js')
const { laneFacts, TREND_FACTS } = await import('../../apps/control-plane/lib/hub/editorial.js')

const realFetch = globalThis.fetch
afterEach(() => { globalThis.fetch = realFetch })

/** A response whose body arrives in 16 KB chunks, counting how many were pulled. */
function streamed(body: string, contentType: string | null, status = 200) {
  const bytes = new TextEncoder().encode(body)
  let at = 0
  const pulled = { chunks: 0, cancelled: false }
  const stream = new ReadableStream<Uint8Array>({
    pull(ctrl) {
      if (at >= bytes.length) { ctrl.close(); return }
      ctrl.enqueue(bytes.slice(at, at + 16_384))
      at += 16_384
      pulled.chunks++
    },
    cancel() { pulled.cancelled = true },
  })
  const headers = new Headers(contentType ? { 'content-type': contentType } : {})
  return { res: new Response(stream, { status, headers }), pulled }
}

const NUMBER = 'Revenue from the five largest customers rose to 25 per cent of the total in the first half of 2026.'

describe('fetchPage reads the whole page, within its cap', () => {
  it('reaches an article that starts past the old 40 KB cut, and takes its text from the article block', async () => {
    const furniture = '<nav>' + 'Menu item. '.repeat(5_000) + '</nav>'
    const html = `<html><head><title>Filing</title></head><body>${furniture}<article><p>${NUMBER}</p><p>${'More detail on the filing. '.repeat(20)}</p></article><footer>Copyright</footer></body></html>`
    expect(html.indexOf(NUMBER)).toBeGreaterThan(40_000)
    const { res } = streamed(html, 'text/html; charset=utf-8')
    globalThis.fetch = vi.fn(async () => res) as typeof fetch
    const page = await fetchPage('https://example.com/filing', newBudget())
    expect(page.ok).toBe(true)
    expect(page.title).toBe('Filing')
    expect(page.text).toContain(NUMBER)
    expect(page.text).not.toContain('Menu item')
    expect(page.text).not.toContain('Copyright')
    expect(page.fetch).toEqual({ http: 200, truncated: false, contentType: 'text/html', bytes: new TextEncoder().encode(html).length, from: 'article' })
  })

  it('stops reading at FETCH_BYTES and says the page was cut', async () => {
    const html = `<html><body><main><p>${'A long transcript line. '.repeat(40_000)}</p></main></body></html>`
    const { res, pulled } = streamed(html, 'text/html')
    globalThis.fetch = vi.fn(async () => res) as typeof fetch
    const page = await fetchPage('https://example.com/long', newBudget())
    expect(page.fetch?.truncated).toBe(true)
    expect(page.fetch?.bytes).toBe(FETCH_BYTES)
    expect(page.fetch?.from).toBe('main')
    expect(pulled.cancelled).toBe(true)
    // It stopped pulling soon after the cap, not at the end of an 900 KB body.
    expect(pulled.chunks).toBeLessThanOrEqual(Math.ceil(FETCH_BYTES / 16_384) + 1)
  })

  it('reads no body of a type it cannot read, and reads json as text', async () => {
    const pdf = streamed('%PDF-1.7 binary', 'application/pdf')
    globalThis.fetch = vi.fn(async () => pdf.res) as typeof fetch
    const p1 = await fetchPage('https://example.com/a.pdf', newBudget())
    expect(p1.ok).toBe(false)
    expect(p1.error).toBe('unsupported_content_type')
    expect(p1.text).toBe('')
    expect(p1.fetch).toMatchObject({ http: 200, contentType: 'application/pdf', bytes: 0 })

    const json = streamed('{"revenue": {"h1_2026": 16.3}}', 'application/json')
    globalThis.fetch = vi.fn(async () => json.res) as typeof fetch
    const p2 = await fetchPage('https://example.com/data.json', newBudget())
    expect(p2.ok).toBe(true)
    expect(p2.text).toBe('{"revenue": {"h1_2026": 16.3}}')
    expect(p2.fetch?.from).toBe('document')
  })

  it('records the http status of a page that refused', async () => {
    const gone = streamed('not here', 'text/html', 404)
    globalThis.fetch = vi.fn(async () => gone.res) as typeof fetch
    const page = await fetchPage('https://example.com/gone', newBudget())
    expect(page).toMatchObject({ ok: false, status: 404, text: '' })
    expect(page.fetch?.http).toBe(404)
  })

  it('picks the article, then main, then body, and only types it can read', () => {
    const long = 'Words that make a real paragraph of evidence. '.repeat(10)
    expect(extractPageText(`<body><main><p>${long}</p></main></body>`).from).toBe('main')
    expect(extractPageText(`<body><article><p>short</p></article><main><p>${long}</p></main></body>`).from).toBe('main')
    expect(extractPageText(`<body><div>${long}</div></body>`).from).toBe('body')
    // An article the cap cut off before it closed still counts.
    expect(extractPageText(`<body><article><p>${long}`)).toMatchObject({ from: 'article' })
    expect(readableType('text/html')).toBe(true)
    expect(readableType('application/ld+json')).toBe(true)
    expect(readableType('image/png')).toBe(false)
    expect(readableType('application/pdf')).toBe(false)
  })
})

const PAGE = `Anthropic files S-1. Today, Anthropic, PBC filed a registration statement on Form S-1 with the U.S. Securities and
Exchange Commission. ${NUMBER} The company intends to list on the Nasdaq Global Select Market under the symbol "ANT."`

describe('the claim reader keeps only claims whose quote is in the page', () => {
  it('keeps a verbatim quote across line breaks and curly quotes, and drops a paraphrase or a made-up quote', () => {
    const kept = anchorClaims({ claims: [
      { claim: 'Anthropic filed an S-1.', quote: 'filed a registration statement on Form S-1 with the U.S. Securities and Exchange Commission' },
      { claim: 'It will list as ANT.', quote: 'under the symbol “ANT.”' },
      { claim: 'Five customers are a quarter of revenue.', quote: 'five biggest customers made up a quarter of revenue' },
      { claim: 'It raised $10 billion.', quote: 'Anthropic raised $10 billion in the offering' },
      { claim: 'Too short to anchor.', quote: 'S-1' },
    ] }, PAGE)
    expect(kept.map(c => c.claim)).toEqual(['Anthropic filed an S-1.', 'It will list as ANT.'])
  })

  it('reads on the fleet route with job read and json, and falls back to nothing when the route refuses', async () => {
    const seen: any[] = []
    const ok = await readPageClaims({ url: 'https://anthropic.com/news', title: 'S-1', text: PAGE }, {
      label: 'test',
      chat: async req => { seen.push(req); return { ok: true, model: 'bedrock/us.amazon.ergo-1.0', text: JSON.stringify({ claims: [{ claim: 'Revenue share.', quote: NUMBER }] }), costUsd: 0.002, inputTokens: 100, outputTokens: 50 } },
    })
    expect(seen[0]).toMatchObject({ job: 'draft', json: true, label: 'test' })
    expect(ok).toMatchObject({ outcome: 'read', offered: 1, claims: [{ claim: 'Revenue share.', quote: NUMBER }] })

    const refused = await readPageClaims({ url: 'https://anthropic.com/news', text: PAGE }, {
      label: 'test', chat: async () => ({ ok: false, error: 'daily_cap_reached', status: 429 }),
    })
    expect(refused).toMatchObject({ outcome: 'failed', claims: [], error: 'daily_cap_reached' })
  })

  it('sends the whole page up to its cap, not the first 900 characters', () => {
    const deep = 'x '.repeat(15_000) + NUMBER
    expect(JSON.parse(buildClaimReadPrompt({ url: 'https://e.com', text: deep }).user).page_text).toContain(NUMBER)
    const huge = 'x '.repeat(60_000)
    expect(JSON.parse(buildClaimReadPrompt({ url: 'https://e.com', text: huge }).user).page_text.length).toBe(CLAIM_READ_MAX_CHARS)
  })
})

describe('the fleet route client', () => {
  it('posts to the content-engine caller on the operator bearer and reads the answer', async () => {
    const calls: any[] = []
    const fetchImpl = async (url: string, init: any) => {
      calls.push({ url, init })
      return { status: 200, json: async () => ({ ok: true, model: 'm', text: '{"claims":[]}', usage: { input_tokens: 10, output_tokens: 2 }, cost_usd: 0.0001 }) }
    }
    const env = { ENGINE_OPERATOR_TOKEN: 'fixture-bearer', CONTROL_CENTER_URL: 'https://cc.example/' }
    const r = await fleetChat({ job: 'read', label: 'Bad Label!', user: 'hi', max_tokens: 10, json: true }, { env, fetchImpl })
    expect(r).toMatchObject({ ok: true, text: '{"claims":[]}', inputTokens: 10, costUsd: 0.0001 })
    expect(calls[0].url).toBe('https://cc.example/api/models/content-engine')
    expect(calls[0].init.headers.authorization).toBe('Bearer fixture-bearer')
    // A label the route would refuse is left off rather than failing the call.
    expect(JSON.parse(calls[0].init.body)).toEqual({ kind: 'chat', user: 'hi', max_tokens: 10, job: 'read', json: true })
    expect(fleetUrl({})).toBe('https://controlcenter.krishraja.com/api/models/content-engine')
  })

  it('answers the route refusal in its own words, and calls nothing without a bearer', async () => {
    const fetchImpl = vi.fn(async () => ({ status: 429, json: async () => ({ ok: false, error: 'daily_cap_reached' }) }))
    expect(await fleetEmbed(['a chunk'], {}, { env: { ENGINE_OPERATOR_TOKEN: 't' }, fetchImpl })).toEqual({ ok: false, error: 'daily_cap_reached', status: 429 })
    const none = vi.fn()
    expect(await fleetChat({ user: 'hi', max_tokens: 5 }, { env: {}, fetchImpl: none })).toMatchObject({ ok: false, error: 'no_token' })
    expect(none).not.toHaveBeenCalled()
  })

  it('refuses an embed answer whose vectors do not match its inputs', async () => {
    const fetchImpl = async () => ({ status: 200, json: async () => ({ ok: true, model: 'titan', vectors: [[0.1, 0.2]], usage: { input_tokens: 4 }, cost_usd: 0 }) })
    expect((await fleetEmbed(['one', 'two'], {}, { env: { ENGINE_OPERATOR_TOKEN: 't' }, fetchImpl })).ok).toBe(false)
  })
})

describe('the ladder reads anchored claims instead of the 900-character cut', () => {
  const rows = [1, 2, 3, 4, 5, 6, 7, 8].map(i => ({
    ref: `e${i}`, url: `https://site${i}.example/a`, domain: `site${i}.example`, headline: `Headline ${i}`,
    pageText: `Opening of page ${i}. `.repeat(100),
  }))
  const deep = `${'Furniture. '.repeat(2_000)}${NUMBER}`
  const fullText = new Map(rows.map(r => [r.url, r.url.includes('site1') ? deep : r.pageText]))

  it('reads at most CLAIM_READ_MAX_PAGES pages and hands their anchored claims to the descent prompt', async () => {
    const asked: string[] = []
    const chat = async (req: any) => {
      const sent = JSON.parse(req.user)
      asked.push(sent.url)
      const quote = sent.url.includes('site1') ? NUMBER : `Opening of page ${sent.url.match(/site(\d)/)[1]}.`
      return { ok: true as const, model: 'ergo', text: JSON.stringify({ claims: [{ claim: 'A claim.', quote }, { claim: 'Invented.', quote: 'a sentence that is on no page at all' }] }), costUsd: 0.001, inputTokens: 1, outputTokens: 1 }
    }
    const { evidence, reads } = await anchorDescentEvidence(rows, fullText, { runId: 'Run-1', chat })
    expect(asked.length).toBe(CLAIM_READ_MAX_PAGES)
    expect(reads.map(r => r.ref)).toEqual(['e1', 'e2', 'e3', 'e4', 'e5', 'e6'])
    // The quote on page one sits past the 12,000 characters the store keeps, and past the old 900-character cut.
    expect(evidence[0].claims).toEqual([{ claim: 'A claim.', quote: NUMBER }])
    expect(evidence[6].claims).toBeUndefined()
    const sent = JSON.parse(buildDescentPrompt('Why?', 1, [], evidence).user).evidence
    expect(sent[0]).toEqual({ ref: 'e1', domain: 'site1.example', headline: 'Headline 1', claims: [{ claim: 'A claim.', quote: NUMBER }] })
    expect(sent[0].snippet).toBeUndefined()
    expect(sent[6].snippet.length).toBe(900)
    // A rung that quotes the anchored claim is grounded against text that holds it.
    expect(rungSourceText([rows[0]], evidence)).toContain(NUMBER)
  })

  it('keeps every snippet when the route refuses', async () => {
    const { evidence, reads } = await anchorDescentEvidence(rows, fullText, { runId: 'r', chat: async () => ({ ok: false, error: 'monthly_ceiling_reached', status: 429 }) })
    expect(reads.every(r => r.outcome === 'failed' && r.error === 'monthly_ceiling_reached')).toBe(true)
    expect(evidence.every(e => !e.claims && e.snippet.length === 900)).toBe(true)
  })
})

describe('trend lane stories carry quoted facts', () => {
  const story = (i: number, subsector: string) => ({ id: `s${i}`, subsector, date: '2026-12-03', source: 'Outlet', url: `https://outlet.example/${i}`,
    headline: 'Headline', dek: 'Dek.', why: 'Why.', companies: [], tickers: [], coverage: 1, image: { kind: null, url: null } })
  const snapshot = (facts: unknown) => ({
    ok: true, version: 1, generated_at: '2026-12-03T06:00:00.000Z', edition_date: '2026-12-03',
    subsectors: sectors.map(s => ({ key: s.key, label: s.label, line: '', story_count: s.key === sectors[0].key ? 3 : 0, index: { day_pct: null, month_pct: null, series: [] } })),
    items: [1, 2, 3].map(i => story(i, sectors[0].key)),
    ticker: { as_of: null, index: { name: 'Creative 24', day_pct: null, month_pct: null, series: [] },
      stocks: Object.fromEntries(Object.keys(stocks).map(sym => [sym, { name: sym, subsector: sectors[0].key, price: null, currency: null, day_pct: null, month_pct: null, spark: [], as_of: null, missing: true }])) },
    attention: [], pieces: [],
    trends: [{ key: trendLanes[0].key, label: trendLanes[0].label, line: trendLanes[0].line, moving: null, why: null,
      items: [{ id: 't1', trend: trendLanes[0].key, date: '2026-12-03', source: 'Outlet', url: 'https://outlet.example/t1', headline: 'H', dek: 'D.', why: 'W.', coverage: 1, facts }] }],
  })

  it('the snapshot carries facts on a lane item, and refuses a malformed one', () => {
    const good = readSnapshot(snapshot([{ claim: 'Revenue share rose.', quote: NUMBER }]))
    expect(good?.trends?.[0].items[0].facts).toEqual([{ claim: 'Revenue share rose.', quote: NUMBER }])
    expect(readSnapshot(snapshot(undefined))).not.toBeNull()
    expect(readSnapshot(snapshot([{ claim: 'No quote.' }]))).toBeNull()
  })

  it('a lane story keeps at most TREND_FACTS anchored facts, and none when the read fails', async () => {
    const claims = Array.from({ length: 8 }, (_, i) => ({ claim: `Claim ${i}.`, quote: `Sentence number ${i} of the article.` }))
    const text = claims.map(c => c.quote).join(' ')
    const facts = await laneFacts('https://outlet.example/t1', 'H', text, async () => ({ ok: true, model: 'ergo', text: JSON.stringify({ claims }), costUsd: 0, inputTokens: 0, outputTokens: 0 }))
    expect(facts.length).toBe(TREND_FACTS)
    expect(await laneFacts('https://outlet.example/t1', 'H', text, async () => ({ ok: false, error: 'not_configured', status: 503 }))).toEqual([])
  })
})

describe('the research library embeds whole documents in chunks', () => {
  it('chunks every character of a document far past 200,000 characters', () => {
    const doc = Array.from({ length: 50_000 }, (_, i) => `word${i}`).join(' ')
    expect(doc.length).toBeGreaterThan(300_000)
    const chunks = chunkText(doc)
    expect(chunks[0].start).toBe(0)
    expect(chunks.at(-1)!.end).toBe(doc.length)
    for (let i = 1; i < chunks.length; i++) expect(chunks[i].start).toBeLessThan(chunks[i - 1].end)
    expect(chunks.every(c => c.text.length <= CHUNK_CHARS && c.text === doc.slice(c.start, c.end))).toBe(true)
    expect(doc.slice(-20)).toBe(chunks.at(-1)!.text.slice(-20))
  })

  function fakeStore(texts: Record<string, string>, opts: { ready?: boolean; have?: Record<string, number[]> } = {}) {
    const written: any[] = []
    return {
      written,
      store: {
        ready: async () => opts.ready !== false,
        researchShas: async () => Object.keys(texts),
        pendingShas: async () => [],
        stored: async () => new Map(Object.entries(opts.have || {}).map(([k, v]) => [k, new Set(v)])),
        text: async (sha: string) => texts[sha] ?? null,
        write: async (rows: any[]) => { written.push(...rows); return { ok: true } },
      },
    }
  }
  const doc = (n: number) => Array.from({ length: n * 1_000 }, (_, i) => `w${i}`).join(' ')

  it('embeds only missing chunks, at most EMBED_MAX_CHUNKS_PER_RUN, in calls of EMBED_BATCH, and stores vectors', async () => {
    const texts = { a: doc(20), b: doc(400) }
    const have = { a: chunkText(texts.a).map(c => c.index).slice(0, 2) }
    const { store, written } = fakeStore(texts, { have })
    const sizes: number[] = []
    const embed = vi.fn(async (input: string[]) => { sizes.push(input.length); return { ok: true as const, model: 'titan', vectors: input.map(() => [0.5, 0.25]), costUsd: 0.0001, inputTokens: 1 } })
    const r = await embedPending(store, embed)
    expect(r.chunks_embedded).toBe(EMBED_MAX_CHUNKS_PER_RUN)
    expect(sizes.every(s => s <= EMBED_BATCH)).toBe(true)
    expect(written.some(w => w.sha256 === 'a' && have.a.includes(w.chunk_index))).toBe(false)
    expect(written[0]).toMatchObject({ sha256: 'a', model: 'titan', embedding: '[0.5,0.25]' })
    expect(r.texts_left).toBeGreaterThan(0)
  })

  it('spends nothing before the migration, and stops at the first refusal', async () => {
    const embed = vi.fn()
    const missing = fakeStore({ a: doc(5) }, { ready: false })
    expect(await embedPending(missing.store, embed)).toMatchObject({ ok: false, skipped: 'chunk_table_unavailable', chunks_embedded: 0 })
    expect(embed).not.toHaveBeenCalled()

    const capped = fakeStore({ a: doc(400) })
    const refuse = vi.fn(async () => ({ ok: false as const, error: 'daily_cap_reached', status: 429 }))
    const r = await embedPending(capped.store, refuse)
    expect(refuse).toHaveBeenCalledTimes(1)
    expect(r).toMatchObject({ ok: false, stopped: 'daily_cap_reached', chunks_embedded: 0 })
    expect(capped.written).toEqual([])
  })

  it('starts no call past its deadline', async () => {
    const { store } = fakeStore({ a: doc(400) })
    const embed = vi.fn()
    const r = await embedPending(store, embed, { deadline: 100, now: () => 200 })
    expect(r.stopped).toBe('out_of_time')
    expect(embed).not.toHaveBeenCalled()
  })
})
