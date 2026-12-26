import { createHash } from 'node:crypto'
import { stableJson } from './_viewContract.js'
import { CHANNEL_NAME, SCHEDULE_CONFIG, bufferUrl, linkField, scheduleChannels, srcOf, type LinkField, type ScheduleConfig } from './_growthPlacement.js'
import type { PostedDay } from './_posted.js'
import type { PressAction } from './_viewExtras.js'
import type { Draft } from './_manifest.js'

// The week's schedule (contract 1.40.0): one card a week, one press, Schedule the week (the Buffer plan of 8 Dec 2026,
// plays B1 to B3, judged and approved with the plan Krish approved that day).
//
// It lists every made, approved post line of the week's day pieces for Growth's kept and trial channels: a channel's post
// in the manifest of a piece scheduled on a publishing day (_view.ts readDrafts) whose Approve for publish binds that
// manifest as it stands now (_manifest.ts dayManifest, state approved) and whose QA has passed. Off-day board items
// (offday_items: carousels, memes, voiceovers) carry no manifest here and are not in the set or the supply count yet. Each line
// carries its channel, its New York time with its UTC offset, the sha256 of its caption (and title), its files at the
// address Buffer fetches, and Growth's one link field. The Saturday Note is one more line, built from the week's format 2
// question (_edition.ts, the thread section), held until Brain Food has sent that Saturday. payload_sha256 is the sha256
// of the whole set, and his press (picks/week-schedule, kind schedule_week) binds it through the existing board press
// route; a press bound to another payload is refused (409 schedule_changed), so an edited caption voids the press.
//
// Two gates come first. The edition-sent gate: the card offers no press unless Brain Food sent on the Saturday before
// the week, as Growth reads it back from Substack; unknown is held, never a pass. The supply count: the approved post
// lines per kept channel, said plainly when a channel has fewer than the floor; nothing is invented to fill it.
//
// Off by default (config/week-schedule.json enabled false): the press as the go-live for the kept channels is Krish's
// ruling to make (decision 3 of that plan), and the kept channels follow his decision 20. Nothing here sends, schedules
// or posts: Growth's release (growth-makeyourmindup engine/run/autorelease.py) schedules exactly the signed lines.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const DAY_MS = 86_400_000
const HHMM = /^([01]\d|2[0-3]):[0-5]\d$/
const SHA = /^[a-f0-9]{64}$/
export const SCHEDULE_SCHEMA = 'content-engine-week-schedule/1'

export interface ScheduleAsset { name: string; url: string; sha256: string }
/** One line of the signed set: exactly what Growth's release schedules, and nothing else. */
export interface ScheduleLine {
  /** `<day>-<channel>-<first 8 of the piece id>` for a post, `note-<MMDD>` for the Saturday Note. */
  key: string
  kind: 'post' | 'note'
  channel: string
  channel_name: string
  day: PostedDay
  date: string
  /** When it is due, New York wall time with its UTC offset (2026-12-14T12:30:00-05:00). */
  due_at: string
  /** The board item it belongs to: `piece:<id>` for a post, `edition:<Saturday>` for the Note. */
  item: string
  piece_id: string | null
  /** The manifest his Approve for publish binds (a post), or the edition draft the question comes from (the Note). */
  source_sha256: string
  caption_sha256: string
  title_sha256: string | null
  assets: ScheduleAsset[]
  cover: { asset: string; sha256: string; cover_offset_ms: number | null } | null
  /** Growth's one link field (B2), or null when the channel has none. */
  link: (LinkField & { src: string; utm_content: string; title?: string; description?: string }) | null
  /** The Note's words (its caption, public, Brain Food's own question); absent on a post, whose words stay in its manifest. */
  text?: string
  /** A line released only once the Saturday's Brain Food has sent (the Note); null on a post. */
  holds_until: 'edition_sent' | null
}
export interface ScheduleSupply { channel: string; channel_name: string; count: number; floor: number; short: boolean }
export interface ScheduleGate { edition_date: string; state: 'sent' | 'not_sent' | 'unknown'; sent_at: string | null }
export interface WeekSchedule {
  version: 1
  week: string
  /** The channels the set may carry: kept, then trial (config/week-schedule.json). */
  channels: string[]
  lines: ScheduleLine[]
  /** The sha256 of the whole set (schedulePayloadSha256): what his press binds. */
  payload_sha256: string
  supply: ScheduleSupply[]
  /** Brain Food on the Saturday before the week: no press until it sent. */
  gate: ScheduleGate
  /** Brain Food on the week's own Saturday: the Note holds until it sent. */
  note_gate: ScheduleGate
  /** held: the gate; empty: nothing to schedule; waiting: his press; signed: his press binds exactly this set;
   *  changed: his press binds another set; declined: he said Not this week. */
  state: 'held' | 'empty' | 'waiting' | 'signed' | 'changed' | 'declined'
  title: string
  sub: string
  /** Where it is, in one sentence. */
  line: string
  /** The plain lines under it: short supply, the Note's hold, the Wednesday line. */
  says: string[]
  press: PressAction | null
  others: PressAction[]
  approved_at: string | null
  approved_sha256: string | null
}

/** The inputs the schedule reads, all already read by the view. */
export interface ScheduleInputs {
  week: string
  today: string
  /** Each day of the week with its piece and that piece's manifest as the view carries it. */
  days: Array<{ day: PostedDay; date: string; piece_id: string | null; manifest: { sha256: string; state: string } | null }>
  /** Each piece's draft manifest, by piece id (_manifest.ts readDrafts). */
  drafts: Record<string, Draft>
  pieces: Body[]
  /** The week's edition draft: its Saturday, its sha256 and its format 2 question. */
  edition: { edition_date: string; sha256: string; question: string | null } | null
  /** When Brain Food sent, by Saturday (YYYY-MM-DD to ISO time), as Growth read it back from Substack; a Saturday not in
   *  it is unknown, and a null value is read as not sent. */
  editionSent?: Record<string, string | null> | null
  /** The last post sent on each channel (YYYY-MM-DD), for the Wednesday line; a channel not in it is not said. */
  lastSent?: Record<string, string> | null
  picks: Array<{ doc_id: string; body: Body; updated_by?: string; revision?: number }>
}

export const shiftDays = (ymd: string, n: number): string => new Date(Date.parse(`${ymd}T00:00:00Z`) + n * DAY_MS).toISOString().slice(0, 10)
const fill = (t: string, v: Record<string, string | number>): string => t.replace(/\{(\w+)\}/g, (m, k: string) => (k in v ? String(v[k]) : m))
const sha256 = (s: string) => createHash('sha256').update(s).digest('hex')
const mmdd = (ymd: string) => ymd.slice(5, 7) + ymd.slice(8, 10)
const DAY_NAME: Record<string, string> = { mon: 'Mon', tue: 'Tue', wed: 'Wed', thu: 'Thu', fri: 'Fri', sat: 'Sat', sun: 'Sun' }
const MONTH = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const dateWord = (ymd: string) => `${DAY_NAME[['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'][new Date(`${ymd}T00:00:00Z`).getUTCDay()]]} ${Number(ymd.slice(8, 10))} ${MONTH[Number(ymd.slice(5, 7)) - 1]}`
const words = (xs: string[]): string => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}` : xs[0] ?? '')

/** The UTC offset of a time zone at an instant, as +HH:MM. */
function offsetAt(instant: number, timeZone: string): string {
  const part = new Intl.DateTimeFormat('en-US', { timeZone, timeZoneName: 'longOffset' }).formatToParts(new Date(instant)).find(p => p.type === 'timeZoneName')?.value ?? 'GMT'
  const m = /GMT([+-])(\d{1,2})(?::?(\d{2}))?/.exec(part)
  return m ? `${m[1]}${m[2].padStart(2, '0')}:${m[3] ?? '00'}` : '+00:00'
}
const minutes = (off: string) => (off.startsWith('-') ? -1 : 1) * (Number(off.slice(1, 3)) * 60 + Number(off.slice(4, 6)))

/** A wall time in a time zone, with its offset: localTime('2026-12-14', '12:30', 'America/New_York') is
 *  2026-12-14T12:30:00-05:00. Read twice, so a time either side of a clock change takes the offset in force then. */
export function localTime(date: string, hhmm: string, timeZone: string): string {
  const wall = Date.parse(`${date}T${hhmm}:00Z`)
  let off = offsetAt(wall, timeZone)
  off = offsetAt(wall - minutes(off) * 60_000, timeZone)
  return `${date}T${hhmm}:00${off}`
}

/** The sha256 of a set of lines: what Schedule the week binds. Pure; any change to any line changes it. */
export function schedulePayloadSha256(week: string, lines: ScheduleLine[]): string {
  return sha256(stableJson({ schema: SCHEDULE_SCHEMA, week, lines }))
}

/** The edition-sent gate for a Saturday. */
export function editionGate(date: string, sent: ScheduleInputs['editionSent']): ScheduleGate {
  if (!sent || !Object.hasOwn(sent, date)) return { edition_date: date, state: 'unknown', sent_at: null }
  const at = sent[date]
  return typeof at === 'string' && Number.isFinite(Date.parse(at)) ? { edition_date: date, state: 'sent', sent_at: at } : { edition_date: date, state: 'not_sent', sent_at: null }
}

/** The post lines of one day's approved manifest, on the channels the set may carry. The Publish prompt reads the same
 *  lines (_weekModel.ts publishHead), so a channel this sets out is never also scheduled by hand. */
export function postLines(i: Pick<ScheduleInputs, 'drafts' | 'pieces'>, d: ScheduleInputs['days'][number], channels: string[], cfg: ScheduleConfig): ScheduleLine[] {
  if (!d.piece_id || !d.manifest || d.manifest.state !== 'approved') return []
  const pid = d.piece_id.toLowerCase()
  const draft = i.drafts[pid]
  // The approved manifest only: a draft that is not the one his press binds is not his approval. Its QA must have passed
  // too: Growth holds every post until QA has passed, even after his Approve (_manifest.ts dayManifest), so a line whose
  // manifest has not passed QA is neither in the set nor in the supply count.
  if (!draft || draft.sha256 !== d.manifest.sha256 || draft.qa !== 'passed' || !draft.posts) return []
  const row = i.pieces.find(p => String(p.id).toLowerCase() === pid)
  const own = row && isObj(row.meta) && isObj(row.meta.offday) ? String(row.meta.offday.slot || '') : ''
  const slot = HHMM.test(own) ? own : cfg.slot.time
  const byName = new Map(draft.assets.map(a => [a.name, a]))
  const out: ScheduleLine[] = []
  for (const channel of channels) {
    const post = draft.posts[channel]
    if (!post) continue
    // Every file it posts must be in the manifest: a post naming a file the manifest does not hold is not a line.
    const files = post.assets.map(n => byName.get(n))
    if (!files.length || files.some(f => !f)) continue
    const key = `${d.day}-${channel}-${pid.slice(0, 8)}`
    const src = srcOf(`piece:${pid}`)
    const utm = `piece-${pid}-${channel}`
    const link = linkField(channel, src, utm, cfg)
    out.push({
      key, kind: 'post', channel, channel_name: CHANNEL_NAME[channel] ?? channel, day: d.day, date: d.date,
      due_at: localTime(d.date, slot, cfg.slot.timezone), item: `piece:${pid}`, piece_id: pid, source_sha256: draft.sha256,
      caption_sha256: post.words_sha256, title_sha256: post.title_sha256,
      assets: files.map(f => ({ name: f!.name, url: bufferUrl(f!.url), sha256: f!.sha256 })), cover: post.cover,
      link: link ? { ...link, src, utm_content: utm } : null, holds_until: null,
    })
  }
  return out
}

/** The Saturday Note (B3): Brain Food's format 2 question, word for word, on Substack Notes at 09:30 New York, with its
 *  link card, held until that Saturday's edition has sent. Null when Notes is not a channel of the set, or the week's
 *  edition carries no question. */
export function noteLine(i: Pick<ScheduleInputs, 'edition'>, channels: string[], cfg: ScheduleConfig = SCHEDULE_CONFIG): ScheduleLine | null {
  const e = i.edition
  const n = cfg.note
  if (!e?.question || !SHA.test(e.sha256) || !channels.includes(n.channel)) return null
  const src = fill(n.src, { mmdd: mmdd(e.edition_date) })
  const utm = `${src}-${n.channel}`
  const link = linkField(n.channel, src, utm, cfg)
  const text = fill(n.text, { question: e.question })
  return {
    key: src, kind: 'note', channel: n.channel, channel_name: CHANNEL_NAME[n.channel] ?? n.channel, day: 'sat', date: e.edition_date,
    due_at: localTime(e.edition_date, n.time, n.timezone), item: `edition:${e.edition_date}`, piece_id: null, source_sha256: e.sha256,
    caption_sha256: sha256(text), title_sha256: null, assets: [], cover: null,
    link: link ? { ...link, src, utm_content: utm, title: n.card_title, description: n.card_description } : null, text, holds_until: 'edition_sent',
  }
}

/** His Schedule the week (or Not this week) as the picks document stands now, his login only, for this week. */
function hisPress(i: Pick<ScheduleInputs, 'picks' | 'week'>, cfg: ScheduleConfig) {
  const doc = i.picks.find(p => p.doc_id === cfg.board.press_doc && p.updated_by === 'Krish' && isObj(p.body) && p.body.kind === cfg.board.press_kind && p.body.week === i.week)
  return doc ? { body: doc.body, revision: Number.isInteger(doc.revision) ? Number(doc.revision) : 0 } : null
}

/** The week's schedule card, or null while the switch is off. Pure. */
export function weekSchedule(i: ScheduleInputs, cfg: ScheduleConfig = SCHEDULE_CONFIG): WeekSchedule | null {
  if (cfg.enabled !== true) return null
  const channels = scheduleChannels(i.week, cfg)
  const posts = i.days.flatMap(d => postLines(i, d, channels, cfg))
  const note = noteLine(i, channels, cfg)
  const lines = [...posts, ...(note ? [note] : [])].sort((a, b) => a.due_at.localeCompare(b.due_at) || a.key.localeCompare(b.key))
  const payload = schedulePayloadSha256(i.week, lines)
  const supply = cfg.kept_channels.map(c => {
    const count = posts.filter(l => l.channel === c).length
    return { channel: c, channel_name: CHANNEL_NAME[c] ?? c, count, floor: cfg.supply_floor, short: count < cfg.supply_floor }
  })
  const gate = editionGate(shiftDays(i.week, -2), i.editionSent)
  const noteGate = editionGate(shiftDays(i.week, 5), i.editionSent)
  const b = cfg.board
  // The channels the set carries, in the set's own order (kept, then trial).
  const named = words(channels.filter(c => lines.some(l => l.channel === c)).map(c => CHANNEL_NAME[c] ?? c))
  const title = fill(b.title, { n: lines.length, channels: named || words(channels.map(c => CHANNEL_NAME[c] ?? c)), from: dateWord(i.week), to: dateWord(shiftDays(i.week, 6)) })
  const says = supply.filter(s => s.short).map(s => fill(b.supply_line, { k: s.count, posts: s.count === 1 ? 'post' : 'posts', channel: s.channel_name }))
  if (note && noteGate.state !== 'sent') says.push(b.note_hold_line)
  const his = hisPress(i, cfg)
  const yes = his?.body.approved === true
  const bound = yes && his!.body.payload_sha256 === payload
  const base = { version: 1 as const, week: i.week, channels, lines, payload_sha256: payload, supply, gate, note_gate: noteGate, title, sub: b.sub,
    approved_at: bound && typeof his!.body.at === 'string' ? his!.body.at : null, approved_sha256: yes && typeof his!.body.payload_sha256 === 'string' ? his!.body.payload_sha256 : null }
  // The gate first: no social post promises a Saturday email that did not go out. Unknown is held too.
  if (gate.state !== 'sent') return { ...base, state: 'held', line: b.gate_line, says, press: null, others: [] }
  if (!lines.length) return { ...base, state: 'empty', line: says[0] ?? fill(b.supply_line, { k: 0, posts: 'posts', channel: words(channels.map(c => CHANNEL_NAME[c] ?? c)) }), says, press: null, others: [] }
  if (bound) {
    return { ...base, state: 'signed', says, press: null, others: [],
      line: `Approved: exactly ${lines.length === 1 ? 'this 1 post' : `these ${lines.length} posts`}. The posting program schedules each one at its time. Nothing else will be posted.` }
  }
  const revision = his?.revision ?? i.picks.find(p => p.doc_id === b.press_doc)?.revision ?? 0
  const press: PressAction = {
    kind: 'press', label: yes ? b.label_changed : b.label, collection: 'picks', id: b.press_doc, revision,
    body: { kind: b.press_kind, week: i.week, approved: true, payload_sha256: payload, lines: lines.length },
    stamp: ['at'],
    done: `Approved: exactly ${lines.length === 1 ? 'this 1 post' : `these ${lines.length} posts`}, with the times, captions, files and links shown. The posting program schedules them. Nothing else will be posted.`,
  }
  const quiet: PressAction = {
    kind: 'press', label: b.quiet_label, collection: 'picks', id: b.press_doc, revision,
    body: { kind: b.press_kind, week: i.week, approved: false, reason: '' },
    choose: { path: 'reason', ask: 'Why not this week?', multi: false, required: true, options: b.reasons.map(r => ({ value: r.value, label: r.label })) },
    stamp: ['at'], done: 'Not this week. Nothing on this page will be posted.',
  }
  const declined = his?.body.approved === false
  const reason = declined ? b.reasons.find(r => r.value === reasonOf(his!.body))?.label ?? null : null
  // From Wednesday, silence is said with what it costs; it never falls back to sending on its own. Only a channel quiet
  // for a day or more is named (one that posted today is not quiet), and the days are the shortest of their gaps.
  if (!declined && i.today >= shiftDays(i.week, 2)) {
    const gap = (c: string) => Math.round((Date.parse(`${i.today}T00:00:00Z`) - Date.parse(`${i.lastSent![c]}T00:00:00Z`)) / DAY_MS)
    const quietOn = channels.filter(c => typeof i.lastSent?.[c] === 'string' && gap(c) >= 1)
    const d = quietOn.length ? Math.min(...quietOn.map(gap)) : null
    const n = { n: lines.length, posts: lines.length === 1 ? 'post' : 'posts', are: lines.length === 1 ? 'is' : 'are' }
    says.push(d !== null
      ? fill(b.waiting_line, { ...n, channels: words(quietOn.map(c => CHANNEL_NAME[c] ?? c)), d, days: d === 1 ? 'day' : 'days' })
      : fill(b.waiting_short, n))
  }
  const line = declined ? `Not this week${reason ? `: ${reason}` : ''}. Nothing on this page will be posted.`
    : yes ? 'These posts changed after you approved them, so your approval does not cover them. Look again and schedule the week again. Nothing is posted until you do.'
      : b.sub
  return { ...base, state: declined ? 'declined' : yes ? 'changed' : 'waiting', line, says, press, others: [quiet] }
}

/** The view's days as the schedule reads them. */
export function scheduleDays(days: Array<{ day: PostedDay; date: string; piece_id: string | null; manifest: { sha256: string; state: string } | null }>): ScheduleInputs['days'] {
  return days.map(d => ({ day: d.day, date: d.date, piece_id: d.piece_id, manifest: d.manifest ? { sha256: d.manifest.sha256, state: d.manifest.state } : null }))
}

export class ScheduleBindError extends Error { constructor(public status: number, message: string) { super(message) } }

/** His Schedule the week binds the set as the view builds it now: refused while the switch is off (409 schedule_off),
 *  while the edition-sent gate holds (409 schedule_held), for an empty week (409 schedule_empty), and when the press
 *  carries another payload (409 schedule_changed: a caption, file, time or link changed under his page). Not this week
 *  is not this check's. */
export function checkScheduleBind(body: Body, current: WeekSchedule | null | undefined, cfg: ScheduleConfig = SCHEDULE_CONFIG): void {
  if (body.kind !== cfg.board.press_kind || body.approved !== true) return
  if (!current) throw new ScheduleBindError(409, 'schedule_off')
  if (body.week !== current.week) throw new ScheduleBindError(409, 'schedule_not_found')
  if (current.state === 'held') throw new ScheduleBindError(409, 'schedule_held')
  if (!current.lines.length) throw new ScheduleBindError(409, 'schedule_empty')
  if (body.payload_sha256 !== current.payload_sha256) throw new ScheduleBindError(409, 'schedule_changed')
}

/** A Schedule the week document's shape (picks/week-schedule): his press with the week and the payload it binds, or Not
 *  this week with one of the reasons. */
export function scheduleBody(id: string, body: Body, cfg: ScheduleConfig = SCHEDULE_CONFIG): boolean {
  const b = cfg.board
  if (id !== b.press_doc || body.kind !== b.press_kind) return false
  const week = String(body.week)
  const d = new Date(`${week}T00:00:00Z`)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(week) || isNaN(+d) || d.toISOString().slice(0, 10) !== week || d.getUTCDay() !== 1) return false
  if (typeof body.approved !== 'boolean') return false
  if (body.approved === true) {
    if (Object.keys(body).some(k => !['kind', 'week', 'approved', 'payload_sha256', 'lines', 'at'].includes(k))) return false
    return SHA.test(String(body.payload_sha256)) && (!('lines' in body) || (Number.isSafeInteger(body.lines) && Number(body.lines) >= 0 && Number(body.lines) <= 500))
  }
  if (Object.keys(body).some(k => !['kind', 'week', 'approved', 'reason', 'at'].includes(k))) return false
  return b.reasons.some(r => r.value === reasonOf(body))
}
/** The reason chip he chose: one value, as the board writes a single choice (a string, or a list of one). */
export function reasonOf(body: Body): string | null {
  const r = Array.isArray(body.reason) && body.reason.length === 1 ? body.reason[0] : body.reason
  return typeof r === 'string' ? r : null
}
