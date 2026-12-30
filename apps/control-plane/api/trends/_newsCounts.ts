// Counts only. Both clocks measure the same archive, not independent evidence.
export const NEWS_KINDS = ['outage', 'pricing', 'partnership', 'policy', 'organisation', 'usage', 'agents', 'model', 'product', 'other'] as const
export type NewsWindow = {
  recent: number
  prior: number
  tagged: number
  tagged_prior: number
  comparable: boolean
  types: Partial<Record<typeof NEWS_KINDS[number], [number, number]>>
}
export type NewsCounts = {
  cutoff: string
  stories: number
  dated: number
  selections: number
  shifts: number
  sequences: number
  pairings: number
  published: NewsWindow
  seen: NewsWindow
}

const count = (v: unknown): v is number => Number.isSafeInteger(v) && Number(v) >= 0 && Number(v) <= 1000000000
const record = (v: unknown): v is Record<string, unknown> => !!v && typeof v === 'object' && !Array.isArray(v)
function windowCounts(v: unknown, total: number): v is NewsWindow {
  if (!record(v) || Object.keys(v).length !== 6 || typeof v.comparable !== 'boolean' || !record(v.types) ||
      !count(v.recent) || !count(v.prior) || !count(v.tagged) || !count(v.tagged_prior) ||
      v.recent + v.prior > total || v.tagged > v.recent || v.tagged_prior > v.prior) return false
  let now = 0, before = 0
  for (const [k, pair] of Object.entries(v.types)) {
    if (!NEWS_KINDS.some(kind => k === kind) || !Array.isArray(pair) || pair.length !== 2 || !pair.every(count)) return false
    now += pair[0]!
    before += pair[1]!
  }
  return now === v.recent && before === v.prior
}

export function validNews(v: unknown): v is NewsCounts {
  return record(v) && Object.keys(v).length === 9 &&
    typeof v.cutoff === 'string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(v.cutoff) &&
    Number.isFinite(Date.parse(v.cutoff)) && new Date(v.cutoff).toISOString() === v.cutoff &&
    count(v.stories) && count(v.dated) && v.dated <= v.stories && count(v.selections) &&
    count(v.shifts) && v.shifts <= 4 && count(v.sequences) && v.sequences <= 1 && count(v.pairings) && v.pairings <= 1 &&
    windowCounts(v.published, v.dated) && windowCounts(v.seen, v.stories)
}

// Same public-engine counts when the planning host cannot reach Control Center.
// Fixed destination and caller. Never forward an arbitrary response or request.
export function planningCounts(block: any) {
  if (block?.scope !== 'counts' || block?.status !== 'ok' || !block.reading) return null
  const r = block.reading
  const metrics = ['active','open','revised','held','reports']
  const code = (s: unknown) => typeof s === 'string' && /^[a-z0-9][a-z0-9_.:-]{0,119}$/.test(s) ? s : null
  const number = (n: unknown) => typeof n === 'number' && Number.isFinite(n) ? n : null
  const day = (s: unknown) => typeof s === 'string' && /^\d{4}-\d\d-\d\d$/.test(s) ? s : null
  if (!day(r.as_of) || ![r.domains, r.series, r.movers].every(Array.isArray)) return null
  return {
    status: 'ok', scope: 'counts', reading: {
      as_of: r.as_of,
      ...(metrics.every(k => count(r.discovery?.[k])) ? {discovery:Object.fromEntries(metrics.map(k=>[k,r.discovery[k]]))} : {}),
      domains: r.domains.map((d: any) => ({ domain: code(d.domain), observations: number(d.observations), momentum: number(d.momentum) })),
      movers: r.movers.map((m: any) => ({ key: code(m.key), domain: code(m.domain), direction: ['up', 'down'].includes(m.direction) ? m.direction : null, momentum: number(m.momentum) })),
      series: r.series.map((s: any) => ({ series_key: code(s.series_key), points: number(s.points), last_observed_on: day(s.last_observed_on), momentum: number(s.momentum) })),
      calls_summary: Object.fromEntries(['open', 'due', 'resolved', 'not_checkable'].map(k => [k, number(r.calls_summary?.[k])])),
      ...(validNews(r.news) ? { news: r.news } : {}),
    },
  }
}
