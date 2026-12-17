// _curationMix: the one classifier and the curation mix.
//
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
// of bucket shares, set by him and versioned, steers every stage. His words: "every single adjustment to the curation
// pipeline comes at the cost of a previous adjustment - how can we move to a world where we can perhaps better
// control this?"
//
// Three things live here and nowhere else in TypeScript:
//   classify   tags an idea once with one bucket and its sectors, by fixed rules over config/curation-mix.json, never a
//              model. scripts/post-pack/curation.py is its Python twin; tests/fixtures/curation/classify.json holds
//              both to the same answers.
//   the mix    Krish's bucket shares: the latest row of curation_mix_versions for the venture, else the defaults in
//              config/curation-mix.json (version 0). Saving appends a version; nothing is ever rewritten.
//   fill       turns shares into slots (largest remainder) and fills them from ranked candidates, a short bucket
//              giving its slots to the next by share. Python's fill is the same rule.
//
// The blind judges never read this module or the mix (apps/control-plane/scripts/check-judges.ts): the mix decides
// how many of each kind of idea reach the board, the judges decide which are good.

import type { SupabaseClient } from '@supabase/supabase-js'
import taxonomy from '../../../config/curation-mix.json' with { type: 'json' }

export interface Bucket { id: string; label: string; about: string; cues: readonly string[]; decisive?: readonly string[] }
export interface Sector { id: string; label: string; keywords: readonly string[] }

export const CURATION = taxonomy as unknown as {
  rev: string
  from: string
  ventures: readonly string[]
  title_weight: number
  buckets: readonly Bucket[]
  sectors: readonly Sector[]
  defaults: Record<string, { shares: Record<string, number>; sectors: readonly string[]; note: string }>
  selection: { sector_bonus: number; tolerance_slots: number }
  radar_kinds: Record<string, string | null>
}

export const BUCKET_IDS: readonly string[] = CURATION.buckets.map(b => b.id)
export const SECTOR_IDS: readonly string[] = CURATION.sectors.map(s => s.id)
export const CURATION_REV = CURATION.rev

// ── The classifier ────────────────────────────────────────────────────────

/** One keyword as a regex alternative, the same rule as _beat.ts and idea_checks.keyword_pattern: case-blind, whole
 *  word, a trailing * matches any ending, a space or hyphen between words matches either. */
function keywordSource(keyword: string): string {
  const stem = keyword.trim().toLowerCase()
  const prefix = stem.endsWith('*')
  const words = (prefix ? stem.slice(0, -1) : stem)
    .split(/[\s-]+/)
    .filter(Boolean)
    .map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  return words.length ? words.join('[\\s-]+') + (prefix ? '\\w*' : '') : ''
}

function cueRegexes(words: readonly string[]): RegExp[] {
  return words.map(keywordSource).filter(Boolean).map(src => new RegExp(`(?<![\\w])(?:${src})(?![\\w])`, 'i'))
}

const BUCKET_CUES: ReadonlyArray<{ id: string; res: RegExp[]; decisive: RegExp[] }> = CURATION.buckets.map(b => ({ id: b.id, res: cueRegexes(b.cues), decisive: cueRegexes(b.decisive ?? []) }))
const SECTOR_CUES: ReadonlyArray<{ id: string; res: RegExp[] }> = CURATION.sectors.map(s => ({ id: s.id, res: cueRegexes(s.keywords) }))

/** How many distinct cues of a row appear in the text. */
function hits(res: readonly RegExp[], text: string): number {
  if (!text) return 0
  let n = 0
  for (const re of res) if (re.test(text)) n++
  return n
}

export interface CurationTag {
  bucket: string | null
  sectors: string[]
  rev: string
  by: 'rules' | 'none'
  scores: Record<string, number>
}

/** Tag an idea: a bucket whose decisive cue is in the title settles it (most decisive hits, ties to the earlier
 *  bucket); else the bucket whose cues it carries most (title hits count title_weight times, ties to the earlier
 *  bucket). And every sector it names. No cue at all is bucket null, by 'none': the preview counts those apart and
 *  the fill never gives them a bucket's slot. */
export function classify(input: { title?: string | null; body?: string | null } | string): CurationTag {
  const title = typeof input === 'string' ? input : String(input.title ?? '')
  const body = typeof input === 'string' ? '' : String(input.body ?? '')
  const weight = CURATION.title_weight
  const scores: Record<string, number> = {}
  let best: string | null = null
  let top = 0
  for (const b of BUCKET_CUES) {
    const s = hits(b.res, title) * weight + hits(b.res, body)
    scores[b.id] = s
    if (s > top) { top = s; best = b.id }
  }
  let settled: string | null = null
  let most = 0
  for (const b of BUCKET_CUES) {
    const d = hits(b.decisive, title)
    if (d > most) { most = d; settled = b.id }
  }
  if (settled) best = settled
  const both = `${title}\n${body}`
  const sectors = SECTOR_CUES.filter(s => hits(s.res, both) > 0).map(s => s.id)
  return { bucket: best, sectors, rev: CURATION_REV, by: best ? 'rules' : 'none', scores }
}

/** A big tech move's tag (the AI observatory's radar, collector ai-observatory/radar): read from what it says like any
 *  story, and only when its words carry no cue at all, the bucket its radar kind names (config/curation-mix.json
 *  radar_kinds), so the sliders steer moves as they steer every story (Ruling, Krish, 2026-12-17). The twin of
 *  scripts/post-pack/curation.py move_tag, held to the same answers by tests/fixtures/curation/classify.json. */
export function moveTag(move: { kind?: string | null; title?: string | null; body?: string | null }): CurationTag {
  const tag = classify({ title: move.title, body: move.body })
  if (tag.bucket) return tag
  const kinds = CURATION.radar_kinds ?? {}
  const kind = typeof move.kind === 'string' && Object.hasOwn(kinds, move.kind) && !move.kind.startsWith('_') ? kinds[move.kind] : null
  return kind && BUCKET_IDS.includes(kind) ? { ...tag, bucket: kind, by: 'rules' } : tag
}

/** The tag kept on a content_ideas row, in meta.curation (written with a jsonb merge, never a whole-meta write). */
export function metaTag(tag: CurationTag, at: Date = new Date()) {
  return { bucket: tag.bucket, sectors: tag.sectors, rev: tag.rev, by: tag.by, classified_at: at.toISOString() }
}

/** The text of a content_ideas row the classifier reads: its title, then its summary or hook. */
export function ideaText(row: { title?: string | null; summary?: string | null; hook?: string | null; meta?: unknown }) {
  const meta = (row.meta && typeof row.meta === 'object' ? row.meta : {}) as Record<string, unknown>
  const body = [row.summary, row.hook, typeof meta.summary === 'string' ? meta.summary : null].filter(Boolean).join('\n')
  return { title: row.title ?? '', body }
}

/** A row's tag: the one it carries when its rev is current, else read again. */
export function tagOf(row: { title?: string | null; summary?: string | null; hook?: string | null; meta?: unknown }): CurationTag {
  const meta = (row.meta && typeof row.meta === 'object' ? row.meta : {}) as Record<string, any>
  const kept = meta.curation
  if (kept && kept.rev === CURATION_REV && (kept.bucket === null || BUCKET_IDS.includes(kept.bucket))) {
    return { bucket: kept.bucket, sectors: Array.isArray(kept.sectors) ? kept.sectors : [], rev: kept.rev, by: kept.by === 'none' ? 'none' : 'rules', scores: {} }
  }
  return classify(ideaText(row))
}

// ── The mix ───────────────────────────────────────────────────────────────

export interface Mix {
  id: string | null
  venture: string
  version: number
  shares: Record<string, number>
  sectors: string[]
  note: string | null
  based_on: number | null
  rev: string
  decided_by: 'Krish' | 'default'
  decided_at: string | null
}

export class MixError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

export function defaultMix(venture = 'publication'): Mix {
  const d = CURATION.defaults[venture] ?? CURATION.defaults.publication
  return { id: null, venture, version: 0, shares: { ...d.shares }, sectors: [...d.sectors], note: d.note, based_on: null, rev: CURATION_REV, decided_by: 'default', decided_at: null }
}

/** Shares checked as the database checks them: every bucket present, whole numbers 0 to 100, summing to 100. */
export function checkShares(raw: unknown): Record<string, number> {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw new MixError(400, 'shares_must_total_100')
  const shares: Record<string, number> = {}
  const keys = Object.keys(raw as object)
  for (const k of keys) if (!BUCKET_IDS.includes(k)) throw new MixError(400, 'unknown_bucket')
  let total = 0
  for (const id of BUCKET_IDS) {
    const v = (raw as Record<string, unknown>)[id]
    if (typeof v !== 'number' || !Number.isInteger(v) || v < 0 || v > 100) throw new MixError(400, 'shares_must_total_100')
    shares[id] = v
    total += v
  }
  if (total !== 100) throw new MixError(400, 'shares_must_total_100')
  return shares
}

export function checkSectors(raw: unknown): string[] {
  if (raw == null) return []
  if (!Array.isArray(raw)) throw new MixError(400, 'unknown_sector')
  const out: string[] = []
  for (const s of raw) {
    if (typeof s !== 'string' || !SECTOR_IDS.includes(s)) throw new MixError(400, 'unknown_sector')
    if (!out.includes(s)) out.push(s)
  }
  return SECTOR_IDS.filter(id => out.includes(id))
}

function toMix(row: any): Mix {
  return {
    id: row.id, venture: row.venture, version: row.version, shares: row.shares, sectors: row.sectors ?? [],
    note: row.note ?? null, based_on: row.based_on ?? null, rev: row.rev, decided_by: 'Krish', decided_at: row.decided_at,
  }
}

/** The mix in force for a venture: his latest save, else the defaults (version 0). A failed read throws: an unread
 *  mix is unknown, never the defaults. */
export async function readMix(db: SupabaseClient, venture = 'publication'): Promise<Mix> {
  const r = await db.from('curation_mix_versions')
    .select('id, venture, version, shares, sectors, note, based_on, rev, decided_at')
    .eq('venture', venture).order('decided_at', { ascending: false }).order('version', { ascending: false }).limit(1)
  if (r.error) throw new MixError(503, 'mix_unavailable')
  return r.data && r.data[0] ? toMix(r.data[0]) : defaultMix(venture)
}

export async function readVersions(db: SupabaseClient, venture = 'publication', limit = 1000): Promise<Mix[]> {
  const r = await db.from('curation_mix_versions')
    .select('id, venture, version, shares, sectors, note, based_on, rev, decided_at')
    .eq('venture', venture).order('version', { ascending: false }).limit(limit)
  if (r.error) throw new MixError(503, 'mix_unavailable')
  return [...(r.data ?? []).map(toMix), defaultMix(venture)]
}

/** Save a new version. base_version is the version he was looking at: a save over an older one is refused 409 so a
 *  second tab never silently undoes his last edit. Only Krish saves (the caller checks his session). */
export async function saveMix(db: SupabaseClient, body: any, venture = 'publication'): Promise<Mix> {
  if (!CURATION.ventures.includes(venture)) throw new MixError(400, 'unknown_venture')
  const shares = checkShares(body?.shares)
  const sectors = checkSectors(body?.sectors)
  const note = typeof body?.note === 'string' ? body.note.replace(/[–—]/g, ',').trim().slice(0, 2000) || null : null
  const current = await readMix(db, venture)
  if (typeof body?.base_version !== 'number' || body.base_version !== current.version) throw new MixError(409, 'stale_version')
  const row = {
    venture, version: current.version + 1, shares, sectors, note,
    based_on: typeof body?.based_on === 'number' ? body.based_on : current.version,
    rev: CURATION_REV, decided_by: 'Krish', source: 'control-centre settings',
  }
  const r = await db.from('curation_mix_versions').insert(row).select('id, venture, version, shares, sectors, note, based_on, rev, decided_at').single()
  if (r.error) {
    if ((r.error as any).code === '23505') throw new MixError(409, 'stale_version')
    throw new MixError(503, 'mix_unavailable')
  }
  return toMix(r.data)
}

// ── The fill ──────────────────────────────────────────────────────────────

/** Whole slots per bucket for n slots, by largest remainder: ties to the larger share, then the bucket's order. */
export function allocate(shares: Record<string, number>, n: number): Record<string, number> {
  const out: Record<string, number> = {}
  const total = BUCKET_IDS.reduce((a, id) => a + Math.max(0, shares[id] ?? 0), 0)
  if (n <= 0 || total <= 0) { for (const id of BUCKET_IDS) out[id] = 0; return out }
  const rows = BUCKET_IDS.map((id, i) => {
    const exact = (Math.max(0, shares[id] ?? 0) * n) / total
    return { id, i, share: shares[id] ?? 0, floor: Math.floor(exact), rem: exact - Math.floor(exact) }
  })
  let left = n - rows.reduce((a, r) => a + r.floor, 0)
  for (const r of rows) out[r.id] = r.floor
  const order = [...rows].filter(r => r.share > 0).sort((a, b) => b.rem - a.rem || b.share - a.share || a.i - b.i)
  for (let k = 0; left > 0 && order.length; k = (k + 1) % order.length, left--) out[order[k].id]++
  return out
}

export interface Candidate { id: string; bucket: string | null; sectors?: readonly string[]; score: number }

/** Fill n slots from candidates by the shares. Within a bucket the best score first, an emphasised sector adding
 *  sector_bonus; a bucket short of candidates gives its slots to the next bucket by share that has some left. A
 *  candidate with no bucket, or in a bucket at 0, never fills a slot. Returns the chosen ids in board order (bucket by
 *  share, then rank) and what each bucket was given and got. */
export function fill(candidates: readonly Candidate[], shares: Record<string, number>, n: number, sectors: readonly string[] = []) {
  const want = allocate(shares, n)
  const bonus = CURATION.selection.sector_bonus
  const rank = (c: Candidate) => c.score + ((c.sectors ?? []).some(s => sectors.includes(s)) ? bonus : 0)
  const pools: Record<string, Candidate[]> = {}
  for (const id of BUCKET_IDS) pools[id] = []
  for (const c of candidates) if (c.bucket && (shares[c.bucket] ?? 0) > 0 && pools[c.bucket]) pools[c.bucket].push(c)
  for (const id of BUCKET_IDS) pools[id].sort((a, b) => rank(b) - rank(a) || a.id.localeCompare(b.id))
  const byShare = BUCKET_IDS.map((id, i) => ({ id, i, s: shares[id] ?? 0 })).filter(r => r.s > 0).sort((a, b) => b.s - a.s || a.i - b.i).map(r => r.id)
  const got: Record<string, number> = {}
  const chosen: Record<string, Candidate[]> = {}
  for (const id of BUCKET_IDS) { got[id] = 0; chosen[id] = [] }
  let spare = 0
  for (const id of byShare) {
    const take = Math.min(want[id], pools[id].length)
    chosen[id].push(...pools[id].slice(0, take))
    got[id] = take
    spare += want[id] - take
  }
  while (spare > 0) {
    const next = byShare.find(id => pools[id].length > got[id])
    if (!next) break
    chosen[next].push(pools[next][got[next]])
    got[next]++
    spare--
  }
  const ids = byShare.flatMap(id => chosen[id].map(c => c.id))
  return { ids, want, got, short: n - ids.length }
}

/** How far a set of tagged items sits from the shares: per bucket, the slots it should have and has. Off when any
 *  bucket is more than tolerance_slots away. */
export function mixGap(buckets: readonly (string | null)[], shares: Record<string, number>) {
  const n = buckets.length
  const want = allocate(shares, n)
  const have: Record<string, number> = {}
  for (const id of BUCKET_IDS) have[id] = 0
  let untagged = 0
  for (const b of buckets) if (b && b in have) have[b]++; else untagged++
  const tol = CURATION.selection.tolerance_slots
  const off = BUCKET_IDS.filter(id => Math.abs(have[id] - want[id]) > tol)
  return { n, want, have, untagged, off }
}
