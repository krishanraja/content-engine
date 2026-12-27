import type { SupabaseClient } from '@supabase/supabase-js'
import config from '../../../../config/hub-tools.json' with { type: 'json' }

// What AI tools cost a month: the prices each tool's maker prints on its own price page, as the price reader last saw
// them. config/hub-tools.json names every tool that may be served. It reads and sorts; nothing here writes, converts a
// currency, adds tax or fills a gap.

export interface Plan {
  name: string
  market: string
  currency: string
  /** What one person pays a month. A plan sold only by the year is its yearly price over twelve. */
  month: number
  /** The yearly price, where that is how it is billed. */
  year?: number
  /** The day this price was last seen on the maker's page. */
  seen: string
}
export interface Tool { key: string; name: string; job: string; url: string; plans: Plan[] }

const PAGE = 1000, MAX_ROWS = 20_000
type Row = { raw?: unknown }
const obj = (x: unknown): Record<string, unknown> => x && typeof x === 'object' && !Array.isArray(x) ? x as Record<string, unknown> : {}

/** The stored price records as the public answer: the newest accepted terms of each plan, monthly where the maker sells it
 *  monthly, cheapest first, and no tool without a price seen in the last weeks. */
export function toolsOf(rows: readonly Row[], now: Date): Tool[] {
  const offers = new Map<string, { at: string; offer: Record<string, unknown>; url: string }>(), seen = new Map<string, string>()
  for (const { raw } of rows) {
    const r = obj(raw), key = String(r.logical_key ?? ''), checked = String(r.verified_at ?? ''), at = String(r.accepted_at ?? '')
    if (r.event === 'refresh_failed' || !key) continue
    if (Number.isFinite(Date.parse(checked)) && checked > (seen.get(key) ?? '')) seen.set(key, checked)
    const held = offers.get(key)
    if (r.offer && (!held || at > held.at)) offers.set(key, { at, offer: obj(r.offer), url: String(obj(r.evidence).source_url ?? '') })
  }
  const oldest = new Date(now.getTime() - config.max_age_days * 86_400_000).toISOString()
  return config.tools.flatMap(t => {
    const plans = new Map<string, Plan & { url: string }>()
    for (const [key, { offer: o, url }] of offers) {
      const checked = seen.get(key) ?? '', market = String(o.market), currency = String(o.currency), name = String(o.planName ?? '').trim()
      if (o.vendorId !== t.key || !config.markets.includes(market) || checked < oldest || !/^[A-Z]{3}$/.test(currency) || !name || !url.startsWith('https://')) continue
      // One flat price, or a price a seat with none included. Anything priced by use is not a monthly bill.
      const rules = (Array.isArray(o.rules) ? o.rules : []).map(obj)
      const price = rules.find(r => r.kind === 'fixed') ?? rules.find(r => r.kind === 'seats' && Number(r.included) === 0 && Number(r.minimum) <= 1)
      const amount = Number(price?.amount), yearly = price?.cadence === 'year'
      if (!price || !(amount > 0) || (!yearly && price.cadence !== 'month')) continue
      const plan = { name, market, currency, month: Math.round(yearly ? amount / 12 * 100 : amount * 100) / 100, ...(yearly && { year: amount }), seen: checked.slice(0, 10), url }
      const id = market + '|' + name.toLowerCase(), held = plans.get(id)
      // The price paid month by month leads; of two readings of the same price, the newer.
      if (!held || (held.year && !yearly) || (Boolean(held.year) === yearly && plan.seen > held.seen)) plans.set(id, plan)
    }
    const list = [...plans.values()].sort((a, b) => a.market.localeCompare(b.market) || a.month - b.month)
    return list.length ? [{ key: t.key, name: t.name, job: t.job, url: list[0].url, plans: list.map(({ url: _, ...p }) => p) }] : []
  })
}

/** Every listed tool's prices, or a throw: a read that failed or stopped early is never served as a short answer. */
export async function readTools(db: SupabaseClient, now = new Date()): Promise<Tool[]> {
  const rows: Row[] = []
  for (let at = 0; ; at += PAGE) {
    if (at >= MAX_ROWS) throw new Error('tools_truncated')
    const { data, error } = await db.from('trend_observations').select('id,raw').eq('collector', config.collector)
      .order('id', { ascending: true }).range(at, at + PAGE - 1)
    if (error || !Array.isArray(data)) throw new Error('tools_unavailable')
    rows.push(...data as Row[])
    if (data.length < PAGE) break
  }
  const out = toolsOf(rows, now)
  if (!out.length) throw new Error('tools_unavailable')
  return out
}
