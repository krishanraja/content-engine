import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardCronRoute, operatorBearerAllowed } from '../_auth.js'
import { withContentRun } from '../_runs.js'
import { runMirror } from '../_researchLibraryGoogle.js'

// The research library's sweep, recorded in the run ledger as research_library_mirror (docs/DRIVE.md, "The research
// library"; api/_researchLibrary.ts has the rules).
//
//   GET  /api/research-library/sweep                      cron, hourly
//   POST /api/research-library/sweep [{ material }]        by hand, on the cron secret, his login or the engine key; with a
//                                                          material id (or ?material=), copies that one now
//
// Copies every research material in the piece store that has no copy in `makeyourmindup > 6 Research library` yet, and
// adds each one's row to the library's `00 Index`. It leaves a material younger than ten minutes to the write that filed
// it. In Drive it only adds: a folder, a file. It keeps the index to one row per material (Ruling, Krish, 2026-11-11):
// a later row for a material already listed is removed, bottom first, in one batchUpdate, the first row taking the live
// link when its own copy is binned or missing; never the header or a material's only row, and nothing when the read looks
// short or malformed. The ledger counts it as index_deduped (and index_repaired). It fails, so Control Center shows it,
// when the library cannot be reached, a copy failed, or the index could not be written or tidied; the store keeps every
// material either way and the next run tries again.
//
// One sweep at a time: every run holds the library's lease (engine_leases), so a second sweep started while one runs, by
// hand or on the hour, answers `skipped: already_running` with when that lease runs out, writes nothing, and is recorded
// as skipped. Without the lease (its migration not applied, the database down) it writes nothing and fails.
//
// The same hourly run makes a moved piece's folder in 3 Posts follow it to its new date and day (api/_postFolder.ts
// followMovedPieces; Krish, 2026-11-18: "close the gap"): it renames only that folder, by its ID, and never fails the
// mirror; the answer's post_folders says how many followed and which were held, and why.
//
// And it embeds the research library's whole documents in chunks (api/_researchChunks.ts, 2026-12-03): the chunks still
// missing from the newest research texts, at most 64 a run, with Titan V2 on Control Center's fleet route, into
// material_text_chunks (migration 20261231090000_material_text_chunks.sql). It never fails the mirror; the answer's
// chunks says what it embedded, or why it spent nothing (the table missing before that migration, a daily cap reached).
// With RESEARCH_CHUNKS_BACKFILL=on (it ships off, and needs 20270103090000_research_passages.sql) it embeds the older
// documents too, the same 64 chunks a run, until none is left.

export const config = { maxDuration: 120 }

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/

async function handler(req: VercelRequest, res: VercelResponse) {
  const startedAt = Date.now()
  // A session on the engine key may run it by hand (a backfill, a check); everything else is the cron guard's.
  if (!(req.method === 'POST' && operatorBearerAllowed(req)) && guardCronRoute(req, res)) return
  res.setHeader('Cache-Control', 'no-store')
  const body = req.body && typeof req.body === 'object' && !Array.isArray(req.body) ? req.body as Record<string, unknown> : {}
  const raw = req.method === 'POST' ? String(body.material ?? (Array.isArray(req.query.material) ? req.query.material[0] : req.query.material) ?? '') : ''
  const material = raw.trim().toLowerCase()
  if (material && !UUID.test(material)) return res.status(400).json({ ok: false, error: 'invalid_material' })
  const report = await runMirror({ only: material ? [material] : undefined, budgetMs: 90_000 })
  // Every piece that moved after its folder was bound, and that nothing filed into since, has its folder follow it
  // (_postFolder.ts followMovedPieces: renamed in Drive by its ID, waiting files moved, the binding), at most 10 a run.
  // A held one is said in the answer and tried again next hour; it never fails the mirror.
  const post_folders = material ? null : await (async () => {
    const { followMovedPieces } = await import('../_postFolder.js')
    const { supabase } = await import('../_supabase.js')
    return followMovedPieces(supabase as never).catch(() => ({ followed: 0, held: [{ piece: '*', why: 'the sweep failed' }] }))
  })()
  const chunks = material ? null : await (async () => {
    const { embedPending, supabaseChunkStore } = await import('../_researchChunks.js')
    const { fleetEmbed } = await import('../_fleet.js')
    const { supabase } = await import('../_supabase.js')
    // Inside the function's 120 seconds: no embed call starts past 100, and none may run past 110.
    const deadline = startedAt + 100_000
    return embedPending(supabaseChunkStore(supabase as never),
      (input, opts) => fleetEmbed(input, opts, { timeoutMs: Math.max(1_000, startedAt + 110_000 - Date.now()) }), { deadline, backfill: process.env.RESEARCH_CHUNKS_BACKFILL === 'on' })
  })().catch(e => ({ ok: false, stopped: String((e as Error)?.message || e).slice(0, 160) }))
  // The ledger keeps counts, never payloads: the links stay in the answer only.
  return res.status(200).json({ ...report, failed: report.failed.slice(0, 20), copies: report.copies.filter(c => c.created).slice(0, 50), ...(post_folders ? { post_folders } : {}), ...(chunks ? { chunks } : {}) })
}

export default withContentRun('research_library_mirror', handler)
