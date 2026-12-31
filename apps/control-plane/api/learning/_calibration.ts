import type { SupabaseClient } from '@supabase/supabase-js'
import type { CalibrationRow } from './_patterns.js'

// The judges' report card: how often each judge called what Krish then decided.
//
// It read the judge_calibration view, which sees only decisions in content_edit_events that name a panel run. Since
// 11 November his answers on ideas are recorded in idea_outcomes, from his presses on the board, so by 30 December the
// view could settle 26 decisions while more than 40 approved ideas sat unread. This reads both. It is code and not a
// wider view because idea_outcomes is closed to the browser's key, and the view is open to it.
//
// The rules, each one there so the card never claims a prediction nobody made:
//   Same piece. A verdict is compared only with his decision on the piece it judged.
//   Before. The panel finished before he first gave the answer. A verdict given after it predicts nothing.
//   One decision a piece. However often he pressed, and in however many places, a piece settles each judge once.
//   Approve and decline only. Filed, a trend, improved, withdrawn and silence are neither, and count for nobody.
//   A pass or a kill only. An abstention or a "revise" is not a wrong answer (the view's own rule).
//
// ANTI-ECHO: nothing here reads what a piece was about.

export interface OutcomeRow { id: number; week: string; doc: string; idea_id: string; outcome: string; decided_at: string }
export interface LedgerDecision { sequence_id: number; subject_table: string; subject_id: string; action: string; panel_run_id: string | null; occurred_at: string }
export interface PanelRun { id: string; gate: string; subject_table: string; subject_id: string; finished_at: string }
export interface Verdict { panel_run_id: string; judge: string; verdict: string }

type Answer = 'approve' | 'decline'
type Press = { answer: Answer; at: number; source: 'board' | 'ledger'; run: string | null }
/** His one decision on a piece: the answer that stands, when he first gave it, and what may settle a judge with it. */
export interface PieceDecision { piece: string; answer: Answer; at: number; board: boolean; runs: string[] }

const BOARD: Record<string, Answer> = { approved: 'approve', rejected: 'decline' }
const LEDGER: Record<string, Answer> = { approved: 'approve', published: 'approve', binned: 'decline' }
const pieceKey = (table: string, id: string) => `${table}:${id.toLowerCase()}`

/** The board answers that stand. A board document holds one answer at a time, so a later press on it (taken back,
 *  changed, or another idea picked for that day) ends the earlier one. */
function standing(rows: OutcomeRow[]): OutcomeRow[] {
  const docs = new Map<string, OutcomeRow[]>()
  for (const r of [...rows].sort((a, b) => Date.parse(a.decided_at) - Date.parse(b.decided_at) || a.id - b.id)) {
    const key = `${r.week}/${r.doc}`
    const held = docs.get(key) ?? []
    const last = held.at(-1)
    docs.set(key, last && last.outcome === r.outcome && last.idea_id === r.idea_id ? [...held, r] : [r])
  }
  return [...docs.values()].flat()
}

/** Each piece's one decision, from both records. The latest answer stands, dated from the first press that gave it with
 *  no other answer since, so a panel that ran between two approvals is never credited with predicting the second. */
export function pieceDecisions(outcomes: OutcomeRow[], ledger: LedgerDecision[]): PieceDecision[] {
  const pieces = new Map<string, Press[]>()
  const add = (key: string, press: Press) => {
    if (Number.isFinite(press.at)) pieces.set(key, [...(pieces.get(key) ?? []), press])
  }
  for (const r of standing(outcomes)) {
    const answer = BOARD[r.outcome]
    if (answer) add(pieceKey('content_ideas', r.idea_id), { answer, at: Date.parse(r.decided_at), source: 'board', run: null })
  }
  for (const r of ledger) {
    const answer = LEDGER[r.action]
    if (answer) add(pieceKey(r.subject_table, r.subject_id), { answer, at: Date.parse(r.occurred_at), source: 'ledger', run: r.panel_run_id })
  }
  return [...pieces].map(([piece, presses]) => {
    presses.sort((a, b) => a.at - b.at)
    const answer = presses.at(-1)!.answer
    const streak = presses.slice(presses.map(p => p.answer === answer).lastIndexOf(false) + 1)
    return { piece, answer, at: streak[0]!.at, board: streak.some(p => p.source === 'board'), runs: streak.flatMap(p => p.run ?? []) }
  })
}

/** The panel run a decision settles: the latest one he was shown when a press names it, else, for a board answer, the
 *  latest run of the idea gate. Always on the same piece, and always finished before he decided. A ledger press that
 *  names no run settles nothing by itself, as in the view. */
export function settledRun(d: PieceDecision, runs: PanelRun[]): PanelRun | null {
  const before = runs
    .filter(r => pieceKey(r.subject_table, r.subject_id) === d.piece && Date.parse(r.finished_at) < d.at)
    .sort((a, b) => Date.parse(b.finished_at) - Date.parse(a.finished_at))
  return before.find(r => d.runs.includes(r.id)) ?? (d.board ? before.find(r => r.gate === 'idea') : undefined) ?? null
}

export function calibrationRows(settled: Array<{ decision: PieceDecision; run: PanelRun }>, verdicts: Verdict[]): CalibrationRow[] {
  const byRun = new Map(settled.map(s => [s.run.id, s.decision]))
  return verdicts.flatMap(v => {
    const d = byRun.get(v.panel_run_id)
    if (!d) return []
    const agreed = v.verdict === 'pass' ? d.answer === 'approve' : v.verdict === 'kill' ? d.answer === 'decline' : null
    return [{ panel_run_id: v.panel_run_id, judge: v.judge, verdict: v.verdict, agreed }]
  })
}

export interface Calibration { rows: CalibrationRow[]; decisions: number; compared: number }

const PAGE = 1000, CHUNK = 100
type Page = PromiseLike<{ data: unknown; error: { message: string } | null }>

/** Every row, a page at a time: the database serves at most a thousand, and a short read would be a false score. */
async function all<T>(page: (from: number, to: number) => Page): Promise<T[]> {
  const out: T[] = []
  for (let at = 0; ; at += PAGE) {
    const { data, error } = await page(at, at + PAGE - 1)
    if (error || !Array.isArray(data)) throw new Error(`calibration_read_failed: ${error?.message ?? 'no rows returned'}`)
    out.push(...data as T[])
    if (data.length < PAGE) return out
  }
}
async function allIn<T>(ids: string[], page: (ids: string[], from: number, to: number) => Page): Promise<T[]> {
  const out: T[] = []
  for (let i = 0; i < ids.length; i += CHUNK) out.push(...await all<T>((from, to) => page(ids.slice(i, i + CHUNK), from, to)))
  return out
}

/** The report card's rows from the live records. Reads only, and throws on any failed read rather than score a part. */
export async function readCalibration(db: Pick<SupabaseClient, 'from'>): Promise<Calibration> {
  const [outcomes, ledger] = await Promise.all([
    all<OutcomeRow>((a, b) => db.from('idea_outcomes').select('id,week,doc,idea_id,outcome,decided_at').order('id', { ascending: true }).range(a, b)),
    // His own decisions only: an agent session's row is an observation (operatorAttribution in _editEvents.ts).
    all<LedgerDecision>((a, b) => db.from('content_edit_events').select('sequence_id,subject_table,subject_id,action,panel_run_id,occurred_at')
      .eq('actor', 'Krish').neq('confirmation_state', 'observation_only').in('action', Object.keys(LEDGER))
      .order('sequence_id', { ascending: true }).range(a, b)),
  ])
  const decisions = pieceDecisions(outcomes, ledger).filter(d => d.board || d.runs.length)
  const columns = 'id,gate,subject_table,subject_id,finished_at'
  const boardPieces = decisions.filter(d => d.board).map(d => d.piece.slice('content_ideas:'.length))
  const named = [...new Set(decisions.flatMap(d => d.runs))]
  const [ofPieces, ofNames] = await Promise.all([
    allIn<PanelRun>(boardPieces, (ids, a, b) => db.from('panel_runs').select(columns).eq('subject_table', 'content_ideas').eq('gate', 'idea')
      .in('subject_id', ids).order('id', { ascending: true }).range(a, b)),
    allIn<PanelRun>(named, (ids, a, b) => db.from('panel_runs').select(columns).in('id', ids).order('id', { ascending: true }).range(a, b)),
  ])
  const byPiece = new Map<string, PanelRun[]>()
  for (const r of new Map([...ofPieces, ...ofNames].map(r => [r.id, r])).values()) {
    const key = pieceKey(r.subject_table, r.subject_id)
    byPiece.set(key, [...(byPiece.get(key) ?? []), r])
  }
  const settled = decisions.flatMap(decision => {
    const run = settledRun(decision, byPiece.get(decision.piece) ?? [])
    return run ? [{ decision, run }] : []
  })
  const verdicts = await allIn<Verdict>(settled.map(s => s.run.id), (ids, a, b) => db.from('judge_verdicts').select('panel_run_id,judge,verdict')
    .in('panel_run_id', ids).order('sequence_id', { ascending: true }).range(a, b))
  return { rows: calibrationRows(settled, verdicts), decisions: decisions.length, compared: settled.length }
}
