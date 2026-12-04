// The curation mix on the board's routes: GET and POST /api/board/mix, GET /api/board/mix/versions and POST
// /api/board/mix/preview, which Control Centre's Content, Settings reads and writes through its /api/board/:week
// forwarding, and the mix the week's view carries (contract 1.39.0).
//
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
// bucket shares, set by him and versioned, steers every stage. His words: "I'm always going to want to tweak this week
// over week and we need to find a better way of allowing that in a way that doesn't just undo last weeks edits".
//
//   GET  mix            the mix in force (his latest save, else the defaults, version 0) and the taxonomy his sliders
//                       draw: every bucket with its label and what it holds, every sector with its label.
//   POST mix            his save: a new dated version, never an edit (_curation.ts saveMix). His login only; a session on
//                       the operator key is refused 403 his_decision, as on the standards page.
//   GET  mix/versions   every version, newest first, ending with version 0, so going back is a new save of an old one.
//   POST mix/preview    what a mix would put on the Sunday board from the pool as it stands: the pool by bucket, the 12
//                       slots it would want and get, and the ideas that would fill them. Reads only; spends nothing.
//
// The rules live in _curation.ts (one classifier, one fill); this file only reads, shapes and answers. The blind judges
// never read it (apps/control-plane/scripts/check-judges.ts).

import type { SupabaseClient } from '@supabase/supabase-js'
import {
  BUCKET_IDS, CURATION, CURATION_REV, MixError, allocate, checkSectors, checkShares, classify, defaultMix, fill, readMix,
  tagOf, type CurationTag, type Mix,
} from '../_curationMix.js'
import { POOL_DAYS, readPool } from '../_weekSources.js'

/** How many hero options the Sunday board carries: four for each of Monday, Wednesday and Friday. */
export const PREVIEW_SLOTS = 12

const LABEL: Readonly<Record<string, string>> = Object.fromEntries(CURATION.buckets.map(b => [b.id, b.label]))
const YMD = /^\d{4}-\d{2}-\d{2}$/
const DAY = 86_400_000
const cut = (s: unknown, n: number) => {
  const t = typeof s === 'string' ? s.trim().replace(/\s+/g, ' ') : ''
  return t.length > n ? `${t.slice(0, n - 3).trimEnd()}...` : t
}

/** What his sliders draw: the buckets in order, each with its label and what it holds, and the sectors he may emphasise. */
export function taxonomy() {
  return {
    rev: CURATION_REV,
    from: CURATION.from,
    buckets: CURATION.buckets.map(b => ({ id: b.id, label: b.label, about: b.about })),
    sectors: CURATION.sectors.map(s => ({ id: s.id, label: s.label })),
  }
}

/** The venture a request names (?venture=, or the body's), publication when it names none. Only a venture with a
 *  selection stage has a mix (config/curation-mix.json ventures): anything else is refused, never filed under a guess. */
export function ventureOf(raw: unknown): string {
  const v = typeof raw === 'string' ? raw.trim() : Array.isArray(raw) && typeof raw[0] === 'string' ? raw[0].trim() : ''
  if (!v) return 'publication'
  if (!CURATION.ventures.includes(v)) throw new MixError(400, 'unknown_venture')
  return v
}

/** A content_ideas row's tag: the one it carries when its rev is current, else read again from its words (its title,
 *  else its idea, then its thesis). The same text the daily sweep tags it from (api/curation/sweep.ts). */
export function rowTag(row: Record<string, any>): CurationTag {
  return tagOf({ title: (row.title || row.idea || '') as string, summary: (row.thesis ?? null) as string | null, meta: row.meta })
}

/** An idea's bucket and sectors as the board shows them (contract 1.39.0): from its content_ideas row when the view has
 *  it, else from the tag the week's plan kept on the option when its rev is current, else read from the words shown. */
export function ideaCuration(input: { row?: Record<string, any> | null; kept?: unknown; title?: string | null; body?: string | null }):
  { bucket: string | null; bucket_label: string | null; sectors: string[] } {
  let tag: { bucket: string | null; sectors: string[] }
  const kept = input.kept && typeof input.kept === 'object' ? input.kept as Record<string, unknown> : null
  if (input.row) tag = rowTag(input.row)
  else if (kept && kept.rev === CURATION_REV && (kept.bucket === null || (typeof kept.bucket === 'string' && BUCKET_IDS.includes(kept.bucket)))) {
    tag = { bucket: kept.bucket as string | null, sectors: Array.isArray(kept.sectors) ? kept.sectors.filter((s): s is string => typeof s === 'string') : [] }
  } else tag = classify({ title: input.title ?? '', body: input.body ?? '' })
  return { bucket: tag.bucket, bucket_label: tag.bucket ? LABEL[tag.bucket] ?? null : null, sectors: [...tag.sectors] }
}

/** The Monday of the week the next Sunday board plans: the Monday after today (on a Monday, the one a week on). */
export function nextMonday(now: Date): string {
  const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()))
  const ahead = ((8 - d.getUTCDay()) % 7) || 7
  return new Date(d.getTime() + ahead * DAY).toISOString().slice(0, 10)
}
const isMonday = (v: unknown): v is string => typeof v === 'string' && YMD.test(v) && new Date(`${v}T12:00:00Z`).getUTCDay() === 1

/** What a mix would put on the Sunday board from the pool as it stands (POST /api/board/mix/preview). The pool is read
 *  the way the Sunday gather reads it (_weekSources.ts readPool); each idea is tagged (its kept tag when current); within
 *  a bucket the pool's own order decides, his ideas first, then the ladder score, then the newest; then the one fill
 *  gives each bucket its share of 12 slots. Reads only: nothing is written and no model is called. */
export async function previewMix(db: SupabaseClient, body: any, venture = 'publication', now = new Date()) {
  const shares = checkShares(body?.shares)
  const sectors = checkSectors(body?.sectors)
  const week = isMonday(body?.week_start) ? body.week_start : nextMonday(now)
  const current = await readMix(db, venture)
  let read: Awaited<ReturnType<typeof readPool>>
  try { read = await readPool(db as never, week) } catch { throw new MixError(503, 'pool_unavailable') }
  const since = Date.parse(read.since)
  const span = Math.max(1, Date.parse(`${week}T00:00:00Z`) - since)
  const byBucket: Record<string, number> = Object.fromEntries(BUCKET_IDS.map(id => [id, 0]))
  let untagged = 0
  const tagged = read.pool.map(({ row, candidate: c }) => {
    const tag = rowTag(row)
    if (tag.bucket) byBucket[tag.bucket]++
    else untagged++
    // The pool's own order as a number: his ideas above everything, then the ladder score (0 to 10, none below any),
    // then a thousandth for being newer, so the fill's order inside a bucket is the order the Sunday gather reads.
    const newer = Math.min(1, Math.max(0, (Date.parse(c.created_at) - since) / span))
    const score = (c.source_kind === 'his' ? 1000 : 0) + (c.score ?? -1) + newer / 1000
    return { id: c.id, bucket: tag.bucket, sectors: tag.sectors, score, title: cut(c.idea, 200) }
  })
  const f = fill(tagged, shares, PREVIEW_SLOTS, sectors)
  const byId = new Map(tagged.map(t => [t.id, t]))
  return {
    pool: { days: POOL_DAYS, week_start: week, n: tagged.length, untagged, by_bucket: byBucket },
    board: {
      slots: PREVIEW_SLOTS, want: f.want, got: f.got, short: f.short,
      ideas: f.ids.map(id => { const t = byId.get(id)!; return { id, title: t.title, bucket: t.bucket, sectors: t.sectors } }),
    },
    current: { version: current.version, shares: current.shares, want: allocate(current.shares, PREVIEW_SLOTS) },
  }
}

/** The mix a week's view carries (contract 1.39.0): the version stamped on the week's options (meta.week_option.
 *  curation_version, written by POST /api/week/options), the newest stamp when they differ, else the version in force.
 *  Null when the ledger or the options cannot be read, or a stamped version is no longer found: an unread mix is
 *  unknown, never the defaults. */
export interface ViewMix {
  version: number
  decided_by: 'Krish' | 'default'
  decided_at: string | null
  rev: string
  shares: Record<string, number>
  sectors: string[]
  note: string | null
  /** True when the week's options were made under this version; false when none carries a stamp and this is the
   *  version in force. */
  stamped: boolean
}

const viewOf = (m: Mix, stamped: boolean): ViewMix =>
  ({ version: m.version, decided_by: m.decided_by, decided_at: m.decided_at, rev: m.rev, shares: { ...m.shares }, sectors: [...m.sectors], note: m.note, stamped })

/** The newest stamp among a week's options, by when each option was written; undefined when none carries one. */
export function stampOf(options: unknown[]): number | undefined {
  let best: { v: number; at: string } | undefined
  for (const o of options) {
    if (!o || typeof o !== 'object') continue
    const v = (o as Record<string, unknown>).curation_version
    if (typeof v !== 'number' || !Number.isInteger(v) || v < 0) continue
    const at = String((o as Record<string, unknown>).at ?? '')
    if (!best || at > best.at || (at === best.at && v > best.v)) best = { v, at }
  }
  return best?.v
}

export async function readWeekMix(db: SupabaseClient, week: string, venture = 'publication'): Promise<ViewMix | null> {
  try {
    const opts = await db.from('content_ideas').select('id, week_option:meta->week_option').eq('meta->week_option->>week_start', week).limit(60)
    if (opts.error) return null
    const v = stampOf(((opts.data || []) as Array<{ week_option?: unknown }>).map(r => r.week_option))
    if (v === undefined) return viewOf(await readMix(db, venture), false)
    if (v === 0) return viewOf(defaultMix(venture), true)
    const r = await db.from('curation_mix_versions').select('id, venture, version, shares, sectors, note, based_on, rev, decided_at')
      .eq('venture', venture).eq('version', v).maybeSingle()
    if (r.error || !r.data) return null
    const row = r.data as Record<string, any>
    return viewOf({ id: row.id, venture: row.venture, version: row.version, shares: row.shares, sectors: row.sectors ?? [], note: row.note ?? null,
      based_on: row.based_on ?? null, rev: row.rev, decided_by: 'Krish', decided_at: row.decided_at }, true)
  } catch {
    return null
  }
}
