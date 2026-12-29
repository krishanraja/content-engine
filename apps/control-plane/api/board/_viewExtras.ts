import { saturdayHold } from './_goodNews.js'
import { POSTED_CHANNELS, dayDate, latestReceipt, type PostedDay } from './_posted.js'
import { offdaySides } from './_offdaySides.js'
import { yesByDay } from './_yes.js'
import { filesSide, filesYes } from './_offdayFinal.js'
import { offdayPieceId } from './_offdayPiece.js'
import type { Draft } from './_manifest.js'
import { OUTCOMES, OUTCOME_OF_USE, OUTCOME_OF_VERDICT, approvedLabel, cutSoWhat, dayShort, dayWords, goes, optionSha, pickHold, seriesChoices, type Approval, type Outcome } from './_gate.js'
import { channelOfUrl, type LivePost } from './_itsLive.js'
import { driveFolderIdOf } from './_drivePosts.js'
import { carriedItems, dayLabel as dateLabel, dayOptions, elsewhereLines, moveSpec, twinLines, viewPosts, type MoveSpec, type OffdayItem, type ViewGrowthPost } from './_offdayItems.js'
import type { ViewStage } from './_stage.js'
import { replacePress, seriesMoveSpec } from './_seriesMoves.js'
import { headlineOf } from './_ideaRecord.js'

// The parts of the week the live board needs beside each day's next step (Ruling, Krish, 2026-11-11: one live board, in
// Control Centre; the old board is a read-only archive; Ruling, Krish, 2026-11-13: the old boards are retired for good and redirect to it). Contract 1.2.0 of GET /api/board/<Monday>/view adds, on each
// day: every piece on it (`pieces`, so a second piece or an off-day piece is never hidden behind the first), the day's
// options in full with the presses that answer them (`options`), his comments on it (`comments`), what Growth has
// posted (`posted`) and his yes (`yes`); and on the week, the board's change signal (`revision`).
//
// A press is the action kind `press`: the document the old board's button saved, built here from the same records, so
// the live board saves it as it is (PUT /api/board/<Monday>/<collection>/<id>) or posts it to one of this board's own
// routes (op). The live board fills in only his words (`words.path`) and the time (`stamp`); the server checks every
// body as before (validBody) and binds each hash it binds (preparePress). Nothing here decides for him.
//
// The ideas gate (contract 1.3.0; docs/PUBLISH_BOARDS.md, "The ideas gate"): every idea on the ideas board ends in one
// of five outcomes (_gate.ts OUTCOMES), each a press that says where it sends the idea (`goes`), and only Approve puts an
// idea on the publish board. An option says which outcome it has (`outcome`), and an option whose words a session wrote
// as decided is held until he presses (`held`): his words in a session are kept, never read as his press.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const DAY_NAME: Record<string, string> = { mon: 'Monday', tue: 'Tuesday', wed: 'Wednesday', thu: 'Thursday', fri: 'Friday', sat: 'Saturday', sun: 'Sunday' }
const SERIES_SLOT: Record<string, string> = { mon: 'follow_the_money', wed: 'under_the_hood', fri: 'mind_the_gap' }
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const cut = (v: unknown, n: number) => (typeof v === 'string' ? v.trim().replace(/\s+/g, ' ').slice(0, n) : '')
const https = (v: unknown) => (typeof v === 'string' && /^https:\/\/[^\s]{1,2000}$/.test(v) ? v : undefined)

/** A press on the live board: a board document saved as built here, or a post to one of the board's own routes. */
export type PressAction = {
  kind: 'press'
  label: string
  /** PUT /api/board/<Monday>/<collection>/<id> with { body, revision }. `{t}` in id is replaced by the press time, and a
   *  body value that is exactly "{id}" by the id (a comment is its own thread). */
  collection?: 'picks' | 'queue' | 'comments'
  id?: string
  revision?: number
  /** Or POST /api/board/<Monday>/<op> with the body (material: his research pasted onto the piece; live: a post he
   *  marked live, contract 1.8.0, _itsLive.ts; replace: his Approve on a day that already holds a piece, contract 1.13.0,
   *  _seriesMoves.ts, with the chosen `current_to`). */
  op?: 'material' | 'live' | 'replace' | 'look' | 'style' | 'takes-in'
  /** Contract 1.8.0: the week the press saves into, when it is not the week the board shows (an idea for later,
   *  answered on its own week's board or approved onto a later one; GET /api/board/later). */
  week?: string
  body: Body
  /** His words: asked before the press, written at this dot path; required ones are never sent empty. */
  words?: { path: string; ask: string; required: boolean }
  /** Contract 1.8.0: a choice he makes before the press, written at this dot path as the values he chose (several when
   *  multi). from_link: the option whose hosts the link names is chosen for him first, and he can change it. */
  choose?: { path: string; ask: string; multi: boolean; required: boolean; from_link?: boolean; options: Array<{ value: string; label: string; hosts?: string[]; still?: string; line?: string; why?: string; audio?: string }> }
  /** Dot paths set to the press time (ISO). */
  stamp: string[]
  /** What the board says once it is saved. */
  done: string
  /** Contract 1.3.0: which of the five outcomes the press gives an idea, and where that sends it, said before he presses. */
  outcome?: Outcome
  goes?: string
  /** Contract 1.17.0: what the board does once the press is saved: the prompt it opens (Open a production session
   *  saves his approval of the story, then opens the production session). */
  after?: import('./_view.js').PromptAction
  /** Contract 1.21.0: an Approve scripts press carries the scripts for the board to show as a review: each cut's words,
   *  readable and editable in place, with one Approve (Krish, 2026-11-17: "Surely we can do a 10x better job of having
   *  the scripts easy to review, and ideally I can manually edit them too"). The board writes the words he approves at
   *  `path` (body.texts.<cut>) and his press's own words: `approve` as he leaves them, `approve_edited` when he changed any. */
  scripts?: ScriptReview
}

/** The scripts an Approve scripts press shows (contract 1.21.0). */
export interface ScriptReview {
  path: string
  approve: string
  approve_edited: string
  /** Said under the scripts once he changes a word: what happens to edited words before his Teleprompter. */
  edited_note: string
  cuts: Array<{ cut: 'long' | 'short'; label: string; text: string; words: number; minutes: number; filed_at: string | null; material_id: string }>
}

export interface ViewOption {
  id: string
  doc_id: string
  title: string
  text: string
  format: string | null
  source: string | null
  /** Where it stands: open, picked, approved, decided, improve, rejected, next_week, revised, or a press use. */
  status: string
  /** His words on it, or the decision the week's plan records in his words. */
  said: string | null
  /** Contract 1.18.0: what it came from, to open (the card he saved, on a held ask of his). https only. */
  link?: { label: string; href: string }
  stories?: Array<{ headline: string; what: string; date: string | null; source: string | null; href?: string; media_kind: string | null; media?: string }>
  stories_due?: string | null
  /** Whether the good news holds this week's stories (found on or after the week's Thursday). */
  stories_fresh?: boolean
  actions: PressAction[]
  /** Contract 1.3.0: the outcome he gave it (one of five), or null while it waits on him. */
  outcome?: { id: Outcome; label: string; at: string | null; words: string | null } | null
  /** Contract 1.3.0: why it cannot cross to the publish board yet (words a session wrote for him, changed words). */
  held?: string
  /** Contract 1.7.0: the Drive folder of the post made for it (the week's plan, `drive`), whose assets the day's
   *  `posts` lists; null when nothing is filed for it yet. An off-day option only. */
  post?: string | null
  /** Contract 1.9.0: an off-day option's item in the one place its day lives (offday_items, _offdayItems.ts): its key,
   *  the version a move names, where it came from (the engine's plan or Growth) and where it stands. */
  item?: { key: string; version: number; source: 'engine' | 'growth'; state: string; origin_week: string }
  /** Contract 1.9.0: "Move to…", the days it may go to and whether it may go back to his Ideas for Later; null when
   *  the one place could not be read (nothing moves on a guess). */
  move?: MoveSpec | null
  /** Contract 1.9.0: a post Growth scheduled on a platform for a day it is no longer on, said plainly. */
  elsewhere?: string[]
  /** Contract 1.9.0: Growth's own record of the post (made, scheduled with when, live with its link). */
  posts?: ViewGrowthPost[]
  /** Contract 1.10.0, one post, one item (_onePost.ts): this option is a post that is already an item on another day
   *  (or in his Ideas for Later) under another id. It is that item: its Approve here moves it here, never a copy. */
  same_post?: { item: string; week: string | null; day: string | null; date: string | null; state: string; line: string }
  /** Contract 1.10.0 (_stage.ts): the one state the board shows it in, from the records: idea, approved, made,
   *  scheduled (with when), live (with its links) or missed (its day passed and it is not marked live). */
  stage?: ViewStage
  /** Contract 1.24.0, a meme template (Krish, 2026-11-17: "why can we not create a pipeline of existing meme videos that
   *  could be good to reskin, and show me those in here? Then I could think of a funny caption for it thats related to
   *  AI."): the clip to reskin, where it was found, who made it, what happens in it and why it fits an AI caption. An
   *  off-day option of kind meme only; https links only. His caption goes in the option's note, his Approve makes it a
   *  meme post, and Move to puts it on any day. */
  template?: ViewTemplate
  /** Contract 1.24.0: 2 to 4 caption drafts for a meme template, ideas only; his own caption is the one used. */
  caption_ideas?: string[]
}
/** A meme template as the view shows it (contract 1.24.0). */
export interface ViewTemplate {
  title: string
  clip: { url: string; page: string; poster: string | null; seconds: number | null }
  found: { place: string; label: string; url: string | null }
  credit: string
  what_happens: string
  why_it_works: string
  mechanism: string[]
  moment: string | null
  date: string | null
}
export interface ViewPiece {
  id: string; title: string; series: string; state: string; published: boolean; on_day: boolean
  /** Contract 1.13.0: Move to… on the piece, the same shape as an off-day item's `move` (_seriesMoves.ts), its item
   *  piece:<id>; null when it does not move here (out, buried, an off-day post, or the view has no clock). */
  move?: MoveSpec | null
  /** Contract 1.3.0: the approval that holds it on its day ("Approved by you, Sun 9 Nov, 08:07"). */
  approval?: { at: string; label: string; via: string } | null
  /** Contract 1.10.0 (_stage.ts): the one state the board shows it in, from the records. */
  stage?: ViewStage
}
export interface ViewComment { at: string; by: string; anchor: string; text: string }
/** What went out on a day: Growth's posts (its ticks) and, from contract 1.8.0, the posts he marked live (by 'you'). */
export interface ViewPosted { step: string; label: string; at: string | null; href?: string; by?: 'growth' | 'you' }
export interface ViewYes { approved: boolean; via: string; at: string; words: string | null }

export interface ExtrasInputs {
  week: string
  pieces: Body[]
  picks: Array<{ doc_id: string; body: Body; updated_by: string; updated_at?: string; revision?: number }>
  queue: Array<{ doc_id: string; body: Body; updated_by: string; updated_at?: string; revision?: number }>
  ideas: Body | null
  comments?: Array<{ doc_id: string; body: Body; updated_by: string; updated_at?: string }>
  ticks?: Array<{ tick_id: string; body: Body; updated_by: string }>
  /** The approvals that stand now (board_approvals_now), or null when they cannot be read: then nothing is approved. */
  approvals: Approval[] | null
  /** The one place an off-day item's day lives (offday_items), or null when it cannot be read; left out, the plan only. */
  items?: OffdayItem[] | null
  /** Every item of every week on a day or in his Ideas for Later, for one post, one item (_onePost.ts); left out, the
   *  week's own only. */
  all_items?: OffdayItem[] | null
  /** The week plans beside this one (the week before and after, by Monday), so an item on a day says where else the
   *  same post is up as an idea. */
  plans?: Record<string, Body | null>
  /** When the view is read: a move offers today through the next four weeks. */
  now?: Date
  /** Each piece's draft manifest, by piece id (_manifest.ts readDrafts); left out, no off-day post offers its final yes. */
  drafts?: Record<string, Draft>
  /** The day from which an off-day post he does not record offers its final yes (_offdayFinal.ts finalYesFrom); off unless said. */
  final_yes?: string | null
  /** Every Undo of a day he pressed that week (_offdayFinal.ts readUndos). */
  undos?: ExtrasInputs['picks']
}

const his = <T extends { updated_by: string }>(rows: T[]) => rows.filter(r => r.updated_by === 'Krish')
const rev = (rows: Array<{ doc_id: string; revision?: number }>, id: string) => {
  const r = rows.find(x => x.doc_id === id)
  return r && Number.isInteger(r.revision) ? Number(r.revision) : 0
}

/** The Thursday of the week (kept for readers of the older rule). */
export function thursdayOf(week: string): string { return dayDate(week, 'thu' as PostedDay) }

/** The day the week's one ideas run fills its whole ideas board: the Saturday nine days before its Monday, when the
 *  Sunday ideas run first fires (.github/workflows/sunday-ideas.yml). Ruling (Krish, 2026-11-11): the ideas board fills
 *  once a week in full, Saturday's good news included; the Thursday good-news schedule is retired. */
export function ideasRunOf(week: string): string {
  const d = new Date(`${week}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() - 9)
  return d.toISOString().slice(0, 10)
}

/** How many stories the good news needs from the 3-second carousel's first week, pinned from config/carousel-format.json
 *  (good_news.items and from); five before it. The ideas run and saturday-goodnews.yml read four there. While this asked
 *  for five, a week they had filled never read as built, and the run's next firing would have made its board again. */
export const GOOD_NEWS_FORMAT = { from: '2026-11-30', items: 4, before: 5 } as const

export function goodNewsCount(date: string): number {
  return date >= GOOD_NEWS_FORMAT.from ? GOOD_NEWS_FORMAT.items : GOOD_NEWS_FORMAT.before
}

/** Whether a weekly good-news option holds this week's stories: as many as its week's carousel carries
 *  (GOOD_NEWS_FORMAT), found for a due date on or after the day the week's ideas run fills its board (ideasRunOf), or up
 *  to EARLY_RUN_DAYS before it, when the run was started by hand ahead of its Saturday (the week of 23 Nov's went on
 *  Friday 13 Nov, and its board read the good news as missing and offered to find it again). Stories found earlier than
 *  that were found for another week. */
export const EARLY_RUN_DAYS = 2
export function storiesFresh(week: string, o: Body): boolean {
  const stories = Array.isArray(o.stories) ? o.stories.filter(isObj) : []
  const due = typeof o.stories_due === 'string' ? o.stories_due : ''
  const from = new Date(`${ideasRunOf(week)}T00:00:00Z`)
  from.setUTCDate(from.getUTCDate() - EARLY_RUN_DAYS)
  return stories.length >= goodNewsCount(week) && /^\d{4}-\d{2}-\d{2}$/.test(due) && due >= from.toISOString().slice(0, 10)
}

/** Every piece on the day his approval holds there, the one the day shows first marked, each with that approval. The
 *  pieces it does not hold are the day's `held` lines (_gate.ts gatePieces), never here. */
export function dayPieces(pieces: Body[], date: string, shown: string | null, approvalOf: Map<string, Approval> = new Map(), now?: Date): ViewPiece[] {
  return pieces.filter(p => p.scheduled_for === date && !p.buried_at && p.state !== 'dropped' && typeof p.id === 'string')
    .map(p => {
      const id = String(p.id).toLowerCase()
      const a = approvalOf.get(id)
      return { id, title: cut(p.idea || p.thesis || 'Untitled', 140), series: String(p.lane_slot || ''), state: String(p.state || ''),
        published: p.state === 'published' || Boolean(p.published_at), on_day: id === shown,
        approval: a ? { at: a.decided_at, label: approvedLabel(a), via: a.via } : null,
        ...(now && a ? { move: seriesMoveSpec(p, now) } : {}) }
    })
    .sort((a, b) => Number(b.on_day) - Number(a.on_day) || a.id.localeCompare(b.id))
}

/** His comments that name the day in their anchor (idea-fri-2, off-thu-x, desk:mon:story, mon-dl-video), newest first. */
export function dayComments(rows: ExtrasInputs['comments'], day: string): ViewComment[] {
  const names = new RegExp(`(?:^|[-:])${day}(?:[-:]|$)`)
  return (rows || []).filter(c => isObj(c.body) && typeof c.body.text === 'string' && names.test(String(c.body.anchor || '')))
    .map(c => ({ at: String(c.body.at || c.updated_at || ''), by: c.updated_by === 'Krish' ? 'You' : String(c.updated_by), anchor: String(c.body.anchor), text: cut(c.body.text, 600) }))
    .sort((a, b) => b.at.localeCompare(a.at)).slice(0, 12)
}

/** What went out on the day: Growth's posts (its ticks), with each post's public address when it gave one, then each
 *  channel he marked live (contract 1.8.0), with the post's link on the channel the link belongs to. */
export function dayPosted(rows: ExtrasInputs['ticks'], day: string, live: LivePost[] = []): ViewPosted[] {
  const growth = (rows || []).filter(t => t.updated_by === 'growth' && isObj(t.body) && t.body.done === true && t.body.day === day)
    .map((t): ViewPosted => {
      const posts = Array.isArray(t.body.posts) ? t.body.posts.filter(isObj) : []
      const latest = latestReceipt(posts)
      // Older ticks have a single link and only the box itself carries the timestamp.
      const href = latest?.url ?? (posts.length === 1 && !posts[0].posted_at ? https(posts[0].url) : undefined)
      const at = latest?.posted_at ?? (typeof t.body.at === 'string' ? t.body.at : null)
      return { step: String(t.body.step || ''), label: String(t.body.label || t.body.step || ''), at, ...(href ? { href } : {}), by: 'growth' }
    })
  const mine = live.flatMap(p => p.channels.map((c): ViewPosted => {
    const href = https(p.url)
    const own = channelOfUrl(p.url) === c || p.channels.length === 1
    return { step: c, label: POSTED_CHANNELS[c] || c, at: p.at, ...(href && own ? { href } : {}), by: 'you' }
  }))
  return [...growth, ...mine]
}

export function dayYes(picks: ExtrasInputs['picks'], day: string): ViewYes | null {
  const y = yesByDay(picks)[day]
  return y ? { approved: y.approved, via: y.via, at: y.at, words: y.words } : null
}

/** The Sunday room's options for a publishing day, each with its outcome and the five presses that answer it. Approve is
 *  his pick for the day (picks/<day>): it puts the idea on the publish board on that day (placePick, _presses.ts). The
 *  other four are queue/<pick> with the use each outcome is stored as (_gate.ts OUTCOME_OF_USE). An idea he approved
 *  carries no other press: one idea, one outcome. An idea with an id has all five whether or not the engine holds a
 *  record of it: his Approve makes the record (_ideaRecord.ts), so nothing here looks for one. */
export function seriesOptions(i: ExtrasInputs, day: string, placed: boolean, onDay: Body | null = null): ViewOption[] {
  const list = seriesChoices(i.ideas, day) ?? []
  const current = (i.approvals || []).find(a => a.via === 'pick' && a.day === day) || null
  const problem = current && pickHold(current, list)
  return list.map((o, n) => {
    const pick = `${day}-${n + 1}`
    const press = his(i.queue).find(q => q.doc_id === pick)?.body
    const ideaId = typeof o.id === 'string' ? o.id : null
    const picked = Boolean(current && ideaId && current.idea_id === ideaId.toLowerCase())
    const hold = picked ? problem : null
    const approved = picked && !hold
    const pressed = !hold && typeof press?.use === 'string' ? OUTCOME_OF_USE[press.use] : undefined
    const status = hold ? 'held' : approved ? 'approved' : pressed || 'open'
    const pressWords = typeof press?.reason === 'string' && press.reason.trim() ? press.reason : typeof press?.note === 'string' && press.note.trim() ? press.note : null
    const said = picked ? current!.words : pressWords
    const story = String(o.story || o.so_what || '')
    const so_what = cutSoWhat(o.so_what)
    const card = { pick, idea_id: ideaId, so_what, story, series: SERIES_SLOT[day], week: i.week, day, option_sha256: optionSha({ so_what, story }) }
    const use = (u: string, outcome: Outcome, label: string, done: string, words?: PressAction['words'], extra: Body = {}): PressAction => ({
      kind: 'press', label, collection: 'queue', id: pick, revision: rev(i.queue, pick),
      body: { ...card, queued: true, use: u, ...extra }, ...(words ? { words } : {}), stamp: ['at'], done, outcome, goes: goes(outcome, i.week, day) })
    const actions: PressAction[] = []
    let held: string | undefined = hold?.reason
    if (!approved && (!hold || hold.canReview)) {
      // A day that already holds his piece: the Approve says what it replaces and asks where that piece goes
      // (contract 1.13.0, _seriesMoves.ts). Every option keeps an Approve.
      if (placed && onDay && i.now && ideaId && UUID.test(ideaId) && ideaId.toLowerCase() !== String(onDay.id).toLowerCase()) {
        actions.push(replacePress({ week: i.week, day, revision: rev(i.picks, day), now: i.now, current: onDay,
          card: { pick, idea_id: ideaId.toLowerCase(), series: SERIES_SLOT[day], story, so_what, option_sha256: card.option_sha256 } }))
      }
      if (!placed) {
        if (ideaId && UUID.test(ideaId)) {
          actions.push({ kind: 'press', label: `Approve for ${dayShort(i.week, day)}`, collection: 'picks', id: day, revision: rev(i.picks, day),
            body: { day, pick, idea_id: ideaId, series: SERIES_SLOT[day], story, so_what, option_sha256: card.option_sha256 }, stamp: ['at'],
            words: { path: 'note', ask: 'Anything the story must do? (optional)', required: false },
            done: `Approved. It is planned for ${dayWords(i.week, day)}.`, outcome: 'approved', goes: goes('approved', i.week, day) })
        } else {
          held = 'This idea has no saved record yet, so it cannot be approved. The program makes the record the next time it looks for ideas.'
        }
      }
      actions.push(
        use('next_week', 'filed', 'Save for later', 'Saved for later. It comes back on the Ideas board in a later week.',
          { path: 'note', ask: 'Anything to remember when it comes back? (optional)', required: false }, { target_week: nextMonday(i.week) }),
        use('not_for_us', 'rejected', 'Reject', 'Rejected. The program reads your reason the next time it looks for ideas.',
          { path: 'reason', ask: 'Why not? The program reads your reason the next time it looks for ideas.', required: true }),
        use('wider_piece_context', 'trend', 'Save as a trend', 'Saved with the trend you named, to use in a bigger piece.',
          { path: 'note', ask: 'Which trend is it part of?', required: true }),
        use('improve', 'improved', 'Improve for a future piece', 'Saved with your note, for a future piece.',
          { path: 'note', ask: 'What would make it good enough to use later?', required: true }),
      )
    }
    const outcome = approved
      ? { id: 'approved' as const, label: approvedLabel(current!), at: current!.decided_at, words: current!.words }
      : pressed ? { id: pressed, label: OUTCOMES[pressed], at: typeof press?.at === 'string' ? press.at : null, words: pressWords } : null
    // The plain question first (house rules STORY_ARC and BIG_PICTURE; the ideas quality plan, item 7), then the headline.
    const question = isObj(o.pitch) ? cut(o.pitch.question, 200) : ''
    return { id: String(o.id || pick), doc_id: pick, title: question || headlineOf(story) || cut(o.so_what, 200), text: warned(o) + closeCall(o) + thinWeek(o) + tickNote(o) + cut(o.so_what, 600),
      format: null, source: isObj(o.source) ? cut(o.source.label, 200) || null : typeof o.source === 'string' ? cut(o.source, 200) : null,
      status, said: said ? cut(said, 600) : null, actions, outcome, ...(held ? { held } : {}) }
  })
}

/** The two notes story_score.py writes on an option, as the page says them. The record keeps its own words
 *  (config/story-score.json), which the ideas gate checks; any other note is shown as it was written. */
const SCORE_NOTE: Readonly<Record<string, string>> = {
  'close call, your pick': 'The top two ideas scored almost the same, so the choice is yours',
  'a thin week: only two options passed every floor after a second gather': 'Only two ideas were good enough for this day, even after a second search',
}
const scoreNote = (v: unknown): string => {
  const says = typeof v === 'string' ? v.trim().replace(/[.\s]+$/, '') : ''
  return says ? SCORE_NOTE[says] ?? says : ''
}

/** The story score's close call on an option (ideas.json `story_score.close_call`, written by story_score.py order when
 *  a slot's top two scored within its margin and no council read decided them; config/story-score.json council): said
 *  first, so a close call is his pick and never a silent pass. Empty when there is none. */
export function closeCall(o: Body): string {
  const s = isObj(o.story_score) ? o.story_score : null
  const says = scoreNote(s?.close_call)
  return says ? `${says[0]!.toUpperCase()}${says.slice(1)}. ` : ''
}

/** The thin-week line on a hero option (ideas.json `story_score.thin_week`, written by story_score.py order when only two
 *  options on the day passed every floor after one re-gather; config/story-score.json hero_floors.thin_week): said on
 *  the card, plainly, so a short day is never silent. The floors are never relaxed. Empty when there is none. */
export function thinWeek(o: Body): string {
  const s = isObj(o.story_score) ? o.story_score : null
  const says = scoreNote(s?.thin_week)
  return says ? `${says[0]!.toUpperCase()}${says.slice(1)}. ` : ''
}

/** The warning line on an option he warned off in another press (ideas.json `warning`, his words exactly, checked by
 *  board_feed.py cover): said first, before the idea, so he sees it before he presses. Empty when there is none. */
export function warned(o: Body): string {
  const w = isObj(o.warning) ? o.warning : null
  const said = w ? cut(w.said, 300) : ''
  return said ? `Before you decide: you said "${said}"${typeof w!.at === 'string' ? ` on ${dayLabel(w!.at)}` : ''}. ` : ''
}

/** What an idea from his ticked Inspiration card says first when it is on a subject he refused before (ideas.json
 *  `refused_before`, written by inspiration_act.py place): each refusal with his words exactly and the day, then that his
 *  tick put it here and his Approve decides. Ruling (Krish, 2026-11-12): his own tick outranks an older refusal; the idea
 *  comes to him with the refusal shown, and only his Approve places it. The words match inspiration_act.py note_words. */
export function tickNote(o: Body): string {
  const notes = (Array.isArray(o.refused_before) ? o.refused_before : []).filter(isObj)
  if (!notes.length) return ''
  const one = (n: Body) => {
    const when = typeof n.at === 'string' && /^\d{4}-\d{2}-\d{2}/.test(n.at) ? `on ${dayLabel(n.at)} ` : ''
    const said = typeof n.said === 'string' ? n.said.trim().split(/\s+/).join(' ') : ''
    return said ? `Turned down before: ${when}you said "${said}"${/[.!?]$/.test(said) ? '' : '.'}`
      : `Turned down before: ${when}you turned down ${cut(n.subject, 120) || 'this idea'}.`
  }
  return `${notes.map(one).join(' ')} It is here because you ticked it on your Inspiration board. It is only used if you approve it. `
}

const dayLabel = (at: string) => {
  const d = new Date(`${at.slice(0, 10)}T12:00:00Z`)
  return Number.isNaN(d.getTime()) ? at.slice(0, 10) : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' })
}
const slugOf = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 59)

/** The ideas board's own lines on a day, drawn after its options (the ideas quality plan, items 1 and 3): each subject
 *  he refused that the run will not offer again, with his words and one press to give it back ("Offer it again",
 *  queue/veto-<subject>, his alone), and each return or ask held back, with the reason. From ideas.json `vetoes` and
 *  `held`; a line with no day of its own goes on Monday. */
export function ideaLines(i: ExtrasInputs, day: string): ViewOption[] {
  const plan = isObj(i.ideas) ? i.ideas : {}
  const on = (d: unknown) => (typeof d === 'string' && ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'].includes(d) ? d : 'mon') === day
  const out: ViewOption[] = []
  for (const v of (Array.isArray(plan.vetoes) ? plan.vetoes : []).filter(isObj)) {
    const subject = cut(v.subject, 120), slug = slugOf(subject)
    if (!subject || !slug || !on(v.day)) continue
    const id = `veto-${slug}`
    const back = his(i.queue).find(q => q.doc_id === id && isObj(q.body) && typeof q.body.unveto === 'string')
    out.push({ id, doc_id: id, title: `No longer offered: ${subject}`, format: null, source: null, said: cut(v.said, 600) || null, outcome: null,
      text: `You said${typeof v.at === 'string' ? ` on ${dayLabel(v.at)}` : ''}: "${cut(v.said, 400)}" The program will not offer this subject again until you ask for it.`,
      status: back ? 'given back' : 'not offered again',
      actions: back ? [] : [{ kind: 'press', label: 'Offer it again', collection: 'queue', id, revision: rev(i.queue, id),
        body: { pick: id, queued: false, unveto: subject }, stamp: ['at'], done: 'Done. The program may offer it again the next time it looks for ideas.' }] })
  }
  for (const h of (Array.isArray(plan.held) ? plan.held : []).filter(isObj)) {
    const ref = cut(h.ref, 160)
    if (!ref || !on(h.day)) continue
    // A held ask of his keeps the card he saved, its link and his words (Krish, 2026-11-16: "I actually put on the
    // inspiration board something very specific"); 1.18.0.
    const src = isObj(h.source) ? h.source : {}
    const href = typeof src.url === 'string' && /^https:\/\/[^\s"<>]+$/.test(src.url) ? src.url : null
    out.push({ id: `held-${slugOf(ref)}`, doc_id: `held-${slugOf(ref)}`, title: `Held back: ${cut(h.title, 200) || ref}`, text: cut(h.reason, 600),
      format: null, source: null, status: 'held back', said: cut(h.said, 600) || null, actions: [], outcome: null,
      ...(href ? { link: { label: cut(src.label, 120) || 'What you saved', href } } : {}) })
  }
  return out
}

function nextMonday(week: string): string { const d = new Date(`${week}T00:00:00Z`); d.setUTCDate(d.getUTCDate() + 7); return d.toISOString().slice(0, 10) }

/** The verdict on one side of an off-day option, read as the full board reads it: only a side bound to what is shown now. */
function sideOf(b: Body | undefined, side: string, sha: string | null): Body | null {
  return isObj(b) && isObj(b[side]) && (b[side] as Body).sha256 === sha ? b[side] as Body : null
}

/** The approval that stands for an off-day option, while it still covers the words shown (its hash), or null. */
export function offdayApproval(approvals: Approval[] | null, day: string, o: Body): { approval: Approval | null; changed: boolean } {
  const s = offdaySides(o)
  const a = (approvals || []).find(x => x.doc === `queue/off-${day}-${s.id}`) || null
  if (!a) return { approval: null, changed: false }
  const covers = !a.option_sha256 || a.via === 'recorded' || a.option_sha256 === s.idea_sha256 || a.option_sha256 === s.copy_sha256
  return covers ? { approval: a, changed: false } : { approval: null, changed: true }
}

/** A day's off-day options: the week's ideas.json first, then each option he approved onto this day from another board
 *  (an idea for later, GET /api/board/later; or an option the week's file no longer lists), rebuilt from the words his
 *  Approve was bound to (idea.shown), so the approval still covers them and the day draws it. */
export function offdayList(ideas: Body | null, queue: ExtrasInputs['queue'], day: string): Body[] {
  const list = isObj(ideas) && isObj(ideas.offdays) && Array.isArray(ideas.offdays[day]) ? (ideas.offdays[day] as unknown[]).filter(isObj) : []
  const have = new Set(list.map(o => String(o.id)))
  const carried = his(queue).filter(q => q.doc_id.startsWith(`off-${day}-`) && isObj(q.body) && isObj(q.body.idea) && q.body.idea.verdict === 'approve' && isObj(q.body.idea.shown))
    .map(q => {
      const shown = q.body.idea as Body
      const s = shown.shown as Body
      const id = typeof q.body.option_id === 'string' && q.body.option_id ? q.body.option_id : q.doc_id.slice(`off-${day}-`.length)
      return { id, copy: s.copy ?? '', hook: s.hook ?? null, pitch: s.pitch ?? null, cards: s.cards ?? null,
        ...(typeof q.body.format === 'string' ? { format: q.body.format } : {}), ...(typeof q.body.source === 'string' ? { source: q.body.source } : {}), carried: true } as Body
    })
    .filter(o => !have.has(String(o.id)))
  return [...list, ...carried]
}

/** The week's off-day options for a day, each as the full board shows it, with the five presses on its idea saved to the
 *  same queue/off-<day>-<id> record the full board writes (week_board.py; the desk's ReviewCard). Approve puts it on the
 *  publish board for its day; content-engine makes it and Growth posts it. An option a session wrote as decided is held until he presses: his words
 *  in a session are shown, never read as his press (Krish, 2026-11-11: only his Approved crosses). */
export function offdayOptions(i: ExtrasInputs, day: string): ViewOption[] {
  // The day's options from the one place their day lives (_offdayItems.ts): the plan's and the approvals carried here
  // (offdayList), minus what moved away, plus what moved here and Growth's own.
  const plans: Record<string, Body | null> = { ...(i.plans || {}), [i.week]: i.ideas }
  const list = dayOptions(i.ideas, i.items === undefined ? null : i.items, i.week, day, offdayList(i.ideas, i.queue, day), i.all_items, carriedItems(plans))
  const known = i.items !== undefined && i.items !== null
  return list.map(({ o, placed }) => {
    const s = offdaySides(o)
    const docId = `off-${day}-${s.id}`
    const row = his(i.queue).find(q => q.doc_id === docId)
    const prev = row?.body
    const idea = sideOf(prev, 'idea', s.idea_sha256), direction = sideOf(prev, 'direction', s.direction_sha256)
    const { approval, changed } = offdayApproval(i.approvals, day, o)
    const decided = typeof o.decided === 'string' && o.decided.trim() ? cut(o.decided, 300) : null
    const verdictOf = (v: Body | null) => (v && typeof v.verdict === 'string' ? v.verdict : null)
    const iv = verdictOf(idea), dv = verdictOf(direction)
    const pressed = iv && iv !== 'approve' ? OUTCOME_OF_VERDICT[iv] : undefined
    const satHold = saturdayHold(i.week, day, o as Body, Boolean(approval))
    const held = satHold ? satHold : changed ? 'Its words changed after you approved it, so your approval does not cover the new words.'
      : !approval && decided ? 'An AI session noted that you decided on this, but you have not pressed Approve here, so it is not planned yet.'
        : !approval && iv === 'approve' ? 'Your approval could not be loaded just now, so it is not shown as approved.' : undefined
    const status = approval ? 'approved' : held ? 'held' : s.revised && !verdictOf(s.revised.side === 'direction' ? direction : idea) ? 'revised'
      : dv === 'improve' || iv === 'improve' ? 'improved'
        : iv === 'reject' || dv === 'reject' ? 'rejected'
          : iv === 'next_week' ? 'filed' : iv === 'trend' ? 'trend' : 'open'
    const words = [idea?.words, direction?.words, isObj(prev?.note) ? (prev!.note as Body).words : null].find(w => typeof w === 'string' && w.trim())
    // As the full board saves it; an empty format or source is left out (the board refuses an empty one).
    const base: Body = { pick: docId, use: 'offday', day, week: i.week, option_id: s.id, ...(s.format ? { format: s.format } : {}), ...(s.source ? { source: s.source } : {}), copy_sha256: s.copy_sha256 }
    const stamp: string[] = ['at']
    for (const side of ['idea', 'direction'] as const) {
      const sha = side === 'idea' ? s.idea_sha256 : s.direction_sha256
      if (!sha) continue
      const kept = side === 'idea' ? idea : direction
      if (kept) base[side] = kept
      else { base[side] = { verdict: null, words: null, sha256: sha }; stamp.push(`${side}.at`) }
    }
    if (isObj(prev?.note)) base.note = prev!.note
    if (isObj(prev?.mock)) base.mock = prev!.mock
    const ASK: Record<string, string> = { improve: 'What would make it good enough to use later?', reject: 'Why not? The program reads your reason the next time it looks for ideas.', trend: 'Which trend is it part of?' }
    const press = (side: 'idea' | 'direction', verdict: string, label: string, done: string, outcome?: Outcome): PressAction => {
      const sha = side === 'idea' ? s.idea_sha256 : s.direction_sha256!
      const shown = verdict === 'approve' ? { shown: side === 'idea' ? s.shown_idea : s.direction } : {}
      const ask = side === 'idea' ? ASK[verdict] : verdict === 'improve' ? 'What should change?' : verdict === 'reject' ? 'Why not?' : ''
      return { kind: 'press', label, collection: 'queue', id: docId, revision: rev(i.queue, docId),
        body: { ...base, [side]: { verdict, words: null, sha256: sha, ...shown } },
        ...(ask ? { words: { path: `${side}.words`, ask, required: true } } : {}),
        stamp: [...stamp.filter(p => p !== `${side}.at`), `${side}.at`], done,
        ...(outcome ? { outcome, goes: goes(outcome, i.week, day, true) } : {}) }
    }
    const actions: PressAction[] = []
    const ideaOpen = !idea || s.revised?.side === 'idea'
    // One post, one item: this option is a post already on another day, so its Approve moves that one item here.
    const twin = placed.twin && placed.row ? placed.twin : null
    const twinWhere = twin ? (twin.date ? dateLabel(twin.date) : 'your Ideas for Later') : ''
    const approveIt = press('idea', 'approve', `Approve for ${dayShort(i.week, day)}`,
      twin ? `Approved. The post moved here from ${twinWhere}. It is now planned for ${dayWords(i.week, day)} only.`
        : `Approved. It is planned for ${dayWords(i.week, day)}. The content program makes it, and the posting program posts it.`, 'approved')
    if (twin) approveIt.goes = `Moves the post here from ${twinWhere} and plans it for ${dayWords(i.week, day)}. The same post is never on two days.`
    if (!approval || ideaOpen) {
      actions.push(
        approveIt,
        press('idea', 'improve', 'Improve for a future piece', 'Saved with your note. The program also writes a new version and brings it back here.', 'improved'),
        press('idea', 'reject', 'Reject', 'Rejected. The program reads your reason the next time it looks for ideas.', 'rejected'),
        press('idea', 'trend', 'Save as a trend', 'Saved with the trend you named, to use in a bigger piece.', 'trend'),
        press('idea', 'next_week', 'Save for later', 'Saved for later. It comes back on the Ideas board in a later week.', 'filed'))
    } else if (s.direction_sha256 && (!direction || s.revised?.side === 'direction')) {
      actions.push(press('direction', 'approve', 'Approve the visual direction', 'Approved. The content program makes it, and the posting program posts it.'), press('direction', 'improve', 'Improve the visual direction', 'Saved. The program writes a new version and brings it back here.'),
        press('direction', 'reject', 'Reject the visual direction', 'Rejected, and your reason was saved.'))
    }
    // His final yes on the finished files (_offdayFinal.ts), once the post's draft manifest is filed. A piece placed on the
    // day itself (one he records) keeps its own Approve for publish. Behind its own switch, off until his words.
    const record = offdayPieceId(i.week, docId, o)
    const draft = i.final_yes && approval && !twin && !actions.length && !i.pieces.some(p => String(p.id).toLowerCase() === record && p.scheduled_for) ? i.drafts?.[record] : undefined
    if (draft) {
      const yes = filesYes(prev, draft, [...i.picks, ...(i.undos ?? [])], day, i.final_yes!)
      const answer = (label: string, mock: Body, done: string, ask?: string): PressAction => ({ kind: 'press', label, collection: 'queue', id: docId, revision: rev(i.queue, docId),
        body: { ...base, mock }, ...(ask ? { words: { path: 'mock.words', ask, required: true } } : {}), stamp: [...stamp, 'mock.at'], done })
      const side = filesSide(draft)
      if (yes.state === 'approved') {
        actions.push(answer('Take back my approval of the files', { ...side, verdict: null }, 'Your approval of these files is taken back. The post is not handed over until you approve again. If it is already scheduled, cancel it there too.'))
      } else {
        const n = draft.assets.length
        actions.push(
          answer(yes.state === 'changed' ? 'Approve the new files for publish' : 'Approve for publish', side, `Approved for publish: exactly ${n === 1 ? 'this 1 file' : `these ${n} files`} and their words. If a file or a word changes, you are asked again.`),
          answer('Improve the files', { ...side, verdict: 'improve' }, 'Saved with your note. The files are made again from it and come back here.', 'What should change?'),
          answer('Reject the files', { ...side, verdict: 'reject' }, 'Rejected, and your reason was saved. These files are not posted.', 'Why not?'))
      }
    }
    const pitch = s.pitch ? [s.pitch.see, s.pitch.lands].filter(Boolean).join(' ') : ''
    const ownWords = typeof words === 'string' ? cut(words, 600) : s.revised ? `This is a new version, made after your note: ${cut(s.revised.words, 400)}` : null
    const said = !approval && decided ? `Noted by an AI session, but you have not approved it here: ${decided}` : approval ? approval.words || ownWords : ownWords
    const outcome = approval ? { id: 'approved' as const, label: approvedLabel(approval), at: approval.decided_at, words: approval.words }
      : pressed ? { id: pressed, label: OUTCOMES[pressed], at: typeof (idea as Body | null)?.at === 'string' ? String((idea as Body).at) : null, words: typeof idea?.words === 'string' ? idea.words : null } : null
    const out: ViewOption = { id: s.id, doc_id: docId, title: s.hook || cut(s.copy, 200) || s.id, text: closeCall(o) + tickNote(o) + cut(pitch || s.copy, 600), format: s.format || null,
      source: s.source || null, status, said, actions, outcome, ...(held ? { held } : {}), post: driveFolderIdOf(o.drive) ?? placed.row?.drive_folder ?? null }
    if (known) {
      out.item = { key: placed.key, version: placed.version, source: placed.source, state: placed.state, origin_week: placed.origin_week }
      out.move = moveSpec(placed, o, i.week, day, i.now ?? new Date())
      // Growth's posts are the item's own only where the item is: a twin's posts belong to the day it is on.
      const away = twin ? [] : [...elsewhereLines(placed.row, i.now ?? new Date()), ...twinLines(placed.row, plans)]
      if (twin && placed.row) {
        const line = twin.state === 'later' ? `This is the same post as one in your Ideas for Later (${placed.row.option_id}). If you approve it here, it is planned for ${dayWords(i.week, day)}.`
          : `This is the same post as the one ${twin.state === 'approved' ? 'approved' : 'offered'} for ${twinWhere} (${placed.row.option_id}). If you approve it here, it moves here, so it is only ever on one day.`
        out.same_post = { item: placed.key, week: twin.week, day: twin.day, date: twin.date, state: twin.state, line }
        away.unshift(line)
      }
      if (away.length) out.elsewhere = away
      const record = twin ? [] : viewPosts(placed.row)
      if (record.length) out.posts = record
    }
    const template = templateOf(o)
    if (template) {
      out.template = template
      out.caption_ideas = (Array.isArray(o.caption_ideas) ? o.caption_ideas : []).map(c => cut(c, 200)).filter(Boolean).slice(0, 4)
    }
    if (o.weekly) {
      const stories = Array.isArray(o.stories) ? o.stories.filter(isObj) : []
      out.stories = stories.slice(0, 8).map(st => {
        const src = isObj(st.source) ? st.source : {}, media = isObj(st.media) ? st.media : {}
        const href = https(src.url), m = https(media.url)
        return { headline: cut(st.headline, 200), what: cut(st.what, 600), date: typeof st.date === 'string' ? st.date : null,
          source: cut(src.label, 200) || null, ...(href ? { href } : {}), media_kind: typeof media.kind === 'string' ? media.kind : null, ...(m ? { media: m } : {}) }
      })
      out.stories_due = typeof o.stories_due === 'string' ? o.stories_due : null
      out.stories_fresh = storiesFresh(i.week, o)
      // The week's mix of good news, said before he presses (the ideas quality plan, item 12).
      const mix = mixOf(stories)
      if (mix) out.text = cut(`Story topics: ${mix}. ${out.text}`, 700)
    }
    return out
  })
}

/** Where a meme template was found (contract 1.24.0). */
export const TEMPLATE_PLACES = ['sheet', 'card', 'reddit', 'instagram', 'tiktok', 'youtube', 'pop_culture'] as const
/** The humour engine's mechanism ids, pinned from krishanraja/humour-engine schemas/ontology.json (the same list as
 *  scripts/post-pack/idea_checks.py MECHANISMS). */
export const MECHANISMS = ['ambiguity', 'incongruity', 'misdirection', 'reversal', 'literalisation', 'exaggeration', 'understatement',
  'callback', 'self_defeating_logic', 'personification', 'irony', 'sarcasm', 'absurd_reasoning'] as const
/** A meme template on an off-day option (kind meme with a template object), sanitised for the view: strings trimmed and
 *  capped, links https only. Null when it has no https clip and page, or no known place it was found (contract 1.24.0). */
export function templateOf(o: Body): ViewTemplate | null {
  if (o.kind !== 'meme' || !isObj(o.template)) return null
  const t = o.template, clip = isObj(t.clip) ? t.clip : {}, found = isObj(t.found) ? t.found : {}
  const url = https(clip.url), page = https(clip.page)
  if (!url || !page || !(TEMPLATE_PLACES as readonly string[]).includes(String(found.place))) return null
  const seconds = typeof clip.seconds === 'number' && Number.isFinite(clip.seconds) && clip.seconds > 0 ? Math.round(clip.seconds * 10) / 10 : null
  return {
    title: cut(t.title, 200) || cut(o.hook, 200),
    clip: { url, page, poster: https(clip.poster) ?? null, seconds },
    found: { place: String(found.place), label: cut(found.label, 200), url: https(found.url) ?? null },
    credit: cut(t.credit, 200),
    what_happens: cut(t.what_happens, 400),
    why_it_works: cut(t.why_it_works, 400),
    mechanism: (Array.isArray(t.mechanism) ? t.mechanism : []).map(m => cut(m, 40)).filter(m => (MECHANISMS as readonly string[]).includes(m)).slice(0, 6),
    moment: cut(t.moment, 300) || null,
    date: typeof t.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(t.date) ? t.date : null,
  }
}

/** "2 health, 1 work, 1 money": the kinds of the week's good-news stories, most first, or '' when none says its kind. */
export function mixOf(stories: Body[]): string {
  const counts = new Map<string, number>()
  for (const st of stories) if (typeof st.kind === 'string' && st.kind.trim()) counts.set(st.kind.trim(), (counts.get(st.kind.trim()) || 0) + 1)
  return [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([k, n]) => `${n} ${k}`).join(', ')
}

/** The day's "Add your thoughts": a comment pinned to the day and its step, as the desk saved it (desk:<day>:<step>). */
export function thoughtPress(day: string, step: string): PressAction {
  return { kind: 'press', label: 'Add your thoughts', collection: 'comments', id: `desk-${day}-${step}-{t}`, revision: 0,
    body: { thread_id: '{id}', anchor: `desk:${day}:${step}` }, words: { path: 'text', ask: 'Your thoughts on this step', required: true }, stamp: ['at'],
    done: 'Saved with this step.' }
}

/** His research pasted onto the piece (POST /api/board/<Monday>/material): filed as the desk filed a dropped file. */
export function materialPress(pieceId: string): PressAction {
  return { kind: 'press', label: 'Paste research', op: 'material', body: { piece_id: pieceId, title: 'Research' },
    words: { path: 'content', ask: 'Paste your research here', required: true }, stamp: [], done: 'Saved with this piece. Every later step reads it.' }
}

/** His yes for a series day on the board (picks/yes-<day>-board): one yes anywhere (Ruling, Krish, 2026-11-02). */
export function yesPress(i: ExtrasInputs, day: string): PressAction {
  const id = `yes-${day}-board`
  return { kind: 'press', label: 'Yes, post it', collection: 'picks', id, revision: rev(i.picks, id),
    body: { kind: 'yes', day, via: 'board', approved: true }, stamp: ['at'], done: 'Approved. The posting program posts it on the day.' }
}

/** Every press on a view, for the tests: each must be a body the board accepts once filled in. */
export function fillPress(a: PressAction, words: string, at: string): { id: string; body: Body } {
  const id = (a.id || '').replace('{t}', 'test1')
  const body = JSON.parse(JSON.stringify(a.body)) as Body
  for (const [k, v] of Object.entries(body)) if (v === '{id}') body[k] = id
  const set = (path: string, value: unknown) => {
    const keys = path.split('.'); let o: Body = body
    for (const k of keys.slice(0, -1)) { if (!isObj(o[k])) o[k] = {}; o = o[k] as Body }
    o[keys[keys.length - 1]] = value
  }
  if (a.words && words) set(a.words.path, words)
  for (const p of a.stamp) set(p, at)
  return { id, body }
}
