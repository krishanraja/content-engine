// Sunday's idea pool from every source, and the evidence of Krish's taste (GET /api/week/options?include=sources).
//
// Krish, 2026-10-21: Sunday's Ideas tab is gathered from every source and ranked by what he picked and marked
// before; "the judges stay blind". So this file only sorts and explains what is already in the engine. It never
// scores, calls a model or writes, and the judge ladder never reads it (scripts/check-judges.ts holds the panel
// blind). Learning queue-consolidation-and-fresh-sunday-ideas.
//
// Three pools, by where an idea came from:
//   his     what Krish put in himself: a 'manual' row (his words through Control Center's one door, source_ref
//           said:<part>; the database refuses any other manual row), or a topic he asked the engine to research
//           from Control Center ('requested_research' whose record says requested_by 'Krish'). Last 14 days,
//           the same window as the engine's, so none of his is dropped while the engine's from that day stays.
//   inspo   'inspiration_sweep' rows, last 14 days. Almost all of them are the Mindmake Gmail newsletter sweep (n8n's
//           Inspiration Sweep): 53 of the 54 such rows in the fortnight to 4 Dec 2026 were newsletters, one was the Drive
//           scan of his Content Inspo folder. So this pool is mostly newsletters, not his saved inspiration, and is
//           scored by the same curation mix as everything else (Ruling, Krish, 2026-12-04: one pipeline).
//   engine  every other source, still seeded or researching, last 14 days, with its ladder score.
// Never offered: buried, absorbed, dropped or library rows, anything scheduled or published, and queued ideas
// (they are the Queue tab, and "From your queue" on each day).
//
// The taste evidence is his own marks only: Story and Angle verdicts on the queue, his picks (scheduled pieces and
// week options he chose himself), A/B wins, and his Drops, his Reject on an ideas board among them (the ideas gate's
// idea_outcomes, since 11 November). A candidate within LIKED_COSINE of something he liked says so in `why_here`; one
// that close to a Drop carries `near_drop`. An idea whose latest answer is his Reject leaves the pool the moment he
// presses (`skipped.rejected`), never only at the next clean-up sweep (the ideas quality plan, item 1).

import { dropHints } from './inspiration/_markdown.js'
import { cosine, parseVec } from './_vectors.js'

export const LIKED_COSINE = 0.75
export const POOL_DAYS = 14
export type SourceKind = 'his' | 'inspo' | 'engine'
export type HisVia = 'said' | 'research'

const DAY = 86_400_000
const OFFERABLE = ['seeded', 'researching', 'drafting', 'review']
const ENGINE_STATES = ['seeded', 'researching']

export type Row = Record<string, any>

export interface Candidate {
  id: string
  idea: string
  thesis: string | null
  lane_slot: string | null
  source_type: string | null
  source_kind: SourceKind
  his_via: HisVia | null
  source_url: string | null
  created_at: string
  score: number | null
  why_here: string | null
  near: { id: string; kind: TasteKind; similarity: number } | null
  near_drop: { id: string; idea: string; similarity: number } | null
}

export type TasteKind = 'story' | 'angle' | 'pick' | 'ab_win' | 'drop'
export interface TasteItem { id: string; idea: string; kind: TasteKind; angle: string | null; reason: string | null; at: string | null; vec: number[] | null }

/** The two windows, from the Monday of the week being planned. */
export function windows(weekStart: string) {
  const monday = Date.parse(`${weekStart}T00:00:00Z`)
  // Fourteen days back from the Sunday the week is planned on, for every source: an idea he said eight days ago is
  // never dropped while engine research from the same day stays.
  const since = new Date(monday - (POOL_DAYS + 1) * DAY).toISOString()
  return { his_since: since, pool_since: since }
}

/** Where an idea came from, or null when the record cannot say. `his` only when the record shows Krish put it there. */
export function sourceKind(row: Row): { kind: SourceKind; via: HisVia | null } {
  const type = String(row.source_type || '')
  // His words carry a said:<part> ref (the database refuses a manual row without one), so the ref is the mark.
  if (/^said:/.test(String(row.source_ref || ''))) return { kind: 'his', via: 'said' }
  if (type === 'requested_research' && row.meta?.requested_by === 'Krish') return { kind: 'his', via: 'research' }
  if (type === 'inspiration_sweep') return { kind: 'inspo', via: null }
  return { kind: 'engine', via: null }
}

const ladderScore = (r: Row): number | null => {
  const s = r.meta?.ladder?.final?.score ?? r.meta?.ladder?.score
  return typeof s === 'number' && Number.isFinite(s) ? s : null
}

/** Why a row is never offered, or null when it may be. */
export function excluded(row: Row): string | null {
  if (row.buried_at) return 'buried'
  if (row.library_at) return 'library'
  if (row.queued_at) return 'queued'
  if (row.scheduled_for) return 'scheduled'
  if (row.published_at || row.state === 'published') return 'published'
  if (!OFFERABLE.includes(String(row.state))) return String(row.state || 'no state')
  if (String(row.source_ref).startsWith('observatory:open:') && !('observatory_brief' in dropHints(row))) return 'held_research'
  return null
}

/** His marks, as evidence. Each comes from his own tap or words (meta.queue.triage decided_by Krish, a week option
 *  he wrote himself, a piece scheduled for a day, an A/B win he tapped). Never inferred. */
export function tasteOf(rows: Row[]): TasteItem[] {
  const out: TasteItem[] = []
  const seen = new Set<string>()
  const add = (r: Row, kind: TasteKind, extra: Partial<TasteItem> = {}) => {
    const key = `${kind}:${r.id}`
    if (seen.has(key)) return
    seen.add(key)
    out.push({ id: String(r.id), idea: String(r.idea || ''), kind, angle: null, reason: null, at: null, vec: parseVec(r), ...extra })
  }
  for (const r of rows) {
    const q = r.meta?.queue || {}
    const t = q.triage
    if (t && t.decided_by === 'Krish' && ['story', 'angle', 'drop'].includes(t.verdict)) {
      add(r, t.verdict, { angle: t.angle || null, reason: t.reason || null, at: t.at || null })
    }
    if (Array.isArray(q.beat) && q.beat.length) add(r, 'ab_win', { at: q.beat[q.beat.length - 1]?.at || null })
    const option = r.meta?.week_option
    if (r.scheduled_for && r.state !== 'dropped') add(r, 'pick', { at: String(r.scheduled_for) })
    else if (option && option.by === 'Krish' && option.rank === 1) add(r, 'pick', { at: option.at || null })
  }
  return out
}

/** His Reject on an ideas board, as a Drop: the rejected row with his reason, so a near copy is flagged (near_drop). A
 *  row he already dropped in the queue is not counted twice. */
export function rejectedTaste(rows: Row[], refused: Map<string, { said: string | null; at: string | null }>): TasteItem[] {
  return rows.filter(r => refused.has(String(r.id).toLowerCase()) && r.meta?.queue?.triage?.verdict !== 'drop').map(r => {
    const no = refused.get(String(r.id).toLowerCase())!
    return { id: String(r.id), idea: String(r.idea || ''), kind: 'drop' as const, angle: null, reason: no.said, at: no.at, vec: parseVec(r) }
  })
}

function describe(t: TasteItem): string {
  const idea = t.idea.length > 90 ? `${t.idea.slice(0, 87)}...` : t.idea
  if (t.kind === 'story') return `close to your Story mark on "${idea}"`
  if (t.kind === 'angle') return `close to your Angle mark on "${idea}"${t.angle ? ` (your angle: ${t.angle})` : ''}`
  if (t.kind === 'ab_win') return `close to "${idea}", which won your A/B`
  return `close to "${idea}", which you picked${t.at ? ` for ${String(t.at).slice(0, 10)}` : ''}`
}

/** The nearest thing he liked, and the nearest thing he dropped, each at LIKED_COSINE or closer. */
export function nearest(vec: number[] | null, taste: TasteItem[], selfId?: string) {
  let liked: { item: TasteItem; similarity: number } | null = null
  let dropped: { item: TasteItem; similarity: number } | null = null
  if (!vec) return { liked, dropped }
  for (const t of taste) {
    if (!t.vec || t.id === selfId) continue
    const s = cosine(vec, t.vec)
    if (s < LIKED_COSINE) continue
    if (t.kind === 'drop') { if (!dropped || s > dropped.similarity) dropped = { item: t, similarity: s } }
    else if (!liked || s > liked.similarity) liked = { item: t, similarity: s }
  }
  return { liked, dropped }
}

const round = (n: number) => Math.round(n * 1000) / 1000

/** One candidate, with the evidence beside it. */
export function candidate(row: Row, taste: TasteItem[]): Candidate {
  const { kind, via } = sourceKind(row)
  const { liked, dropped } = nearest(parseVec(row), taste, String(row.id))
  return {
    id: String(row.id), idea: String(row.idea || ''), thesis: row.thesis || null, lane_slot: row.lane_slot || null,
    source_type: row.source_type || null, source_kind: kind, his_via: via, source_url: row.source_url || null,
    created_at: String(row.created_at || ''), score: ladderScore(row),
    ...dropHints(row),
    why_here: liked ? describe(liked.item) : null,
    near: liked ? { id: liked.item.id, kind: liked.item.kind, similarity: round(liked.similarity) } : null,
    near_drop: dropped ? { id: dropped.item.id, idea: dropped.item.idea, similarity: round(dropped.similarity) } : null,
  }
}

/** His ideas first, then candidates near something he liked (closest first), then the ladder score, then newest. */
export function rank(a: Candidate, b: Candidate): number {
  const tier = (c: Candidate) => (c.source_kind === 'his' ? 0 : c.near ? 1 : 2)
  return tier(a) - tier(b)
    || (b.near?.similarity ?? 0) - (a.near?.similarity ?? 0)
    || (b.score ?? -1) - (a.score ?? -1)
    || b.created_at.localeCompare(a.created_at)
}

/** Whether a row belongs in its pool's window and state. */
export function inWindow(row: Row, kind: SourceKind, win: ReturnType<typeof windows>): boolean {
  const at = String(row.created_at || '')
  if (kind === 'his') return at >= win.his_since
  if (kind === 'engine' && !ENGINE_STATES.includes(String(row.state))) return false
  return at >= win.pool_since
}

export interface Relayed { id: string; title: string; detail: string | null; created_at: string | null }

/**
 * The sources block. rows: candidate content_ideas rows (any source, the route reads the last 15 days);
 * tasteRows: rows that may carry his marks; relayed: open board items holding his words relayed by a session
 * (`krish-ideas-*`) or filed by Control Center (`said-*`), which have no idea row yet.
 */
export function buildSources(input: { weekStart: string; series: string[]; rows: Row[]; tasteRows: Row[]; relayed?: Row[];
  rejected?: Array<{ id: string; said: string | null; at: string | null }>; rejectedRows?: Row[] }) {
  const win = windows(input.weekStart)
  const refused = new Map((input.rejected || []).filter(r => r.id).map(r => [String(r.id).toLowerCase(), r]))
  const taste = [...tasteOf(input.tasteRows), ...rejectedTaste(input.rejectedRows || [], refused)]
  const skipped: Record<string, number> = {}
  const pool: Candidate[] = []
  for (const row of input.rows) {
    const why = refused.has(String(row.id).toLowerCase()) ? 'rejected' : excluded(row)
    if (why) { skipped[why] = (skipped[why] || 0) + 1; continue }
    const { kind } = sourceKind(row)
    if (!inWindow(row, kind, win)) continue
    pool.push(candidate(row, taste))
  }
  pool.sort(rank)
  const counts = { his: 0, inspo: 0, engine: 0 }
  for (const c of pool) counts[c.source_kind]++
  const relayed: Relayed[] = (input.relayed || []).map(r => ({
    id: String(r.id), title: String(r.title || ''), detail: r.detail ? String(r.detail) : null, created_at: r.created_at || null,
  }))
  // 'cues' is added by the route when his feedback cues are missing (_feedbackCues.ts).
  const empty: Array<{ source: SourceKind | 'cues'; why: string }> = []
  if (!counts.his) empty.push({ source: 'his', why: relayed.length
    ? `no idea rows from Krish since ${win.his_since.slice(0, 10)}; ${relayed.length} relayed board item(s) hold his words (his_relayed)`
    : `nothing from Krish since ${win.his_since.slice(0, 10)}: no idea through Control Center's one door, no topic he asked to research, no relayed board item` })
  if (!counts.inspo) empty.push({ source: 'inspo', why: `neither the Gmail newsletter sweep nor the Drive scan wrote anything new since ${win.pool_since.slice(0, 10)}; read the Content Inspo folder (Ventures > Inspiration) through the Drive connector` })
  if (!counts.engine) empty.push({ source: 'engine', why: `no seeded or researching engine idea since ${win.pool_since.slice(0, 10)}` })
  const strip = (t: TasteItem) => ({ id: t.id, idea: t.idea, angle: t.angle, reason: t.reason, at: t.at })
  return {
    week_start: input.weekStart,
    windows: win,
    counts,
    empty,
    skipped,
    series: input.series.map(slug => ({ slug, pool: pool.filter(c => c.lane_slot === slug) })),
    unassigned: pool.filter(c => !c.lane_slot || !input.series.includes(c.lane_slot)),
    his_relayed: relayed,
    taste: {
      liked: taste.filter(t => t.kind === 'story' || t.kind === 'angle').map(t => ({ ...strip(t), verdict: t.kind })),
      picks: taste.filter(t => t.kind === 'pick').map(strip),
      ab_wins: taste.filter(t => t.kind === 'ab_win').map(strip),
      drops: taste.filter(t => t.kind === 'drop').map(strip),
    },
  }
}


// ── The pool as the curation preview reads it ─────────────────────────────

/** The columns the pool reader reads: what buildSources needs, without the embedding (the preview never ranks by
 *  nearness to his taste, which needs every row's vector), plus the title the classifier reads first. */
export const POOL_COLS = 'id,idea,title,thesis,state,lane_slot,source_type,source_url,source_ref,source_snippet,origin,created_at,scheduled_for,published_at,buried_at,library_at,queued_at,meta'

export interface PoolRow { row: Row; candidate: Candidate }

/** The Sunday pool for a week, read the way the Sunday gather reads it (GET /api/week/options?include=sources): every
 *  content_ideas row from the last fifteen days that buildSources would offer, his Reject on an ideas board in the eight
 *  weeks before taking an idea out the moment he pressed it, each with its candidate in the pool's own order (his
 *  first, then the ladder score, then newest). Read-only; one failed read throws, never an empty pool. The nearness to
 *  his taste that buildSources also ranks by is left out: it needs every row's vector, and the preview only asks how a
 *  mix would fill the board from the pool as it stands. */
export async function readPool(db: { from: (table: string) => any }, weekStart: string): Promise<{ week_start: string; since: string; pool: PoolRow[] }> {
  const win = windows(weekStart)
  const outcomesSince = new Date(Date.parse(`${weekStart}T00:00:00Z`) - 56 * DAY).toISOString().slice(0, 10)
  const [rows, outcomes] = await Promise.all([
    db.from('content_ideas').select(POOL_COLS).gte('created_at', win.pool_since).order('created_at', { ascending: false }).limit(600),
    db.from('idea_outcomes').select('week,doc,idea_id,outcome,decided_at,id').gte('week', outcomesSince).lt('week', weekStart)
      .order('decided_at', { ascending: false }).order('id', { ascending: false }).limit(2000),
  ])
  if (rows.error) throw new Error(`pool: ${String(rows.error.message || 'unreadable')}`)
  // His latest answer on each idea of each board, as readOutcomes takes it (api/week/options.ts): only a Reject leaves.
  const refused = new Set<string>()
  if (!outcomes.error) {
    const seen = new Set<string>()
    for (const r of (outcomes.data || []) as Row[]) {
      const key = `${String(r.week).slice(0, 10)}/${r.doc}`
      if (seen.has(key)) continue
      seen.add(key)
      if (r.outcome === 'rejected' && r.idea_id) refused.add(String(r.idea_id).toLowerCase())
    }
  }
  return { week_start: weekStart, since: win.pool_since, pool: poolOf((rows.data || []) as Row[], weekStart, refused) }
}

/** The rows buildSources would offer, each with its candidate, in the pool's order. Pure. */
export function poolOf(rows: Row[], weekStart: string, refused: ReadonlySet<string> = new Set()): PoolRow[] {
  const win = windows(weekStart)
  const out: PoolRow[] = []
  for (const row of rows) {
    if (refused.has(String(row.id).toLowerCase()) || excluded(row)) continue
    if (!inWindow(row, sourceKind(row).kind, win)) continue
    out.push({ row, candidate: candidate(row, []) })
  }
  return out.sort((a, b) => rank(a.candidate, b.candidate))
}
