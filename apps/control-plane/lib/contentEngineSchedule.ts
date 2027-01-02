// The Content Engine's schedule, as the dashboard knows it.
//
// One row per scheduled job: the cron path in vercel.json, how often it is
// meant to succeed, and how long past that we wait before saying something.
// scripts/check-content-engine-schedule.ts holds this list and vercel.json
// to the same set, so a cron added or removed on one side fails the build.
//
// The rows are read against content_engine_runs (api/_runs.ts) to produce
// attention lines in the obligation strip. The OS is pull-only: a stale job
// is said here, on the tab Krish opens, and nowhere else.

export interface ContentEngineJob {
  job: string
  path: string
  label: string
  /** How often a success is expected, in hours. */
  everyHours: number
  /** How long past the expectation we stay quiet, in hours. */
  graceHours: number
  /** Who fires it. 'cron' (default) is a vercel.json cron; 'external' is a
   *  machine outside this repo POSTing in (the AEO engine on GitHub Actions).
   *  An external job has no cron entry, but its silence is still said here.
   *  'ledger' is a job another repository runs and records straight into
   *  content_engine_runs, with no route here: its `path` names that repository. */
  trigger?: 'cron' | 'external' | 'ledger'
  /** Run only when asked (a press, a card): judged on a failed last run, never on silence. */
  onDemand?: boolean
}

const DAY = 24
const WEEK = 24 * 7
const FORTNIGHT = 24 * 14

export const CONTENT_ENGINE_JOBS: ContentEngineJob[] = [
  { job: 'hub_edition', path: '/api/hub/edition', label: 'Daily edition', everyHours: DAY, graceHours: 3 },
  { job: 'hub_prices', path: '/api/hub/prices', label: 'Creative 24 price refresh', everyHours: DAY, graceHours: 3 },
  { job: 'feed_ingest',      path: '/api/feed/ingest',                   label: 'Feed ingest',           everyHours: DAY,  graceHours: 12 },
  { job: 'editorial_radar',  path: '/api/content-opportunities/refresh', label: 'Editorial radar',       everyHours: DAY,  graceHours: 12 },
  { job: 'triage_sweep',     path: '/api/triage/sweep',                  label: 'Triage sweep',          everyHours: DAY,  graceHours: 12 },
  { job: 'judge_sweep',      path: '/api/judge/sweep',                   label: 'Judge sweep',           everyHours: DAY,  graceHours: 12 },
  { job: 'content_cluster',  path: '/api/content-ideas/cluster',         label: 'Draft clustering',      everyHours: DAY,  graceHours: 12 },
  { job: 'archive_stale',    path: '/api/content-ideas/archive-stale',   label: 'Stale idea archive',    everyHours: DAY,  graceHours: 12 },
  { job: 'lens_radar',       path: '/api/discover-lens-radar',           label: 'Lens radar',            everyHours: WEEK, graceHours: DAY },
  { job: 'creator_posts',    path: '/api/discover-creator-posts',        label: 'Creator scout',         everyHours: WEEK, graceHours: DAY },
  { job: 'build_signals',    path: '/api/discover-build-signals',        label: 'Build signals',         everyHours: WEEK, graceHours: DAY },
  { job: 'investigations',   path: '/api/investigations/run',            label: 'Investigations',        everyHours: WEEK, graceHours: DAY },
  { job: 'shifts_detect',    path: '/api/shifts/detect',                 label: 'Shift detection',       everyHours: WEEK, graceHours: DAY },
  { job: 'arcs_surface',     path: '/api/arcs/surface',                  label: 'Weekly surfacing',      everyHours: WEEK, graceHours: DAY },
  { job: 'briefs_assemble',  path: '/api/briefs/assemble',               label: 'Weekly brief',          everyHours: WEEK, graceHours: DAY },
  { job: 'purge',            path: '/api/purge/run',                     label: 'Monday purge',          everyHours: WEEK, graceHours: DAY },
  { job: 'runner_watch',     path: '/api/video-studio/runner/watch',     label: 'Studio runner watch',   everyHours: 3,    graceHours: 1 },
  { job: 'learning_compile', path: '/api/learning/compile',              label: 'Learning compiler',     everyHours: WEEK, graceHours: DAY },
  // The heartbeat is a completed scan, including a quiet folder.
  { job: 'inspiration_scan', path: '/api/inspiration/drive-scan', label: 'Drive inspiration scan', everyHours: 2, graceHours: 1 },
  // Fortnightly since 2026-10-15 (odd ISO weeks, AEO-Engine 6041cb5): about $10 a probe run.
  { job: 'aeo_ingest',       path: '/api/aeo/ingest',                    label: 'AEO research',          everyHours: FORTNIGHT, graceHours: DAY, trigger: 'external' },
  // The trend record's own jobs. Entity tagging is cheap and daily; the weekly
  // series is snapshotted on Saturday, after Friday's detection and brief have
  // already landed in what it counts.
  { job: 'trend_entities',   path: '/api/trends/entities',               label: 'Entity tagging',        everyHours: DAY,  graceHours: 12 },
  { job: 'trend_metrics',    path: '/api/trends/metrics',                label: 'Weekly trend series',   everyHours: WEEK, graceHours: DAY },
  // The outside signals (docs/ENGINE_100X.md): news velocity for the pieces
  // in play. Keyless.
  { job: 'signals_news',     path: '/api/signals/news',                  label: 'News velocity',         everyHours: DAY,  graceHours: 12 },
  // Hourly, keyless: marks a piece published when its post is live on
  // Substack, and closes the board items that waited on it.
  { job: 'publish_watch',    path: '/api/publish/watch',                 label: 'Publish watcher',       everyHours: DAY,  graceHours: 12 },
  // Every ten minutes: the Video Engine Inbox, read from Google by its folder
  // ID, copied into the recordings store. A home computer's own problem is
  // said by runner_watch, not here (api/library/_lanes.ts).
  { job: 'recordings_drive_inbox', path: '/api/library/recordings/drive-inbox', label: 'Recordings Inbox', everyHours: 1, graceHours: 1 },
  // Hourly: every piece's research copied from the piece store into his Drive's Research library, with a row in its
  // index (docs/DRIVE.md, "The research library"). A failed copy loses nothing: the store is the record.
  { job: 'research_library_mirror', path: '/api/research-library/sweep', label: 'Research library', everyHours: 1, graceHours: 2 },
  // Hourly: a checked machine record for each research document that has none, for the Observatory (docs/DRIVE.md, "A
  // record for the Observatory"). Switched off, or at its count for the day, is a good run.
  { job: 'research_records', path: '/api/research-library/records', label: 'Research records', everyHours: 1, graceHours: 2 },
  // Daily: every idea of the last 30 days whose curation tag is missing or of an older rev is tagged with one bucket and
  // its sectors (api/curation/sweep.ts; Ruling, Krish, 2026-12-04: sliders replace the bans).
  { job: 'curation_tag',     path: '/api/curation/sweep',                label: 'Curation tags',         everyHours: DAY,  graceHours: 12 },
  // The taste engine (krishanraja/inspirationhouse), started by Control Center's clock and recorded by
  // inspirationhouse itself into content_engine_runs (its src/runs.ts). Keys as the ledger records them (read
  // 14 Nov 2026): taste_daily 05:17 UTC, taste_harness 05:47 UTC, taste_weekly Saturday 18:23 UTC; taste_cards and
  // taste_retro run when asked, so only a failed last run is said.
  { job: 'taste_daily',      path: 'inspirationhouse',                   label: 'Taste daily',           everyHours: DAY,  graceHours: 12, trigger: 'ledger' },
  { job: 'taste_harness',    path: 'inspirationhouse',                   label: 'Taste harness',         everyHours: DAY,  graceHours: 12, trigger: 'ledger' },
  { job: 'taste_weekly',     path: 'inspirationhouse',                   label: 'Taste weekly',          everyHours: WEEK, graceHours: DAY, trigger: 'ledger' },
  { job: 'taste_cards',      path: 'inspirationhouse',                   label: 'Taste cards',           everyHours: WEEK, graceHours: DAY, trigger: 'ledger', onDemand: true },
  { job: 'taste_retro',      path: 'inspirationhouse',                   label: 'Taste retro',           everyHours: WEEK, graceHours: DAY, trigger: 'ledger', onDemand: true },
]

export interface ContentEngineRunRow {
  job: string
  status: 'ok' | 'skipped' | 'failed'
  reason: string | null
  finished_at: string
}

export interface ContentEngineAttention {
  job: string
  label: string
  /** What is wrong, in one plain sentence. */
  line: string
  kind: 'failed' | 'stale'
}

/** Which jobs need saying. Reads newest-first rows; ignores jobs that have no
 *  history at all, because a brand-new ledger is not fourteen failures. */
export function contentEngineAttention(rows: ContentEngineRunRow[], now: Date = new Date()): {
  attention: ContentEngineAttention[]
  unrecorded: number
} {
  const newest = new Map<string, ContentEngineRunRow>()
  const newestOk = new Map<string, ContentEngineRunRow>()
  for (const row of rows) {
    if (!newest.has(row.job)) newest.set(row.job, row)
    // These handlers completed their checks and found no work. Keep the original skip and
    // runner state visible. Failures (including a silent runner with work) still alert below.
    const idle = row.status === 'skipped' && (
      row.job === 'inspiration_scan' ||
      (row.job === 'runner_watch' && row.reason === 'runner silent, nothing waiting for it') ||
      (row.job === 'signals_news' && row.reason === 'no piece in review, approved or published in the last thirty days')
    )
    if ((row.status === 'ok' || idle) && !newestOk.has(row.job)) newestOk.set(row.job, row)
  }
  const attention: ContentEngineAttention[] = []
  let unrecorded = 0
  for (const job of CONTENT_ENGINE_JOBS) {
    const last = newest.get(job.job)
    if (!last) { unrecorded += 1; continue }
    const ok = newestOk.get(job.job)
    const allowanceMs = (job.everyHours + job.graceHours) * 3_600_000
    const okAge = ok ? now.getTime() - Date.parse(ok.finished_at) : Number.POSITIVE_INFINITY
    if (last.status === 'failed') {
      attention.push({
        job: job.job, label: job.label, kind: 'failed',
        line: `${job.label} failed on its last run${last.reason ? `: ${last.reason}` : ''}.`,
      })
    } else if (!job.onDemand && okAge > allowanceMs) {
      const days = Math.floor(okAge / 86_400_000)
      const elapsed = days ? `${days} day${days === 1 ? '' : 's'}` : `${Math.floor(okAge / 3_600_000)} hours`
      attention.push({
        job: job.job, label: job.label, kind: 'stale',
        line: ok
          ? `${job.label} has not succeeded in ${elapsed}${last.reason ? ` (last run: ${last.reason})` : ''}.`
          : `${job.label} has never succeeded${last.reason ? ` (last run: ${last.reason})` : ''}.`,
      })
    }
  }
  return { attention, unrecorded }
}
