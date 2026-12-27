import type { SupabaseClient } from '@supabase/supabase-js'
import config from '../../../../config/hub-headlines.json' with { type: 'json' }
import sources from '../../../../config/hub-sources.json' with { type: 'json' }

// Who the AI headlines are about: a count of the headlines the morning news search has already logged, by the names in
// config/hub-headlines.json. It reads and counts; nothing here writes, calls a model or judges a story. A headline that
// ran on many sites, or was found again the next morning, is one headline, counted on the day it was first found.

export interface Headline { title: string; outlet: string; url: string; day: string; room: string }
export interface NamedInHeadlines {
  key: string
  name: string
  total: number
  /** How many of them came from each industry's search. */
  rooms: Record<string, number>
  /** How many were first found on each of `days`, in the same order. */
  daily: number[]
  /** From outlets on the list, at most two an outlet: two of its busiest day, two of each industry and the newest. */
  headlines: Headline[]
}
export interface Headlines { days: string[]; read: number; sites: number; names: NamedInHeadlines[] }

const ROOMS = sources.subsectors.map(s => s.key)
const PAGE = 1000, MAX_ROWS = 20_000, DAY = /^\d{4}-\d{2}-\d{2}$/
const whole = (words: string, flags: string) => new RegExp(`(?<![\\p{L}\\p{N}-])(?:${words})(?![\\p{L}\\p{N}-])`, flags + 'u')
const KEEP_OUT = whole(config.keep_out, 'i')
// Names are matched in their own capitals: "Meta" is the company, "meta" is a word.
const NAMES = config.names.map(n => ({ key: n.key, name: n.name, in: whole(n.words, '') }))
const OUTLETS: Record<string, string> = config.outlets
type Row = Record<string, unknown>

/** The logged rows as the public answer, most-named first. */
export function headlinesOf(rows: readonly Row[]): Headlines {
  const first = new Map<string, Headline & { host: string }>(), sites = new Set<string>()
  for (const r of rows) {
    const title = String(r.title ?? '').replace(/\s+/g, ' ').trim(), day = String(r.observed_on ?? '').slice(0, 10)
    const host = String(r.source_host ?? '').replace(/^www\./, ''), url = String(r.url ?? ''), room = String(r.category ?? '')
    if (!title || title.length > 240 || !DAY.test(day) || !ROOMS.includes(room) || !url.startsWith('https://')) continue
    sites.add(host)
    const key = String(r.title_norm ?? '') || title.toLowerCase(), held = first.get(key)
    // The first day it was found; on that day, the copy from an outlet a reader knows.
    if (!held || day < held.day || (day === held.day && !OUTLETS[held.host] && OUTLETS[host])) first.set(key, { title, outlet: OUTLETS[host] ?? '', url, day, room, host })
  }
  const all = [...first.values()], days = [...new Set(all.map(h => h.day))].sort()
  const names = NAMES.flatMap(n => {
    const found = all.filter(h => n.in.test(h.title))
    if (!found.length) return []
    const rooms: Record<string, number> = {}, perOutlet = new Map<string, number>(), said = new Set<string>(), headlines: Headline[] = []
    for (const h of found) rooms[h.room] = (rooms[h.room] ?? 0) + 1
    const daily = days.map(d => found.filter(h => h.day === d).length), busiest = days[daily.indexOf(Math.max(...daily))]
    const newest = found.slice().sort((a, b) => b.day.localeCompare(a.day) || a.title.localeCompare(b.title))
    const take = (from: typeof newest, most: number) => {
      for (const { host, ...h } of from) {
        if (most <= 0) return
        const opening = h.title.toLowerCase().slice(0, 32)
        if (!OUTLETS[host] || KEEP_OUT.test(h.title) || said.has(opening) || (perOutlet.get(h.outlet) ?? 0) >= 2) continue
        said.add(opening); perOutlet.set(h.outlet, (perOutlet.get(h.outlet) ?? 0) + 1); headlines.push(h); most--
      }
    }
    // Two from its busiest day, which say what the busy day was about, two from each industry, then the newest.
    take(newest.filter(h => h.day === busiest), 2)
    for (const room of ROOMS) take(newest.filter(h => h.room === room), 2)
    take(newest, config.shown - headlines.length)
    headlines.sort((a, b) => b.day.localeCompare(a.day))
    return [{ key: n.key, name: n.name, total: found.length, rooms, daily, headlines }]
  }).sort((a, b) => b.total - a.total || a.name.localeCompare(b.name))
  return { days, read: all.length, sites: sites.size, names }
}

/** The last weeks' AI headlines, or a throw: a read that failed or stopped early is never served as a short answer. */
export async function readHeadlines(db: SupabaseClient, now = new Date()): Promise<Headlines> {
  const from = new Date(now.getTime() - config.days * 86_400_000).toISOString().slice(0, 10), rows: Row[] = []
  for (let at = 0; ; at += PAGE) {
    if (at >= MAX_ROWS) throw new Error('headlines_truncated')
    const { data, error } = await db.from('trend_observations').select('id,title,title_norm,url,source_host,category,observed_on')
      .like('collector', 'hub/%').in('category', ROOMS).gte('observed_on', from).filter('title', 'imatch', config.ai)
      .order('id', { ascending: true }).range(at, at + PAGE - 1)
    if (error || !Array.isArray(data)) throw new Error('headlines_unavailable')
    rows.push(...data as Row[])
    if (data.length < PAGE) break
  }
  const out = headlinesOf(rows)
  if (!out.names.length) throw new Error('headlines_unavailable')
  return out
}
