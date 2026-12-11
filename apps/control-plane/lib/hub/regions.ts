import sources from '../../../../config/hub-sources.json' with { type: 'json' }

/**
 * Where the edition's stories come from (Ruling, Krish, 2026-12-11: the news is 60% United States, 25% United Kingdom
 * and 15% Australia, and nothing from anywhere else; config/hub-sources.json regions_about). One pure rule places a
 * story, with no model call, and every stage reads it: the feed gate (feeds.ts onBeat), the shortlist and the writer's
 * order (editorial.ts), the stories carried forward (carry.ts) and the week's cards (weekCards.ts).
 */
export type Region = 'us' | 'uk' | 'au'
export type Place = Region | 'elsewhere'
export type Market = { key: Region; label: string; share: number; google: { hl: string; gl: string; ceid: string };
  marks: string[]; cues: string[]; tlds: string[] }

const all = sources.regions as Market[]
/** The markets with a share, biggest share first as the config lists them: the only ones the edition prints. */
export const markets: Market[] = all.filter(m => m.share > 0)
export const SHARES: Record<Region, number> = Object.fromEntries(all.map(m => [m.key, Math.max(0, m.share)])) as Record<Region, number>

const escape = (w: string) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
/** A space or hyphen between words matches either, as config/beat.json keywords do. */
const phrase = (p: string) => p.trim().split(/[\s-]+/).filter(Boolean).map(escape).join('[\\s-]+')
const key = (m: string, blind: boolean) => (blind ? m.toLowerCase() : m).replace(/[\s-]+/g, ' ')

/** One scan over every phrase at once, longest first, so "New South Wales" is Australia and never Wales, and
 *  "Latin America" is elsewhere and never America. Letters and digits on either side end a match, in any script. */
function scanner(rows: { place: Place; phrases: string[] }[], blind: boolean) {
  const places = new Map<string, Place>()
  for (const r of rows) for (const p of r.phrases) if (!places.has(key(p, blind))) places.set(key(p, blind), r.place)
  const body = [...places.keys()].sort((a, b) => b.length - a.length).map(phrase).join('|')
  const re = new RegExp(`(?<![\\p{L}\\p{N}])(?:${body})(?![\\p{L}\\p{N}])`, blind ? 'giu' : 'gu')
  return (text: string, counts: Record<Place, number>) => {
    for (const m of text.matchAll(re)) {
      const place = places.get(key(m[0], blind))
      if (place) counts[place]++
    }
  }
}
const cues = scanner([...all.map(m => ({ place: m.key as Place, phrases: m.cues })), { place: 'elsewhere', phrases: sources.elsewhere.cues }], true)
/** Marks keep their capitals: US is the United States, us is a pronoun. */
const marks = scanner([...all.map(m => ({ place: m.key as Place, phrases: m.marks })), { place: 'elsewhere', phrases: sources.elsewhere.marks }], false)

/** How often a text names each market and everywhere else. */
export function namedPlaces(text: string): Record<Place, number> {
  const counts: Record<Place, number> = { us: 0, uk: 0, au: 0, elsewhere: 0 }
  cues(text, counts)
  marks(text, counts)
  return counts
}

const tradeHome = new Map<string, Region>(sources.trades.map(t => [new URL(t.url).hostname.replace(/^www\./, ''), t.region as Region]))
const neutral = new Set(sources.elsewhere.neutral_tlds)
const within = (host: string, domain: string) => host === domain || host.endsWith('.' + domain)

/** Where an outlet is: a known outlet elsewhere, a trade's home market, then the country ending of its address. A
 *  two-letter ending that is not a market's and is not used worldwide (.ai, .io, .tv) is elsewhere. */
export function outletPlace(host: string | null | undefined): Place | null {
  const h = (host || '').trim().toLowerCase().replace(/^www\./, '').replace(/\.$/, '')
  if (!h || !h.includes('.')) return null
  if (sources.elsewhere.outlets.some(o => within(h, o))) return 'elsewhere'
  for (const [domain, home] of tradeHome) if (within(h, domain)) return home
  const tld = h.split('.').pop()!
  const home = all.find(m => m.tlds.includes(tld))
  if (home) return home.key
  return tld.length === 2 && !neutral.has(tld) ? 'elsewhere' : null
}

export function hostOf(url: string | null | undefined): string | null {
  try { return new URL(String(url)).hostname } catch { return null }
}

/**
 * Where a story is from. An outlet based elsewhere settles it. Otherwise the places its own words name: the market named
 * most, provided it is named at least as often as everywhere else (a tie between markets goes to the outlet's market,
 * then to the one that found it, then to the bigger share); a story that names only places elsewhere is elsewhere. A
 * story that names no place is its outlet's market, then the market whose edition or trade found it, else unknown.
 */
export function placeOf(row: { text: string; host?: string | null; found?: Region | null }): Place | null {
  const outlet = outletPlace(row.host)
  if (outlet === 'elsewhere') return 'elsewhere'
  const n = namedPlaces(row.text)
  const top = Math.max(...all.map(m => n[m.key]))
  if (top > 0 && top >= n.elsewhere) {
    const tied = all.map(m => m.key).filter(k => n[k] === top)
    return [outlet, row.found].find((k): k is Region => !!k && tied.includes(k as Region)) ?? tied[0]
  }
  if (n.elsewhere > 0) return 'elsewhere'
  return outlet ?? row.found ?? null
}

/** Whether a story may be printed: a market with a share. A story the rule cannot place is let through, so an edition
 *  printed before the rule is never emptied by it; every fresh candidate is placed, by its feed at least. */
export const admitted = (place: Place | null) => place === null || (place !== 'elsewhere' && SHARES[place] > 0)

/** A printed story's place, from its headline, its summary and its publisher's address. */
export const storyPlace = (s: { headline: string; dek?: string | null; url: string }) =>
  placeOf({ text: s.headline + ' ' + (s.dek || ''), host: hostOf(s.url) })

/**
 * Rows in the order the shares set: each next row comes from the market furthest below its share of the rows taken so
 * far, among the markets with rows left (ties to the bigger share). Rows keep their own order within a market, so the
 * best stays first; a market that runs out gives its turns to the rest. Rows that cannot be placed follow, in order.
 * Rows placed elsewhere, or in a market with no share, are left out.
 */
export function byShares<T>(rows: readonly T[], place: (row: T) => Place | null, shares: Record<Region, number> = SHARES): T[] {
  const live = markets.filter(m => (shares[m.key] ?? 0) > 0)
  const total = live.reduce((a, m) => a + shares[m.key], 0)
  const pools = new Map<Region, T[]>(live.map(m => [m.key, []]))
  const unplaced: T[] = []
  for (const row of rows) {
    const p = place(row)
    if (p === null) unplaced.push(row)
    else if (p !== 'elsewhere') pools.get(p)?.push(row)
  }
  const taken = new Map<Region, number>(live.map(m => [m.key, 0]))
  const out: T[] = []
  for (;;) {
    let pick: Region | null = null, gap = -Infinity
    for (const m of live) {
      if (!pools.get(m.key)!.length) continue
      const g = (out.length + 1) * shares[m.key] / total - taken.get(m.key)!
      if (g > gap + 1e-9) { gap = g; pick = m.key }
    }
    if (!pick) break
    out.push(pools.get(pick)!.shift()!)
    taken.set(pick, taken.get(pick)! + 1)
  }
  return [...out, ...unplaced]
}
