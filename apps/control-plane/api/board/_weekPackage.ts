import type { SupabaseClient } from '@supabase/supabase-js'
import CONFIG from '../../../../config/growth-week-package.json' with { type: 'json' }
import mix from '../../../../vendor/makeyourmindup/mix.json' with { type: 'json' }
import { canonical, digest } from './_contracts.js'
import { dayManifest, draftPath, readDrafts, sha256, type Draft } from './_manifest.js'
import { contentOf, readItems, type OffdayItem } from './_offdayItems.js'
import { offdayPieceId } from './_offdayPiece.js'
import { finalYesFrom, filesYes, readUndos, switchedOnFrom, type Switch } from './_offdayFinal.js'
import { offdaySides } from './_offdaySides.js'
import { dayDate, readPieces, type PostedDay } from './_posted.js'
import type { YesRow } from './_yes.js'
import { readWorkingSets } from '../_workingSet.js'

// The weekly package krishanraja/growth-makeyourmindup lays a week out from (growth-week-package/1; its docs/MIX.md,
// "Built by a job"; docs/GROWTH-HANDOFF.md, "The weekly package"), worked out from the board's own records each time
// it is read. Nothing is stored, so what Krish took back is gone from the next answer, and there is no second rule for
// what he approved: readPieces says which ideas stand, and _offdayFinal.ts and dayManifest say which files do. The
// option's own yes on files is built and switched off (config/growth-week-package.json, offday_final_yes); until Krish
// turns it on, those posts are listed as ideas and their files are left out as final_yes_off.
//
// Every approved idea whose lane is decided is listed, finished or not, in the order he approved them and under the
// same id, so the Sunday read and the Monday read name the same ideas. A post's files, words and claim go in only when
// every part is on record and is what he approved; anything else is left out and counted by reason, never filled in.
// A record that cannot be read answers 503, never a package with something silently missing.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const text = (v: unknown): string | null => (typeof v === 'string' && v.trim() ? v.trim() : null)
const obj = (v: unknown): Body => (isObj(v) ? v : {})
const list = (v: unknown): Body[] => (Array.isArray(v) ? v.filter(isObj) : [])

export interface WeekPackageConfig { enabled: boolean; ruling: string | null; offday_final_yes?: Switch; lanes: Record<string, string>; subject_of_kind: Record<string, string>; subject_of_set: Record<string, string>; no_lane_sets: string[] }
export const WEEK_PACKAGE_CONFIG = CONFIG as unknown as WeekPackageConfig
/** On only with Krish's own words beside the switch. */
export const packageOn = (c: WeekPackageConfig): boolean => switchedOnFrom(c) !== null

/** Growth reads at most 1 MB. */
export const MAX_PACKAGE_BYTES = 1_000_000
// Growth's own limits (engine/run/weekplan.py, engine/run/handoff.py, engine/mix.py, engine/concepts.py).
const MAX_IDEAS = 200, MAX_FILES = 400, MAX_CONCEPT_FILES = 20, MAX_WORDS = 5000, MAX_CLAIM = 2000, MAX_CHOICE = 2400
const CAPTION_CHANNELS = ['x', 'instagram', 'tiktok', 'youtube', 'threads', 'facebook', 'substack-notes']
const VIDEOS = ['short_video', 'long_video', 'feature_video', 'snackable_video']
const FIGURE = /[$£€]\s?\d|\d[\d,.]*\s?(?:%|percent\b|per cent\b|x\b|times\b|million\b|billion\b|trillion\b|[kmb]n?\b)|\b\d{1,3}(?:,\d{3})+\b/i
const LANES = (mix as unknown as { lanes: Record<string, { source: string; needs_source?: boolean; fresh_days?: number }> }).lanes

/** Why an idea, a post's files or a choice is left out. Only these codes and their counts leave in the answer's header. */
export type Left =
  // the idea itself
  | 'item_not_on_record' | 'day_not_planned' | 'changed_since_approved' | 'lane_not_decided' | 'source_missing' | 'source_date_missing' | 'source_old' | 'same_name' | 'too_many_ideas'
  // its files
  | 'not_finished' | 'not_filed_for_this_post' | 'final_yes_off' | 'checks_not_passed' | 'files_answer_not_approve' | 'files_not_approved' | 'files_changed_since_approved' | 'no_claim' | 'words_changed'
  | 'claim_not_in_words' | 'number_without_source' | 'no_files' | 'too_many_files' | 'no_cover_time' | 'cover_times_differ'
  // its recorded choice only
  | 'choice_not_in_shape'
class Out extends Error { constructor(public code: Left) { super(code) } }

/** Growth's engine/mix.py _slug. */
const slug = (v: string) => v.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 48).replace(/^-+|-+$/g, '')
/** The days Growth's plan can hold an idea on. */
const DAYS_PLANNED = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat']
export const conceptId = (lane: string, ideaId: string) => slug(`${lane.replace(/_/g, '-')}-${slug(ideaId)}`)

const https = (v: unknown): string | null => {
  if (typeof v !== 'string' || !/^https:\/\/\S+$/.test(v)) return null
  try { const u = new URL(v); return u.hostname && !u.username && !u.password ? v : null } catch { return null }
}

/** Growth's id for a carousel made from a past piece: "carousel-" and the first 20 of the sha256 of its address
 *  (engine/core.py canonical and identity). Null for an address Growth would rewrite in a way not copied here. */
export function carouselId(address: unknown): string | null {
  const url = https(address)
  if (!url || /[?#]/.test(url) || /[^\x21-\x7e]/.test(url)) return null
  const m = /^https:\/\/([^/]+)(\/.*)?$/.exec(url)!
  const host = m[1].toLowerCase()
  return `carousel-${digest(JSON.stringify([`https://${host === 'www.makeyourmindup.ai' ? 'makeyourmindup.ai' : host}${m[2] || '/'}`])).slice(0, 20)}`
}

/** What the post is about, from the option's own record. */
function subjectOf(o: Body, c: WeekPackageConfig): string | null {
  if (c.no_lane_sets.includes(setOf(o))) return null
  return text(o.subject) ?? c.subject_of_kind[String(o.kind)] ?? c.subject_of_set[setOf(o)] ?? null
}
const setOf = (o: Body) => String(text(o.set) ?? text(obj(o.make).set))
/** The subject the filing step may add to an option that says none: any for a voiceover, and only the practical move for
 *  an explainer (Ruling, Krish, 2026-12-27: "Count explainers", when each gives the reader one thing to do). */
const mayFile = (o: Body, subject: string) => o.kind === 'voiceover' || (o.kind === 'explainer' && subject === 'practical_move')
const sourceUrl = (o: Body) => (isObj(o.source) ? o.source.url : null) ?? null

/** Everything about an option the package repeats or relies on. His Approve hashes its copy, hook, pitch and cards
 *  (idea_sha256); the item kept, at that press, the whole option he was shown, so its kind, source and dates are held
 *  to that. An option that says anything else now is not the one he approved. */
function facts(o: Body, c: WeekPackageConfig): string {
  return canonical({ idea: offdaySides(o).idea_sha256, kind: o.kind ?? null, subject: subjectOf(o, c), lane: o.lane ?? null, source: isObj(o.source) ? { label: o.source.label ?? null, url: o.source.url ?? null } : o.source ?? null,
    stories: list(o.stories).map(s => ({ date: s.date ?? null, url: sourceUrl(s) })), repurposes: o.repurposes ?? null })
}

function laneOf(o: Body, item: OffdayItem, c: WeekPackageConfig): string | null {
  // An option Growth offered carries Growth's own lane.
  const lane = item.source === 'growth' && typeof o.lane === 'string' ? o.lane : Object.hasOwn(c.lanes, String(subjectOf(o, c))) ? c.lanes[String(subjectOf(o, c))] : null
  return lane && Object.hasOwn(LANES, lane) && LANES[lane].source === 'ideas' ? lane : null
}

/** The source of an idea, held to its lane's rules. Good news needs the date recorded for the story its source tells. */
function sourceOf(o: Body, lane: string, week: string): Body {
  const url = https(sourceUrl(o)), rule = LANES[lane]
  if (!rule.needs_source) return { source_url: url }
  if (!url) throw new Out('source_missing')
  const dates = [...new Set(list(o.stories).filter(s => sourceUrl(s) === url).map(s => s.date))]
  const date = dates[0]
  if (dates.length !== 1 || typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Out('source_date_missing')
  const first = new Date(`${week}T00:00:00Z`)
  first.setUTCDate(first.getUTCDate() - (rule.fresh_days ?? 0))
  if (date < first.toISOString().slice(0, 10) || date > dayDate(week, 'sun')) throw new Out('source_old')
  return { source_url: url, source_date: date }
}

/** Growth's concepts.carries: the words hold the claim word for word, as whole words. */
export function carries(claim: string, words: string): boolean {
  const flat = (s: string) => s.trim().split(/\s+/).join(' ')
  const c = flat(claim), w = flat(words), alnum = (ch: string | undefined) => Boolean(ch) && /[\p{L}\p{N}]/u.test(ch!)
  if (!c) return false
  for (let at = w.indexOf(c); at !== -1; at = w.indexOf(c, at + 1)) {
    const before = [...w.slice(0, at)].at(-1), after = [...w.slice(at + c.length)][0]
    if (!(alnum([...c][0]) && alnum(before)) && !(alnum([...c].at(-1)) && alnum(after))) return true
  }
  return false
}

const said = (v: unknown, cap: number) => typeof v === 'string' && Boolean(v.trim()) && [...v].length <= cap
const only = (v: Body, keys: string[]) => Object.keys(v).length === keys.length && keys.every(k => Object.hasOwn(v, k))
/** Growth's closed shape of a recorded choice. */
function goodChoice(c: unknown): boolean {
  return isObj(c) && only(c, ['checked_against', 'alternatives', 'why_this_one']) && said(c.checked_against, 300) && said(c.why_this_one, 600)
    && Array.isArray(c.alternatives) && c.alternatives.length >= 2 && c.alternatives.length <= 5
    && c.alternatives.every(a => isObj(a) && only(a, ['what', 'why_not']) && said(a.what, 300) && said(a.why_not, 300)) && [...canonical(c)].length <= MAX_CHOICE
}

/** The newest ready copy of each library file asked for, its bytes checked against the recorded sha256. Throws when the
 *  store cannot be read. A file that is not JSON is `undefined`, which no reader takes for a good record. */
async function libraryJson(db: SupabaseClient, paths: string[]): Promise<Map<string, unknown>> {
  const out = new Map<string, unknown>()
  if (!paths.length) return out
  const rows = await db.from('content_library_files').select('path, object_key, sha256, ready_at').eq('library', 'makeyourmindup').eq('state', 'ready')
    .in('path', paths).order('ready_at', { ascending: false })
  if (rows.error || !Array.isArray(rows.data)) throw new Error('library_unreadable')
  for (const path of paths) {
    const row = (rows.data as Body[]).find(r => r.path === path)
    if (!row) continue
    const file = await db.storage.from('content-library').download(String(row.object_key))
    if (file.error || !file.data) throw new Error('library_unreadable')
    const bytes = new Uint8Array(await file.data.arrayBuffer())
    if (sha256(bytes) !== row.sha256) throw new Error('library_unreadable')
    try { out.set(path, JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes))) } catch { out.set(path, undefined) }
  }
  return out
}

interface Finished { claim: string; files: Record<string, string>; covers: Record<string, number>; captions: Record<string, Body>; choice: unknown }
/** A post's files, words, claim and cover times, from the draft he approved and the receipt of the words step. */
/** Growth's maker drops blanks from both ends of a caption and a title before it saves them (Python's `str.strip`), and
 *  its release compares the fingerprint of what is left. Sent the same way, or a stray blank would hold the post for good. */
const trimmed = (v: string) => v.replace(/^[\s\x1c-\x1f\x85]+|[\s\x1c-\x1f\x85]+$/g, '')

function finished(draft: Draft, manifest: unknown, receipt: unknown): Omit<Finished, 'choice'> {
  const r = obj(receipt), claim = text(r.claim), wrote = obj(obj(manifest).channels), checked = obj(r.channels)
  if (!claim || [...claim].length > MAX_CLAIM || String(r.piece_id).toLowerCase() !== draft.piece_id) throw new Out('no_claim')
  const assets = new Map(draft.assets.map(a => [a.name, a]))
  const captions: Record<string, Body> = {}, covers: Record<string, number> = {}, posted = new Set<string>(), videos = new Set<string>()
  for (const ch of CAPTION_CHANNELS) {
    const post = draft.posts?.[ch]
    if (!post) continue
    const words = String(obj(wrote[ch]).words), title = obj(wrote[ch]).title, held = obj(checked[ch])
    if (held.words_sha256 !== post.words_sha256 || sha256(words) !== post.words_sha256 || (post.title_sha256 && held.title_sha256 !== post.title_sha256) || [...words].length > MAX_WORDS) throw new Out('words_changed')
    if (!carries(claim, words)) throw new Out('claim_not_in_words')
    captions[ch] = { words: trimmed(words), ...(typeof title === 'string' ? { title: trimmed(title) } : {}) }
    for (const name of post.assets) {
      const file = assets.get(name)!
      posted.add(name)
      if (!VIDEOS.includes(name)) continue
      videos.add(file.sha256)
      const at = post.cover?.cover_offset_ms
      if (typeof at !== 'number') continue
      if (Object.hasOwn(covers, file.sha256) && covers[file.sha256] !== at) throw new Out('cover_times_differ')
      covers[file.sha256] = at
    }
  }
  const files = Object.fromEntries(draft.assets.filter(a => posted.has(a.name)).map(a => [a.sha256, a.drive_id]))
  const n = Object.keys(files).length
  if (!n) throw new Out('no_files')
  if (n > MAX_CONCEPT_FILES) throw new Out('too_many_files')
  if ([...videos].some(v => !Object.hasOwn(covers, v))) throw new Out('no_cover_time')
  return { claim, files, covers, captions }
}

/** An approved option as Growth's release has to match it: the concept id its plan gives it, and what his final yes
 *  covers on this read, the sha256 of every file and of each channel's words. Null without a standing yes: never pressed,
 *  taken back, a newer draft, or the press switched off. */
export interface NamedConcept { concept_id: string; files: string[] | null; words: Body | null }
/** `concepts` is each approved option still as he approved it, by its queue document (_handler.ts, op `pieces`). */
export interface WeekPackageResult { status: number; body: Body; left?: Record<string, number>; concepts?: Record<string, NamedConcept> }

export async function weekPackage(db: SupabaseClient, week: string, loadIdeas: (week: string) => Promise<Body | null>, config: WeekPackageConfig): Promise<WeekPackageResult> {
  const unread = (error: string): WeekPackageResult => ({ status: 503, body: { ok: false, error } })
  const standing = await readPieces(db, week, loadIdeas)
  if (standing.status !== 200) return standing
  const approved = list(standing.body.offdays)
  const left: Record<string, number> = {}
  const drop = (e: unknown) => { if (!(e instanceof Out)) throw e; left[e.code] = (left[e.code] ?? 0) + 1 }
  if (!approved.length) return { status: 404, body: { ok: false, error: 'week_package_not_found' }, left, concepts: {} }

  const docs = await db.from('board_documents').select('collection,doc_id,body,updated_by').eq('week', week).in('collection', ['queue', 'picks'])
  const items = await readItems(db, week)
  if (docs.error || !Array.isArray(docs.data) || !items) return unread('board_store_unavailable')
  const rows = docs.data as Array<{ collection: string; doc_id: string; body: Body; updated_by: string }>
  const picks = rows.filter(r => r.collection === 'picks')
  let ideasFile: Body | null, undos: YesRow[] = []
  try { ideasFile = await loadIdeas(week) } catch { return unread('ideas_unavailable') }
  const from = finalYesFrom({ offday_final_yes: config.offday_final_yes })
  if (from) try { undos = await readUndos(db, week) } catch { return unread('board_store_unavailable') }
  // The week's own options came from this file, so a missing one is a file that could not be read.
  if (!ideasFile && items.some(i => i.source === 'engine' && i.origin_week === week)) return unread('ideas_unavailable')

  // Each approved post as he approved it.
  const stood: Array<{ doc: string; day: string; press: Body; option: Body; then: Body; item: OffdayItem; id: string }> = []
  for (const a of approved) {
    try {
      const doc = String(a.id), press = rows.find(r => r.collection === 'queue' && r.doc_id === doc && r.updated_by === 'Krish')?.body
      const item = items.find(i => i.week === week && i.doc === `queue/${doc}` && i.state === 'approved')
      if (!press || !item) throw new Out('item_not_on_record')
      const now = contentOf(item, ideasFile, week), then: Body = { ...item.option, id: item.option_id }
      if (obj(press.idea).verdict !== 'approve' || obj(press.idea).sha256 !== offdaySides(then).idea_sha256 || facts(now, config) !== facts(then, config)) throw new Out('changed_since_approved')
      // Growth plans no post on a Sunday and refuses an idea dated for one.
      if (!DAYS_PLANNED.includes(item.day!)) throw new Out('day_not_planned')
      stood.push({ doc, day: item.day!, press, option: now, then, item, id: offdayPieceId(week, doc, now) })
    } catch (e) { drop(e) }
  }

  // Their records, drafts and the receipts filed beside each draft (scripts/post-pack/piece_manifest.py offday).
  const ids = stood.map(p => p.id)
  const pieces = ids.length ? await readWorkingSets(db, db.from('content_ideas').select('id, body, meta, scheduled_for, state, buried_at').in('id', ids)) : { data: [], error: null }
  if (pieces.error || !Array.isArray(pieces.data)) return unread('board_store_unavailable')
  const records = new Map((pieces.data as Body[]).map(p => [String(p.id).toLowerCase(), p]))
  const drafts = await readDrafts(db, [...records.values()], true)
  const folder = (id: string) => (records.has(id) ? draftPath(records.get(id)!) : null)?.replace(/manifest\.draft\.json$/, '') ?? null
  const beside = await libraryJson(db, ids.flatMap(id => (folder(id) ? (drafts.has(id) ? ['manifest.draft.json', 'captions.json', 'choice.json'] : ['captions.json']).map(f => folder(id) + f) : [])))
  /** What the filing step recorded for this very post and approval. It says what the post is about, which stays true
   *  while its files are being filed again. */
  const about = (p: { id: string; doc: string; press: Body }): Body | null => {
    const f = obj(obj(beside.get(`${folder(p.id)}captions.json`)).offday)
    return f.week === week && f.item === p.doc && f.idea_sha256 === obj(p.press.idea).sha256 ? f : null
  }
  /** The same record, only when it was also written for the draft as it stands now: the one that covers files. */
  const filing = (p: { id: string; doc: string; press: Body }): Body | null => {
    const f = about(p)
    return f && f.draft_sha256 === drafts.get(p.id)?.sha256 ? f : null
  }

  // The approved ideas, in the order he approved them.
  const posts: Array<{ id: string; doc: string; day: string; press: Body; lane: string | null; cid: string; at: string; idea: Body | null; url: string | null }> = []
  for (const p of stood) {
    try {
      const { id, doc, day, press, then, item } = p
      const at = String(obj(press.idea).at ?? '')
      const known = laneOf(then, item, config), filed = known ? null : about(p)
      const past = then.repurposes ?? filed?.repurposes
      if (past !== undefined) {
        // A carousel made from a past piece: Growth lists those itself, from its own backlog, so only its files go in.
        const cid = carouselId(past)
        if (!cid) throw new Out('source_missing')
        posts.push({ id, doc, day, press, lane: null, cid, at, idea: null, url: String(past) })
        continue
      }
      const lane = known ?? (filed?.subject && mayFile(then, String(filed.subject)) ? laneOf({ ...then, subject: filed.subject }, item, config) : null)
      if (!lane) throw new Out('lane_not_decided')
      const source = sourceOf(then, lane, week), shown = offdaySides(then)
      // A lane known only since the filing puts the idea after the ones already listed, so an earlier read keeps its order.
      const since = known ? at : [at, String(filed!.recorded_at)].filter(x => Date.parse(x)).sort((x, y) => Date.parse(y) - Date.parse(x))[0] ?? at
      posts.push({ id, doc, day, press, lane, cid: conceptId(lane, item.option_id), at: since, url: source.source_url as string | null,
        idea: { idea_id: item.option_id, lane, idea: shown.hook || shown.copy, claim: null, day, ...source } })
    } catch (e) { drop(e) }
  }
  posts.sort((a, b) => Date.parse(a.at) - Date.parse(b.at) || a.doc.localeCompare(b.doc))
  const kept: typeof posts = [], names = new Set<string>()
  for (const p of posts) {
    try {
      if (names.has(p.cid)) throw new Out('same_name')
      if (names.size >= MAX_IDEAS) throw new Out('too_many_ideas')
      names.add(p.cid)
      kept.push(p)
    } catch (e) { drop(e) }
  }

  const concepts: Record<string, NamedConcept> = Object.fromEntries(kept.map(p => [p.doc, { concept_id: p.cid, files: null, words: null }]))
  const mocks: Body = {}, files: Record<string, string> = {}, covers: Record<string, number> = {}, captions: Body = {}, choices: Body = {}
  kept.forEach(p => {
    try {
      const id = p.id, draft = drafts.get(id), verdict = obj(p.press.mock).verdict
      if (typeof verdict === 'string' && verdict !== 'approve') throw new Out('files_answer_not_approve')
      if (!draft) throw new Out('not_finished')
      if (draft.qa !== 'passed') throw new Out('checks_not_passed')
      // His final yes: on the option's files, or, for a piece placed on the day itself, his Approve for publish there.
      // The option's press counts only while it is switched on: until his words, no answer there is read as his yes on files.
      const own = from ? filesYes(p.press, draft, [...picks, ...undos], p.day, from) : { state: 'off' as const }
      const placed = records.get(id)!.scheduled_for === dayDate(week, p.day as PostedDay) ? dayManifest(draft, picks, p.day)?.state : undefined
      if (own.state !== 'approved' && placed !== 'approved') throw new Out(own.state === 'changed' || placed === 'changed' ? 'files_changed_since_approved' : own.state === 'off' && !placed ? 'final_yes_off' : 'files_not_approved')
      // The draft and its receipt have to be the pair the filing step wrote for this post and this approval. A piece placed
      // on the day is filed as a day's piece, and his press there already names the piece and the draft.
      if (placed !== 'approved' && !filing(p)) throw new Out('not_filed_for_this_post')
      const done = finished(draft, beside.get(`${folder(id)}manifest.draft.json`), beside.get(`${folder(id)}captions.json`))
      if (FIGURE.test(done.claim) && !p.url) throw new Out('number_without_source')
      if (new Set([...Object.keys(files), ...Object.keys(done.files)]).size > MAX_FILES) throw new Out('too_many_files')
      if (Object.entries(done.covers).some(([s, at]) => Object.hasOwn(covers, s) && covers[s] !== at)) throw new Out('cover_times_differ')
      // His approval is for one day, so a carousel of a past piece, which is no idea of the week, says its day here.
      mocks[p.cid] = { claim: done.claim, mock_sha256: Object.keys(done.files), ...(p.idea ? {} : { day: p.day }) }
      concepts[p.doc] = { concept_id: p.cid, files: Object.keys(done.files), words: Object.fromEntries(Object.entries(done.captions).map(([ch, c]) =>
        [ch, { words_sha256: sha256(String(c.words)), ...(typeof c.title === 'string' ? { title_sha256: sha256(c.title) } : {}) }])) }
      captions[p.cid] = done.captions
      Object.assign(covers, done.covers)
      for (const [s, d] of Object.entries(done.files)) files[s] ??= d
      const path = `${folder(id)}choice.json`
      if (beside.has(path)) {
        if (goodChoice(beside.get(path))) choices[p.cid] = beside.get(path)
        else throw new Out('choice_not_in_shape')
      }
    } catch (e) { drop(e) }
  })

  const ideas = kept.flatMap(p => (p.idea ? [p.idea] : []))
  if (!ideas.length && !Object.keys(mocks).length) return { status: 404, body: { ok: false, error: 'week_package_not_found' }, left, concepts }
  const some = (key: string, value: Body) => (Object.keys(value).length ? { [key]: value } : {})
  const body: Body = { schema: 'growth-week-package/1', week_of: week, ideas, mocks,
    ...some('mock_files', files), ...some('mock_covers', covers), ...some('mock_captions', captions), ...some('mock_choices', choices) }
  // Never cut short: a package Growth cannot read whole is an error it can see.
  if (Buffer.byteLength(JSON.stringify(body)) >= MAX_PACKAGE_BYTES) return { status: 500, body: { ok: false, error: 'week_package_too_large' }, left, concepts }
  return { status: 200, body, left, concepts }
}

/** Growth's read of the week's pieces with each approved option named as Growth's plan names it (`concept_id`), and the
 *  files and words his final yes covers now (`files`, `words`; NamedConcept), so a yes he takes back stops a post already
 *  planned. An option that is no longer what he approved, or has no lane, gets none, so Growth holds it. `concepts_read` false says the
 *  names could not be worked out on this read, which is never the same as "not approved". */
export async function withConcepts(answer: Body, db: SupabaseClient, week: string, loadIdeas: (week: string) => Promise<Body | null>, config: WeekPackageConfig): Promise<Body> {
  const named = await weekPackage(db, week, loadIdeas, config).then(r => r.concepts ?? null).catch(() => null)
  return { ...answer, concepts_read: named !== null, offdays: list(answer.offdays).map(o => (named && Object.hasOwn(named, String(o.id)) ? { ...o, ...named[String(o.id)] } : o)) }
}
