import type { SupabaseClient } from '@supabase/supabase-js'
import sources from '../../../config/hub-sources.json' with { type: 'json' }
import { moveTag } from '../api/_curationMix.js'
import { ENGLISH, FOREIGN, inEnglish } from './hub/feeds.js'

// Big tech moves: the one reader of the AI observatory's radar in this repository (Ruling, Krish, 2026-12-17: Brain
// Food carries the big tech moves, steered by the same curation mix; and they appear on the public daily hub as
// headlines linking their official source).
//
// krishanraja/ai-observatory captures every material move by twenty watched companies every 15 minutes and posts each
// to trend_observations under the collector ai-observatory/radar (its src/radar/run.ts toObservation): the source's own
// title and address, an excerpt of its own words, the radar's kind (category) and tier (score, 1 most material), the
// companies it affects, and raw {company, kind, tier, why, judged, official, source_kind, corroborates}. A move is a fact
// with a source, never one of the observatory's calls (its AGENTS.md rule 3), so a publishing engine may read it.
//
// Three readers here, one function: the hub's lane (lib/hub/pipeline.ts, radarLane), Brain Food's news candidates
// (api/board/_edition.ts readHubWeek, then scripts/edition/edition.py) and, through the hub's lanes, the Sunday ideas
// (scripts/post-pack/board_feed.py). Every move is tagged by the one classifier (moveTag), so the sliders in Control
// Centre steer moves exactly as they steer every story. Nothing here writes, calls a model or sends.

export const RADAR_COLLECTOR = 'ai-observatory/radar'

export interface RadarLaneConfig {
  key: string
  label: string
  line: string
  collector: string
  hours: number
  max_items: number
  max_tier: number
  primary_kinds: readonly string[]
}
export const RADAR_LANE = (sources as unknown as { radar_lane: RadarLaneConfig }).radar_lane

export interface RadarMove {
  /** radar-<observation id>: stable, and the id Krish's Keep and Leave out name. */
  id: string
  story_key: string | null
  company: string | null
  /** The radar's kind: pricing, partnership, policy, organisation, usage, agents, model, product, outage or other. */
  kind: string | null
  tier: 1 | 2 | 3
  title: string
  url: string
  /** Who published it, as its address names it (openai.com). */
  host: string
  published_at: string
  /** The source's own words, at most 280 characters (the radar's excerpt). */
  excerpt: string
  /** The radar's line on why a leader should care: its model's words, checked against the source by the radar, kept
   *  internal (Brain Food's drafter reads it as a lead; the public lane never prints it). */
  why: string | null
  judged: boolean
  /** The company's own page, a regulator or a filing: a primary source by itself. */
  primary: boolean
  source_kind: string | null
  /** The curation bucket by the one classifier, words first, the radar kind only with no cue (moveTag). */
  bucket: string | null
}

type Row = Record<string, unknown>
const text = (v: unknown) => (typeof v === 'string' ? v.trim() : '')
const hostOf = (url: string) => { try { return new URL(url).hostname.replace(/^www\./, '') } catch { return '' } }

/** One stored observation as a move, or null when it is not one the readers can use (no https address, no title, a
 *  repeat of a story the radar already reported, a tier outside 1 to 3). */
export function moveOf(row: Row): RadarMove | null {
  const raw = (row.raw && typeof row.raw === 'object' && !Array.isArray(row.raw) ? row.raw : {}) as Row
  const url = text(row.url)
  const title = text(row.title)
  const tier = Number(row.score ?? raw.tier)
  if (!url.startsWith('https://') || !title || ![1, 2, 3].includes(tier)) return null
  // A later report of a story the radar already posted names the first in raw.corroborates: the story is read once.
  if (raw.corroborates) return null
  const published = text(row.published_at) || text(row.observed_at)
  if (!Number.isFinite(Date.parse(published))) return null
  const kind = text(row.category) || text(raw.kind) || null
  const excerpt = text(row.snippet).slice(0, 280)
  const sourceKind = text(raw.source_kind) || null
  const primary = !!sourceKind && RADAR_LANE.primary_kinds.includes(sourceKind) && (raw.official === true || sourceKind === 'policy')
  return {
    id: `radar-${row.id}`, story_key: text(row.story_key) || null, company: text(raw.company) || null, kind,
    tier: tier as 1 | 2 | 3, title, url, host: hostOf(url), published_at: new Date(published).toISOString(), excerpt,
    why: text(raw.why) || null, judged: raw.judged === true, primary, source_kind: sourceKind,
    bucket: moveTag({ kind, title, body: excerpt }).bucket,
  }
}

/** Every move published between from and to (ISO), tier maxTier or better, newest first. Throws on a failed read so a
 *  caller says the radar was unread rather than empty. */
export async function readRadarMoves(db: SupabaseClient, from: string, to: string, maxTier = 2, limit = 400): Promise<RadarMove[]> {
  const { data, error } = await db.from('trend_observations')
    .select('id,title,url,published_at,observed_at,snippet,category,score,story_key,raw')
    .eq('collector', RADAR_LANE.collector).gte('published_at', from).lte('published_at', to).lte('score', maxTier)
    .order('published_at', { ascending: false }).limit(limit)
  if (error || !Array.isArray(data)) throw new Error('radar_unavailable')
  return (data as Row[]).map(moveOf).filter((m): m is RadarMove => m !== null)
}

/** Whether Brain Food takes a move (config/weekly-edition.json news.radar): in English (the hub's own check), no status
 *  page, confirmed by the radar's judge when judged_only. The observatory's drawer still shows every move. */
export function editionTakes(m: RadarMove, rule: { leave_out_kinds?: readonly string[]; judged_only?: boolean; english_only?: boolean }): boolean {
  if (rule.judged_only && !m.judged) return false
  if (m.source_kind && (rule.leave_out_kinds ?? []).includes(m.source_kind)) return false
  if (rule.english_only && !moveInEnglish(m)) return false
  return true
}

/** A move in English: the hub's own check, and, since a move is often a title alone (a feed with no summary), a title
 *  with a foreign word and no English one is not (read live on 17 Dec 2026: an English Oracle page whose feed gave it a
 *  French title passed the hub's check, which wants three foreign words). */
export function moveInEnglish(m: Pick<RadarMove, 'title' | 'excerpt' | 'host'>): boolean {
  if (!inEnglish({ title: m.title, summary: m.excerpt, outlet: m.host })) return false
  const text = `${m.title} ${m.excerpt}`
  return !((text.match(FOREIGN)?.length ?? 0) >= 1 && !(text.match(ENGLISH)?.length ?? 0))
}

/** The public lane's stories: primary sources only, judged by the radar, best tier first then newest, at most
 *  max_items. The headline is the source's own title and the dek its own words; why names the source and its date
 *  plainly, never a model's line. */
export function radarLaneItems(moves: readonly RadarMove[], date: string) {
  const day = (iso: string) => iso.slice(0, 10)
  return moves.filter(m => m.primary && m.judged && m.tier <= RADAR_LANE.max_tier && moveInEnglish(m))
    .sort((a, b) => a.tier - b.tier || b.published_at.localeCompare(a.published_at))
    .slice(0, RADAR_LANE.max_items)
    .map(m => ({
      id: m.id, trend: RADAR_LANE.key, date: day(m.published_at) > date ? date : day(m.published_at), source: m.host,
      url: m.url, headline: m.title, dek: m.excerpt || m.title,
      why: `From ${m.host}'s own page, published ${day(m.published_at)}.`, coverage: 1,
    }))
}

/** The lane as the hub's snapshot carries it, or null when no move qualifies (then the edition has no lane that day). */
export function radarLane(moves: readonly RadarMove[], date: string) {
  const items = radarLaneItems(moves, date)
  return items.length ? { key: RADAR_LANE.key, label: RADAR_LANE.label, line: RADAR_LANE.line, moving: null, why: null, items } : null
}
