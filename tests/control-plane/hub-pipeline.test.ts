import { afterEach, expect, it, vi } from 'vitest'
import { hubCheck, hubClaim } from '../helpers/hub-facts.js'
import { readSnapshot } from '../../apps/control-plane/lib/hub/snapshot.js'

const io = vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL','https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY','fixture-only')
  return { readPage:vi.fn(),readArticle:vi.fn(),model:vi.fn(),facts:vi.fn(),panel:vi.fn(),quotes:vi.fn() }
})
vi.mock('../../apps/control-plane/lib/hub/articles.js', () => ({ readPage:io.readPage,readArticle:io.readArticle }))
vi.mock('../../apps/control-plane/api/_content.js', async load => ({ ...await load<object>(),callClaude:io.model }))
vi.mock('../../apps/control-plane/api/content-ideas/[id]/fact-check.js', () => ({ checkSourcedBody:io.facts }))
vi.mock('../../apps/control-plane/api/_judges/panel.js', async load => ({ ...await load<object>(),runPanel:io.panel }))
vi.mock('../../apps/control-plane/lib/hub/markets.js', async load => ({ ...await load<object>(),fetchMarkets:io.quotes }))
afterEach(() => vi.unstubAllGlobals())

// Supabase's real query builder talks to this offline transport. No model, database or provider account is used.
it('persists the verified edition, serves it publicly, refreshes only prices and survives the next failed edition', async () => {
  const now = Date.parse('2026-11-26T06:00Z')
  const rows: any[] = []
  const observed: any[] = []
  const read = vi.fn(async (input: any, init: any) => {
    const u = new URL(input)
    // The publication's own Substack archive: two pieces, so each gets its question to sit with.
    if (u.origin === 'https://home.makeyourmindup.ai') return new Response(JSON.stringify({ posts:[
      { canonical_url:'https://home.makeyourmindup.ai/p/one', title:'One piece', subtitle:'What happened first.' },
      { canonical_url:'https://home.makeyourmindup.ai/p/two?utm=x', title:'Two piece', subtitle:'What happened next.' }] }),{ headers:{ 'Content-Type':'application/json' } })
    expect(u.origin).toBe('https://fixture.invalid')
    const table = u.pathname.split('/').at(-1)
    const body = init.body ? JSON.parse(init.body) : null
    const reply = (data: unknown,status=200) => new Response(JSON.stringify(data),{ status,headers:{ 'Content-Type':'application/json' } })
    if (table === 'hub_claim_run') return reply(true)
    if (table === 'content_ideas') {
      expect(u.searchParams.get('state')).toBe('eq.published')
      expect(u.searchParams.get('limit')).toBe('3')
      return reply([1,2,3].map(i => ({ id:'p'+i,idea:'Published '+i,published_at:'2026-11-25T15:00:00Z',published_url:'https://publisher.example/p/'+i })))
    }
    // The AI observatory's radar (lib/radar.ts; Ruling, Krish, 2026-12-17): one move from the company's own newsroom
    // and one from the trade press, which the public lane never prints.
    if (table === 'trend_observations' && init.method === 'POST') {
      // The edition's own record of every candidate it ranked (lib/hub/observe.ts).
      expect(u.searchParams.get('on_conflict')).toBe('origin,observed_on,url_hash,content_hash')
      observed.push(...body)
      return new Response(null,{ status:201,headers:{ 'Content-Range':'*/'+body.length } })
    }
    if (table === 'trend_observations') {
      expect(u.searchParams.get('collector')).toBe('eq.ai-observatory/radar')
      const raw = (official: boolean, source_kind: string) => ({ company:'openai',kind:'pricing',tier:1,why:'Cheaper seats.',judged:true,official,source_kind,corroborates:null })
      return reply([
        { id:41,title:'New pricing for ChatGPT Business',url:'https://openai.com/index/business-pricing',published_at:'2026-11-25T18:00:00Z',
          snippet:'Seats now cost less for teams of more than 150.',category:'pricing',score:1,story_key:'openai:1',raw:raw(true,'newsroom') },
        { id:42,title:'OpenAI cuts prices, says a report',url:'https://press.example/openai-prices',published_at:'2026-11-25T19:00:00Z',
          snippet:'A report says prices fell.',category:'pricing',score:1,story_key:'openai:2',raw:raw(false,'trade_press') }])
    }
    if (table !== 'hub_snapshots') return reply([])
    if (init.method === 'GET') {
      const before = u.searchParams.get('edition_date')?.slice(3)
      return reply(rows.filter(r => !before || r.edition_date < before).sort((a,b) => b.edition_date.localeCompare(a.edition_date)).slice(0,1))
    }
    if (init.method === 'PATCH') {
      expect(u.searchParams.get('revision')).toBe('eq.'+rows[0].revision)
      rows[0] = body
    } else {
      expect(init.method).toBe('POST')
      rows.push(body)
    }
    return reply({ revision:body.revision,payload:body.payload })
  })
  vi.stubGlobal('fetch',read)
  const trades = ['www.billboard.com','musically.com']
  io.readPage.mockImplementation(async (url: string) => {
    const host = new URL(url).hostname
    const entries = !trades.includes(host) ? [] : Array.from({ length:10 },(_,i) =>
      '<item><title>AI music licensing event '+i+'</title><link>https://'+host+'/story/'+i+'</link><pubDate>25 Nov 2026 16:00 GMT</pubDate></item>')
    return { url,body:'<rss><channel>'+entries.join('')+'</channel></rss>' }
  })
  io.readArticle.mockImplementation(async url => ({ url,text:'Published account of AI music licensing event '+url.split('/').at(-1) }))
  io.model.mockImplementation(async opts => {
    const input = JSON.parse(opts.user)
    if (opts.agent === 'hub-piece-question') return JSON.stringify({ question: JSON.parse(opts.user).title === 'One piece' ? 'Who pays when the first version is free?' : 'You must read this!' })
    if (opts.agent === 'hub-relevance') return JSON.stringify({ stories:input.map((r:any) => ({ ids:[r.id],subsector:'music' })) })
    if (opts.agent === 'hub-week-card') return JSON.stringify({ change:'A label licensed its music for AI training.', you:'If you make music, your label can now license it for AI training.' })
    return JSON.stringify({ headline:input.title,dek:'The publisher documented the offer.',why:'The licence covers studios.',
      question:input.title.endsWith(' 3') ? 'Leaders must act now, so what will you do?' : 'Who decides what counts as the song once a machine has heard it?',
      companies:[],people:[],accusation:false,subject:'a mixing desk in the studio' })
  })
  io.facts.mockImplementation(async (body: string) => hubCheck(body, [hubClaim(body, body.includes('event 8') ? 'not_found' : 'supported')]))
  // The curation gate (Ruling, Krish, 2026-12-01): three lenses and a prosecutor; event 9 is plain news.
  io.panel.mockImplementation(async input => {
    expect(input.gate).toBe('curation')
    const plain = input.artifact.includes('event 9')
    return { verdicts:[{ judge:'idea',score:8,verdict:'pass' },{ judge:'angle',score:plain ? 4 : 7,verdict:plain ? 'revise' : 'pass' },
      { judge:'question',score:plain ? 3 : 9,verdict:plain ? 'revise' : 'pass' },{ judge:'prosecutor',score:plain ? 9 : 2,verdict:plain ? 'kill' : 'pass',adversarial:true }] }
  })
  const chart = (price: number) => ({ SPOT:{ currency:'USD',closes:[{ symbol:'SPOT',day:'2026-11-24',price:90,currency:'USD' }],
    live:{ day:'2026-11-25',price },asOf:'2026-11-25T21:00:00Z' } })
  io.quotes.mockResolvedValue(chart(100))

  const { refresh } = await import('../../apps/control-plane/lib/hub/pipeline.js')
  const { default:handler } = await import('../../apps/control-plane/api/hub/today.js')
  const response = async (method='GET') => {
    const result = { code:0,body:null as any,headers:{} as Record<string,string> }
    const res = { setHeader:(k:string,v:string) => { result.headers[k]=v },status:(n:number) => { result.code=n;return res },json:(data:unknown) => { result.body=data } }
    await handler({method} as any,res as any)
    return result
  }

  expect(await response()).toMatchObject({ code:503,body:{ok:false},headers:{'Cache-Control':'no-store'} })
  expect((await response('POST')).code).toBe(405)
  const ran = await refresh('daily',now)
  // Each piece gets one question, checked like a story's: the preaching one is dropped, never shown.
  expect(rows[0].payload.piece_questions).toEqual({ 'https://home.makeyourmindup.ai/p/one':'Who pays when the first version is free?' })
  // What this week means for you (Krish, 2026-12-03): the music stories are about licensing, so music has its card.
  expect(rows[0].payload.week_cards.map((c: any) => [c.subsector, c.you])).toEqual([['music','If you make music, your label can now license it for AI training.']])
  expect(ran).toMatchObject({ edition_date:'2026-11-26',items:8,indexnow:'skipped' })
  // Every ranked candidate is recorded, printed or not, and the run counts what it wrote.
  expect(ran).toMatchObject({ observations_failed:0,observations_written:observed.length })
  expect(observed.length).toBeGreaterThan(8)
  expect(observed.every(o => o.origin === 'hub' && o.observed_on === '2026-11-26' && o.collector.startsWith('hub/'))).toBe(true)
  expect(observed.filter(o => o.surfaced)).toHaveLength(8)
  expect(observed.filter(o => !o.surfaced).every(o => o.drop_reason)).toBe(true)
  const morning = await response()
  expect(morning.code).toBe(200)
  expect(morning.headers).toMatchObject({ 'Access-Control-Allow-Origin':'*','Cache-Control':expect.stringContaining('s-maxage=300') })
  expect(readSnapshot(morning.body)).toEqual(morning.body)
  // What people are saying (voices.ts): with no YouTube key the edition has no quotes and still reads; the quotes it
  // carries when it has them keep the shape makeyourmindup.ai reads, and a quote with a plain-http link is refused.
  expect(morning.body.piece_voices).toEqual({})
  expect(morning.body.items.some((i:any) => i.voices)).toBe(false)
  const quote = { text:'At least own the fact that it is AI.',author:'viewer',platform:'youtube',likes:3,url:'https://www.youtube.com/watch?v=Vh8JL7bRzfM&lc=t' }
  const voiced = { ...morning.body,items:morning.body.items.map((i:any,n:number) => n ? i : { ...i,voices:[quote,quote] }),
    piece_voices:{ 'https://home.makeyourmindup.ai/p/one':[quote,quote] } }
  expect(readSnapshot(voiced)).toEqual(voiced)
  expect(readSnapshot({ ...voiced,piece_voices:{ 'https://home.makeyourmindup.ai/p/one':[quote,{ ...quote,url:'http://example.org' }] } })).toBeNull()
  expect(readSnapshot({ ...voiced,piece_voices:{ 'https://home.makeyourmindup.ai/p/one':[quote] } })).toBeNull()
  expect(morning.body.items).toHaveLength(8)
  expect(morning.body.pieces).toHaveLength(3)
  expect(morning.body.items.every((i:any) => i.coverage === 2)).toBe(true)
  expect(morning.body.items.filter((i:any) => i.image.brief)).toHaveLength(3)
  // Each story carries its strong lenses and its acceptance score, the mean of four criteria scored at once (Ruling,
  // Krish, 2026-12-02): idea 8, angle 7, question 9 and 11 minus the prosecutor's 2. A question that preaches is dropped.
  expect(morning.body.items.every((i:any) => i.lenses?.join() === 'idea,angle,question' && i.curation === 8.3)).toBe(true)
  // The run says where the day thinned: its stage counts ride on the answer, so content_engine_runs.counts keeps them.
  expect((ran as any).accepted).toBe(8)
  expect((ran as any).vetoed).toBeGreaterThan(0)
  expect(morning.body.items.filter((i:any) => i.question)).toHaveLength(7)
  expect(morning.body.items.find((i:any) => i.headline.endsWith(' 3')).question).toBeUndefined()
  expect(morning.body.subsectors.find((s:any) => s.key === 'music').story_count).toBe(8)
  expect(morning.body.trends.map((t:any) => [t.key,t.items.length,t.moving])).toEqual([['money',0,null],['behaviour',0,null],['technology',0,null],['big_tech',1,null]])
  // The big tech moves lane prints the company's own page in its own words, never the trade press or the radar's model line.
  expect(morning.body.trends.at(-1).items[0]).toMatchObject({ id:'radar-41',headline:'New pricing for ChatGPT Business',
    dek:'Seats now cost less for teams of more than 150.',url:'https://openai.com/index/business-pricing',source:'openai.com' })
  expect(JSON.stringify(morning.body.trends.at(-1))).not.toContain('Cheaper seats')
  expect(morning.body.ticker.stocks.SPOT.price).toBe(100)
  expect(io.model.mock.calls.filter(([o]) => o.agent === 'hub-relevance')).toHaveLength(1)
  expect(await refresh('daily',now + 1000)).toEqual({ skipped:'already published' })
  const calls = io.model.mock.calls.length
  io.quotes.mockResolvedValue(chart(110))
  await refresh('prices',now + 9 * 3600000)
  const afternoon = await response()
  expect(afternoon.body.ticker.stocks.SPOT.price).toBe(110)
  expect(afternoon.body.items).toEqual(morning.body.items)
  expect(io.model).toHaveBeenCalledTimes(calls)
  io.quotes.mockResolvedValueOnce({})
  await expect(refresh('prices',now + 10 * 3600000)).rejects.toThrow('prices_unavailable')
  expect((await response()).body).toEqual(afternoon.body)
  io.model.mockRejectedValue(Error('provider unavailable'))
  await expect(refresh('daily',now + 86400000)).rejects.toThrow()
  expect((await response()).body).toEqual(afternoon.body)
  await refresh('prices',now + 33 * 3600000)
  const heldEdition = (await response()).body
  expect(heldEdition.edition_date).toBe(morning.body.edition_date)
  expect(heldEdition.items).toEqual(morning.body.items)

  rows.push({ edition_date:'2026-11-27',revision:'bad',payload:{ ok:true,items:[] } })
  expect((await response()).body).toEqual(heldEdition)
  read.mockRejectedValue(Error('database offline'))
  expect(await response()).toMatchObject({ code:503,body:{ ok:false },headers:{ 'Cache-Control':'no-store' } })
},30000)

it('counts each outlet once across repeated links, aliases and coverage on two feeds', async () => {
  const { outletCount } = await import('../../apps/control-plane/lib/hub/editorial.js')
  const members = [['Trade','trade.example'],['Trade UK','trade.example'],['Trade UK','uk.trade.example'],['Another outlet','another.example']]
  expect(outletCount(members.map(([outlet,domain]) => ({ outlet,domain })) as any)).toBe(2)
})

it('picks trend stories by lane, and writes what is moving only from checked stories that pass the fact gate', async () => {
  const ed = await import('../../apps/control-plane/lib/hub/editorial.js')
  const row = (i: number, trend: string) => ({ title: 'AI spending story '+i, url: 'https://news.example/'+trend+'/'+i, summary: 'AI investment rose',
    date: '2026-11-27T10:00:00Z', outlet: 'News '+i, domain: 'news'+i+'.example', sector: '', trend })
  io.model.mockImplementationOnce(async (opts: any) => {
    expect(opts.agent).toBe('hub-trends')
    return JSON.stringify({ stories: [{ trend:'money',ids:[0] },{ trend:'money',ids:[1] },{ trend:'behaviour',ids:[0] },{ trend:'behaviour',ids:[2] },{ trend:'astrology',ids:[2] }] })
  })
  const groups = await ed.classifyTrends([row(1,'money'),row(2,'money'),row(3,'behaviour')])
  expect(groups.map(g => [g.trend,g.members[0].url])).toEqual([
    ['money','https://news.example/money/1'],['money','https://news.example/money/2'],['behaviour','https://news.example/behaviour/3']])

  const items = [{ id:'t1',trend:'money',date:'2026-11-27',source:'News 1',url:'https://news.example/money/1',headline:'Spending rose',dek:'A firm said spending rose.',why:'Because demand grew.',coverage:1 }]
  io.model.mockResolvedValueOnce(JSON.stringify({ moving:'Spending on AI is rising.',why:'The firm says demand grew.' }))
  io.facts.mockImplementationOnce(async (body: string) => hubCheck(body))
  expect(await ed.writeTrendLine({ key:'money',label:'Money' },items)).toEqual({ moving:'Spending on AI is rising.',why:'The firm says demand grew.' })
  expect(io.facts.mock.calls.at(-1)![2]).toContain('Because demand grew.')

  io.model.mockResolvedValueOnce(JSON.stringify({ moving:'Spending on AI will triple.',why:'Everyone wants it.' }))
  io.facts.mockImplementationOnce(async (body: string) => hubCheck(body, [hubClaim(body,'not_found')]))
  expect(await ed.writeTrendLine({ key:'money',label:'Money' },items)).toBeNull()
  io.model.mockResolvedValueOnce(JSON.stringify({ moving:null,why:null }))
  expect(await ed.writeTrendLine({ key:'money',label:'Money' },items)).toBeNull()
  expect(await ed.writeTrendLine({ key:'money',label:'Money' },[])).toBeNull()
})

it('passes a story on the curation rule, keeps the fact gate strict on facts, and lets the why line interpret', async () => {
  const ed = await import('../../apps/control-plane/lib/hub/editorial.js')
  expect(ed.MIN_ITEMS).toBe(3)
  expect(ed.hubQuestion('Who owns a voice once its owner has gone?')).toBe('Who owns a voice once its owner has gone?')
  for (const bad of ['Who owns it', 'You should ask who owns it?', 'Who owns it \u2014 really?', 'What would Krish do?', 'x'.repeat(161) + '?', 42])
    expect(ed.hubQuestion(bad)).toBeNull()
  const body = 'Tidal will delete 29 million AI tracks\n\nFrom 9 December it stops accepting them.\n\nThe first big streamer to choose removal over labels.'
  const why = 'The first big streamer to choose removal over labels.'
  const facts = [hubClaim('Tidal will delete 29 million AI tracks'), hubClaim('From 9 December it stops accepting them.')]
  const reading = hubClaim(why, 'not_found', 'Tidal is the first big streamer to choose removal')
  const check = hubCheck(body, [...facts, reading])
  expect(ed.hubFactOk(check, body, why)).toBe(true)
  expect(ed.hubFactOk(hubCheck(body, [...facts, hubClaim(why, 'not_found', 'Tidal is the first of 3 streamers')]), body, why)).toBe(false)
  expect(ed.hubFactOk(hubCheck(body, [...facts, hubClaim(why, 'contradicted')]), body, why)).toBe(false)
  expect(ed.hubFactOk(hubCheck(body, [facts[0], hubClaim(facts[1].sentence, 'not_found')]), body, why)).toBe(false)
  expect(ed.hubFactOk({ ...check, unchecked: 1 }, body, why)).toBe(false)
})

it('never treats a failed evidence check on a fact as an interpretation', async () => {
  const { hubFactOk } = await import('../../apps/control-plane/lib/hub/editorial.js')
  const headline = 'Sales rose.'
  const detail = 'The firm reported a rise.'
  const why = 'Sales rose. That may pay for new work.'
  const body = [headline, detail, why].join('\n\n')
  const fact = hubClaim(detail)
  const reading = hubClaim(why, 'not_found')
  for (const claim of [
    { ...fact, on_file: { ...fact.on_file, quote: null } },
    { ...fact, independent: { ...fact.independent, verdict: 'contradicted' as const } },
  ]) {
    expect(hubFactOk(hubCheck(body, [claim]), body, why)).toBe(false)
    expect(hubFactOk(hubCheck(body, [claim, reading]), body, why)).toBe(false)
  }
  expect(hubFactOk(hubCheck(body, [fact, hubClaim(headline, 'not_found'), reading]), body, why)).toBe(false)
  expect(hubFactOk(hubCheck(body, [fact, hubClaim(headline), reading]), body, why)).toBe(true)
})

it('checks the figures readers see, including a number lost by a paraphrased interpretation', async () => {
  const { hubFactOk } = await import('../../apps/control-plane/lib/hub/editorial.js')
  const news = ['The register is out.', 'The council published the file.']
  const why = 'That leaves 24 families waiting.'
  const body = [...news, why].join('\n\n')
  const facts = news.map(line => hubClaim(line))
  const shortened = 'Some families are waiting.'
  const absent = hubClaim(why, 'not_found', shortened)
  const badSource = { verdict: 'supported' as const, primary: false, note: null, quote: 'The office is open.' }
  for (const claim of [absent, { ...absent, on_file: badSource },
    { ...hubClaim(why, 'supported', shortened), on_file: { ...badSource, primary: true } }]) {
    expect(hubFactOk(hubCheck(body, [...facts, claim]), body, why)).toBe(false)
  }
  expect(hubFactOk(hubCheck(body, facts), body, why)).toBe(false)
  expect(hubFactOk(hubCheck(body, [...facts, hubClaim(why)]), body, why)).toBe(true)
})
