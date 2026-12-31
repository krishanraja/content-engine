import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

// GET and POST /api/research-library/ask: many research documents questioned at once. The database is a fixture and the
// two model calls are fakes, so nothing here spends; tests/research-passages-db.mjs runs the SQL itself.

const ENGINE = 'eot_' + 'f'.repeat(40)
process.env.ENGINE_OPERATOR_TOKEN = ENGINE
process.env.SUPABASE_URL = 'https://store.example'
process.env.SUPABASE_SERVICE_ROLE_KEY = 'not-a-key'
delete process.env.RESEARCH_ASK

const { createAskHandler, askSwitchedOn } = await import('../../apps/control-plane/api/research-library/ask.js')
const { questionTerms, rankByWords, joinRanks, searchPassages, supabasePassageStore, PER_DOCUMENT } = await import('../../apps/control-plane/api/_researchPassages.js')
const { buildAnswerPrompt, citedClaims, passagesToRead, ANSWER_MAX_CHARS } = await import('../../apps/control-plane/api/_researchAnswer.js')
const { LINK_WORDS } = await import('../../apps/control-plane/api/_claimCheck.js')
const { embedPending } = await import('../../apps/control-plane/api/_researchChunks.js')
const { memoryStore, rankOfRight, runInMemory, summarise } = await import('../../apps/control-plane/scripts/eval/retrieval.js')

const TEXTS: Record<string, string> = {
  a: 'Northwind said its data centre lease runs for fifteen years. The lease is worth $9.2 billion in all.',
  b: 'Contoso reported that revenue rose 11% in the third quarter. Its chief executive, Ada Bell, credited subscriptions.',
}
const meta = (sha256: string) => ({ material_id: `m-${sha256}`, scope: 'piece', piece_id: null, piece_title: null, title: `Notes ${sha256}`, sha256, added_at: '2026-12-01T00:00:00Z' })
const cut = (sha256: string, index: number, text: string) => ({ ...meta(sha256), chunk_index: index, char_start: 0, char_end: text.length, text })
const passage = (sha: string) => ({ ...cut(sha, 0, TEXTS[sha]), found_by: ['words' as const] })

type Call = { fn: string; args: Record<string, unknown> }
function db(calls: Call[] = [], opts: { size?: unknown; fail?: string } = {}) {
  return {
    async rpc(fn: string, args: Record<string, unknown>) {
      calls.push({ fn, args })
      if (opts.fail === fn) return { data: null, error: { message: 'down' } }
      if (fn.startsWith('research_s')) return { data: 'size' in opts ? opts.size : 2, error: null }
      if (fn === 'research_passage_docs') return { data: [meta('a')], error: null }
      return { data: [{ ...meta('b'), chunk_index: 0, char_start: 0, char_end: TEXTS.b.length, similarity: 0.8 }], error: null }
    },
    from: () => ({ select: () => ({ in: async (_: string, shas: string[]) => ({ data: shas.map(s => ({ sha256: s, content: TEXTS[s] })), error: null }) }) }),
  }
}
const embedOk = async () => ({ ok: true as const, model: 'titan', vectors: [[0.1, 0.2]], costUsd: 0.00001, inputTokens: 5 })
const says = (reply: unknown) => async () => ({ ok: true as const, model: 'reader', text: JSON.stringify(reply), costUsd: 0.002, inputTokens: 1, outputTokens: 1 })
const never = async () => { throw new Error('a model was called') }

async function call(deps: Partial<Parameters<typeof createAskHandler>[0]>, req: Record<string, unknown>, auth = true) {
  const res: any = { statusCode: 200, headers: {} }
  res.status = (c: number) => { res.statusCode = c; return res }
  res.json = (b: unknown) => { res.body = b; return res }
  res.setHeader = (k: string, v: string) => { res.headers[k] = v }
  res.end = () => res
  const handler = createAskHandler({ db: async () => db(), embed: never, chat: never, on: () => false, ...deps })
  await handler({ query: {}, headers: auth ? { authorization: `Bearer ${ENGINE}` } : {}, ...req } as any, res)
  return res
}
const ask = (question: string, more = {}) => ({ method: 'POST', body: { question, ...more } })
const LEASE = 'How much is the Northwind lease worth?'

describe('the switch', () => {
  it('ships off, and only "on" turns it on', () => {
    expect(askSwitchedOn()).toBe(false)
    for (const v of ['', '1', 'true', 'off']) expect(askSwitchedOn({ RESEARCH_ASK: v })).toBe(false)
    expect(askSwitchedOn({ RESEARCH_ASK: 'on' })).toBe(true)
  })

  it('off, calls no model: the free search answers, a question gets its passages and the reason, meaning is refused', async () => {
    const got = await call({}, { method: 'GET', query: { q: LEASE } })
    expect(got.body).toMatchObject({ ok: true, searched_by: ['words'], cost_usd: 0, shelf_size: 2, passages: [{ number: 1, sha256: 'a', found_by: ['words'] }] })
    const asked = await call({}, ask(LEASE))
    expect(asked.body).toMatchObject({ ok: true, answered: false, why: 'answers_switched_off', claims: [], cost_usd: 0 })
    expect(asked.body.passages).toHaveLength(1)
    expect((await call({}, { method: 'GET', query: { q: LEASE, meaning: '1' } })).statusCode).toBe(409)
  })

  it('on, the plain search still spends nothing', async () => {
    expect((await call({ on: () => true }, { method: 'GET', query: { q: LEASE } })).body.cost_usd).toBe(0)
  })
})

describe('an answer over many documents', () => {
  const two = { answered: true, claims: [
    { claim: 'The Northwind lease is worth $9.2 billion.', passage: 1, quote: TEXTS.a },
    { claim: 'Contoso revenue rose 11%.', passage: 2, quote: 'Contoso reported that revenue rose 11% in the third quarter' },
  ] }

  it('searches by words and meaning, and ties each claim to its passage', async () => {
    const calls: Call[] = []
    const { body } = await call({ on: () => true, db: async () => db(calls), embed: embedOk, chat: says(two) }, ask(LEASE))
    expect(body).toMatchObject({ answered: true, why: null, dropped: 0, searched_by: ['words', 'meaning'], cost_usd: 0.00201 })
    expect(body.claims.map((c: any) => body.passages[c.cites - 1].sha256)).toEqual(['a', 'b'])
    for (const c of body.claims) expect(body.passages[c.cites - 1].text).toContain(c.quote)
    expect(calls.find(c => c.fn === 'research_passages_near')!.args).toMatchObject({ p_model: 'titan', p_embedding: '[0.1,0.2]' })
  })

  it('refuses when the passages do not hold it, or nothing the reader said can be traced', async () => {
    const on = { on: () => true, embed: embedOk }
    expect((await call({ ...on, chat: says({ answered: false, claims: [] }) }, ask(LEASE))).body).toMatchObject({ answered: false, why: 'not_in_the_passages', claims: [] })
    // It says it cannot answer, so a claim it adds anyway is not an answer.
    expect((await call({ ...on, chat: says({ ...two, answered: false }) }, ask(LEASE))).body).toMatchObject({ answered: false, claims: [] })
    expect((await call({ ...on, chat: says({ answered: true, claims: [{ claim: 'It is worth a lot.', passage: 1, quote: 'worth an enormous amount of money' }] }) }, ask(LEASE))).body)
      .toMatchObject({ answered: false, why: 'no_claim_held_up', claims: [], dropped: 1 })
    expect((await call({ ...on, chat: async () => ({ ok: false, error: 'daily_cap_reached', status: 429 }) }, ask(LEASE))).body).toMatchObject({ answered: false, why: 'daily_cap_reached' })
  })

  it('still answers from the words when the embedding is refused, and says so', async () => {
    const { body } = await call({ on: () => true, embed: async () => ({ ok: false, error: 'daily_cap_reached', status: 429 }), chat: says({ answered: true, claims: [two.claims[0]] }) }, ask(LEASE))
    expect(body).toMatchObject({ answered: true, searched_by: ['words'], meaning_error: 'daily_cap_reached' })
  })

  it('asks no reader when nothing was found', async () => {
    const empty = { ...db(), rpc: async (fn: string) => ({ data: fn.startsWith('research_s') ? 0 : [], error: null }) }
    expect((await call({ on: () => true, db: async () => empty, embed: embedOk, chat: never }, ask(LEASE))).body).toMatchObject({ answered: false, why: 'nothing_found' })
  })
})

describe('which claims are kept', () => {
  const on = [passage('a'), passage('b')]
  const one = (c: Record<string, unknown>) => citedClaims({ claims: [c] }, on)
  const lease = { claim: 'The Northwind lease is worth $9.2 billion.', passage: 1, quote: TEXTS.a }

  it('keeps one whose quote is in the passage it names, with its figures and names in that quote', () => {
    expect(one(lease)).toEqual({ claims: [{ claim: lease.claim, quote: lease.quote, cites: 1 }], dropped: 0 })
  })
  it.each([
    ['cites another passage than the quote is in', { ...lease, passage: 2 }],
    ['cites a passage that was never sent', { ...lease, passage: 3 }],
    ['cites none', { claim: lease.claim, quote: lease.quote }],
    ['gives a figure its quote does not', { ...lease, claim: 'The Northwind lease is worth $9.7 billion.' }],
    ['gives a figure in words its quote does not', { ...lease, claim: 'The Northwind lease is worth nine trillion dollars.' }],
    ['quotes words that are not there', { ...lease, quote: 'The lease is worth $9.2 billion in total.' }],
    ['names someone the passage does not', { ...lease, claim: 'The lease Contoso signed is worth $9.2 billion.' }],
    ['opens with a company the passage does not name', { ...lease, claim: 'Contoso signed a lease worth $9.2 billion.' }],
    ['opens with a person the passage does not name', { ...lease, claim: 'Ada Bell says the lease is worth $9.2 billion.' }],
    ['opens with a wrong name in the possessive', { ...lease, claim: "Contoso's lease is worth $9.2 billion." }],
    ['opens with a wrong name written without a capital', { ...lease, claim: 'adidas signed a lease worth $9.2 billion.' }],
    ['opens with a wrong name after a mark', { ...lease, claim: '"Contoso" signed a lease worth $9.2 billion.' }],
    ['puts a wrong name straight after an opening word', { ...lease, claim: 'In March Contoso signed a lease worth $9.2 billion.' }],
  ])('drops one that %s', (_, c) => {
    expect(one(c)).toEqual({ claims: [], dropped: 1 })
  })

  it('drops a wrong name that the passage or its title gives elsewhere, but the quote does not', () => {
    const both = [{ ...passage('a'), title: 'Contoso and its rivals', text: `Contoso is a rival. ${TEXTS.a}` }]
    for (const claim of ['Contoso signed a lease worth $9.2 billion.', 'The lease Contoso signed is worth $9.2 billion.']) {
      expect(citedClaims({ claims: [{ claim, passage: 1, quote: 'The lease is worth $9.2 billion in all.' }] }, both)).toEqual({ claims: [], dropped: 1 })
    }
  })
  it('drops a name that is only an ordinary word in the quote', () => {
    const plain = [{ ...passage('a'), text: 'The target lease for us is worth $9.2 billion in all.' }]
    for (const claim of ['Target has a lease worth $9.2 billion.', 'The lease Target has is worth $9.2 billion.', 'The US lease is worth $9.2 billion.']) {
      expect(citedClaims({ claims: [{ claim, passage: 1, quote: plain[0].text }] }, plain).claims).toEqual([])
    }
  })
  it.each(['The lease is worth $9.2 billion.', 'The lease is worth $9.2bn in all.', 'The NORTHWIND lease is worth $9.2 billion.', 'Northwind said its data centre lease runs for 15 years.'])('keeps "%s"', claim => {
    expect(one({ ...lease, claim }).claims).toHaveLength(1)
  })
  it('drops a claim long enough to have been cut short, because the part cut off may change it', () => {
    const quote = `The lease of the ${'old '.repeat(66)}site is worth much`.slice(0, 300)
    const from = [{ ...passage('a'), text: `${quote}.` }]
    const kept = (claim: string) => citedClaims({ claims: [{ claim, passage: 1, quote }] }, from).claims.length
    expect([quote.length < 300, kept(quote), kept(`${quote} ${'less than was said '.repeat(3)}`)]).toEqual([true, 1, 0])
  })
  it('tells the reader the rules its claims are held to', () => {
    const { system } = buildAnswerPrompt(LEASE, on)
    expect(system).toContain(LINK_WORDS.join(', '))
  })
})

describe('the route', () => {
  it('refuses a caller without the key, another method, and a query it would have to half obey', async () => {
    expect((await call({}, ask(LEASE), false)).statusCode).toBe(401)
    expect((await call({}, { method: 'DELETE' })).statusCode).toBe(405)
    for (const bad of [{ q: 'x' }, { q: LEASE, limit: '21' }, { q: LEASE, since: '2026-12-01' }, { q: LEASE, fresh: '1' }, { q: LEASE, meaning: 'yes' }, { q: LEASE, shelf: 'book', venture: 'mindmake' }]) {
      expect((await call({}, { method: 'GET', query: bad })).statusCode).toBe(400)
    }
    expect((await call({}, { method: 'POST', body: {} })).statusCode).toBe(400)
  })

  it('refuses anything it does not act on, in the body, the address or a repeated field, rather than ignore it', async () => {
    for (const more of [{ since: '2026-12-01' }, { kinds: 'note' }, { fresh: '1' }, { limit: '20' }, { meaning: '1' }, { nonsense: 1 }]) {
      expect((await call({}, ask(LEASE, more))).statusCode, JSON.stringify(more)).toBe(400)
      expect((await call({}, { ...ask(LEASE), query: more })).statusCode, JSON.stringify(more)).toBe(400)
    }
    expect((await call({}, { ...ask(LEASE), query: { shelf: 'book' } })).statusCode).toBe(400)
    for (const bad of [{ kind: 'note' }, { shelf: ['book', 'other'] }]) expect((await call({}, { method: 'GET', query: { q: LEASE, ...bad } })).statusCode).toBe(400)
    expect((await call({}, ask(LEASE, { venture: null, shelf: null }))).statusCode).toBe(200)
  })

  it('searches the one shelf it was asked for, and pays for nothing on an unknown one', async () => {
    const calls: Call[] = []
    const { body } = await call({ on: () => true, db: async () => db(calls), embed: embedOk, chat: says({ answered: false }) }, ask(LEASE, { shelf: 'book' }))
    expect(body).toMatchObject({ shelf: 'book', venture: null })
    for (const c of calls.filter(c => c.fn.startsWith('research_passage'))) expect(c.args).toMatchObject({ p_shelf: 'book', p_venture: null })
    expect((await call({ on: () => true, db: async () => db([], { size: null }) }, ask(LEASE, { shelf: 'nosuch' }))).statusCode).toBe(404)
  })

  it('says the library cannot be read, never that it holds nothing', async () => {
    for (const fail of ['research_passage_docs', 'research_shelf_size']) {
      expect((await call({ db: async () => db([], { fail }) }, { method: 'GET', query: { q: LEASE } })).statusCode).toBe(503)
    }
  })
})

describe('ranking passages', () => {
  it('searches a question by the words that carry it', () => {
    expect(questionTerms('How much does the iZotope Nectar 5 cost?')).toEqual(['izotope', 'nectar', '5', 'cost'])
    expect(questionTerms('What is it?')).toEqual([])
  })
  it('puts the passage holding the rarer words first, and leaves out one holding none', () => {
    const cuts = [cut('x', 0, 'The market for leases grew.'), cut('y', 0, 'Northwind signed leases.'), cut('z', 0, 'Nothing here.')]
    expect(rankByWords(['northwind', 'lease'], cuts, 5).map(c => c.sha256)).toEqual(['y', 'x'])
  })
  it('raises a passage both searches found, keeps the same words once, and lets no document crowd out the rest', () => {
    const [p, q, r] = [cut('p', 0, 'one'), cut('q', 0, 'two'), cut('r', 0, 'three')]
    const joined = joinRanks([{ by: 'words', cuts: [p, q] }, { by: 'meaning', cuts: [r, q, cut('copy', 0, 'three')] }], 9)
    expect(joined.map(j => j.sha256)).toEqual(['q', 'p', 'r'])
    expect(joined[0].found_by).toEqual(['words', 'meaning'])
    const long = Array.from({ length: 9 }, (_, i) => cut('long', i, `part ${i}`))
    expect(joinRanks([{ by: 'words', cuts: [...long, p] }], 9).map(j => j.sha256)).toEqual([...Array(PER_DOCUMENT).fill('long'), 'p'])
  })
  it('finds a document by words that come only after its first 200,000 characters', async () => {
    const store = memoryStore([{ title: 'Filing', content: `Annual filing. ${'Filler words go here. '.repeat(12_000)}The Zephyr covenant expires in 2031.` }])
    const { passages } = await searchPassages(store, 'When does the Zephyr covenant expire?', { on: { venture: null, shelf: null } })
    expect(passages[0].text).toContain('covenant expires in 2031')
    expect(passages[0].char_start).toBeGreaterThan(200_000)
  })
  it('throws when the store cannot be read', async () => {
    await expect(searchPassages(supabasePassageStore(db([], { fail: 'research_passage_docs' })), LEASE, { on: { venture: null, shelf: null } })).rejects.toThrow('research_passage_docs')
  })
  it('sends whole passages while they fit, and always the first', () => {
    const big = (n: number) => ({ ...passage('a'), text: 'x'.repeat(n) })
    expect(passagesToRead([big(ANSWER_MAX_CHARS + 1), big(1)])).toHaveLength(1)
    expect(passagesToRead([big(30_000), big(10_000), big(1)])).toHaveLength(2)
  })
})

describe('the retrieval check', () => {
  const root = new URL('../..', import.meta.url).pathname
  const set = JSON.parse(readFileSync(new URL('../../apps/control-plane/scripts/eval/cases/retrieval.json', import.meta.url), 'utf8'))
  it('finds the right passage by any of its words, and counts a miss as one', () => {
    const q = { id: 'x', question: '', right: ['it’s   here'] }
    expect(rankOfRight(q, [{ text: 'no' }, { text: "Yes, IT'S here." }])).toBe(2)
    expect(rankOfRight(q, [{ text: 'no' }])).toBeNull()
    expect(summarise([{ id: 'a', rank: 1 }, { id: 'b', rank: 4 }, { id: 'c', rank: null }])).toMatchObject({ questions: 3, first: 1, top3: 1, top8: 2, missed: ['c'] })
  })
  it('brings back the right passage for at least 27 of the 32 public questions, with no model call', async () => {
    const got = summarise(await runInMemory(set, root))
    expect(got.questions).toBe(32)
    expect(got.top8).toBeGreaterThanOrEqual(27)
  }, 60_000)
})

describe('the backfill', () => {
  const run = (backfill: boolean) => {
    const texts = Object.fromEntries(Array.from({ length: 20 }, (_, i) => [`t${String(i).padStart(2, '0')}`, `Text ${i}`]))
    const stored = new Map<string, Set<number>>(Object.keys(texts).slice(0, 15).map(s => [s, new Set([0])]))
    const written: string[] = []
    return embedPending({
      ready: async () => true, researchShas: async () => Object.keys(texts),
      pendingShas: async limit => Object.keys(texts).filter(s => !stored.has(s)).slice(0, limit),
      stored: async () => stored, text: async s => texts[s],
      write: async rows => { written.push(...rows.map(r => r.sha256)); return { ok: true } },
    }, async input => ({ ok: true, model: 'titan', vectors: input.map(() => [1]), costUsd: 0, inputTokens: 0 }), { backfill }).then(() => written)
  }
  it('reaches documents older than the newest twelve only when it is switched on', async () => {
    expect(await run(false)).toEqual([])
    expect(await run(true)).toEqual(['t15', 't16', 't17', 't18', 't19'])
  })
})
