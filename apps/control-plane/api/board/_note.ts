import type { SupabaseClient } from '@supabase/supabase-js'
import note from '../../../../config/daily-note.json' with { type: 'json' }
import { atOrAfter } from '../_checkedTime.js'
import { EDITION_DOC, NOTE_KIND } from './_contracts.js'
import { editionView, newest, readEdition, sha256 } from './_edition.js'
import { approvalFor, approvedWhen, readApprovals } from './_gate.js'
import { parseDraft } from './_manifest.js'
import { DAYS, dayDate, type PostedDay } from './_posted.js'
import type { PressAction } from './_viewExtras.js'
import { yesByDay } from './_yes.js'

// The daily Note on its day, and Krish's one press on it (config/daily-note.json; scripts/post-pack/daily_note.py).
//
// A Note is no piece, so it cannot use a day's Approve for publish: that press is one a day and binds the day's piece.
// It has its own, picks/<day>-note, kind approve_note, which binds two hashes: the draft piece manifest Growth reads
// (the words) and the Note's own record (the source and the link, which Growth's manifest has no field for). The route
// refuses a press bound to anything but the Note as it is filed now, and `piece_manifest.py seal` seals only a draft
// that press binds. While config/daily-note.json `enabled` is false the board reads no Note, draws none and takes no
// press. Nothing here sends, schedules or posts.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
type PickDoc = { doc_id: string; body: Body; updated_by?: string; revision?: number }

export const NOTE_ON: boolean = note.enabled
export const NOTE_DAYS = note.days as PostedDay[]
export const NOTE_ITEM_KIND: string = note.board.item_kind
export const NOTE_ITEM_LABEL: string = note.board.item_label
export const NOTE_PATH = [
  { key: 'drafted', label: 'Drafted' },
  { key: 'approved', label: 'Approved' },
  { key: 'scheduled', label: 'Scheduled' },
  { key: 'live', label: 'Live' },
] as const
const SOURCES = note.sources.rows as Record<string, { label: string }>
const SHORT: Record<string, string> = { mon: 'Mon', tue: 'Tue', wed: 'Wed', thu: 'Thu', fri: 'Fri' }

/** A filed Note as the board reads it. */
export interface NoteRead {
  day: PostedDay; date: string; piece_id: string; words: string
  link: { field: string; url: string }
  /** What it was drawn from. ref is its name on the board and refs every name it has there (an option, and the piece
   *  made from it). */
  source: { kind: string; ref: string; refs: string[]; label: string; title: string; date: string; links: Array<{ label: string; href: string }> }
  checked_at: string; qa: string; manifest_sha256: string; note_sha256: string
  /** Whether the source still stands by his latest answer (sourceStands): null until it is read, or when it cannot be. */
  source_stands: boolean | null
}

const LINK = /[a-z][a-z0-9+.-]*:\/\/|@|\d{1,3}(?:\.\d{1,3}){3}|<\/?[a-z!]/i
const JOINED = /[\p{L}\p{N}_-]\.\p{L}{2}/u
/** Whether the words carry anything a platform could turn into a link. The same rule as daily_note.py address_finding,
 *  and both are tested on tests/fixtures/note-words-cases.json: full-width letters are made plain, invisible characters
 *  are taken out and every kind of full stop is read as one; then an address, a scheme, an @, an IP address or an HTML
 *  tag is found, with no list of endings for a new one to slip past. */
export function carriesAddress(words: string): boolean {
  const text = words.normalize('NFKC').replace(/[\p{Cf}\ufe00-\ufe0f]/gu, '').replace(/[\u3002\uff0e\uff61\u2024]/g, '.')
  return LINK.test(text) || JOINED.test(text)
}

/** Where a day's Note is in the library. */
export function notePaths(day: PostedDay, date: string): { note: string; manifest: string } {
  const folder = note.library.folder.replace('{date}', date).replace('{day_short}', SHORT[day] ?? '')
  return { note: `3 Posts/${folder}/${note.library.note}`, manifest: `3 Posts/${folder}/${note.library.manifest}` }
}

/** The Note from its two files, or null when they are not one Note for this day: the record has to name this manifest by
 *  its bytes, and the manifest has to hold exactly the record's words, on Substack Notes and nowhere else. */
export function parseNote(record: Uint8Array, manifest: Uint8Array, day: PostedDay, date: string): NoteRead | null {
  let r: unknown, m: unknown
  try { r = JSON.parse(Buffer.from(record).toString('utf8')); m = JSON.parse(Buffer.from(manifest).toString('utf8')) } catch { return null }
  const id = note.piece_id.replace('{date}', date)
  const draft = parseDraft(manifest, id)
  if (!isObj(r) || !isObj(m) || !draft || r.schema !== note.schema || r.rehearsal !== false || r.day !== day || r.date !== date || r.piece_id !== id) return null
  if (r.manifest_sha256 !== draft.sha256 || typeof r.words !== 'string' || draft.assets.length || draft.channels.length !== 1) return null
  const post = isObj(m.channels) ? m.channels[note.channel] : null
  if (!isObj(post) || post.words !== r.words || r.words_sha256 !== sha256(r.words)) return null
  // No Note reaches him without a recorded voice pass on these very words.
  if (!isObj(r.voice) || r.voice.passed !== true || r.voice.schema !== note.voice.schema || r.voice.words_sha256 !== r.words_sha256) return null
  const link = r.link, source = r.source
  if (!isObj(link) || link.field !== note.link.field || typeof link.url !== 'string' || !link.url.startsWith('https://') || carriesAddress(r.words)) return null
  if (!isObj(source) || !SOURCES[String(source.kind)] || typeof source.title !== 'string' || typeof source.date !== 'string'
    || typeof source.ref !== 'string' || !source.ref) return null
  return {
    day, date, piece_id: id, words: r.words, link: { field: link.field, url: link.url },
    source: { kind: String(source.kind), ref: source.ref,
      refs: [...new Set([source.ref, ...(Array.isArray(source.refs) ? source.refs : []).filter((x): x is string => typeof x === 'string')])], label: SOURCES[String(source.kind)].label, title: source.title, date: source.date,
      links: (Array.isArray(source.links) ? source.links : []).filter(isObj).filter(x => /^https:\/\//.test(String(x.href)))
        .map(x => ({ label: String(x.label || 'Source'), href: String(x.href) })) },
    checked_at: String(draft.checked_at), qa: draft.qa, manifest_sha256: draft.sha256, note_sha256: sha256(record), source_stands: null,
  }
}

/** Whether a Note's source still stands, by the board's own latest answers: an idea needs his approval on its day and no
 *  later take-back of that day (yesByDay), an email his Approve for send on the draft as filed. What was published stays
 *  published. Null when it cannot be read, which is never a yes. */
export async function sourceStands(db: SupabaseClient, source: NoteRead['source']): Promise<boolean | null> {
  if (source.kind === 'published_piece') return true
  const d = new Date(`${source.date}T00:00:00Z`)
  if (!Number.isFinite(d.getTime())) return false
  const day = DAYS[(d.getUTCDay() + 6) % 7]!
  d.setUTCDate(d.getUTCDate() - DAYS.indexOf(day))
  const week = d.toISOString().slice(0, 10)
  try {
    const read = await db.from('board_documents').select('doc_id,body,updated_by,revision').eq('week', week).eq('collection', 'picks')
    if (read.error || !Array.isArray(read.data)) return null
    const picks = read.data as Array<PickDoc & { updated_by: string }>
    if (source.kind === 'approved_edition') return editionView(await readEdition(db, week), picks.filter(p => p.doc_id === EDITION_DOC), week)?.state === 'approved'
    if (yesByDay(picks)[day]?.approved === false) return false
    const approvals = await readApprovals(db, week)
    if (!approvals) return null
    // An off-day approval names its document, queue/off-<day>-<option>; the Note's reference is that option's own name.
    if (approvals.some(a => a.date === source.date && (source.refs.includes(`piece:${a.idea_id}`) || source.refs.includes(`option:${a.doc.replace(/^queue\//, '')}`)))) return true
    // A piece made from an off-day option holds its day by that option's document, which its own record names.
    const ids = source.refs.filter(x => x.startsWith('piece:')).map(x => x.slice('piece:'.length))
    if (!ids.length) return false
    const pieces = await db.from('content_ideas').select('id,meta').in('id', ids)
    if (pieces.error || !Array.isArray(pieces.data)) return null
    return pieces.data.some(p => approvalFor(approvals, p, source.date) !== null)
  } catch { return null }
}

/** One day's Note from the library, or null when none is filed. Throws when the library cannot be read. */
export async function readNote(db: SupabaseClient, week: string, day: PostedDay): Promise<NoteRead | null> {
  const date = dayDate(week, day)
  const at = notePaths(day, date)
  const [record, manifest] = await Promise.all([newest(db, at.note), newest(db, at.manifest)])
  const n = record && manifest ? parseNote(record.bytes, manifest.bytes, day, date) : null
  return n && { ...n, source_stands: await sourceStands(db, n.source) }
}

/** The week's Notes by day. Nothing is read while the switch is off; a day that cannot be read has none. */
export async function readNotes(db: SupabaseClient, week: string, on = NOTE_ON): Promise<Partial<Record<PostedDay, NoteRead>>> {
  if (!on) return {}
  const found = await Promise.all(NOTE_DAYS.map(d => readNote(db, week, d).catch(() => null)))
  return Object.fromEntries(found.filter((n): n is NoteRead => n !== null).map(n => [n.day, n]))
}

/** Whether his latest answer for the Note's day takes it back: an Undo of the day at or after his press on the Note. A
 *  press on the Note is an answer too, so a later one stands above an earlier Undo, as a day's Approve for publish does. */
function dayTakenBack(picks: PickDoc[], day: string, pressedAt: unknown): boolean {
  const yes = yesByDay(picks)[day]
  return yes?.approved === false && (pressedAt === null || atOrAfter(yes.at, pressedAt))
}

/** A Note with his press: waiting, approved (his press binds exactly this Note), changed (it binds another), withdrawn
 *  (he took back the day, or the source it was drawn from) or unread (whether the source still stands could not be read).
 *  A press dated in the future does not count. Pure. */
export function noteView(n: NoteRead, picks: PickDoc[], now = new Date()): { state: 'waiting' | 'approved' | 'changed' | 'withdrawn' | 'unread'
  press: PressAction | null; approved: string | null; approved_at: string | null; why: string | null } {
  const id = `${n.day}-note`
  const doc = picks.find(p => p.doc_id === id && p.updated_by === 'Krish' && p.body.kind === NOTE_KIND)
  const yes = doc?.body.approved === true && atOrAfter(now.toISOString(), doc.body.at)
  const dayBack = dayTakenBack(picks, n.day, yes ? doc!.body.at : null)
  const bound = yes && doc!.body.note_date === n.date && doc!.body.manifest_sha256 === n.manifest_sha256 && doc!.body.note_sha256 === n.note_sha256
    && atOrAfter(doc!.body.at, n.checked_at)
  const state = n.source_stands === false ? 'withdrawn' : n.source_stands === null ? 'unread' : dayBack ? 'withdrawn' : bound ? 'approved' : yes ? 'changed' : 'waiting'
  const at = state === 'approved' ? String(doc!.body.at) : null
  const why = n.source_stands === false ? 'You took back your approval of what this Note was drawn from, so the Note is not approved and nothing is posted.'
    : n.source_stands === null ? 'Whether you still approve what this Note was drawn from could not be read just now, so it cannot be approved yet. Reload the page to try again.'
      : dayBack ? 'You took back your approval for this day, so the Note is not approved. Read it again and approve it if you still want it posted.' : null
  const press: PressAction | null = at || !n.source_stands || n.qa !== 'passed' ? null : {
    kind: 'press', label: state === 'changed' ? note.board.label_changed : note.board.label, collection: 'picks', id,
    revision: Number(picks.find(p => p.doc_id === id)?.revision ?? 0) || 0,
    body: { kind: NOTE_KIND, day: n.day, note_date: n.date, piece_id: n.piece_id, approved: true, manifest_sha256: n.manifest_sha256, note_sha256: n.note_sha256 },
    stamp: ['at'], done: 'Approved: exactly these words and this link. The posting program can now schedule this Note, and nothing else.',
  }
  return { state, press, approved: at ? `Approved by you, ${approvedWhen(at)}` : null, approved_at: at, why }
}

export class NoteBindError extends Error { constructor(public status: number, message: string) { super(message) } }

/** His Approve this Note binds the Note as it is filed now: refused while the switch is off (409 note_off), with no Note
 *  filed for that day (409 note_not_found), before its last check has passed (409 note_not_checked), with a time still to
 *  come (409 note_press_time), when he has taken back what it was drawn from (409 note_source_withdrawn; 503 when that
 *  cannot be read) or taken back the day at or after this press (409 note_day_withdrawn), and when a word or
 *  the link has changed since the page was drawn (409 note_changed). Taking it back is always allowed. */
export async function checkNoteBind(db: SupabaseClient, week: string, body: Body, on = NOTE_ON): Promise<void> {
  if (body.kind !== NOTE_KIND || body.approved !== true) return
  if (!on) throw new NoteBindError(409, 'note_off')
  const day = body.day as PostedDay
  if (!NOTE_DAYS.includes(day) || body.note_date !== dayDate(week, day)) throw new NoteBindError(409, 'note_not_found')
  let n: NoteRead | null
  try { n = await readNote(db, week, day) } catch { throw new NoteBindError(503, 'board_store_unavailable') }
  if (!n) throw new NoteBindError(409, 'note_not_found')
  if (n.qa !== 'passed' || !atOrAfter(body.at, n.checked_at)) throw new NoteBindError(409, 'note_not_checked')
  if (n.piece_id !== body.piece_id || n.manifest_sha256 !== body.manifest_sha256 || n.note_sha256 !== body.note_sha256) throw new NoteBindError(409, 'note_changed')
  if (!atOrAfter(new Date().toISOString(), body.at)) throw new NoteBindError(409, 'note_press_time')
  if (n.source_stands === null) throw new NoteBindError(503, 'board_store_unavailable')
  if (!n.source_stands) throw new NoteBindError(409, 'note_source_withdrawn')
  const picks = await db.from('board_documents').select('doc_id,body,updated_by').eq('week', week).eq('collection', 'picks')
  if (picks.error || !Array.isArray(picks.data)) throw new NoteBindError(503, 'board_store_unavailable')
  if (dayTakenBack(picks.data as PickDoc[], day, body.at)) throw new NoteBindError(409, 'note_day_withdrawn')
}
