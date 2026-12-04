import type { VercelRequest, VercelResponse } from '@vercel/node'
import type { SupabaseClient } from '@supabase/supabase-js'
import { guardCronRoute, operatorBearerAllowed } from '../_auth.js'
import { withContentRun } from '../_runs.js'
import { BUCKET_IDS, CURATION_REV, metaTag } from '../_curationMix.js'
import { rowTag } from '../board/_mix.js'

// The curation tag sweep, recorded in the run ledger as curation_tag.
//
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
// bucket shares, set by him and versioned, steers every stage. Intake stays broad: every incoming idea is tagged once
// with one bucket and its sectors, and nothing is dropped for its topic; the shares bite only at selection. This sweep
// is the daily backstop for the tag: every content_ideas row of the last 30 days whose meta.curation is missing, or was
// written under an older rev of config/curation-mix.json (a rule change bumps the rev, and this re-sorts what was
// tagged before), is tagged again by the one classifier (_curation.ts classify, through _mix.ts rowTag, the text the
// board and the preview read it from).
//
//   GET  /api/curation/sweep                        cron, daily 13:20 UTC, after the feed ingest and the radar
//   POST /api/curation/sweep [{ dry_run, days }]    by hand, on the cron secret, his login or the engine key; dry_run
//                                                   counts what it would tag and writes nothing; days 1 to 90
//
// It writes only meta.curation, through content_ideas_tag_curation (migration 20270101090100_curation_tag.sql), a jsonb
// merge that leaves the rest of meta as it is and never touches updated_at. A route that later writes a stale copy of
// meta may drop the tag; the next sweep puts it back. Fixed rules, never a model; nothing is spent. The answer and the
// ledger keep counts only, never a title.

export const config = { maxDuration: 120 }

export const SWEEP_DAYS = 30
const MAX_DAYS = 90
const PAGE = 1000
/** At most this many rows read a run: a month of ideas is a few hundred; a page short of PAGE ends the read early. */
const MAX_ROWS = 6000
const BATCH = 200
const DAY = 86_400_000

type Db = Pick<SupabaseClient, 'from' | 'rpc'>
type Row = { id: string; idea?: string | null; title?: string | null; thesis?: string | null; curation?: unknown; summary?: unknown }

/** Whether a row's kept tag is current. */
export function tagIsCurrent(kept: unknown): boolean {
  return Boolean(kept && typeof kept === 'object' && (kept as Record<string, unknown>).rev === CURATION_REV)
}

export interface SweepReport {
  ok: boolean
  error?: string
  days: number
  dry_run: boolean
  read: number
  current: number
  needed: number
  tagged: number
  untagged: number
  batches_failed: number
  by_bucket: Record<string, number>
}

/** Tag every row of the window that needs it. Pure but for the reads and the one write it is given. */
export async function sweepCuration(db: Db, opts: { now?: Date; days?: number; dryRun?: boolean } = {}): Promise<SweepReport> {
  const now = opts.now ?? new Date()
  const days = Math.min(MAX_DAYS, Math.max(1, Math.floor(opts.days ?? SWEEP_DAYS)))
  const since = new Date(now.getTime() - days * DAY).toISOString()
  const report: SweepReport = { ok: true, days, dry_run: Boolean(opts.dryRun), read: 0, current: 0, needed: 0, tagged: 0, untagged: 0, batches_failed: 0,
    by_bucket: Object.fromEntries(BUCKET_IDS.map(id => [id, 0])) }
  const rows: Row[] = []
  for (let from = 0; from < MAX_ROWS; from += PAGE) {
    // Only the words the classifier reads and the tag itself: a row's whole meta (its making record) is never read here.
    const r = await db.from('content_ideas').select('id, idea, title, thesis, curation:meta->curation, summary:meta->summary')
      .gte('created_at', since).order('created_at', { ascending: false }).order('id', { ascending: true }).range(from, from + PAGE - 1)
    if (r.error) return { ...report, ok: false, error: 'ideas_unreadable' }
    const page = (r.data || []) as Row[]
    rows.push(...page)
    if (page.length < PAGE) break
  }
  report.read = rows.length
  const due: Array<{ id: string; curation: ReturnType<typeof metaTag> }> = []
  for (const row of rows) {
    if (tagIsCurrent(row.curation)) { report.current++; continue }
    const tag = rowTag({ title: row.title, idea: row.idea, thesis: row.thesis, meta: typeof row.summary === 'string' ? { summary: row.summary } : {} })
    if (tag.bucket) report.by_bucket[tag.bucket]++
    else report.untagged++
    due.push({ id: String(row.id), curation: metaTag(tag, now) })
  }
  report.needed = due.length
  if (opts.dryRun) return report
  for (let k = 0; k < due.length; k += BATCH) {
    const res = await db.rpc('content_ideas_tag_curation', { p: due.slice(k, k + BATCH) })
    if (res.error) { report.batches_failed++; continue }
    report.tagged += typeof res.data === 'number' ? res.data : 0
  }
  // A batch that could not be written (the function not applied yet, the database down) fails the run, so Control
  // Center shows it; the next run tries every untagged row again.
  if (report.batches_failed) return { ...report, ok: false, error: 'tag_write_unavailable' }
  return report
}

export function createCurationSweep(getDb: () => Promise<Db>) {
  return async (req: VercelRequest, res: VercelResponse) => {
    // A session on the engine key may run it by hand (a backfill after a rev bump, a dry run); everything else is the
    // cron guard's.
    if (!(req.method === 'POST' && operatorBearerAllowed(req)) && guardCronRoute(req, res)) return
    res.setHeader('Cache-Control', 'no-store')
    const body = req.method === 'POST' && req.body && typeof req.body === 'object' && !Array.isArray(req.body) ? req.body as Record<string, unknown> : {}
    if (body.days !== undefined && (typeof body.days !== 'number' || !Number.isInteger(body.days) || body.days < 1 || body.days > MAX_DAYS)) {
      return res.status(400).json({ ok: false, error: 'invalid_days' })
    }
    let db: Db
    try { db = await getDb() } catch { return res.status(503).json({ ok: false, error: 'ideas_unreadable' }) }
    const report = await sweepCuration(db, { days: typeof body.days === 'number' ? body.days : SWEEP_DAYS, dryRun: body.dry_run === true })
    return res.status(report.ok ? 200 : 503).json(report)
  }
}

export default withContentRun('curation_tag', createCurationSweep(async () => (await import('../_supabase.js')).supabase as never))
