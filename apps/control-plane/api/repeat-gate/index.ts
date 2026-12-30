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
// service role only (supabase/migrations/20270101090400_repeat_checks.sql). A repeat row carries none of Krish's words:
// it holds a slug, its count, the standards it links to and their how-to-check.
//
// The GET also answers `in_force`: his lasting instructions for the venture, in his exact words, from the view
// taste_in_force (supabase/migrations/20270102090000_taste_judgements.sql), newest first, so scripts/floor.py and the
// repeat gate can put them in front of a maker (Ruling, Krish, 2026-12-30: an instruction he types is in force for
// that venture the same day, in his exact words). These are his words, so they go only to a caller with the operator's
// key and are never logged. What an instruction was about is not always his: about_origin says where the subject came
// from (supabase/migrations/20270102090200_in_force_subject_origin.sql), and about_is_guess marks every subject that
// is not from the reporting session, the source or the conversation, so a maker never reads the engine's guess as his.
// key and are never logged. A view that is not there yet, or cannot be read, answers an empty list with
// `in_force_note`; it never fails the route.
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

/** One row of the view taste_in_force: a lasting instruction of his, not struck. */
export type InForceRow = {
  id?: string | null, venture: string, instruction: string | null, about_kind: string | null, about_label: string | null,
  about_part: string | null, reader: string | null, scope: Record<string, unknown> | null, why: string | null,
  why_origin: string | null, lane: string | null, said_at: string | null, said_where: string | null,
  about_origin?: string | null,
}
/** One in-force instruction as a maker reads it. his_reason is his own reason only; a guessed reason is never served.
 *  about_is_guess says whether the subject is the engine's guess: true unless the view says it came from the session
 *  that reported it, the source it was filed in or the conversation he said it in. */
export type InForceItem = {
  instruction: string, about_kind: string | null, about_label: string | null, about_part: string | null, reader: string | null,
  scope: Record<string, unknown>, his_reason: string | null, lane: string | null, said_at: string | null, said_where: string | null,
  applies_to: 'this venture' | 'every venture', about_origin: string | null, about_is_guess: boolean,
}
/** Where a subject can come from and be firm. Anything else, or an origin that could not be read, is shown as a guess. */
export const FIRM_SUBJECT_ORIGINS = ['session', 'source', 'transcript']
/** The venture name an instruction carries when it is for every venture (the shared layer). */
export const SHARED_VENTURE = 'shared'
/** How many in-force instructions one answer carries, newest first; the rest are counted. */
export const IN_FORCE_MAX = 40
const IN_FORCE_COLUMNS_BEFORE_ORIGIN = 'id, venture, instruction, about_kind, about_label, about_part, reader, scope, why, why_origin, lane, said_at, said_where'
const IN_FORCE_COLUMNS = `${IN_FORCE_COLUMNS_BEFORE_ORIGIN}, about_origin`

const forEveryVenture = (r: InForceRow) => r.venture === SHARED_VENTURE || r.scope?.venture === SHARED_VENTURE

/** The venture's own instructions and those for every venture, never another venture's: newest first, each once, at
 *  most IN_FORCE_MAX, the rest counted. Pure. */
export function inForceView(rows: InForceRow[], venture: string): { in_force: InForceItem[], in_force_more: number } {
  const seen = new Set<string>()
  const mine = rows.filter(r => {
    const said = typeof r.instruction === 'string' ? r.instruction.trim() : ''
    if (!said || (r.venture !== venture && !forEveryVenture(r))) return false
    const key = r.id || `${said}|${r.said_at ?? ''}`
    if (seen.has(key)) return false
    seen.add(key)
    return true
  }).sort((a, b) => String(b.said_at ?? '').localeCompare(String(a.said_at ?? '')))
  const in_force = mine.slice(0, IN_FORCE_MAX).map(r => ({
    instruction: String(r.instruction).trim(), about_kind: r.about_kind ?? null, about_label: r.about_label ?? null,
    about_part: r.about_part ?? null, reader: r.reader ?? null, scope: r.scope && typeof r.scope === 'object' ? r.scope : {},
    his_reason: r.why_origin === 'krish' && r.why ? r.why : null, lane: r.lane ?? null, said_at: r.said_at ?? null,
    said_where: r.said_where ?? null, applies_to: forEveryVenture(r) ? 'every venture' as const : 'this venture' as const,
    about_origin: r.about_origin ?? null,
    about_is_guess: Boolean(r.about_label) && !FIRM_SUBJECT_ORIGINS.includes(String(r.about_origin ?? '')),
  }))
  return { in_force, in_force_more: mine.length - in_force.length }
}

/** His in-force instructions for the venture. Never throws and never fails the route: a view that is not there yet
 *  (the migration is not applied) or a read that fails answers an empty list and says why. */
export async function readInForce(db: SupabaseClient, venture: string): Promise<{ in_force: InForceItem[], in_force_more: number, in_force_note?: string }> {
  try {
    const read = (columns: string) => {
      const view = () => db.from('taste_in_force').select(columns)
      return Promise.all([
        view().in('venture', [...new Set([venture, SHARED_VENTURE])]).order('said_at', { ascending: false }).limit(500),
        view().eq('scope->>venture', SHARED_VENTURE).order('said_at', { ascending: false }).limit(500),
      ])
    }
    let [own, everywhere] = await read(IN_FORCE_COLUMNS)
    // A view from before 20270102090200_in_force_subject_origin.sql has no about_origin. His instructions are still
    // served, read without it, and every subject is then shown as a guess because nothing says it is firm.
    if ((own.error as { code?: string } | null)?.code === '42703') [own, everywhere] = await read(IN_FORCE_COLUMNS_BEFORE_ORIGIN)
    if (own.error) {
      const code = (own.error as { code?: string }).code
      return { in_force: [], in_force_more: 0, in_force_note: code === 'PGRST205' || code === '42P01' ? 'taste_in_force is not there yet' : 'taste_in_force could not be read' }
    }
    const rows = [...(own.data ?? []), ...(everywhere.error ? [] : everywhere.data ?? [])] as unknown as InForceRow[]
    return { ...inForceView(rows, venture), ...(everywhere.error ? { in_force_note: 'the instructions for every venture could not be read' } : {}) }
  } catch { return { in_force: [], in_force_more: 0, in_force_note: 'taste_in_force could not be read' } }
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
        return res.status(200).json({ ok: true, venture, today, ...repeatView((data ?? []) as RepeatRow[], today), ...await readInForce(db, venture) })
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
