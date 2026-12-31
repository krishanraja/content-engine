import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardCronRoute } from '../_auth.js'
import { withContentRun } from '../_runs.js'
import { supabase } from '../_supabase.js'
import {
  LOOKBACK_DAYS, MIN_INSTANCES,
  presetProposals, judgeProposals, handRewriteProposals, repeatedEditClassProposals, spokenProposals, toProposalRow,
  type EditRow, type SpokenRow,
} from './_patterns.js'
import { readCalibration } from './_calibration.js'
import { auditRows, swapProposals } from './_scriptAudit.js'

// The weekly compiler ADR-017 deferred.
//
// It reads the two ledgers and proposes. It never changes anything: a pattern
// becomes a proposal with its evidence, its counterexamples and a regression
// case, and Krish rules on it in the Library. Approval is a receipt, not a
// config write. That boundary is the reason the learning is worth having at
// all, and it is the first thing that would erode if this route ever "just
// applied the obvious ones".
//
// What it looks for, and why each one is worth a proposal rather than a chart:
//
//   Presets he never keeps. An edit offered in the palette that is invoked and
//   then discarded most times is costing him a decision every time it appears.
//   The proposal is to retire it, and the counterexample is the times he did
//   keep it.
//
//   Judges that never change an outcome. The panel's own report card, read from
//   both places his decisions are kept (_calibration.ts). A judge
//   whose verdict never differs from the rest, or never predicts his call, is
//   ceremony; retiring it makes the panel cheaper and its disagreement more
//   meaningful. This is the mechanism that stops the panel becoming theatre.
//
//   The same class of change, made again and again on the publish board. His
//   saved board edits reach the ledger with the class edit_sweep.py gave them
//   (number or fact, claim, structure, tone, wording). Three of one class in
//   the lookback is a candidate standing rule, proposed and never applied.
//
//   What he rewrites by hand after the machine writes it. The highest-signal
//   thing in the product: a manual edit immediately after an accepted machine
//   edit is him fixing something the machine got wrong in a way no rubric
//   caught.
//
// ANTI-ECHO. Everything here keys on FORM: the preset, the judge, the surface,
// the shape of the change. Nothing keys on subject. What he finds interesting
// must never become what ranks, which is the rule api/_arcScore.ts exists to
// hold and the reason the slate record is deliberately not an input to it.

async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardCronRoute(req, res)) return

  const since = new Date(Date.now() - LOOKBACK_DAYS * 86_400_000).toISOString()

  const [edits, calibration] = await Promise.all([
    supabase
      .from('content_edit_events')
      .select('event_id, action, mode, value, subject_id, occurred_at, surface, reason_code')
      // His hand only. An agent session's own drafts and rewrites are
      // recorded as observations (see operatorAttribution in _editEvents.ts)
      // and are never evidence of his taste.
      .eq('actor', 'Krish')
      .neq('confirmation_state', 'observation_only')
      .gte('occurred_at', since)
      .limit(5000),
    readCalibration(supabase).catch(e => { console.warn(`[learning] ${(e as Error).message}`); return null }),
  ])

  if (edits.error || !calibration) {
    return res.status(500).json({ ok: false, error: 'read_failed' })
  }

  const editRows = (edits.data || []) as EditRow[]
  // How much the report card rests on, in every answer, so the run record shows it (content_engine_runs.counts).
  const card = { judge_decisions: calibration.decisions, judge_decisions_compared: calibration.compared,
    judge_calls_settled: calibration.rows.filter(r => r.agreed !== null).length }
  // The card has its own floor (MIN_INSTANCES settled calls a judge), so a week with few edits never silences it: his
  // decisions on ideas are made on the board and are not edits.
  const judges = judgeProposals(calibration.rows)

  // What he changed reading his scripts aloud, as the place-takes job recorded it on each piece (making.spoken_delta;
  // Krish, 2026-10-31: "build the learner proposals onto my list"). A failed read leaves these out, never the week.
  const spoken = await supabase
    .from('content_ideas')
    .select('id, meta->making->spoken_delta')
    .not('meta->making->spoken_delta', 'is', null)
    .gte('updated_at', since)
    .limit(500)
  const spokenRows: SpokenRow[] = spoken.error ? [] : ((spoken.data || []) as { id: string; spoken_delta: unknown }[])
    .filter(r => r.spoken_delta && typeof r.spoken_delta === 'object')
    .map(r => ({ piece_id: r.id, cuts: r.spoken_delta as SpokenRow['cuts'] }))
  // His own narrative scores beside them (piece_scores_current: only his count). Context for his decision, never a reason.
  if (spokenRows.length) {
    const scores = await supabase.from('piece_scores_current').select('piece_id, narrative, basis').in('piece_id', spokenRows.map(r => r.piece_id))
    const best = new Map<string, number>()
    for (const r of (scores.error ? [] : scores.data || []) as { piece_id: string; narrative: number; basis: string }[]) {
      if (r.basis === 'at_publish' || !best.has(r.piece_id)) best.set(r.piece_id, r.narrative)
    }
    for (const row of spokenRows) row.narrative = best.get(row.piece_id) ?? null
  }
  // A pattern already on his list, kept or turned down, is never proposed again (Purge: "will not propose it again").
  const asked = await supabase.from('mindmake_studio_learning_proposals').select('scope').like('scope->>key', 'spoken:%').limit(1000)
  const askedKeys = new Set(((asked.data || []) as { scope: { key?: string } | null }[]).map(r => r.scope?.key).filter(Boolean))
  const spokenNew = asked.error ? [] : spokenProposals(spokenRows).filter(p => !askedKeys.has(String(p.scope.key)))
  // The words he swaps out, from the three-way script audit of every recorded cut (making.script_audit; Krish,
  // 2026-11-18: "The whole system would learn so much from doing that after every video was produced"). A swap seen
  // in two pieces or more goes onto his list as a proposal; a failed read leaves these out, never the week.
  const audited = await supabase
    .from('content_ideas')
    .select('id, meta->making->script_audit')
    .not('meta->making->script_audit', 'is', null)
    .limit(500)
  const auditedRows = audited.error ? [] : auditRows((audited.data || []) as { id: string; script_audit: unknown }[])
  const swapNew = asked.error ? [] : swapProposals(auditedRows).filter(p => !askedKeys.has(String(p.scope.key)))

  // Honest about a thin corpus. A compiler that invents a proposal from two
  // events teaches Krish to ignore the whole surface, which costs far more
  // than a quiet week. A thin week of edits still lets the read-aloud evidence speak.
  const thinEdits = editRows.length < MIN_INSTANCES
  if (thinEdits && !judges.length && !spokenNew.length && !swapNew.length) {
    return res.status(200).json({
      ok: true,
      skipped: `only ${editRows.length} edit events in ${LOOKBACK_DAYS} days: too thin to propose anything`,
      proposals: 0,
      spoken_pieces: spokenRows.length,
      ...card,
    })
  }

  const proposals = [
    ...(thinEdits ? [] : [
      ...presetProposals(editRows),
      ...handRewriteProposals(editRows),
      ...repeatedEditClassProposals(editRows),
    ]),
    ...judges,
    ...spokenNew,
    ...swapNew,
  ]

  if (!proposals.length) {
    return res.status(200).json({ ok: true, proposals: 0, edits_read: editRows.length, spoken_pieces: spokenRows.length, audited_pieces: auditedRows.length, ...card, note: 'nothing recurred often enough to propose' })
  }

  // Every row is checked against the table's own rules before the insert, so
  // one malformed proposal is set aside by name instead of failing the batch.
  // The insert used to send an empty evidence list, which the table refuses,
  // so the week of 2026-09-27 wrote nothing and said only "write_failed".
  const batch = new Date().toISOString().slice(0, 10)
  const rows: Record<string, unknown>[] = []
  const setAside: string[] = []
  for (const p of proposals) {
    const shaped = toProposalRow(p, batch)
    if ('row' in shaped) rows.push(shaped.row)
    else setAside.push(`${String(p.scope.key ?? p.proposal_class)}: ${shaped.reason}`)
  }

  if (!rows.length) {
    return res.status(500).json({ ok: false, error: `no proposal could be stored: ${setAside.join('; ').slice(0, 400)}` })
  }
  const { error } = await supabase.from('mindmake_studio_learning_proposals').insert(rows)
  if (error) {
    return res.status(500).json({ ok: false, error: `write_failed: ${error.message}`.slice(0, 500), proposals: rows.length })
  }

  return res.status(200).json({ ok: true, proposals: rows.length, set_aside: setAside, edits_read: editRows.length, spoken_pieces: spokenRows.length, audited_pieces: auditedRows.length, ...card })
}

export default withContentRun('learning_compile', handler)
