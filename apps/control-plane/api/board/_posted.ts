import { yesByDay, type YesRow } from './_yes.js'
import type { SupabaseClient } from '@supabase/supabase-js'
import { validBody } from './_contracts.js'
import { atOrAfter, validCheck } from '../_checkedTime.js'
import { readWorkingSets } from '../_workingSet.js'
import type { Making, MakingChannel, MakingChannelPost } from '../_making.js'

// Growth's write-back (Krish, 2026-10-29: "Now that the growth repo takes care of more or less ALL posting, we need
// the growth repo to keep the publish board check boxes update with what it has done and when").
//
// POST /api/board/<Monday>/posted, Authorization: Bearer GROWTH_WRITEBACK_TOKEN (or the engine operator's key), body
// { day, piece_id, channel, post_url, posted_at, buffer_post_id }. One post ticks the day's <day>-<channel> box
// (board_ticks, through board_save, actor "growth") and records the channel on the piece's making record
// (content_ideas.meta.making.channels, merged as the making route merges it, guarded on updated_at). A post already
// recorded (the same buffer_post_id on that box) writes nothing and answers duplicate: true, so Growth may replay.
// It never posts anything: it records what Growth already posted. The piece must be scheduled for that day of that
// week, or nothing is written. Any day of the week has boxes: an off-day post is first-class (2026-10-30).
//
// GET /api/board/<Monday>/pieces, the same key, read-only: which piece sits on which day of the week and which boxes
// it has, {days: [{day, date, piece_id, channels, slot?}]}, and (2026-11-12) `live`: every post he marked live. slot (New York HH:MM) is given for an off day only; on
// Monday, Wednesday and Friday Growth uses the series slot it already holds (12:30). Growth's board_tick.py reads it,
// so it keeps no map of its own.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const BUFFER_ID = /^[A-Za-z0-9_-]{1,100}$/
const DAY_OFFSET = { mon: 0, tue: 1, wed: 2, thu: 3, fri: 4, sat: 5, sun: 6 } as const
export type PostedDay = keyof typeof DAY_OFFSET
export const DAYS = Object.keys(DAY_OFFSET) as PostedDay[]
/** The series days: the week's three pieces. Every other day is an off day. */
export const SERIES_DAYS: readonly PostedDay[] = ['mon', 'wed', 'fri']
/** The day's series, by the publication's rhythm (Monday follow.the.money, Wednesday under.the.hood, Friday mind.the.gap). */
const DAY_SERIES: Partial<Record<PostedDay, string>> = { mon: 'follow_the_money', wed: 'under_the_hood', fri: 'mind_the_gap' }
// The day's posting boxes on the board, with the label each box carries (the old board page drew the same boxes).
export const BOARD_CHANNELS = {
  substack: 'Substack: video post with the article',
  youtube: 'YouTube: the 3-minute video',
  shorts: 'YouTube Shorts',
  tiktok: 'TikTok',
  reels: 'Instagram Reels',
  linkedin: 'LinkedIn',
  spotify: 'Spotify: the video episode, its clip and chapters',
} as const
// The boxes Growth adds with its own posts (its board_tick.py BOXES), 2026-10-30.
export const GROWTH_CHANNELS = {
  instagram: 'Instagram',
  x: 'X',
  threads: 'Threads',
  facebook: 'Facebook',
  'substack-notes': 'Substack Notes',
} as const
export const POSTED_CHANNELS = { ...BOARD_CHANNELS, ...GROWTH_CHANNELS } as const
export type PostedChannel = keyof typeof POSTED_CHANNELS
/** The making record's name for a box's channel, where it differs. */
const MAKING_NAME: Partial<Record<PostedChannel, MakingChannel>> = { 'substack-notes': 'notes' }
/** The boxes a series day has, and the boxes an off-day post has (a short cut or a still, never the article). */
export const SERIES_DAY_CHANNELS: readonly PostedChannel[] = ['substack', 'youtube', 'shorts', 'tiktok', 'reels', 'linkedin', 'spotify', 'x', 'threads', 'facebook', 'substack-notes']
export const OFF_DAY_CHANNELS: readonly PostedChannel[] = ['shorts', 'tiktok', 'reels', 'instagram', 'linkedin', 'x', 'threads', 'facebook', 'substack-notes']
/** An off-day post's New York slot. Assumed: the series slot (Growth's mix.json reserved.time) until Krish or Growth
 *  names another; a piece's own meta.offday.slot wins. */
export const OFF_DAY_SLOT = '12:30'
export const POSTED_ACTOR = 'growth'
const MAX_POSTS = 20

export interface PostedInput { day: PostedDay; piece_id: string; channel: PostedChannel; post_url: string; posted_at: string; buffer_post_id: string }
export interface PostedResult { status: number; body: Body }

function receiptUrl(v: unknown): v is string {
  if (typeof v !== 'string' || v.length > 2048 || !/^https:\/\/[^/?#]/.test(v) || /[\s\\]/.test(v)) return false
  try {
    const url = new URL(v)
    return !!url.hostname && !url.username && !url.password
  } catch { return false }
}

function validReceipt(post: unknown): post is Required<MakingChannelPost> {
  return isObj(post) && validCheck(post.posted_at) && receiptUrl(post.url)
    && typeof post.buffer_post_id === 'string' && BUFFER_ID.test(post.buffer_post_id)
}

/** Keep damaged historical rows behind real receipts when applying the existing twenty-post limit. */
function receiptOrder(a: Body, b: Body): number {
  const left = validReceipt(a) ? a.posted_at : null, right = validReceipt(b) ? b.posted_at : null
  if (!left || !right) return Number(!!left) - Number(!!right)
  if (!atOrAfter(left, right)) return -1
  return atOrAfter(right, left) ? 0 : 1
}

/** Old boxes were in arrival order. Pair the time with the URL and id of the same stored delivery. */
export function latestReceipt(posts: unknown): Required<MakingChannelPost> | null {
  let latest: Required<MakingChannelPost> | null = null
  if (!Array.isArray(posts)) return null
  for (const post of posts) {
    if (!validReceipt(post)) continue
    if (!latest || atOrAfter(post.posted_at, latest.posted_at)) {
      latest = { posted_at: post.posted_at, url: post.url, buffer_post_id: post.buffer_post_id }
    }
  }
  return latest
}

/** The body Growth sends, checked, or the reason it is refused. */
export function postedInput(body: unknown): { input?: PostedInput; problem?: string } {
  if (!isObj(body)) return { problem: 'the body is an object' }
  const allowed = ['day', 'piece_id', 'channel', 'post_url', 'posted_at', 'buffer_post_id']
  const extra = Object.keys(body).filter(k => !allowed.includes(k))
  if (extra.length) return { problem: `unknown fields: ${extra.join(', ')}` }
  if (typeof body.day !== 'string' || !Object.hasOwn(DAY_OFFSET, body.day)) return { problem: `day is one of ${DAYS.join(', ')}` }
  if (typeof body.piece_id !== 'string' || !UUID.test(body.piece_id)) return { problem: 'piece_id is the content_ideas id' }
  if (typeof body.channel !== 'string' || !Object.hasOwn(POSTED_CHANNELS, body.channel)) return { problem: `channel is one of ${Object.keys(POSTED_CHANNELS).join(', ')}` }
  if (!receiptUrl(body.post_url)) return { problem: 'post_url is the live post, https' }
  if (!validCheck(body.posted_at)) return { problem: 'posted_at needs the ISO 8601 post time with seconds and a zone, for example 2026-11-09T14:00:00Z' }
  if (typeof body.buffer_post_id !== 'string' || !BUFFER_ID.test(body.buffer_post_id)) return { problem: 'buffer_post_id is the Buffer post id' }
  return { input: { ...(body as unknown as PostedInput), piece_id: body.piece_id.toLowerCase() } }
}

/** The date a day of a week falls on, YYYY-MM-DD. */
export function dayDate(week: string, day: PostedDay): string {
  const d = new Date(`${week}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() + DAY_OFFSET[day])
  return d.toISOString().slice(0, 10)
}

/** Ticks the day's box for one post and records it on the piece. */
export async function recordPosted(db: SupabaseClient, week: string, raw: unknown, now: string): Promise<PostedResult> {
  const { input, problem } = postedInput(raw)
  if (!input) return { status: 400, body: { ok: false, error: 'invalid_posted', problem } }
  const { day, piece_id, channel } = input
  const piece = await db.from('content_ideas').select('id, scheduled_for').eq('id', piece_id).maybeSingle()
  if (piece.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
  if (!piece.data) return { status: 404, body: { ok: false, error: 'piece_not_found' } }
  const date = dayDate(week, day)
  if (String((piece.data as Body).scheduled_for || '') !== date)
    return { status: 409, body: { ok: false, error: 'not_this_day', problem: `the piece is scheduled for ${(piece.data as Body).scheduled_for || 'no day'}, not ${date}` } }

  const tickId = `${day}-${channel}`
  const post = { buffer_post_id: input.buffer_post_id, url: input.post_url, posted_at: input.posted_at, recorded_at: now }
  let tick: Body | null = null, duplicate = false
  for (let tries = 0; tries < 2 && !tick; tries++) {
    const read = await db.from('board_ticks').select('body, revision').eq('week', week).eq('tick_id', tickId).maybeSingle()
    if (read.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
    const held: Body = isObj(read.data?.body) ? read.data!.body : {}
    const posts = Array.isArray(held.posts) ? (held.posts as Body[]).filter(isObj) : []
    if (held.piece_id && held.piece_id !== piece_id) return { status: 409, body: { ok: false, error: 'box_holds_another_piece' } }
    if (posts.some(p => p.buffer_post_id === input.buffer_post_id)) { tick = held; duplicate = true; break }
    const kept = [...posts, post].sort(receiptOrder).slice(-MAX_POSTS)
    const body: Body = { ...held, done: true, day, piece_id, step: channel, channel, label: POSTED_CHANNELS[channel], at: latestReceipt(kept)?.posted_at, by: POSTED_ACTOR, posts: kept }
    if (!validBody('ticks', tickId, body)) return { status: 400, body: { ok: false, error: 'invalid_posted' } }
    const saved = await db.rpc('board_save', { p_week: week, p_collection: 'ticks', p_id: tickId, p_body: body, p_revision: Number(read.data?.revision || 0), p_actor: POSTED_ACTOR })
    if (saved.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
    if (saved.data?.ok) tick = body
    else if (saved.data?.error !== 'revision_conflict') return { status: 409, body: { ok: false, error: String(saved.data?.error || 'board_save_refused') } }
  }
  if (!tick) return { status: 409, body: { ok: false, error: 'revision_conflict', problem: 'the box changed twice while this was written; send it again' } }

  // The making record: where the piece counts (AGENTS.md rule 14). The box is already ticked; a making write that
  // cannot land is said, and a replay writes it (the box answers duplicate, the record is still checked).
  const { mergeMaking } = await import('../_making.js')
  // Replays must use the stored receipt, never a different URL or time
  // supplied on a retry with the same provider id.
  const entry = latestReceipt(tick.posts)
  if (!entry) return { status: 409, body: { ok: false, error: 'invalid_stored_receipt' } }
  const making_name: MakingChannel = MAKING_NAME[channel] ?? channel as MakingChannel
  for (let tries = 0; tries < 2; tries++) {
    const read = await db.from('content_ideas').select('id, meta, updated_at').eq('id', piece_id).maybeSingle()
    if (read.error || !read.data) break
    const meta: Body = isObj((read.data as Body).meta) ? (read.data as Body).meta as Body : {}
    const prev = isObj(meta.making) ? meta.making as unknown as Making : null
    const held = prev?.channels?.[making_name]
    if (held && held.buffer_post_id === entry.buffer_post_id) return { status: 200, body: { ok: true, duplicate, tick_id: tickId, tick, making_channel: held } }
    // Preserve the latest channel receipt when an earlier delivery arrives
    // late or is replayed. The tick above keeps both in chronological order.
    if (validCheck(held?.posted_at) && !atOrAfter(entry.posted_at, held.posted_at))
      return { status: 200, body: { ok: true, duplicate, tick_id: tickId, tick, making_channel: held } }
    const making = mergeMaking(prev, { channels: { [making_name]: entry } }, POSTED_ACTOR, now)
    const written = await db.from('content_ideas').update({ meta: { ...meta, making }, updated_at: now })
      .eq('id', piece_id).eq('updated_at', (read.data as Body).updated_at).select('id')
    if (written.error) break
    if (written.data?.length) return { status: 200, body: { ok: true, duplicate, tick_id: tickId, tick, making_channel: entry } }
  }
  return { status: 200, body: { ok: true, duplicate, tick_id: tickId, tick, making_channel: null, problem: 'the box is ticked; the piece\'s making record could not be written, so send this post again' } }
}

export interface PieceDay { day: PostedDay; date: string; piece_id: string; channels: PostedChannel[]; slot?: string }
const SLOT = /^([01]\d|2[0-3]):[0-5]\d$/

/** The one piece on each day of a week, from the week's content_ideas rows (scheduled_for, lane_slot, state, buried_at,
 *  meta, updated_at): scheduled for that date and not buried or dropped. When two share a date, a series day keeps the
 *  piece of its own series, an off day the piece whose meta.offday names that date, then the one changed last. Growth's
 *  read (readPieces) and the board's live overlay (_live.ts) both use it, so the two never disagree on a day's piece. */
export function piecesByDay(week: string, raw: Body[]): Array<{ day: PostedDay; date: string; piece: Body; series: boolean }> {
  const rows = raw.filter(r => !r.buried_at && r.state !== 'dropped' && typeof r.id === 'string' && UUID.test(r.id))
  const out: Array<{ day: PostedDay; date: string; piece: Body; series: boolean }> = []
  for (const day of DAYS) {
    const date = dayDate(week, day)
    const series = SERIES_DAYS.includes(day)
    const offday = (r: Body) => isObj(r.meta) && isObj(r.meta.offday) && !r.meta.offday.withdrawn_at && r.meta.offday.date === date
    const rank = (r: Body) => (series ? (r.lane_slot === DAY_SERIES[day] ? 2 : 0) : (offday(r) ? 2 : 0))
    const here = rows.filter(r => r.scheduled_for === date)
      .sort((a, b) => rank(b) - rank(a) || String(b.updated_at || '').localeCompare(String(a.updated_at || '')) || String(a.id).localeCompare(String(b.id)))
    if (here[0]) out.push({ day, date, piece: here[0], series })
  }
  return out
}

/** Which piece sits on which day of the week, and its boxes. A piece is on a day when it is scheduled for that date,
 *  not buried or dropped, and his approval holds it there (the ideas gate, _gate.ts: content-engine makes, and Growth posts, only what
 *  he approved). When two share a date, a series day keeps the piece of its own series, an off day the piece whose
 *  meta.offday names that date, then the one changed last; one piece a day, as Growth reads it. When his approvals
 *  cannot be read, nothing is handed over (503 approvals_unavailable), never everything. */
export async function readPieces(db: SupabaseClient, week: string,
  loadIdeas: (week: string) => Promise<Body | null> = async w => (await import('./_view.js')).readWeekIdeas(w)): Promise<{ status: number; body: Body }> {
  const end = dayDate(week, 'sun')
  const read = await readWorkingSets(db, db.from('content_ideas').select('id, body, scheduled_for, lane_slot, state, buried_at, meta, updated_at')
    .gte('scheduled_for', week).lte('scheduled_for', end))
  if (read.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
  const { readApprovals, gatePieces } = await import('./_gate.js')
  const approvals = await readApprovals(db, week)
  if (!approvals) return { status: 503, body: { ok: false, error: 'approvals_unavailable' } }
  // Check the same option text the board checks. Unpinned weeks need no extra read.
  const pinned = approvals.some(a => a.via === 'pick' && a.option_sha256)
  const ideas = pinned ? await loadIdeas(week).catch(() => null) : null
  if (pinned && !isObj(ideas?.days)) return { status: 503, body: { ok: false, error: 'ideas_unavailable' } }
  const { approved, unreadable } = gatePieces(week, (read.data || []) as Body[], approvals, ideas)
  if (unreadable.size) return { status: 503, body: { ok: false, error: 'ideas_unavailable' } }
  const selected = piecesByDay(week, approved)
  const days: PieceDay[] = selected.map(({ day, date, piece, series }) => {
    const entry: PieceDay = { day, date, piece_id: String(piece.id).toLowerCase(), channels: [...(series ? SERIES_DAY_CHANNELS : OFF_DAY_CHANNELS)] }
    if (!series) {
      const own = isObj(piece.meta) && isObj(piece.meta.offday) ? String(piece.meta.offday.slot || '') : ''
      entry.slot = SLOT.test(own) ? own : OFF_DAY_SLOT
    }
    return entry
  })
  // His one press on the week's filler (picks/mix, Ruling, Krish, 2026-10-30): content-engine makes and Growth posts within this mix,
  // and only once approved is true. Null until he presses.
  const pressed = await db.from('board_documents').select('body').eq('week', week).eq('collection', 'picks').eq('doc_id', 'mix').maybeSingle()
  if (pressed.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
  const m = isObj(pressed.data) && isObj(pressed.data.body) ? pressed.data.body : null
  const mix = m && m.kind === 'mix' ? { approved: m.approved === true, days: m.days, mix_sha256: m.mix_sha256, at: m.at ?? null } : null
  // Each off-day option he approved (Ruling, Krish, 2026-11-01: each option is judged on its own, idea and direction):
  // content-engine makes the mock from the direction he approved (Ruling, Krish, 2026-11-26), exactly as it was shown (shown), and puts it back on the card.
  // An option counts once its idea is approved and its direction, if it had one, is too; a returned mock he has not
  // yet approved is said in mock.
  const off = await db.from('board_documents').select('doc_id,body,updated_by').eq('week', week).eq('collection', 'queue').like('doc_id', 'off-%')
  if (off.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
  // Only an option his Approve stands on (the ideas gate): his own press, and its latest answer an approval. And only
  // on the day the one place says it is on (offday_items, _offdayItems.ts; Ruling, Krish, 2026-11-12: any off-day post
  // moves to any day at his press): an option he moved is handed over on its new day, in its new week, and never on
  // the day it left. When the items cannot be read, nothing is handed over (503), never a day that may be stale.
  const standing = new Set(approvals.map(a => a.doc))
  const { readItems, placedHere } = await import('./_offdayItems.js')
  const items = await readItems(db, week)
  if (!items) return { status: 503, body: { ok: false, error: 'items_unavailable' } }
  const offdays = (off.data || []).flatMap(row => {
    if (row.updated_by !== 'Krish' || !standing.has(`queue/${String(row.doc_id)}`)) return []
    const placed = placedHere(items, week, String(row.doc_id))
    if (!placed.keep) return []
    const b = isObj(row.body) ? row.body : null
    const idea = b && isObj(b.idea) ? b.idea : null
    if (!b || !idea || idea.verdict !== 'approve') return []
    const dir = isObj(b.direction) ? b.direction : null
    if (dir && dir.verdict !== 'approve') return []
    const mock = isObj(b.mock) ? b.mock : null
    return [{ id: String(row.doc_id), day: b.day ?? null, option_id: b.option_id ?? null, format: b.format ?? null,
      idea: idea.shown ?? null, direction: dir ? dir.shown ?? null : null,
      mock: mock ? { verdict: mock.verdict ?? null, words: mock.words ?? null } : null,
      // His open words on the option, exactly as typed (Krish, 2026-11-02: "it would contain the exact meme text to
      // put above the meme video"): content-engine makes the post with them.
      note: isObj(b.note) && typeof b.note.words === 'string' ? b.note.words : null,
      approved_at: dir?.at ?? idea.at ?? null,
      // Where its day lives (2026-11-12): the item, the version a move names and its date, so content-engine makes it and Growth posts it
      // on that day and nowhere else; moved_from when he moved it here from another day.
      item: placed.item?.item ?? null, version: placed.item?.version ?? null, date: dayDate(week, String(row.doc_id).slice(4, 7) as PostedDay),
      moved_from: isObj(b.moved) && typeof b.moved.from_week === 'string' ? { week: b.moved.from_week, day: b.moved.from_day ?? null } : null }]
  }).sort((a, b) => String(a.id).localeCompare(String(b.id)))
  // His yes for each day, from wherever he gave it (_yes.ts, one yes anywhere): Growth schedules a day's go-lives on it.
  const said = await db.from('board_documents').select('doc_id,body,updated_by').eq('week', week).eq('collection', 'picks')
    .or('doc_id.like.yes-%,doc_id.like.%-publish,doc_id.like.live-%')
  if (said.error) return { status: 503, body: { ok: false, error: 'board_store_unavailable' } }
  const answers = (said.data || []) as Array<YesRow & { body: Body; updated_by: string }>
  const yes = yesByDay(answers)
  // Keep the date, boxes and actual posts for reconciliation. A day answer
  // alone must never tell Growth to release a stale or unapproved package.
  const { dayManifest, readDrafts } = await import('./_manifest.js')
  const bound = selected.filter(({ day, piece }) => {
    const meta = isObj(piece.meta) ? piece.meta : {}
    const pack = isObj(meta.making) && isObj(meta.making.pack) ? meta.making.pack : {}
    return yes[day]?.approved && (meta.fact_check || pack.parent_sha256 || pack.manifest_sha256)
  })
  const drafts = await readDrafts(db, bound.map(({ piece }) => piece))
  for (const { day, piece } of bound) {
    const draft = drafts.get(String(piece.id).toLowerCase())
    if (draft?.qa !== 'passed' || dayManifest(draft, answers, day)?.state !== 'approved') delete yes[day]
  }
  for (const press of answers) {
    if (!isObj(press.body) || press.body.kind !== 'approve_publish' || !press.body.manifest_sha256) continue
    const day = String(press.body.day)
    if (yes[day]?.via === 'publish_press' && yes[day]?.approved
      && !days.some(d => d.day === day && d.piece_id === press.body.piece_id)) delete yes[day]
  }
  // Every post he marked live on the board ("It's live", _itsLive.ts), for Growth's learning: a post he made by hand
  // is one Buffer never saw. Each with its day, its piece or off-day option, its channels, its link and when.
  const { liveByDay } = await import('./_itsLive.js')
  const marked = liveByDay((said.data || []) as Array<{ doc_id: string; body: Body; updated_by: string }>)
  const live = DAYS.flatMap(d => (marked[d] || []).map(p => ({ day: d, date: dayDate(week, d), piece_id: p.piece_id ?? null, option: p.option ?? null,
    channels: p.channels, url: p.url, at: p.at, by: p.by })))
  return { status: 200, body: { days, mix, offdays, yes, live } }
}

// ── A piece's scheduled posts, from Growth's own record (2026-11-12) ────────────────────────────────────────────────
//
// Ruling (Krish, 2026-11-12): the board shows exactly where everything is. Fri 13 Nov was scheduled while the board said
// "Ready to post: Growth posts it on the day", because the write-back above takes only a post that went out, and an
// off-day item's (POST /offday-posts) has no piece. So POST /api/board/<Monday>/offday-posts also takes a piece's own
// entries, {piece_id, day, state: scheduled | cancelled, channel, due_at, buffer_post_id}: each is kept on the day's box
// for that channel (board_ticks <day>-<channel>, done stays false, actor growth) as `scheduled`, and the view says
// "Scheduled on Substack Notes for Fri 13 Nov, 12:40". A box already ticked done (the post went out) is never touched,
// and the piece must be on that day, as for a post that went out.

export interface PieceScheduled { piece_id: string; day: PostedDay; state: 'scheduled' | 'cancelled'; channel: PostedChannel; due_at: string | null; buffer_post_id: string | null }

/** One piece entry of Growth's posting record, or null when it is not one. */
export function pieceScheduled(v: unknown): PieceScheduled | null {
  if (!isObj(v) || typeof v.piece_id !== 'string' || !UUID.test(v.piece_id)) return null
  if (!Object.hasOwn(DAY_OFFSET, String(v.day)) || !Object.hasOwn(POSTED_CHANNELS, String(v.channel))) return null
  if (v.state !== 'scheduled' && v.state !== 'cancelled') return null
  const due = typeof v.due_at === 'string' && Number.isFinite(Date.parse(v.due_at)) ? new Date(v.due_at).toISOString() : null
  if (v.state === 'scheduled' && !due) return null
  const buffer = typeof v.buffer_post_id === 'string' && BUFFER_ID.test(v.buffer_post_id) ? v.buffer_post_id : null
  return { piece_id: v.piece_id.toLowerCase(), day: v.day as PostedDay, state: v.state, channel: v.channel as PostedChannel, due_at: due, buffer_post_id: buffer }
}

/** Keep each scheduled post on its piece's box; a cancelled one comes off. Counts what it kept and what it left. */
export async function recordScheduled(db: SupabaseClient, week: string, entries: PieceScheduled[], now: string): Promise<{ kept: number; left: number; failed: boolean }> {
  let kept = 0, left = 0
  const days = new Map<string, string | null>()
  for (const e of entries) {
    if (!days.has(e.piece_id)) {
      const p = await db.from('content_ideas').select('id, scheduled_for').eq('id', e.piece_id).maybeSingle()
      if (p.error) return { kept, left, failed: true }
      days.set(e.piece_id, p.data ? String((p.data as Body).scheduled_for || '').slice(0, 10) : null)
    }
    if (days.get(e.piece_id) !== dayDate(week, e.day)) { left++; continue }
    const tickId = `${e.day}-${e.channel}`
    const read = await db.from('board_ticks').select('body, revision').eq('week', week).eq('tick_id', tickId).maybeSingle()
    if (read.error) return { kept, left, failed: true }
    const held: Body = isObj(read.data?.body) ? read.data!.body : {}
    if (held.done === true || (held.piece_id && held.piece_id !== e.piece_id)) { left++; continue }
    const was = Array.isArray(held.scheduled) ? (held.scheduled as Body[]).filter(isObj) : []
    const rest = was.filter(s => !(e.buffer_post_id ? s.buffer_post_id === e.buffer_post_id : s.due_at === e.due_at))
    const scheduled = e.state === 'scheduled' ? [...rest, { due_at: e.due_at, buffer_post_id: e.buffer_post_id, at: now }].slice(-MAX_POSTS) : rest
    const body: Body = { ...held, done: false, day: e.day, piece_id: e.piece_id, step: e.channel, channel: e.channel, label: POSTED_CHANNELS[e.channel], by: POSTED_ACTOR, scheduled }
    if (!validBody('ticks', tickId, body)) { left++; continue }
    const saved = await db.rpc('board_save', { p_week: week, p_collection: 'ticks', p_id: tickId, p_body: body, p_revision: Number(read.data?.revision || 0), p_actor: POSTED_ACTOR })
    if (saved.error) return { kept, left, failed: true }
    if (saved.data?.ok) kept++
    else left++
  }
  return { kept, left, failed: false }
}

/** A day's scheduled posts for its piece, from the boxes Growth keeps (`scheduled`), soonest first; a box already done
 *  is out, not scheduled. Pure. */
export function scheduledOf(ticks: Array<{ tick_id: string; body: Body; updated_by: string }> | undefined, day: string, pieceId: string | null): Array<{ channel: string; label: string; due_at: string }> {
  const out: Array<{ channel: string; label: string; due_at: string }> = []
  for (const t of ticks || []) {
    if (t.updated_by !== POSTED_ACTOR || !isObj(t.body) || t.body.done === true || t.body.day !== day) continue
    if (pieceId && t.body.piece_id && String(t.body.piece_id).toLowerCase() !== pieceId) continue
    for (const s of Array.isArray(t.body.scheduled) ? (t.body.scheduled as Body[]).filter(isObj) : []) {
      if (typeof s.due_at === 'string' && Number.isFinite(Date.parse(s.due_at))) out.push({ channel: String(t.body.channel || t.body.step), label: String(t.body.label || t.body.step), due_at: s.due_at })
    }
  }
  return out.sort((a, b) => Date.parse(a.due_at) - Date.parse(b.due_at))
}
