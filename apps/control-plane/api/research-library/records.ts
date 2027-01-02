import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardCronRoute, operatorBearerAllowed } from '../_auth.js'
import { withContentRun } from '../_runs.js'

// The research library's machine records, recorded in the run ledger as research_records (docs/DRIVE.md, "A record for
// the Observatory"; api/_researchRecordWriter.ts has the rules).
//
//   GET  /api/research-library/records    cron, hourly
//   POST /api/research-library/records    by hand, on the cron secret, his login or the engine key; the same limits hold
//
// Reads the research documents that have no machine record yet, new ones first, and keeps one checked record of each in
// research_records. It ships off: with research_record_settings.mode at 'off' it asks no model and answers what it would
// have been held by. It sends no document anywhere but the fleet model route, and it changes no document.
//
// One run at a time: a second one answers `skipped: already_running`. Reaching a count, an amount or a spending limit is
// a good run. It fails, so Control Center shows it, when the table cannot be reached, the route refuses this engine for
// any other reason, or the model fails three times running. The answer holds counts and reasons, never a title or a word.

export const config = { maxDuration: 600 }

async function handler(req: VercelRequest, res: VercelResponse) {
  const startedAt = Date.now()
  if (!(req.method === 'POST' && operatorBearerAllowed(req)) && guardCronRoute(req, res)) return
  res.setHeader('Cache-Control', 'no-store')
  const { writeRecords, supabaseRecordStore } = await import('../_researchRecordWriter.js')
  const { storeLease } = await import('../_researchLibraryGoogle.js')
  const { fleetChat } = await import('../_fleet.js')
  const { supabase } = await import('../_supabase.js')
  const lease = await storeLease(supabase as never, 'sweep', 'research_library_records', 620_000).take()
  if (lease.ok === false) return res.status(200).json(lease.held ? { ok: true, skipped: 'already_running' } : { ok: false, error: 'lease_unavailable' })
  try {
    // Inside the function's 600 seconds: no document starts after four minutes, and the longest takes two waits of 150.
    const report = await writeRecords(supabaseRecordStore(supabase as never), r => fleetChat(r, { timeoutMs: 150_000 }), { deadline: startedAt + 240_000 })
    return res.status(200).json(report)
  } finally {
    await lease.release()
  }
}

export default withContentRun('research_records', handler)
