import type { VercelRequest, VercelResponse } from '@vercel/node'
import type { SupabaseClient } from '@supabase/supabase-js'
import { guardEngine } from '../_auth.js'

// The repeat gate's two routes (scripts/repeat_gate.py; config/repeat-checks.json), on the engine operator's key only.
//
//   GET  /api/repeat-gate?venture=publication  the latest whole week of taste-engine's taste_repeat_checks for a venture
//                                               (the corrections Krish gave twice or more), and the last four whole
//                                               weeks' slugs with their counts
//   POST /api/repeat-gate  { runs: [...] }       one repeat_gate_runs row per asset and correction a gate run checked
//
// taste-engine writes taste_repeat_checks; this repository only reads it and writes repeat_gate_runs. Both tables are
// service role only (supabase/migrations/20270101090400_repeat_checks.sql). Nothing here carries Krish's words: a row
// holds a slug, its count, the standards it links to and their how-to-check.
//
// Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction
// traced to his own words; everything else is flagged, never stopped.

export type RepeatRow = {
  venture: string, slug: string, week_start: string, evidence_count: number, standard_ids: string[],
  linked_by: 'evidence' | 'layer' | 'none', how_to_check: string | null, computed_at?: string,
}
export type GateRun = {
  venture: string, piece: string | null, format: string, asset_sha256: string, slug: string,
  mode: 'deterministic' | 'judge' | 'flag', verdict: 'pass' | 'fail' | 'pending' | 'flagged', blocked: boolean, detail: string | null,
}

const DAY = 86_400_000
const SLUG = /^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$/
const VENTURE = /^[a-z][a-z0-9_-]{0,40}$/
const SHA = /^[0-9a-f]{64}$/
const MODES = new Set(['deterministic', 'judge', 'flag'])
const VERDICTS = new Set(['pass', 'fail', 'pending', 'flagged'])
export const MAX_RUNS = 200
const HISTORY_WEEKS = 4

const iso = (ms: number) => new Date(ms).toISOString().slice(0, 10)

/** The latest week_start whose week has ended by `today` (week_start + 7 days <= today), or null. */
export function latestWholeWeek(rows: Pick<RepeatRow, 'week_start'>[], today: string): string | null {
  const end = Date.parse(today + 'T00:00:00Z')
  const whole = [...new Set(rows.map(r => r.week_start))].filter(w => Date.parse(w + 'T00:00:00Z') + 7 * DAY <= end).sort()
  return whole.length ? whole[whole.length - 1] : null
}

/** The latest whole week's rows, and each slug of the last four whole weeks with its count in each. */
export function repeatView(rows: RepeatRow[], today: string) {
  const week = latestWholeWeek(rows, today)
  if (!week) return { week_start: null, rows: [] as RepeatRow[], history: [] as { slug: string, weeks: number, counts: { week_start: string, evidence_count: number }[] }[] }
  const latest = rows.filter(r => r.week_start === week).sort((a, b) => b.evidence_count - a.evidence_count || a.slug.localeCompare(b.slug))
  const first = iso(Date.parse(week + 'T00:00:00Z') - (HISTORY_WEEKS - 1) * 7 * DAY)
  const bySlug = new Map<string, { week_start: string, evidence_count: number }[]>()
  for (const r of rows) {
    if (r.week_start < first || r.week_start > week) continue
    bySlug.set(r.slug, [...(bySlug.get(r.slug) ?? []), { week_start: r.week_start, evidence_count: r.evidence_count }])
  }
  const history = [...bySlug].map(([slug, counts]) => ({ slug, weeks: counts.length, counts: counts.sort((a, b) => a.week_start.localeCompare(b.week_start)) }))
    .sort((a, b) => b.weeks - a.weeks || a.slug.localeCompare(b.slug))
  return { week_start: week, rows: latest.map(r => ({ ...r, standard_ids: r.standard_ids ?? [] })), history }
}

/** The runs a POST may write, or the reason it may not. Every field is checked; nothing else is stored. */
export function validRuns(body: unknown): { runs: GateRun[] } | { error: string } {
  const list = (body as { runs?: unknown } | null)?.runs
  if (!Array.isArray(list) || list.length === 0) return { error: 'runs_missing' }
  if (list.length > MAX_RUNS) return { error: 'too_many_runs' }
  const runs: GateRun[] = []
  for (const r of list as Record<string, unknown>[]) {
    if (!r || typeof r !== 'object') return { error: 'run_invalid' }
    const piece = r.piece == null ? null : String(r.piece)
    const detail = r.detail == null ? null : String(r.detail).slice(0, 2000)
    if (typeof r.venture !== 'string' || !VENTURE.test(r.venture)) return { error: 'venture_invalid' }
    if (typeof r.format !== 'string' || !/^[a-z_]{2,40}$/.test(r.format)) return { error: 'format_invalid' }
    if (typeof r.asset_sha256 !== 'string' || !SHA.test(r.asset_sha256)) return { error: 'asset_sha256_invalid' }
    if (typeof r.slug !== 'string' || !SLUG.test(r.slug)) return { error: 'slug_invalid' }
    if (typeof r.mode !== 'string' || !MODES.has(r.mode)) return { error: 'mode_invalid' }
    if (typeof r.verdict !== 'string' || !VERDICTS.has(r.verdict)) return { error: 'verdict_invalid' }
    if (typeof r.blocked !== 'boolean') return { error: 'blocked_invalid' }
    if (r.blocked && r.verdict !== 'fail') return { error: 'blocked_without_fail' }
    if (piece !== null && piece.length > 200) return { error: 'piece_invalid' }
    runs.push({ venture: r.venture, piece, format: r.format, asset_sha256: r.asset_sha256, slug: r.slug,
      mode: r.mode as GateRun['mode'], verdict: r.verdict as GateRun['verdict'], blocked: r.blocked, detail })
  }
  return { runs }
}

export function createRepeatGateHandler(getDb: () => Promise<SupabaseClient>, now: () => Date = () => new Date()) {
  return async function handler(req: VercelRequest, res: VercelResponse) {
    if (guardEngine(req, res, ['GET', 'POST'])) return
    if (req.method === 'GET') {
      const venture = String((req.query?.venture as string | undefined) ?? '')
      if (!VENTURE.test(venture)) return res.status(400).json({ ok: false, error: 'venture_invalid' })
      const today = iso(now().getTime())
      const since = iso(Date.parse(today + 'T00:00:00Z') - (HISTORY_WEEKS + 2) * 7 * DAY)
      try {
        const db = await getDb()
        const { data, error } = await db.from('taste_repeat_checks')
          .select('venture, slug, week_start, evidence_count, standard_ids, linked_by, how_to_check, computed_at')
          .eq('venture', venture).gte('week_start', since).order('week_start', { ascending: false }).limit(2000)
        if (error) return res.status(503).json({ ok: false, error: 'repeat_checks_unreadable' })
        return res.status(200).json({ ok: true, venture, today, ...repeatView((data ?? []) as RepeatRow[], today) })
      } catch { return res.status(503).json({ ok: false, error: 'repeat_checks_unreadable' }) }
    }
    const parsed = validRuns(req.body)
    if ('error' in parsed) return res.status(400).json({ ok: false, error: parsed.error })
    try {
      const db = await getDb()
      const { error } = await db.from('repeat_gate_runs').insert(parsed.runs)
      if (error) return res.status(503).json({ ok: false, error: 'repeat_gate_runs_unwritable' })
      return res.status(200).json({ ok: true, written: parsed.runs.length })
    } catch { return res.status(503).json({ ok: false, error: 'repeat_gate_runs_unwritable' }) }
  }
}

export default createRepeatGateHandler(async () => (await import('../_supabase.js')).supabase)
