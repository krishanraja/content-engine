import { expect, it, vi } from 'vitest'
import { headlinesOf, readHeadlines } from '../../apps/control-plane/lib/hub/headlines.js'
import { readTools, toolsOf } from '../../apps/control-plane/lib/hub/tools.js'
import headlineConfig from '../../config/hub-headlines.json' with { type: 'json' }
import toolConfig from '../../config/hub-tools.json' with { type: 'json' }

// The two reads behind the public site's charts: what is counted, what may be linked, which price wins, and what a
// failed read answers.
const database = vi.hoisted(() => ({ supabase: {} as any }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ get supabase() { return database.supabase } }))

const NOW = new Date('2026-12-27T14:00:00Z')
const head = (title: string, extra = {}) => ({ title, title_norm: title.toLowerCase(), url: 'https://example.com/a', source_host: 'variety.com', category: 'music', observed_on: '2026-12-20', ...extra })
const price = (over: Record<string, any> = {}, offer: Record<string, any> = {}) => ({ raw: {
  event: 'new', logical_key: 'k1', accepted_at: '2026-11-20T00:00:00Z', verified_at: '2026-12-20T00:00:00Z', evidence: { source_url: 'https://runway.com/pricing' },
  offer: { vendorId: 'runway', market: 'US', currency: 'USD', planName: 'Pro', rules: [{ kind: 'fixed', amount: '35', cadence: 'month' }], ...offer }, ...over } })
const table = (rows: any[], fail?: number) => {
  let asked = 0
  const chain: any = { select: () => chain, eq: () => chain, in: () => chain, like: () => chain, gte: () => chain, filter: () => chain, order: () => chain,
    range: async (a: number, b: number) => asked++ === fail ? { data: null, error: { message: 'down' } } : { data: rows.slice(a, b + 1), error: null } }
  return { from: () => chain }
}
const call = async (route: 'headlines' | 'tools', method = 'GET') => {
  const { default: handler } = route === 'headlines' ? await import('../../apps/control-plane/api/hub/headlines.js') : await import('../../apps/control-plane/api/hub/tools.js')
  const result = { code: 0, body: null as any, headers: {} as Record<string, string> }
  const res = { setHeader: (k: string, v: string) => { result.headers[k] = v }, status: (n: number) => { result.code = n; return res }, json: (data: unknown) => { result.body = data } }
  await handler({ method, query: {} } as any, res as any)
  return result
}

it('counts a headline once, on the first day it was found, however many sites and mornings repeat it', () => {
  const got = headlinesOf([head('Suno sued over AI songs', { observed_on: '2026-12-21' }), head('Suno sued over AI songs', { source_host: 'nobody.example' }), head('Suno sued over AI songs', { source_host: 'billboard.com' }), head('Spotify adds AI remixes', { observed_on: '2026-12-21', category: 'film_tv' })])
  expect(got).toMatchObject({ days: ['2026-12-20', '2026-12-21'], read: 2, sites: 3 })
  expect(got.names.map(n => [n.key, n.total, n.rooms, n.daily])).toEqual([['spotify', 1, { film_tv: 1 }, [0, 1]], ['suno', 1, { music: 1 }, [1, 0]]])
  expect(got.names[1].headlines).toEqual([{ title: 'Suno sued over AI songs', outlet: 'Billboard', url: 'https://example.com/a', day: '2026-12-20', room: 'music' }])
})

it('knows a name only as a whole word in its own capitals', () => {
  expect(headlinesOf([head('The meta of AI games'), head('AI meta-analysis'), head('An Epic AI battle'), head('The AI Paradox'), head('An apple a day, says AI')]).names).toEqual([])
  expect(headlinesOf([head('Epic Games bans AI'), head('Epic COO defends AI')]).names[0]).toMatchObject({ key: 'epic-games', total: 2 })
})

it('counts a headline from any site but shows only a listed outlet, at most two each, and none that holds a kept-out word', () => {
  const got = headlinesOf([
    head('Suno one for AI', { source_host: 'nobody.example' }), head('Suno two murder AI trial'), head('Suno three AI'), head('Suno four AI'), head('Suno five AI'), head('Suno six AI', { source_host: 'billboard.com' }),
    head('Suno seven AI', { url: 'http://plain.example' }), head('Suno eight AI', { category: 'money' }),
  ]).names[0]
  expect(got.total).toBe(6)
  expect(got.headlines.map(h => h.outlet).sort()).toEqual(['Billboard', 'Variety', 'Variety'])
  expect(got.headlines.some(h => /murder|one/.test(h.title))).toBe(false)
})

it('always holds a headline from the busiest day and from each industry, however old they are', () => {
  const outlets = ['variety.com', 'billboard.com', 'deadline.com', 'theverge.com', 'techcrunch.com', 'wired.com', 'reuters.com', 'bbc.co.uk'].filter(h => h in headlineConfig.outlets)
  expect(outlets.length).toBeGreaterThan(5)
  const got = headlinesOf([
    head('Suno sued by labels, AI', { observed_on: '2026-12-02' }), head('Suno faces AI claim', { observed_on: '2026-12-02' }), head('Suno AI game deal', { observed_on: '2026-12-03', category: 'gaming', source_host: 'billboard.com' }),
    ...outlets.map((source_host, i) => head(i + ' ways Suno uses AI', { source_host, observed_on: '2026-12-' + (10 + i) })),
  ]).names[0]
  expect(got.headlines.filter(h => h.day === '2026-12-02')).toHaveLength(2)
  expect(got.headlines.map(h => h.room)).toContain('gaming')
  expect(got.headlines.map(h => h.day)).toEqual(got.headlines.map(h => h.day).sort().reverse())
})

it('serves the newest accepted price, dated by the last time it was seen, cheapest first', () => {
  const rows = [
    price(), price({ event: 'correction', accepted_at: '2026-12-01T00:00:00Z', verified_at: '2026-12-01T00:00:00Z' }, { rules: [{ kind: 'fixed', amount: '30', cadence: 'month' }] }),
    { raw: { event: 'reverified', logical_key: 'k1', verified_at: '2026-12-26T09:00:00Z' } },
    price({ logical_key: 'k2' }, { planName: 'Max', rules: [{ kind: 'fixed', amount: '144', cadence: 'year' }] }),
  ]
  expect(toolsOf(rows, NOW)).toEqual([{ key: 'runway', name: 'Runway', job: 'video', url: 'https://runway.com/pricing', plans: [
    { name: 'Max', market: 'US', currency: 'USD', month: 12, year: 144, seen: '2026-12-20' }, { name: 'Pro', market: 'US', currency: 'USD', month: 30, seen: '2026-12-26' }] }])
})

it('prefers a price paid by the month, and leaves out what is priced by use, too old, unlisted or without its page', () => {
  const yearly = price({ logical_key: 'y' }, { rules: [{ kind: 'fixed', amount: '120', cadence: 'year' }] })
  expect(toolsOf([yearly, price()], NOW)[0].plans).toMatchObject([{ month: 35 }])
  expect(toolsOf([price(), yearly], NOW)[0].plans).toMatchObject([{ month: 35 }])
  for (const bad of [
    price({}, { rules: [{ kind: 'usage', amount: '0.01', per: '1' }] }), price({}, { rules: [{ kind: 'seats', amount: '25', cadence: 'month', included: 1, minimum: 1 }] }),
    price({ verified_at: '2026-10-20T00:00:00Z' }), price({}, { vendorId: 'buffer' }), price({}, { market: 'AU' }), price({ evidence: {} }), price({ event: 'refresh_failed' }),
  ]) expect(toolsOf([bad], NOW)).toEqual([])
  expect(toolsOf([price({}, { rules: [{ kind: 'seats', amount: '30', cadence: 'month', included: 0, minimum: 1 }] })], NOW)[0].plans[0].month).toBe(30)
})

it('answers a whole read or a 503, never a short list, and only to GET', async () => {
  const many = Array.from({ length: 1200 }, (_, i) => head('Suno and AI, part ' + i))
  expect((await readHeadlines(table(many) as any, NOW)).names[0].total).toBe(1200)
  await expect(readHeadlines(table(many, 1) as any, NOW)).rejects.toThrow('headlines_unavailable')
  await expect(readTools(table([]) as any, NOW)).rejects.toThrow('tools_unavailable')
  for (const route of ['headlines', 'tools'] as const) {
    database.supabase = table(route === 'headlines' ? many : [price({ verified_at: new Date().toISOString() })])
    const good = await call(route)
    expect([good.code, good.body.ok, good.headers['Cache-Control']]).toEqual([200, true, expect.stringContaining('s-maxage=1800')])
    database.supabase = table([], 0)
    const down = await call(route)
    expect([down.code, down.body, down.headers['Cache-Control']]).toEqual([503, { ok: false, error: route + '_unavailable' }, 'no-store'])
    expect((await call(route, 'POST')).code).toBe(405)
  }
})

it('lists each name, outlet and tool once', () => {
  expect(new Set(headlineConfig.names.map(n => n.key)).size).toBe(headlineConfig.names.length)
  expect(new Set(toolConfig.tools.map(t => t.key)).size).toBe(toolConfig.tools.length)
  for (const host of Object.keys(headlineConfig.outlets)) expect(host).toMatch(/^[a-z0-9.-]+\.[a-z]+$/)
})
