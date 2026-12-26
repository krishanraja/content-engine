import type { SupabaseClient } from '@supabase/supabase-js'
import note from '../../../../config/daily-note.json' with { type: 'json' }
import { atOrAfter } from '../_checkedTime.js'
import { NOTE_KIND } from './_contracts.js'
import { newest, sha256 } from './_edition.js'
import { approvedWhen } from './_gate.js'
import { parseDraft } from './_manifest.js'
import { dayDate, type PostedDay } from './_posted.js'
import type { PressAction } from './_viewExtras.js'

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
  source: { kind: string; label: string; title: string; date: string; links: Array<{ label: string; href: string }> }
  checked_at: string; qa: string; manifest_sha256: string; note_sha256: string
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
  if (!isObj(link) || link.field !== note.link.field || typeof link.url !== 'string' || !link.url.startsWith('https://') || r.words.includes(link.url)) return null
  if (!isObj(source) || !SOURCES[String(source.kind)] || typeof source.title !== 'string' || typeof source.date !== 'string') return null
  return {
    day, date, piece_id: id, words: r.words, link: { field: link.field, url: link.url },
    source: { kind: String(source.kind), label: SOURCES[String(source.kind)].label, title: source.title, date: source.date,
      links: (Array.isArray(source.links) ? source.links : []).filter(isObj).filter(x => /^https:\/\//.test(String(x.href)))
        .map(x => ({ label: String(x.label || 'Source'), href: String(x.href) })) },
    checked_at: String(draft.checked_at), qa: draft.qa, manifest_sha256: draft.sha256, note_sha256: sha256(record),
  }
}

/** One day's Note from the library, or null when none is filed. Throws when the library cannot be read. */
export async function readNote(db: SupabaseClient, week: string, day: PostedDay): Promise<NoteRead | null> {
  const date = dayDate(week, day)
  const at = notePaths(day, date)
  const [record, manifest] = await Promise.all([newest(db, at.note), newest(db, at.manifest)])
  return record && manifest ? parseNote(record.bytes, manifest.bytes, day, date) : null
}

/** The week's Notes by day. Nothing is read while the switch is off; a day that cannot be read has none. */
export async function readNotes(db: SupabaseClient, week: string, on = NOTE_ON): Promise<Partial<Record<PostedDay, NoteRead>>> {
  if (!on) return {}
  const found = await Promise.all(NOTE_DAYS.map(d => readNote(db, week, d).catch(() => null)))
  return Object.fromEntries(found.filter((n): n is NoteRead => n !== null).map(n => [n.day, n]))
}

/** A Note with his press: waiting, approved (his press binds exactly this Note) or changed (it binds another). Pure. */
export function noteView(n: NoteRead, picks: PickDoc[]): { state: 'waiting' | 'approved' | 'changed'; press: PressAction | null; approved: string | null; approved_at: string | null } {
  const id = `${n.day}-note`
  const doc = picks.find(p => p.doc_id === id && p.updated_by === 'Krish' && p.body.kind === NOTE_KIND)
  const yes = doc?.body.approved === true
  const bound = yes && doc!.body.note_date === n.date && doc!.body.manifest_sha256 === n.manifest_sha256 && doc!.body.note_sha256 === n.note_sha256
    && atOrAfter(doc!.body.at, n.checked_at)
  const state = bound ? 'approved' : yes ? 'changed' : 'waiting'
  const at = bound ? String(doc!.body.at) : null
  const press: PressAction | null = bound || n.qa !== 'passed' ? null : {
    kind: 'press', label: state === 'changed' ? note.board.label_changed : note.board.label, collection: 'picks', id,
    revision: Number(picks.find(p => p.doc_id === id)?.revision ?? 0) || 0,
    body: { kind: NOTE_KIND, day: n.day, note_date: n.date, piece_id: n.piece_id, approved: true, manifest_sha256: n.manifest_sha256, note_sha256: n.note_sha256 },
    stamp: ['at'], done: 'Approved: exactly these words and this link. The posting program can now schedule this Note, and nothing else.',
  }
  return { state, press, approved: at ? `Approved by you, ${approvedWhen(at)}` : null, approved_at: at }
}

export class NoteBindError extends Error { constructor(public status: number, message: string) { super(message) } }

/** His Approve this Note binds the Note as it is filed now: refused while the switch is off (409 note_off), with no Note
 *  filed for that day (409 note_not_found), before its last check has passed (409 note_not_checked) and when a word or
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
}
