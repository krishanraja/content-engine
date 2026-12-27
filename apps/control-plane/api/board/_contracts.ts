import { validCheck } from '../_checkedTime.js'
import { PLAN_DOC, planSwapsBody } from './_productionPlan.js'
import { createHash, timingSafeEqual } from 'node:crypto'
import type { VercelRequest } from '@vercel/node'
import { hasEngineAccess, operatorBearerAllowed } from '../_auth.js'
import { AUDIO_ID, audioBody } from './_audio.js'
import { scheduleBody } from './_weekSchedule.js'
import { SCHEDULE_CONFIG } from './_growthPlacement.js'
import weeklyEdition from '../../../../config/weekly-edition.json' with { type: 'json' }
import dailyNote from '../../../../config/daily-note.json' with { type: 'json' }

export const collections = ['ticks', 'links', 'edits', 'picks', 'queue', 'comments'] as const
export type Collection = typeof collections[number]
// Read-only views of his day decisions, which are stored in picks (board_documents takes no other collection without a
// migration): approvals lists his Approve scripts presses (config/teleprompter.json approval.collection, read by
// teleprompter_send.py), titles his Titles presses. Each is the picks documents of that kind; nothing writes to a view.
// The production gates (GATE_KINDS) are views too, so GET /api/board/<Monday>/storyboard (style, proof, cut) lists his
// presses on each gate, one per day: storyboard/<day> is the picks document <day>-storyboard.
// approvals carries his take-backs beside his approvals (17 Nov): teleprompter_send.py reads a take-back as a withdrawal.
export const views = { approvals: ['approve_scripts', 'take_back'], titles: 'titles', storyboard: 'sign_storyboard', style: 'pick_style', proof: 'approve_proof', cut: 'approve_cut', creative: 'sign_creative' } as const
export type View = keyof typeof views
export const MAX_HTML = 16 * 1024 * 1024
export const digest = (value: string | Uint8Array) => createHash('sha256').update(value).digest('hex')
export const canonical = (value: unknown): string => {
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`
  if (value && typeof value === 'object') return `{${Object.keys(value).sort().map(k => `${JSON.stringify(k)}:${canonical((value as Record<string, unknown>)[k])}`).join(',')}}`
  return JSON.stringify(value)
}
export function monday(value: string): boolean {
  const d = new Date(`${value}T00:00:00Z`)
  return /^\d{4}-\d{2}-\d{2}$/.test(value) && !isNaN(+d) && d.toISOString().slice(0, 10) === value && d.getUTCDay() === 1
}
export const validId = (id: string) => /^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,159}$/.test(id)
export const revision = (n: unknown) => Number.isSafeInteger(n) && Number(n) >= 0
/** Growth's key, `Bearer GROWTH_WRITEBACK_TOKEN`, or the engine operator's key. It opens only the board routes that ask
 *  for it in _handler.ts: it writes through posted, offdays, offday-posts, build and judge, and reads pieces, offdays,
 *  edition and week-package (whose answer carries Drive ids). Never a match while the variable is unset. */
export function growthWriter(req: VercelRequest): boolean {
  const token = process.env.GROWTH_WRITEBACK_TOKEN || ''
  const got = String(req.headers.authorization || '')
  const want = `Bearer ${token}`
  const same = Boolean(token) && got.length === want.length && timingSafeEqual(Buffer.from(got), Buffer.from(want))
  return same || operatorBearerAllowed(req)
}
export function actor(req: VercelRequest, operatorOnly = false): string | null {
  if (operatorBearerAllowed(req)) return 'engine_operator'
  if (operatorOnly || !hasEngineAccess(req)) return null
  if (!['GET', 'HEAD'].includes(req.method || '')) {
    const origins = ['https://content.krishraja.com', 'https://controlcenter.krishraja.com', process.env.APP_ORIGIN].filter(Boolean)
    if (!origins.includes(String(req.headers.origin || ''))) return null
  }
  return 'Krish'
}
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const object = (v: unknown): v is Record<string, unknown> => !!v && typeof v === 'object' && !Array.isArray(v)
const SHA256 = /^[a-f0-9]{64}$/
const TP_ID = /^[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}$/
// Krish's five presses on an idea (Krish, 2026-10-28: "pick an idea for a specific day AND add any optional comments
// easily, which can be saved, or I can: mark an idea as being useful in a future wider piece OR mark it as being an
// idea that should be stored for a future trend OR queue it for next week OR reject it"). The pick is picks/<day>; the
// other four are queue/<pick> with one of these uses (null takes a press back). Since 11 November they are four of the
// five outcomes (Krish, 2026-11-11: "filed away for later, rejected and learnt from, saved as a trend for a wider piece,
// improved for a future piece cue"; _gate.ts OUTCOME_OF_USE): next_week is Filed for later, not_for_us Rejected and
// learnt from, wider_piece_context (and the older track_over_time) Saved as a trend, improve Improved for a future piece.
export const PRESS_USES = ['wider_piece_context', 'track_over_time', 'next_week', 'not_for_us', 'improve'] as const
// The off days (Krish, 2026-10-28: "I'm happy to plan the Tuesday, Thursday, Saturday, and Sunday content within the
// Sunday ideas session if you give me a few options to approve as you do the Mon/wed/fri"): queue/off-<day>-<option>.
// Growth's off-day lane runs every day (Krish, 2026-10-29: "Mix wins: every day"), so its options may sit on any day;
// a piece he records stays a Tuesday, Thursday, Saturday or Sunday piece (recordedOffday).
// A refused subject's line on the ideas board (ideas.json vetoes): queue/veto-<the subject, lower case, dashed>.
export const VETO_ID = /^veto-[a-z0-9][a-z0-9-]{0,59}$/
export const OFFDAY_ID = /^off-(mon|tue|wed|thu|fri|sat|sun)-[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,59}$/
// Sunday is a rest day (Ruling, Krish, 2026-11-02: "Let's eliminate Sunday from Publishing anythign permanently").
const RECORDED_DAYS = ['tue', 'thu', 'sat']
// His decisions on a day's tab, stored in picks beside the day's pick: <day>-scripts (Approve scripts), <day>-titles
// (Titles), <day>-publish (Approve for publish) and <day>-reject-<asset> (Reject asset).
// The production gates on a day's tab (docs/PUBLISH_BOARDS.md, "The production gates on a day's tab"; Krish,
// 2026-11-04: "Can I select a visual style now that we have different style skills? Do I get shown mocks at the right
// moment?"): <day>-storyboard (Sign storyboard), <day>-style (Pick a style), <day>-proof (Approve or Reject the moving
// proof) and <day>-cut (Approve cut). Each is bound to the sha256 of what the tab showed him (GATE_KINDS, gateBody).
export const DECISION_ID = /^(mon|wed|fri)-(scripts|titles|publish|storyboard|style|proof|cut|reject-([a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}))$/
// The moving proof of any piece, on any day it is made for (Krish, 2026-11-18, on Tue 17's habits voiceover: the
// produce session filed the proof and the board had no press for it, because <day>-proof is a Monday, Wednesday and
// Friday name): picks/<day>-proof-<the piece id's first 8 hex>, kind approve_proof, one document a piece so two pieces
// on one day never write over each other's answer. The same gate body and the same write (gates.proof) as <day>-proof.
export const PROOF_ID = /^(mon|tue|wed|thu|fri|sat)-proof-([0-9a-f]{8})$/
// His Approve for publish on an off-day piece he records, once its final assets are made and filed (Krish, 2026-11-18:
// "once the final assets, covers, thumbnails are produced and filed in drive, that then replaces the mocks/proofs stage
// ... at which point I can press Publish"): picks/<tue|thu|sat>-publish, the same body and the same seal as a series
// day's (decisionBody, checkPublishBind, piece_manifest.py seal), so Growth's go-live schedules it as it does any piece.
export const OFFDAY_PUBLISH_ID = /^(tue|thu|sat)-(publish)$/
export const DECISION_KIND = { scripts: 'approve_scripts', titles: 'titles', publish: 'approve_publish', reject: 'reject_asset',
  storyboard: 'sign_storyboard', style: 'pick_style', proof: 'approve_proof', cut: 'approve_cut' } as const
/** Each production gate's press kind, and the key it is written under on the piece's making record (meta.making.gates). */
export const GATE_KINDS = { sign_storyboard: 'storyboard', pick_style: 'style', approve_proof: 'proof', approve_cut: 'final' } as const
export type GateKind = keyof typeof GATE_KINDS
export const STYLE_VERDICTS = ['picked', 'seen', 'not_for_us'] as const
export const PROOF_VERDICTS = ['approve', 'reject'] as const
const MODULE_ID = /^[a-z0-9][a-z0-9_.-]{0,79}$/
const words = (v: unknown) => typeof v === 'string' && v.trim().length > 0 && v.length <= 2000
/** A press on a production gate: the day's piece, the sha256 of what the tab showed, and what each gate needs.
 *  - sign_storyboard: approved true, the hash of the storyboard and expectations text shown.
 *  - pick_style: the hash of the styles.json shown; module (the picked motion style id) or null for "None of these",
 *    which needs his words (reason); his verdict on every style shown (verdicts), exactly one picked when he picked one.
 *  - approve_proof: the proof clip's file hash; verdict approve, or reject with his words.
 *  - approve_cut: approved true, the hash of the cut file shown (or of the cuts map, when both are), and cuts. */
function gateBody(kind: GateKind, body: Record<string, unknown>): boolean {
  if (!SHA256.test(String(body.sha256))) return false
  if (kind === 'sign_storyboard') return body.approved === true
  if (kind === 'approve_proof') {
    if (!(PROOF_VERDICTS as readonly unknown[]).includes(body.verdict)) return false
    if ('cut' in body && !(SCRIPT_CUTS as readonly unknown[]).includes(body.cut)) return false
    if (body.verdict === 'reject') return words(body.words)
    return !('words' in body) || body.words === null || words(body.words)
  }
  if (kind === 'approve_cut') {
    if (body.approved !== true) return false
    if (!('cuts' in body)) return true
    if (!keyed(body.cuts, SCRIPT_CUTS, x => SHA256.test(String(x)))) return false
    const cuts = body.cuts as Record<string, string>, shas = Object.values(cuts)
    // One cut shown: its own file hash. Both: the hash of the cuts map (canonical), so the press binds both files.
    return shas.length === 1 ? body.sha256 === shas[0] : body.sha256 === digest(canonical(cuts))
  }
  // pick_style
  const list = body.verdicts
  if (!Array.isArray(list) || list.length < 1 || list.length > 6) return false
  const seen = new Set<string>()
  for (const v of list) {
    if (!object(v) || Object.keys(v).some(k => !['module', 'verdict', 'sha256'].includes(k))) return false
    if (typeof v.module !== 'string' || !MODULE_ID.test(v.module) || seen.has(v.module)) return false
    if (!(STYLE_VERDICTS as readonly unknown[]).includes(v.verdict)) return false
    if ('sha256' in v && !SHA256.test(String(v.sha256))) return false
    seen.add(v.module)
  }
  const picked = list.filter(v => (v as Record<string, unknown>).verdict === 'picked')
  if (!('module' in body)) return false
  if (body.module === null) return picked.length === 0 && words(body.reason)
  return typeof body.module === 'string' && MODULE_ID.test(body.module) && picked.length === 1
    && (picked[0] as Record<string, unknown>).module === body.module
    && (!('reason' in body) || body.reason === null || words(body.reason))
}
// His Approve for send on the week's edition (contract 1.35.0, _edition.ts; Krish, 2026-11-25: one email a week,
// "makeyourmindup weekly", every Saturday at 08:00 New York, sent only on his press): picks/sat-edition, kind
// approve_send, the Saturday it sends on and the sha256 of the exact draft he read (edition_sha256), which the route binds
// to the draft as it stands (checkEditionBind, 409 edition_changed). approved false takes it back. Both names are rows in
// config/weekly-edition.json (board.press_doc, board.press_kind). His press only: a picks document with a kind is his.
export const EDITION_DOC: string = weeklyEdition.board.press_doc
export const EDITION_KIND: string = weeklyEdition.board.press_kind
// His Schedule the week (contract 1.40.0, _weekSchedule.ts; the Buffer plan of 8 Dec 2026, B1): picks/week-schedule,
// kind schedule_week, the week and the payload_sha256 of the exact set he saw, which the route binds to the set as the
// view builds it now (checkScheduleBind, 409 schedule_changed); approved false with a reason is Not this week. Both names
// are rows in config/week-schedule.json (board.press_doc, board.press_kind). His press only: a picks document with a kind
// is his.
export const SCHEDULE_DOC: string = SCHEDULE_CONFIG.board.press_doc
export const SCHEDULE_KIND: string = SCHEDULE_CONFIG.board.press_kind
// His Approve this Note on a day's stand-alone Substack Note (config/daily-note.json, _note.ts): picks/<day>-note, kind
// approve_note, the day, and the sha256 of the draft manifest and of the Note's own record, which the route binds to the
// Note as it is filed (checkNoteBind). approved false takes it back. His press only.
export const NOTE_KIND: string = dailyNote.board.press_kind
export const NOTE_DOC = /^(mon|tue|wed|thu|fri)-note$/
export function noteBody(id: string, body: Record<string, unknown>): boolean {
  const day = NOTE_DOC.exec(id)?.[1]
  if (!day || body.kind !== NOTE_KIND || body.day !== day || typeof body.approved !== 'boolean') return false
  if (Object.keys(body).some(k => !['kind', 'day', 'note_date', 'piece_id', 'approved', 'manifest_sha256', 'note_sha256', 'at'].includes(k))) return false
  const date = String(body.note_date), d = new Date(`${date}T00:00:00Z`)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || isNaN(+d) || d.toISOString().slice(0, 10) !== date || ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'][d.getUTCDay()] !== day) return false
  if (body.piece_id !== dailyNote.piece_id.replace('{date}', date)) return false
  return ['manifest_sha256', 'note_sha256'].every(k => (body.approved === false && !(k in body)) || SHA256.test(String(body[k])))
}
// His steer for the week's news (config/weekly-edition.json news.steer, _edition.ts readEditionSteer; Ruling, Krish,
// 2026-12-17: the control-center UI has a place to view and design Brain Food every week): picks/edition-steer, kind
// edition_steer, the Saturday it steers and two lists of candidate ids, keep and leave_out, at most news.steer.max_ids
// each. It names stories only: it sends, schedules and approves nothing. His press only: a picks document with a kind is
// his.
export const STEER_DOC: string = weeklyEdition.news.steer.doc
export const STEER_KIND: string = weeklyEdition.news.steer.kind
const STEER_ID = /^[A-Za-z0-9][A-Za-z0-9:_.-]{0,119}$/
export function steerBody(id: string, body: Record<string, unknown>): boolean {
  if (id !== STEER_DOC || body.kind !== STEER_KIND || body.day !== weeklyEdition.board.day || 'send' in body) return false
  if (Object.keys(body).some(k => !['kind', 'day', 'edition_date', 'keep', 'leave_out', 'at'].includes(k))) return false
  const date = String(body.edition_date)
  const d = new Date(`${date}T00:00:00Z`)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || isNaN(+d) || d.toISOString().slice(0, 10) !== date || d.getUTCDay() !== 6) return false
  const list = (v: unknown) => Array.isArray(v) && v.length <= weeklyEdition.news.steer.max_ids && v.every(x => typeof x === 'string' && STEER_ID.test(x))
    && new Set(v).size === v.length
  return list(body.keep) && list(body.leave_out)
}
export function editionBody(id: string, body: Record<string, unknown>): boolean {
  if (id !== EDITION_DOC || body.kind !== EDITION_KIND || body.day !== weeklyEdition.board.day || 'send' in body) return false
  if (Object.keys(body).some(k => !['kind', 'day', 'edition_date', 'approved', 'edition_sha256', 'at'].includes(k))) return false
  const date = String(body.edition_date)
  const d = new Date(`${date}T00:00:00Z`)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || isNaN(+d) || d.toISOString().slice(0, 10) !== date || d.getUTCDay() !== 6) return false
  if (typeof body.approved !== 'boolean') return false
  return body.approved === false ? (!('edition_sha256' in body) || SHA256.test(String(body.edition_sha256))) : SHA256.test(String(body.edition_sha256))
}
// His retrospective thoughts on a day's post (the Today view, layout A; Krish, 2026-10-29: "yes, go with A and your
// recommendations and my feedback"; 2026-10-30: "the two feedback buttons need to just be an open text box for my
// retrospective thoughts and feedback rather than Y/N buttons"): picks/<day>-feel, any day of the week, his words, with
// the older Liked or Not it press still read. The server files each save as one taste_reports row (afterPress).
// His one press on the week's filler (Ruling, Krish, 2026-10-30: "approve the week's mix once, let Growth fill it"):
// picks/mix, the mix by day exactly as the board showed it and its sha256. Growth reads it with the week's pieces
// (readPieces) and makes and posts within it; a piece he records keeps its own press on its exact words.
export const MIX_ID = 'mix'
const MIX_DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
export function mixBody(body: Record<string, unknown>): boolean {
  const days = body.days
  return body.kind === 'mix' && typeof body.approved === 'boolean' && SHA256.test(String(body.mix_sha256)) && !('send' in body)
    && !!days && typeof days === 'object' && !Array.isArray(days) && Object.keys(days).length > 0
    && Object.entries(days as Record<string, unknown>).every(([d, v]) => MIX_DAYS.includes(d) && Array.isArray(v) && v.length > 0 && v.length <= 12
      && v.every(x => typeof x === 'string' && x.length > 0 && x.length <= 200))
    && (!('note' in body) || body.note === null || typeof body.note === 'string' && body.note.length <= 2000)
}
export const FEEL_ID = /^(mon|tue|wed|thu|fri|sat|sun)-feel(?:-[1-9])?$/
export const FEELS = ['liked', 'not_it'] as const
export function feelBody(id: string, body: Record<string, unknown>): boolean {
  const m = FEEL_ID.exec(id)
  const words = typeof body.note === 'string' && body.note.trim().length > 0
  return !!m && body.kind === 'feel' && body.day === m[1] && !('send' in body)
    && ('feel' in body ? (FEELS as readonly unknown[]).includes(body.feel) : words)
    && (!('piece_id' in body) || typeof body.piece_id === 'string' && UUID.test(body.piece_id))
    && (!('title' in body) || typeof body.title === 'string' && body.title.length <= 300)
    && (!('note' in body) || body.note === null || typeof body.note === 'string' && body.note.length <= 2000)
}
// His scores for a piece (Krish, 2026-10-29: "allow me to add a score out of 10 for narrative quality and production
// quality"), pressed on a day tab or in the Archive: picks/score-<piece uuid>. The server files each save as one
// piece_scores row (afterPress); the document keeps his latest press for the board to show.
export const SCORE_ID = /^score-([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/
export const SCORE_BASES = ['at_publish', 'hindsight'] as const
// Layout v4 (Krish, 2026-11-07: "It also doesn't allow me to give feedback for every day of publishing stuff last week,
// say, for example, the off days"): a post with no piece yet (an off-day post) is scored on the board as
// picks/score-<date>[-<slot>], with its date and title; it files no piece_scores row until it has a piece.
export const SCORE_DATE_ID = /^score-(\d{4}-\d{2}-\d{2})(?:-([a-z0-9][a-z0-9_-]{0,39}))?$/
const SCORE_DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat']
export function scoreBody(id: string, body: Record<string, unknown>): boolean {
  const m = SCORE_ID.exec(id)
  const dated = SCORE_DATE_ID.exec(id)
  const mark = (v: unknown) => Number.isSafeInteger(v) && Number(v) >= 1 && Number(v) <= 10
  const common = body.kind === 'scores' && mark(body.narrative) && mark(body.production)
    && (SCORE_BASES as readonly unknown[]).includes(body.basis) && !('send' in body)
    && (!('note' in body) || body.note === null || typeof body.note === 'string' && body.note.length <= 4000)
    && (!('day' in body) || SCORE_DAYS.includes(String(body.day)))
  if (m) return common && body.piece_id === m[1]
  if (!dated || !common) return false
  const day = new Date(`${dated[1]}T00:00:00Z`)
  return !isNaN(+day) && day.toISOString().slice(0, 10) === dated[1] && body.date === dated[1]
    && typeof body.title === 'string' && body.title.trim().length > 0 && body.title.length <= 300 && !/[\x00-\x1f\x7f]/.test(body.title)
    && (!('piece_id' in body) || typeof body.piece_id === 'string' && UUID.test(body.piece_id))
}
// Layout v4's Creative step (docs/PUBLISH_BOARDS.md, "Layout v4"; Krish, 2026-11-07: "I want to be able to answer all
// the questions up front on what we should do in terms of creative production... It's important we have mockups and
// really clear ideas before full production"): picks/<day>-creative, any day Monday to Saturday. Sign creative carries
// his pick in each of the four sections, bound to the sha256 of the sheet shown; Change it carries his words.
export const CREATIVE_ID = /^(mon|tue|wed|thu|fri|sat)-creative$/
export const CREATIVE_PICKS = ['opener', 'captions', 'motion', 'thumbnail'] as const
const PICK_VALUE = /^[a-z0-9][a-z0-9_.-]{0,79}$/
export function creativeBody(id: string, body: Record<string, unknown>): boolean {
  const m = CREATIVE_ID.exec(id)
  if (!m || body.kind !== 'sign_creative' || body.day !== m[1] || 'send' in body) return false
  if (!(typeof body.piece_id === 'string' && UUID.test(body.piece_id)) || !SHA256.test(String(body.sha256))) return false
  if (typeof body.approved !== 'boolean') return false
  const picks = body.picks
  if (!object(picks) || Object.keys(picks).some(k => !(CREATIVE_PICKS as readonly string[]).includes(k))
    || Object.values(picks).some(v => typeof v !== 'string' || !PICK_VALUE.test(v))) return false
  if ('storyboard_sha256' in body && !SHA256.test(String(body.storyboard_sha256))) return false
  if ('shown' in body && !(Array.isArray(body.shown) && body.shown.length <= 6 && body.shown.every(x => typeof x === 'string' && MODULE_ID.test(x)))) return false
  const said = 'words' in body && body.words !== null
  if (said && !words(body.words)) return false
  if (body.approved === false) return said
  // Signed: one pick in every section, the motion pick a style the sheet showed, and the storyboard hash ve binds.
  return CREATIVE_PICKS.every(k => k in picks) && MODULE_ID.test(String(picks.motion)) && SHA256.test(String(body.storyboard_sha256))
    && (!('shown' in body) || (body.shown as string[]).includes(String(picks.motion)))
}
// One yes anywhere (Ruling, Krish, 2026-11-02: "yes, start with one yes anywhere"; "the reason I dont press approve is
// cos this board is crap and outdated all the time, and yet you refuse to do work until i press approve"). His yes to
// a day is one record readable by the board, the piece manifest and Growth's scheduler, from either place he gives it:
//   picks/yes-<day>-board  his press on the board (Yes, or Undo), written only through his own login;
//   picks/yes-<day>-words  his exact typed words from a session, carried by the engine with when and where he typed
//                          them and the session link, so it can never pass for a press he did not make.
// The later of the two by `at` is his answer for the day; his Undo on the board beats an earlier chat yes.
export const YES_ID = /^yes-(mon|tue|wed|thu|fri|sat|sun)-(board|words)$/
export function yesBody(id: string, body: Record<string, unknown>): boolean {
  const m = YES_ID.exec(id)
  if (!m || body.kind !== 'yes' || body.day !== m[1] || body.via !== m[2] || typeof body.approved !== 'boolean' || 'send' in body) return false
  if (!validCheck(body.at)) return false
  if (m[2] === 'board') return !('words' in body) || body.words === null || typeof body.words === 'string' && body.words.length <= 2000
  // From his words: the words themselves, verbatim, when and where he typed them, and the session they came from.
  return body.approved === true && typeof body.words === 'string' && body.words.trim().length > 0 && body.words.length <= 2000
    && typeof body.said_at === 'string' && Number.isFinite(Date.parse(body.said_at))
    && oneLine(body.said_where, 300) && typeof body.session_ref === 'string' && /^https:\/\/[^\s]{1,290}$/.test(body.session_ref)
}
// Typed approval, for a narrative lock or a piece's scripts only (Ruling, Krish, 2026-11-12: "Scripts and locks only.
// Typed approval counts for locking a story and approving a script; putting an idea on the publish board still needs
// your press, so that gate is unchanged."). A session carries his exact typed words, verbatim, with when and where he
// typed them and the session link, as one board document per day and decision:
//   picks/<day>-lock-words     kind sign_lock, bound to the lock he approved (lock_path, lock_sha256: making.py
//                              lock_body_hash of the words above his signature);
//   picks/<day>-scripts-words  kind approve_scripts, with the exact words of each cut (texts) as the Approve scripts
//                              press carries them; the server sends them to Teleprompter as it does for the press.
// The board shows each as "Approved in your words". Nothing else counts from a session: his Approve on an idea (the ideas
// gate), any other decision and taking an approval back stay his presses alone (hisOnlyRefusal).
// Any day a piece is placed on (Ruling, Krish, 2026-11-13: he moved the data-centres piece to Tue 17 with place_piece;
// a piece on an off day is still a piece, and its lock and scripts are approved the same way).
// One document per piece, never per day (Ruling, Krish, 2026-11-17: board feedback is done to every day): Tue 17 held two
// pieces, and his approval of one piece's scripts sat in the one picks/tue-scripts-words the other piece's approval
// would overwrite. A new approval is picks/<day>-<lock|scripts>-words-<the piece id's first 8 hex> (wordsDocId); the
// unsuffixed name stays readable, for the approvals saved under it before 17 Nov.
export const WORDS_ID = /^(mon|tue|wed|thu|fri|sat)-(lock|scripts)-words(?:-([0-9a-f]{8}))?$/
/** The typed-approval document of one piece's lock or scripts on its day. */
export function wordsDocId(day: string, what: 'lock' | 'scripts', pieceId: string): string {
  return `${day}-${what}-words-${pieceId.toLowerCase().slice(0, 8)}`
}
export const WORDS_KIND = { lock: 'sign_lock', scripts: 'approve_scripts' } as const
/** A typed approval as the session wrote it: without the `send` answer the server adds once it has tried his Teleprompter
 *  (afterPress). wordsBody refuses `send` from a session; read back, the server's own answer must not unmake his approval
 *  (Tue 17 Nov's voiceover approval, picks/tue-scripts-words, carried a held send and stopped counting). */
export function asWritten(body: Record<string, unknown>): Record<string, unknown> {
  const { send, ...rest } = body
  return object(send) && send.by === 'content-engine server' ? rest : body
}
const LOCK_PATH = /^docs\/plans\/\d{4}-\d{2}-\d{2}-week\/narrative-lock-(mon|tue|wed|thu|fri|sat)\.md$/
/** His words as a session carries them: verbatim, when and where he typed them, and the session they came from. */
export function saidInWords(body: Record<string, unknown>): boolean {
  return typeof body.words === 'string' && body.words.trim().length > 0 && body.words.length <= 2000
    && typeof body.said_at === 'string' && Number.isFinite(Date.parse(body.said_at))
    && oneLine(body.said_where, 300) && typeof body.session_ref === 'string' && /^https:\/\/[^\s]{1,290}$/.test(body.session_ref)
}
/** His words name an approval: approve, approved, approval, sign or signed, said as a word (Ruling, Krish, 2026-11-17:
 *  a typed approval carried from a session counts only when his words name it; "ready in teleprompter for me" was carried
 *  as an approval of Tue 17's voiceover script and he never meant it as one). The board's own presses say "approve",
 *  "approve_edited" or "Signed.", so they pass. */
export const APPROVAL_WORDS = /(?:^|[^a-z])(?:approv(?:e|ed|es|ing|al)|sign(?:ed|s)?)(?![a-z])/i
export function namesApproval(words: unknown): boolean {
  return typeof words === 'string' && APPROVAL_WORDS.test(words)
}
/** A narrative lock may also be approved in words that say to lock it ("Yes, lock it."). */
export const LOCK_WORDS = /(?:^|[^a-z])(?:approv(?:e|ed|es|ing|al)|sign(?:ed|s)?|lock(?:ed|s)?)(?![a-z])/i
/** His words name taking an approval back (to edit it, reopen it or withdraw it). */
export const TAKE_BACK_WORDS = /(?:^|[^a-z])(?:take\b.{0,30}\bback|undo|re-?open|unapprov(?:e|ed)|withdraw(?:n)?|revoke|edit)(?![a-z])/i
export function namesTakeBack(words: unknown): boolean {
  return typeof words === 'string' && TAKE_BACK_WORDS.test(words)
}

export function wordsBody(id: string, body: Record<string, unknown>): boolean {
  const m = WORDS_ID.exec(id)
  if (!m || body.day !== m[1] || body.via !== 'words' || body.approved !== true || 'send' in body) return false
  if (!(m[2] === 'lock' ? typeof body.words === 'string' && LOCK_WORDS.test(body.words) : namesApproval(body.words))) return false
  if (body.kind !== WORDS_KIND[m[2] as keyof typeof WORDS_KIND]) return false
  if (typeof body.piece_id !== 'string' || !UUID.test(body.piece_id)) return false
  if (m[3] && !body.piece_id.toLowerCase().startsWith(m[3])) return false
  if (typeof body.at !== 'string' || !Number.isFinite(Date.parse(body.at)) || !saidInWords(body)) return false
  if (m[2] === 'lock') {
    const path = LOCK_PATH.exec(String(body.lock_path))
    return Boolean(path) && path![1] === m[1] && SHA256.test(String(body.lock_sha256))
  }
  return scriptsBody(body)
}
// Taking his approval back (Ruling, Krish, 2026-11-17: he gets a take-back press on any approval, and his typed words
// carried from a session can take one back too): picks/<day>-<lock|scripts>-back-<the piece id's first 8 hex>, kind
// take_back, approved false. Any approval of that piece's lock or scripts made at or before its `at` stops counting
// (takenBackAt); a newer approval counts again. Teleprompter keeps what it has (nothing there is ever deleted), and
// teleprompter_send.py reads it as a withdrawal. His press, or his words carried from a session that name taking it back.
export const BACK_ID = /^(mon|tue|wed|thu|fri|sat)-(lock|scripts)-back-([0-9a-f]{8})$/
export function backDocId(day: string, what: 'lock' | 'scripts', pieceId: string): string {
  return `${day}-${what}-back-${pieceId.toLowerCase().slice(0, 8)}`
}
export function backBody(id: string, body: Record<string, unknown>): boolean {
  const m = BACK_ID.exec(id)
  if (!m || body.kind !== 'take_back' || body.what !== m[2] || body.day !== m[1] || body.approved !== false || 'send' in body) return false
  if (typeof body.piece_id !== 'string' || !UUID.test(body.piece_id) || !body.piece_id.toLowerCase().startsWith(m[3])) return false
  if (typeof body.at !== 'string' || !Number.isFinite(Date.parse(body.at))) return false
  if (body.via === 'words') return saidInWords(body) && namesTakeBack(body.words)
  return body.via === undefined && (body.words === undefined || (typeof body.words === 'string' && body.words.length <= 2000))
}
/** When his approval of a piece's lock or scripts was last taken back (ms), or -Infinity. An approval made at or before
 *  it no longer counts. */
export function takenBackAt(picks: Array<{ doc_id: string; body: unknown; updated_by?: string | null }>, what: 'lock' | 'scripts', pieceId: string): number {
  const id = pieceId.toLowerCase()
  let at = -Infinity
  for (const p of picks) {
    const m = BACK_ID.exec(p.doc_id)
    if (!m || m[2] !== what || !object(p.body) || String(p.body.piece_id || '').toLowerCase() !== id || !backBody(p.doc_id, p.body)) continue
    if (p.body.via !== 'words' && p.updated_by !== undefined && p.updated_by !== null && p.updated_by !== 'Krish') continue
    at = Math.max(at, Date.parse(String(p.body.at)))
  }
  return at
}

// "It's live" (Krish, 2026-11-12: "How do I indicate that Tuesday the 10th was posted correctly?"): picks/live-<day>,
// the posts he marked live on that day, each with its link and the channels it went out on, appended only by the board's
// own live route (_itsLive.ts recordLive); a plain write of the document is refused (live_is_its_own_press).
export const LIVE_ID = /^live-(mon|tue|wed|thu|fri|sat|sun)$/
const LIVE_CHANNEL = /^[a-z][a-z-]{0,30}$/
export function liveBody(id: string, body: Record<string, unknown>): boolean {
  const m = LIVE_ID.exec(id)
  if (!m || body.kind !== 'live' || body.day !== m[1] || 'send' in body || !Array.isArray(body.posts)) return false
  if (body.posts.length < 1 || body.posts.length > 40) return false
  return body.posts.every(p => object(p) && Object.keys(p).every(k => ['channels', 'url', 'at', 'by', 'piece_id', 'option', 'title', 'note'].includes(k))
    && Array.isArray(p.channels) && p.channels.length >= 1 && p.channels.length <= 12 && new Set(p.channels).size === p.channels.length
    && p.channels.every(c => typeof c === 'string' && LIVE_CHANNEL.test(c))
    && typeof p.url === 'string' && p.url.length <= 2048 && /^https:\/\/[^\s]+$/.test(p.url)
    && typeof p.at === 'string' && Number.isFinite(Date.parse(p.at)) && p.by === 'Krish'
    && (('piece_id' in p) !== ('option' in p))
    && (!('piece_id' in p) || typeof p.piece_id === 'string' && UUID.test(p.piece_id))
    && (!('option' in p) || typeof p.option === 'string' && OFFDAY_ID.test(p.option) && p.option.startsWith(`off-${m[1]}-`))
    && (!('title' in p) || oneLine(p.title, 300)) && (!('note' in p) || typeof p.note === 'string' && p.note.length <= 2000))
}
// The three video sign-offs, one review card each on his board (Ruling, Krish, 2026-11-12; _signOffs.ts, contract
// 1.11.0): picks/signoff-<card>, his presses on its samples appended, written only through POST /api/board/<Monday>/
// sign-off as Krish (hisOnlyRefusal keeps every other writer out: a picks document with a kind is his).
export const SIGN_OFF_ID = /^signoff-(sfx|golden|gate2)$/
/** The most presses one card's record keeps in a week (append only; one more is refused). */
export const MAX_SIGN_OFF_PRESSES = 200
export const SIGN_OFF_WORDS_MAX = 2000
const SIGN_OFF_SHA = /^[a-f0-9]{64}$/
/** One sign-off record's shape: kind sign_off, the card, and its presses. */
export function signOffBody(id: string, body: Record<string, unknown>): boolean {
  const m = SIGN_OFF_ID.exec(id)
  if (!m || body.kind !== 'sign_off' || body.card !== m[1] || !Array.isArray(body.presses) || body.presses.length > MAX_SIGN_OFF_PRESSES) return false
  if (Object.keys(body).some(k => !['kind', 'card', 'presses'].includes(k))) return false
  return body.presses.every(p => object(p) && p.card === m[1] && typeof p.item === 'string' && p.item.length > 0 && p.item.length <= 64
    && (p.verdict === 'approve' || p.verdict === 'not_this') && SIGN_OFF_SHA.test(String(p.sha256)) && p.by === 'Krish'
    && typeof p.at === 'string' && Number.isFinite(Date.parse(p.at))
    && (p.words === null || (typeof p.words === 'string' && p.words.length <= SIGN_OFF_WORDS_MAX))
    && Object.keys(p).every(k => ['card', 'item', 'verdict', 'sha256', 'words', 'at', 'by'].includes(k)))
}
export const SCRIPT_CUTS = ['long', 'short', 'feature'] as const
export const TITLE_SURFACES = ['long_title', 'short_title', 'long_thumbnail', 'short_thumbnail'] as const
const oneLine = (v: unknown, max: number) => typeof v === 'string' && v.trim().length > 0 && v.length <= max && !/[\x00-\x1f\x7f]/.test(v)
/** An object whose keys are some of `keys` (at least one) and whose every value passes `ok`. */
function keyed(v: unknown, keys: readonly string[], ok: (x: unknown) => boolean): v is Record<string, unknown> {
  return object(v) && Object.keys(v).length > 0 && Object.entries(v).every(([k, x]) => keys.includes(k) && ok(x))
}
/** A day decision (DECISION_ID): what each of his presses on a day's tab must carry. The server adds send to an
 *  approval of scripts, so a write that brings its own is refused. */
function decisionBody(id: string, body: Record<string, unknown>): boolean {
  const m = DECISION_ID.exec(id) ?? OFFDAY_PUBLISH_ID.exec(id)
  if (!m || body.day !== m[1] || 'send' in body) return false
  const kind = m[2].startsWith('reject-') ? DECISION_KIND.reject : DECISION_KIND[m[2] as Exclude<keyof typeof DECISION_KIND, 'reject'>]
  if (body.kind !== kind) return false
  const piece = typeof body.piece_id === 'string' && UUID.test(body.piece_id)
  if (kind === 'titles') return (!('piece_id' in body) || piece) && keyed(body.picks, TITLE_SURFACES, x => oneLine(x, 300))
  if (!piece) return false
  if (Object.hasOwn(GATE_KINDS, kind)) return gateBody(kind as GateKind, body)
  if (kind === 'approve_publish') return typeof body.approved === 'boolean' && (!('manifest_sha256' in body) || (typeof body.manifest_sha256 === 'string' && SHA256.test(body.manifest_sha256)))
  if (kind === 'reject_asset') {
    return body.asset === m[3] && oneLine(body.label, 300) && typeof body.reason === 'string' && body.reason.trim().length > 0 && body.reason.length <= 4000
      && (!('drive_id' in body) || /^[A-Za-z0-9_-]{10,80}$/.test(String(body.drive_id)))
      && (!('at_ms' in body) || Number.isSafeInteger(body.at_ms) && Number(body.at_ms) >= 0 && Number(body.at_ms) <= 86_400_000)
      && (!('formats' in body) || Array.isArray(body.formats) && body.formats.length <= 16 && body.formats.every(f => typeof f === 'string' && /^[a-z][a-z0-9_]{1,40}$/.test(f)))
  }
  // approve_scripts: the exact words of each cut he approved (texts), as he saw them on the Drafts step, with the
  // Teleprompter names they go under; scripts, when given, is the hash of each (the server checks it, or fills it).
  if (typeof body.approved !== 'boolean') return false
  if (body.approved === false) return true
  return scriptsBody(body)
}
/** His Approve proof or Reject on a piece's own proof document (PROOF_ID): the day it names, the piece whose id it names,
 *  and the proof gate's body (gateBody: the clip's sha256, approve, or reject with his words). */
function proofDecision(id: string, body: Record<string, unknown>): boolean {
  const m = PROOF_ID.exec(id)
  if (!m || body.day !== m[1] || body.kind !== 'approve_proof' || 'send' in body) return false
  if (typeof body.piece_id !== 'string' || !UUID.test(body.piece_id) || !body.piece_id.toLowerCase().startsWith(m[2])) return false
  return gateBody('approve_proof', body)
}
/** The words of an approval of scripts: each cut's text, its Teleprompter title and the folder they go in. */
function scriptsBody(body: Record<string, unknown>): boolean {
  const cuts = object(body.texts) ? Object.keys(body.texts) : []
  const same = (v: unknown) => object(v) && Object.keys(v).every(k => cuts.includes(k))
  return keyed(body.texts, SCRIPT_CUTS, x => typeof x === 'string' && x.trim().length > 0 && x.length <= 100_000)
    && keyed(body.titles, SCRIPT_CUTS, x => oneLine(x, 200)) && same(body.titles) && Object.keys(body.titles as object).length === cuts.length
    && (!('scripts' in body) || keyed(body.scripts, SCRIPT_CUTS, x => SHA256.test(String(x))) && same(body.scripts))
    && oneLine(body.folder_title, 200) && (!('folder_id' in body) || TP_ID.test(String(body.folder_id)))
    && (!('script_ids' in body) || keyed(body.script_ids, SCRIPT_CUTS, x => TP_ID.test(String(x))) && same(body.script_ids))
}
export function validBody(collection: string, id: string, body: unknown): boolean {
  if (!validId(id) || !object(body) || Buffer.byteLength(JSON.stringify(body)) > 256 * 1024) return false
  if ('at' in body && (typeof body.at !== 'string' || !Number.isFinite(Date.parse(body.at)))) return false
  const day = (v: unknown) => ['mon', 'wed', 'fri'].includes(String(v))
  // A box may sit on any day: an off-day post has its own boxes (2026-10-30).
  const anyDay = (v: unknown) => ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'].includes(String(v))
  const text = (k: string, max = 150000) => typeof body[k] === 'string' && (body[k] as string).length <= max
  if (collection === 'ticks') return typeof body.done === 'boolean' && anyDay(body.day) && text('piece_id', 100) && text('step', 80) && text('label', 300) && id === `${body.day}-${body.step}`
  if (collection === 'links') return day(id) && ['article', 'youtube'].every(k => text(k, 2048) && (!body[k] || /^https?:\/\//.test(body[k] as string)))
  if (collection === 'edits') return text('text') && day(body.day) && text('item', 100) && id === `${body.day}-${body.item}`
  // His pick for a day, with his optional saved note; or one of his decisions on a day's tab (decisionBody).
  if (collection === 'picks' && (YES_ID.test(id) || body.kind === 'yes')) return yesBody(id, body)
  if (collection === 'picks' && (LIVE_ID.test(id) || body.kind === 'live')) return liveBody(id, body)
  if (collection === 'picks' && (SIGN_OFF_ID.test(id) || body.kind === 'sign_off')) return signOffBody(id, body)
  if (collection === 'picks' && FEEL_ID.test(id)) return feelBody(id, body)
  if (collection === 'picks' && (id === MIX_ID || body.kind === 'mix')) return id === MIX_ID && mixBody(body)
  if (collection === 'picks' && (CREATIVE_ID.test(id) || body.kind === 'sign_creative')) return creativeBody(id, body)
  // His Approve for send on the week's edition (picks/sat-edition, kind approve_send; contract 1.35.0).
  if (collection === 'picks' && (id === EDITION_DOC || body.kind === EDITION_KIND)) return editionBody(id, body)
  // His Approve this Note on a day's stand-alone Substack Note (picks/<day>-note, kind approve_note; _note.ts).
  if (collection === 'picks' && (NOTE_DOC.test(id) || body.kind === NOTE_KIND)) return noteBody(id, body)
  // His steer for the week's news (picks/edition-steer, kind edition_steer; Ruling, Krish, 2026-12-17).
  if (collection === 'picks' && (id === STEER_DOC || body.kind === STEER_KIND)) return steerBody(id, body)
  // His Schedule the week, or Not this week, on the week's schedule (picks/week-schedule, kind schedule_week; contract
  // 1.40.0, _weekSchedule.ts): the week and the payload_sha256 of the set he signed, or one reason chip.
  if (collection === 'picks' && (id === SCHEDULE_DOC || body.kind === SCHEDULE_KIND)) return scheduleBody(id, body)
  // His pick of an off-day post's voice or track (picks/audio-<voice|bed>-<item>; contract 1.20.0, _audio.ts).
  if (collection === 'picks' && (AUDIO_ID.test(id) || body.kind === 'audio_pick')) return audioBody(id, body)
  // His swaps on a piece's production plan (picks/plan-<8 hex>, kind plan_swaps, bound to the plan's sha256; contract
  // 1.25.0, _productionPlan.ts). His press only: a picks document with a kind is his.
  if (collection === 'picks' && (PLAN_DOC.test(id) || body.kind === 'plan_swaps')) return planSwapsBody(id, body)
  // His typed approval of a lock or of scripts (WORDS_ID); "via: words" anywhere else is refused, so a session's words
  // never stand as one of his presses.
  // A new approval goes under its piece's own name (wordsDocId: <day>-<lock|scripts>-words-<8 hex>). The bare day-wide name
  // is refused for writes: on 17 Nov one piece's approval was written over another's under picks/tue-scripts-words. Saved
  // ones are still read (typedApproval).
  if (collection === 'picks' && WORDS_ID.test(id)) return Boolean(WORDS_ID.exec(id)?.[3]) && wordsBody(id, body)
  if (collection === 'picks' && BACK_ID.test(id)) return backBody(id, body)
  if (collection === 'picks' && body.via === 'words') return false
  if (collection === 'picks' && PROOF_ID.test(id)) return proofDecision(id, body)
  if (collection === 'picks' && OFFDAY_PUBLISH_ID.test(id)) return decisionBody(id, body)
  if (collection === 'picks' && DECISION_ID.test(id)) return decisionBody(id, body)
  if (collection === 'picks' && (SCORE_ID.test(id) || SCORE_DATE_ID.test(id) || body.kind === 'scores')) return scoreBody(id, body)
  // His Approve on a publishing day's idea: the idea it names (idea_id), and the hash of the words he saw
  // (option_sha256, worked out again by preparePress from so_what and story).
  if (collection === 'picks') return day(id) && day(body.day) && text('pick', 160) && text('story') && !('kind' in body)
    && (!('note' in body) || body.note === null || text('note', 2000))
    && (!('idea_id' in body) || body.idea_id === null || typeof body.idea_id === 'string' && UUID.test(body.idea_id))
    && (!('so_what' in body) || text('so_what', 4000)) && (!('option_sha256' in body) || SHA256.test(String(body.option_sha256)))
  // A Combine tap on the Queue tab's "Could combine" card: his choice only, recorded as queue/combine-<n>; the next
  // session runs synthesize on his word (Krish, 2026-10-21: nothing in the queue is combined without it).
  if (collection === 'queue' && body.combine !== undefined) return /^combine-\d{1,3}$/.test(id) && body.combine === true && body.pick === id
    && Array.isArray(body.members) && body.members.length >= 2 && body.members.length <= 5
    && body.members.every(m => typeof m === 'string' && UUID.test(m)) && new Set(body.members).size === body.members.length
  // An off-day option he approved or skipped: queue/off-<day>-<option>, bound to the copy he was shown (copy_sha256).
  // His comment on any option (Krish, 2026-10-31: every option takes a comment box) rides as its note: with his Approve
  // or Skip, alone on an option he has not pressed (approved null), or added to one he pressed (note_only: the handler
  // keeps the press as saved and only the note changes, so nothing it did runs again).
  // His verdicts on an off-day option, side by side (Ruling, Krish, 2026-11-01: "Mock looks right, lock it and build
  // it"; he asked for "Ideas and a suggested creative direction to approve or improve or flat out reject for a
  // reason"): the idea, the direction and the mock Growth returns, each {verdict, words, sha256, at, shown}. Improve
  // and Reject carry his words (required), and each side is bound to what it showed him (sha256).
  if (collection === 'queue' && OFFDAY_ID.test(id) && (OFFDAY_SIDES.some(k => k in body) || object(body.note))) return offdayVerdicts(id, body)
  if (collection === 'queue' && (OFFDAY_ID.test(id) || body.use === 'offday')) {
    const words = typeof body.note === 'string' && body.note.trim().length > 0
    return OFFDAY_ID.test(id) && body.use === 'offday'
    && body.pick === id && id.startsWith(`off-${String(body.day)}-`)
    && (typeof body.approved === 'boolean' || body.approved === null && words && body.kind === undefined)
    && SHA256.test(String(body.copy_sha256)) && ['format', 'source', 'option_id'].every(k => !(k in body) || text(k, 1000))
    && (!('note' in body) || body.note === null || text('note', 2000))
    && (!('note_only' in body) || body.note_only === true && typeof body.note === 'string')
    && !('send' in body) && (body.kind === undefined || recordedOffday(body))
  }
  // One of the four presses on an idea (PRESS_USES), or null to take it back: queue/<pick>, his optional note (a
  // theme or a note for a wider piece), his reason on a Reject (required, so every rejection carries his words to learn
  // from), and the Monday a Next week mark is for.
  if (collection === 'queue' && 'use' in body) return body.pick === id && text('pick', 160) && typeof body.queued === 'boolean'
    && (body.use === null || (PRESS_USES as readonly unknown[]).includes(body.use))
    && ['note', 'reason'].every(k => !(k in body) || body[k] === null || text(k, 2000)) && (!('theme' in body) || body.theme === null || text('theme', 120))
    // A No pressed on Control Center's one list (via 'list') carries no words, and none are made up for it: a
    // reason is his typed words or absent, never a line written for him (Ruling, Krish, 2026-11-03: Control Center's
    // Content tab approves ideas).
    && (!('via' in body) || body.via === 'list')
    && (body.use !== 'not_for_us' || typeof body.reason === 'string' && body.reason.trim().length > 0 || body.via === 'list')
    // Improved for a future piece is his note: the cue a future slate reads.
    && (body.use !== 'improve' || typeof body.note === 'string' && body.note.trim().length > 0)
    && (!('option_sha256' in body) || SHA256.test(String(body.option_sha256)))
    && (body.use === 'next_week' ? monday(String(body.target_week)) : !('target_week' in body) || body.target_week === null)
  // "Offer it again" on a veto line (the ideas quality plan, item 1): queue/veto-<subject>, the subject he gives back.
  if (collection === 'queue' && 'unveto' in body) return VETO_ID.test(id) && body.pick === id && body.queued === false && text('unveto', 120)
  if (collection === 'queue') return text('pick', 160) && typeof body.queued === 'boolean'
  if (collection === 'comments') return text('text', 30000) && text('thread_id', 160) && validId(String(body.thread_id)) && text('anchor', 160) && validId(String(body.anchor))
    && commentExtras(body)
  return false
}
export const OFFDAY_SIDES = ['idea', 'direction', 'mock'] as const
// The five outcomes on an off-day option's idea (Krish, 2026-11-11): approve, next_week (Filed for later), reject,
// trend (Saved as a trend, his words name it) and improve. The direction and the mock take approve, improve and reject.
export const OFFDAY_VERDICTS = ['approve', 'improve', 'reject', 'next_week', 'trend'] as const
function offdayVerdicts(id: string, body: Record<string, unknown>): boolean {
  const line = (v: unknown, max: number) => typeof v === 'string' && v.length > 0 && v.length <= max
  if (body.use !== 'offday' || body.pick !== id || !id.startsWith(`off-${String(body.day)}-`) || 'send' in body || 'kind' in body
    || 'approved' in body) return false
  // His open words on the option (Krish, 2026-11-02: "feedback on anything in open text format"), exactly as typed.
  if ('note' in body && body.note !== null && !(object(body.note) && Object.keys(body.note).every(k => ['words', 'at'].includes(k))
    && typeof body.note.words === 'string' && body.note.words.trim().length > 0 && body.note.words.length <= 2000)) return false
  if (!SHA256.test(String(body.copy_sha256)) || !['format', 'source', 'option_id'].every(k => !(k in body) || line(body[k], 1000))) return false
  if ('week' in body && !(typeof body.week === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(body.week))) return false
  const sides = OFFDAY_SIDES.filter(k => k in body)
  return (sides.length > 0 || object(body.note)) && sides.every(k => {
    const v = body[k]
    if (!object(v) || Object.keys(v).some(x => !['verdict', 'words', 'sha256', 'at', 'shown'].includes(x))) return false
    const verdict = v.verdict
    if (verdict !== null && !(OFFDAY_VERDICTS as readonly unknown[]).includes(verdict)) return false
    if ((verdict === 'next_week' || verdict === 'trend') && k !== 'idea') return false
    const words = typeof v.words === 'string' && v.words.trim().length > 0
    if ((verdict === 'improve' || verdict === 'reject' || verdict === 'trend') && !words) return false
    if (v.words !== null && v.words !== undefined && !line(v.words, 2000)) return false
    if (!SHA256.test(String(v.sha256))) return false
    if ('shown' in v && v.shown !== null && !(object(v.shown) && JSON.stringify(v.shown).length <= 16000)) return false
    return true
  })
}
// An off-day piece he records (Ruling, Krish, 2026-10-29: an idea he drops in can be a Tuesday, Thursday, Saturday or
// Sunday piece, one short cut, said to camera or a voiceover): his press on its option carries the piece, its series
// and style, the exact words he saw and the names they go under in Teleprompter. The server works out the words' hash
// itself (preparePress) and adds send, so a write that brings its own send is refused above.
export const RECORDED_STYLES = ['to_camera', 'voiceover'] as const
export const RECORDED_SERIES = ['follow_the_money', 'under_the_hood', 'mind_the_gap'] as const
function recordedOffday(body: Record<string, unknown>): boolean {
  return body.kind === 'recorded' && RECORDED_DAYS.includes(String(body.day)) && typeof body.piece_id === 'string' && UUID.test(body.piece_id)
    && (RECORDED_SERIES as readonly unknown[]).includes(body.series) && (RECORDED_STYLES as readonly unknown[]).includes(body.style)
    && typeof body.script === 'string' && body.script.trim().length > 0 && body.script.length <= 20_000
    && (!('script_sha256' in body) || SHA256.test(String(body.script_sha256)))
    && oneLine(body.folder_title, 200) && oneLine(body.title, 200)
    && (!('readers' in body) || Array.isArray(body.readers) && body.readers.length <= 6 && body.readers.every(r => oneLine(r, 200)))
    // A separate reader's tone-floor verdict on these words against his AI Music short (Ruling, Krish, 2026-11-17); the server binds it
    // to the words' hash and the reference, and holds the send without a pass.
    && (!('tone_floor' in body) || (!!body.tone_floor && typeof body.tone_floor === 'object' && !Array.isArray(body.tone_floor)
      && (t => oneLine(t.reader, 200) && (t.verdict === 'pass' || t.verdict === 'fail') && oneLine(t.why, 600))(body.tone_floor as Record<string, unknown>)))
}
// What a comment may carry beyond its words (Krish, 2026-10-21: comment on any passage of a draft, and his taps on
// "Also changed" and "What I learned from your edits"): where in which draft and the words he picked, or one of his
// taps (act) on one change or proposal (ref). Each optional, each bounded; nothing else is checked here.
export const COMMENT_ACTS = ['undo', 'apply', 'lesson_yes', 'lesson_no'] as const
function commentExtras(body: Record<string, unknown>): boolean {
  if ('box' in body && !(typeof body.box === 'string' && validId(body.box))) return false
  if ('paragraph' in body && !(Number.isSafeInteger(body.paragraph) && Number(body.paragraph) >= 0 && Number(body.paragraph) < 10000)) return false
  if ('quote' in body && !(typeof body.quote === 'string' && body.quote.length > 0 && body.quote.length <= 2000)) return false
  // His answer to the production plan's question (1.30.0) is marked so later prompts keep its framing; nothing else is.
  if ('frame' in body && body.frame !== 'visual_points') return false
  if ('act' in body || 'ref' in body) {
    if (!(COMMENT_ACTS as readonly string[]).includes(String(body.act))) return false
    if (!(typeof body.ref === 'string' && validId(body.ref))) return false
  }
  return true
}
/** A Combine tap is his word to combine queued ideas, so only Krish writes one (the access-cookie actor); a session
 *  holding the operator key could otherwise write a tap that the next session relays as his. */
export function combineWriterRefused(collection: string, body: unknown, who: string | null): boolean {
  return collection === 'queue' && object(body) && body.combine !== undefined && who !== 'Krish'
}
/** The writes a session relays as his words: a Combine tap, a saved edit of a draft (edit_sweep.py carries it into
 *  every other draft and the ledger as decided_by Krish), his taps on a change or a lesson (a comment with act), his
 *  note on a pick, a press on an idea or an off-day option (a queue document with use), and his decisions on a day's
 *  tab (a picks document with kind: Approve scripts, Titles, Approve for publish, Reject asset, and his Scores). Only Krish writes
 *  them; any other writer gets the code to refuse with. A plain comment stays open to the engine. */
export function hisOnlyRefusal(collection: string, body: unknown, who: string | null): string | null {
  if (who === 'Krish') return null
  // His typed yes, carried from a session: the engine may write it, only as his words (yesBody holds them verbatim
  // with where, when and the session link), and only a yes; a board press, or taking a yes back, is his alone.
  if (collection === 'picks' && object(body) && body.kind === 'yes') return body.via === 'words' && body.approved === true ? null : 'yes_press_is_his'
  // His typed approval of a narrative lock or of scripts (Ruling, Krish, 2026-11-12: "Scripts and locks only."): the
  // engine may carry it, only as his words and only as a yes (validBody holds the document's id and shape).
  if (collection === 'picks' && object(body) && body.via === 'words' && (body.kind === WORDS_KIND.lock || body.kind === WORDS_KIND.scripts)) {
    return body.approved === true ? null : 'typed_approval_is_a_yes'
  }
  // Taking an approval back in his words (17 Nov): carried only as his words that name it (backBody holds them).
  if (collection === 'picks' && object(body) && body.kind === 'take_back') return body.via === 'words' ? null : 'take_back_is_his'
  if (combineWriterRefused(collection, body, who)) return 'combine_is_his_tap'
  if (collection === 'edits') return 'edit_is_his_save'
  if (collection === 'comments' && object(body) && 'act' in body) return 'tap_is_his'
  if (collection === 'picks' && object(body) && 'kind' in body) return 'decision_is_his'
  if (collection === 'picks' && object(body) && 'note' in body) return 'pick_note_is_his'
  // His Approve on a publishing day's idea puts it on the publish board (the ideas gate): only he makes it, with or
  // without a note.
  if (collection === 'picks' && object(body) && 'pick' in body) return 'pick_is_his'
  if (collection === 'queue' && object(body) && 'use' in body) return 'press_is_his'
  // "Offer it again" on a "No longer offered" line gives a subject he refused back to the next ideas run: his alone.
  if (collection === 'queue' && object(body) && 'unveto' in body) return 'press_is_his'
  return null
}
// Source archives retain the export's selectors, missing anchors and synthesized
// reply identifiers verbatim. Canonical comments still use validBody above.
export function validSourceBody(collection: string, id: unknown, body: unknown): boolean {
  if (collection !== 'comments') return typeof id === 'string' && validBody(collection, id, body)
  const sourceId = (value: unknown) => typeof value === 'string' && value.length > 0 && value.length <= 300 && !/[\x00-\x1f]/.test(value)
  return sourceId(id) && object(body) && Buffer.byteLength(JSON.stringify(body)) <= 256 * 1024
    && sourceId(body.thread_id) && (body.anchor === null || typeof body.anchor === 'string' && body.anchor.length <= 1000)
    && typeof body.text === 'string' && body.text.length <= 30000
    && (!('at' in body) || typeof body.at === 'string' && Number.isFinite(Date.parse(body.at)))
}
export type BoardFile = { sha256: string; bytes: number; type: string; name: string; key: string }
export type Manifest = { version: 1; week: string; html: BoardFile; assets: Record<string, BoardFile>; delivery_review?: unknown }
export function fileSpec(week: string, v: unknown, html = false): v is BoardFile {
  if (!object(v) || !/^[a-f0-9]{64}$/.test(String(v.sha256)) || !Number.isSafeInteger(v.bytes) || Number(v.bytes) <= 0) return false
  if (Number(v.bytes) > (html ? MAX_HTML : 2 * 1024 ** 3)) return false
  if (typeof v.type !== 'string' || !/^[a-z]+\/[a-z0-9.+-]+$/.test(v.type)) return false
  if (html && v.type !== 'text/html') return false
  if (typeof v.name !== 'string' || !/^[^/\\\x00-\x1f]{1,200}$/.test(v.name)) return false
  return v.key === `boards/${week}/${v.sha256}`
}
export function validManifest(week: string, v: unknown): v is Manifest {
  return object(v) && v.version === 1 && v.week === week && fileSpec(week, v.html, true) && object(v.assets)
    && Object.keys(v.assets).length <= 250 && Object.entries(v.assets).every(([id, f]) => validId(id) && fileSpec(week, f))
}
