import { atOrAfter, validCheck } from '../_checkedTime.js'
import { yesByDay } from './_yes.js'
import assetSpec from '../../../../config/asset-spec.json' with { type: 'json' }
import { dayDate, type PostedDay } from './_posted.js'
import { checkedParent } from '../_checkedArticle.js'
import { readWorkingSets } from '../_workingSet.js'
import { createHash } from 'node:crypto'
import type { SupabaseClient } from '@supabase/supabase-js'
import { driveFileUrl } from './_drivePosts.js'

// Approve for publish, bound to the piece's manifest (contract 1.8.0; docs/GROWTH-HANDOFF.md, "The piece manifest").
// Growth posts only what Krish approved: a piece's `0 Publish/manifest.draft.json` (scripts/post-pack/piece_manifest.py
// draft) lists the exact files, in order, with their Drive ids and sha256, and each channel's words. His Approve for
// publish press (picks/<day>-publish, kind approve_publish) carries that draft's sha256, and `piece_manifest.py seal`
// seals only a draft his press binds. The archive board had the press; the live board's view carries it from 1.8.0, so a
// manifest can be sealed again, and he approves exactly the files he can see (Ruling, Krish, 2026-11-12: "I should
// always be able to link the assets in Google Drive as well as see them if I am to approve them").
//
// A draft is read from the library (the session sends it with the post's pack), by the post's own folder on the
// piece's making record (pack.folder): the newest ready copy, its bytes checked against the sha256 the library
// recorded. A draft that changes after his press needs a fresh press: the view says so plainly, and the board's route
// refuses a press bound to anything but the draft as it stands now (409 manifest_changed).

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const SHA = /^[a-f0-9]{64}$/
const LIBRARY = 'makeyourmindup'
const BUCKET = 'content-library'
const MAX_BYTES = 262_144

export interface ManifestAsset { name: string; drive_id: string; sha256: string; order: number; url: string }
/** One channel's post in a draft, as the week's schedule binds it (contract 1.40.0, _weekSchedule.ts): the sha256 of its
 *  words and of its title (1.1), the assets it posts by name in order, and its designed cover. Never in the view. */
export interface DraftPost { words_sha256: string; title_sha256: string | null; assets: string[]; cover: { asset: string; sha256: string; cover_offset_ms: number | null } | null }
/** A piece's draft manifest as the board reads it. */
export interface Draft { checked_at?: string; piece_id: string; sha256: string; qa: string; assets: ManifestAsset[]; channels: string[]; posts?: Record<string, DraftPost> }
/** The view's `manifest` on a series day (1.8.0). */
export interface ViewManifest {
  sha256: string
  qa: string
  assets: ManifestAsset[]
  channels: string[]
  /** waiting: no press of his binds it; approved: his press binds exactly this draft; changed: his press binds another. */
  state: 'waiting' | 'approved' | 'changed'
  approved_at: string | null
  /** His Approve for publish, bound to this draft's sha256; null once his press binds it. */
  press: ManifestPress | null
  /** Why it waits, in his words, or null. */
  why: string | null
}
export interface ManifestPress {
  kind: 'press'; label: string; collection: 'picks'; id: string; revision: number
  body: { kind: 'approve_publish'; day: string; piece_id: string; approved: true; manifest_sha256: string }
  stamp: string[]; done: string
}

export const sha256 = (b: Uint8Array | string) => createHash('sha256').update(b).digest('hex')

/** Where a piece's draft is in the library: its post's own folder, from the making record (pack.folder). An off-day post's
 *  own record has no pack: piece_manifest.py offday binds its folder instead (making.post_folder). */
export function draftPath(piece: Body): string | null {
  const meta = isObj(piece.meta) ? piece.meta : {}
  const making = isObj(meta.making) ? meta.making : {}
  let pack = isObj(making.pack) && typeof making.pack.folder === 'string' ? making.pack.folder.trim() : ''
  if (!pack && isObj(meta.offday_link) && !piece.scheduled_for && isObj(making.post_folder) && typeof making.post_folder.folder === 'string') pack = making.post_folder.folder.trim()
  return pack ? `3 Posts/${pack}/0 Publish/manifest.draft.json` : null
}

/** The piece manifest's schema ids: /1, and /1.1 when a channel carries a title (scripts/post-pack/piece_manifest.py). */
export const MANIFEST_SCHEMAS = ['content-engine-piece-manifest/1', 'content-engine-piece-manifest/1.1']

// These constraints are also exercised against piece_manifest.py. The public shape stays Growth's.
const channels = new Set(['substack-notes', 'threads', 'x', 'instagram', 'facebook', 'tiktok', 'youtube', 'linkedin'])
const videoChannels = new Set(['instagram', 'facebook', 'tiktok', 'youtube', 'threads', 'x'])
const videos = new Set(['short_video', 'long_video', 'feature_video', 'snackable_video'])
const covers = new Set(['vertical_cover', 'thumb_tall', 'thumb_wide', 'square_cover', 'face_cover_wide', 'face_cover_tall'])
const exact = (value: Body, keys: string[]) => Object.keys(value).length === keys.length && keys.every(k => Object.hasOwn(value, k))

function knownAsset(name: string): boolean {
  const names: Record<string, { numbered?: boolean }> = assetSpec.assets as Record<string, { numbered?: boolean }>
  const numbered = /^([a-z][a-z0-9_]*?)_([1-9][0-9]{0,2})$/.exec(name)
  return numbered ? names[numbered[1]]?.numbered === true : Object.hasOwn(names, name) && !names[name].numbered
}

// JSON may contain an escaped, unpaired surrogate. It has no UTF-8
// representation in Python, while the JS encoder silently substitutes U+FFFD.
const text = (value: unknown): value is string => typeof value === 'string' && !/[\uD800-\uDFFF]/u.test(value)
const readable = (value: unknown): value is string => text(value) && !!value.replace(/[\u001c-\u001f\u0085\ufeff]/g, '').trim()

function parsePost(ch: string, e: unknown, byName: Map<string, ManifestAsset>, titled: boolean): DraftPost | null {
  if (!channels.has(ch) || !isObj(e) || Object.keys(e).some(k => !['words', 'alt_text', 'assets', 'cover', 'title'].includes(k))
    || !readable(e.words) || !Array.isArray(e.assets)
    || !e.assets.every(n => typeof n === 'string' && byName.has(n)) || new Set(e.assets).size !== e.assets.length
    || !(e.alt_text === null || (Array.isArray(e.alt_text) && e.alt_text.length === e.assets.length && e.alt_text.every(text)))) return null
  if ('title' in e && (!titled || !readable(e.title) || [...e.title].length > 100)) return null
  let cover: DraftPost['cover'] = null
  if ('cover' in e) {
    const c = e.cover
    if (!isObj(c) || !exact(c, ['asset', 'sha256', 'cover_offset_ms']) || typeof c.asset !== 'string' || !covers.has(c.asset)
      || typeof c.sha256 !== 'string' || byName.get(c.asset)?.sha256 !== c.sha256
      || (c.cover_offset_ms !== null && (!Number.isSafeInteger(c.cover_offset_ms) || Number(c.cover_offset_ms) < 0))) return null
    cover = { asset: c.asset, sha256: c.sha256, cover_offset_ms: c.cover_offset_ms === null ? null : Number(c.cover_offset_ms) }
  } else if (videoChannels.has(ch) && e.assets.some(n => videos.has(n))) return null
  return { words_sha256: sha256(e.words), title_sha256: typeof e.title === 'string' ? sha256(e.title) : null, assets: e.assets, cover }
}

/** Never show a filtered subset of the package as the whole thing being approved. */
export function parseDraft(bytes: Uint8Array, pieceId: string): Draft | null {
  if (bytes.length > MAX_BYTES) return null
  let d: unknown
  try {
    d = JSON.parse(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes),
      (_key: string, value: unknown, context?: { source?: string }) => {
        // The only numbers permitted here are integer ordinals and offsets.
        // Python and Growth reject floating-point literals such as 1.0.
        if (typeof value === 'number' && context?.source && !/^-?\d+$/.test(context.source)) throw new Error('integer required')
        return value
      })
  } catch { return null }
  if (!isObj(d) || !exact(d, ['schema', 'piece_id', 'qa', 'assets', 'channels'])
    || typeof d.schema !== 'string' || !MANIFEST_SCHEMAS.includes(d.schema)
    || typeof d.piece_id !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9:._-]{0,119}$/.test(d.piece_id) || d.piece_id !== pieceId.toLowerCase()
    || !isObj(d.qa) || !exact(d.qa, ['state', 'checked_at']) || !validCheck(d.qa.checked_at)
    || typeof d.qa.state !== 'string' || !['passed', 'held', 'failed'].includes(d.qa.state)
    || !Array.isArray(d.assets) || d.assets.length > 40 || !isObj(d.channels) || !Object.keys(d.channels).length) return null
  const byName = new Map<string, ManifestAsset>()
  const orders = new Set<number>()
  for (const a of d.assets) {
    if (!isObj(a) || !exact(a, ['name', 'drive_id', 'sha256', 'order']) || typeof a.name !== 'string' || !knownAsset(a.name)
      || typeof a.drive_id !== 'string' || !/^[A-Za-z0-9_-]{10,100}$/.test(a.drive_id)
      || typeof a.sha256 !== 'string' || !SHA.test(a.sha256) || byName.has(a.name)
      || typeof a.order !== 'number' || !Number.isSafeInteger(a.order) || a.order < 1 || orders.has(a.order)) return null
    byName.set(a.name, { name: a.name, drive_id: a.drive_id, sha256: a.sha256, order: a.order, url: driveFileUrl(a.drive_id) })
    orders.add(a.order)
  }
  const posts: Record<string, DraftPost> = {}
  for (const [ch, e] of Object.entries(d.channels)) {
    const post = parsePost(ch, e, byName, d.schema === MANIFEST_SCHEMAS[1])
    if (!post) return null
    posts[ch] = post
  }
  return { checked_at: d.qa.checked_at, piece_id: pieceId.toLowerCase(), sha256: sha256(bytes), qa: d.qa.state,
    assets: [...byName.values()].sort((a, b) => a.order - b.order), channels: Object.keys(posts), posts }
}

// The private pack record joins the checked article to the exact closed Growth draft.
// A normal piece outside the article gate keeps its existing route.
function packOf(piece: Body): Body {
  return isObj(piece.meta) && isObj(piece.meta.making) && isObj(piece.meta.making.pack) ? piece.meta.making.pack : {}
}

export function currentParent(piece: Body): boolean {
  if (piece.state === 'dropped' || piece.buried_at) return false
  const meta = isObj(piece.meta) ? piece.meta : {}
  const pack = packOf(piece)
  if (!meta.fact_check && !pack.parent_sha256) return true
  return typeof pack.parent_sha256 === 'string' && pack.parent_sha256 === checkedParent(meta, String(piece.body ?? ''))
    && typeof pack.pack_sha256 === 'string' && SHA.test(pack.pack_sha256)
}

/** Check cached inputs too. An article pack without a draft may be filed, but cannot be approved. */
export function currentDraft(piece: Body, draft?: Draft): boolean {
  if (!draft || draft.piece_id !== String(piece.id).toLowerCase() || !currentParent(piece)) return false
  const pack = packOf(piece)
  if (pack.manifest_sha256 && pack.manifest_sha256 !== draft.sha256) return false
  if (!isObj(piece.meta) || !piece.meta.fact_check) return true
  return isObj(piece.meta.fact_check) && pack.manifest_sha256 === draft.sha256
    && atOrAfter(draft.checked_at, piece.meta.fact_check.ran_at)
}

/** The week's drafts, by piece id: the newest ready library copy of each piece's draft, its bytes matching the hash the
 *  library recorded. A piece with none, or a store that cannot be read, is left out (no manifest, no press); with
 *  `strict`, a store or a file that cannot be read throws, for a reader that must never take "unread" for "none". */
export async function readDrafts(db: SupabaseClient, pieces: Body[], strict = false): Promise<Map<string, Draft>> {
  const out = new Map<string, Draft>()
  const want = pieces.filter(currentParent).map(p => ({ piece: p, id: String(p.id).toLowerCase(), path: draftPath(p) })).filter((x): x is { piece: Body; id: string; path: string } => Boolean(x.path))
  if (!want.length) return out
  const rows = await db.from('content_library_files').select('path, object_key, sha256, ready_at').eq('library', LIBRARY).eq('state', 'ready')
    .in('path', want.map(w => w.path)).order('ready_at', { ascending: false })
  if (rows.error || !Array.isArray(rows.data)) { if (strict) throw new Error('drafts_unreadable'); return out }
  for (const w of want) {
    const row = (rows.data as Body[]).find(r => r.path === w.path)
    if (!row || typeof row.object_key !== 'string' || typeof row.sha256 !== 'string') continue
    const meta = w.piece.meta
    if (isObj(meta) && isObj(meta.fact_check) && !atOrAfter(row.ready_at, meta.fact_check.ran_at)) continue
    const file = await db.storage.from(BUCKET).download(row.object_key)
    if (file.error || !file.data) { if (strict) throw new Error('drafts_unreadable'); continue }
    const bytes = new Uint8Array(await file.data.arrayBuffer())
    if (strict && sha256(bytes) !== row.sha256) throw new Error('drafts_unreadable')
    // A filed draft that is not JSON is a broken record, never "no draft yet".
    if (strict) try { JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)) } catch { throw new Error('drafts_unreadable') }
    if (bytes.length > MAX_BYTES || sha256(bytes) !== row.sha256) continue
    const draft = parseDraft(bytes, w.id)
    if (!draft || !currentDraft(w.piece, draft)) continue
    out.set(w.id, draft)
  }
  return out
}

/** His Approve for publish on a day, as the picks document stands now (his login only), or null. */
function hisPress(picks: Array<{ doc_id: string; body: Body; updated_by: string; revision?: number }>, day: string) {
  const doc = picks.find(p => p.doc_id === `${day}-publish` && p.updated_by === 'Krish' && isObj(p.body) && p.body.kind === 'approve_publish' && p.body.day === day)
  return doc ? { body: doc.body, revision: Number.isInteger(doc.revision) ? Number(doc.revision) : 0 } : null
}

export function pressTimeCovers(at: unknown, draft: Draft): boolean {
  return atOrAfter(new Date().toISOString(), at) && (!draft.checked_at || atOrAfter(at, draft.checked_at))
}

/** The day's manifest with its press: waiting, approved (his press binds exactly this draft) or changed (his press binds
 *  another draft, so it needs his press again). Pure. */
export function dayManifest(draft: Draft | undefined, picks: Array<{ doc_id: string; body: Body; updated_by: string; revision?: number }>, day: string): ViewManifest | null {
  if (!draft) return null
  const his = hisPress(picks, day)
  // A day-level Undo pauses the release without erasing the old file decision.
  const withdrawn = yesByDay(picks)[day]?.approved === false
  const yes = his?.body.approved === true && !withdrawn
  const bound = yes && pressTimeCovers(his!.body.at, draft) && his!.body.manifest_sha256 === draft.sha256 && his!.body.piece_id === draft.piece_id
  const state: ViewManifest['state'] = bound ? 'approved' : yes ? 'changed' : 'waiting'
  const id = `${day}-publish`
  const press: ManifestPress | null = bound ? null : {
    kind: 'press', label: state === 'changed' ? 'Approve the new files for publish' : 'Approve for publish', collection: 'picks', id,
    revision: his?.revision ?? picks.find(p => p.doc_id === id)?.revision ?? 0,
    body: { kind: 'approve_publish', day, piece_id: draft.piece_id, approved: true, manifest_sha256: draft.sha256 },
    stamp: ['at'], done: `Approved for publish: exactly these ${draft.assets.length} files and their words. The posting program posts these and nothing else.`,
  }
  const why = withdrawn ? 'The approval for this day was taken back. Look at the files before you approve again.' : yes && !pressTimeCovers(his!.body.at, draft) ? 'Your earlier approval was not made after the last check of these files, so it does not count. Look at this version and approve it again.' : state === 'changed'
    ? 'The files or words changed after you approved them, so your approval does not cover them. Look at them and approve again. Nothing is posted until you do.'
    : draft.qa !== 'passed' ? `The final checks have not passed yet (${draft.qa === 'failed' ? 'they failed' : 'they are on hold'}). Nothing is posted until they pass, even after you approve.` : null
  return { sha256: draft.sha256, qa: draft.qa, assets: draft.assets, channels: draft.channels, state,
    approved_at: bound && typeof his!.body.at === 'string' ? his!.body.at : null, press, why }
}

export class ManifestBindError extends Error { constructor(public status: number, message: string) { super(message) } }

/** Take-backs never depend on the files still being available. Only a legacy piece
 *  without a pack or fact record may save a day decision without a draft. */
export async function checkPublishBind(db: SupabaseClient, body: Body, week?: string): Promise<void> {
  if (body.kind !== 'approve_publish' || body.approved !== true) return
  const pieceId = String(body.piece_id || '').toLowerCase()
  if (pieceId !== body.piece_id) throw new ManifestBindError(409, 'manifest_changed')
  const row = await readWorkingSets(db, db.from('content_ideas').select('id, body, meta, scheduled_for, buried_at, state').eq('id', pieceId).maybeSingle())
  if (row.error) throw new ManifestBindError(503, 'board_store_unavailable')
  if (!row.data) throw new ManifestBindError(404, 'piece_not_found')
  const piece = row.data as Body
  if (piece.buried_at || piece.state === 'dropped' || (week && piece.scheduled_for !== dayDate(week, body.day as PostedDay)))
    throw new ManifestBindError(409, 'not_this_day')
  if (!currentParent(piece)) throw new ManifestBindError(409, 'stale_pack')
  if (!('manifest_sha256' in body) && !draftPath(piece) && !(isObj(piece.meta) && piece.meta.fact_check)) return
  if (typeof body.manifest_sha256 !== 'string' || !SHA.test(body.manifest_sha256)) throw new ManifestBindError(409, 'manifest_not_found')
  const draft = (await readDrafts(db, [piece])).get(pieceId)
  if (!draft) throw new ManifestBindError(409, 'manifest_not_found')
  if (draft.sha256 !== body.manifest_sha256) throw new ManifestBindError(409, 'manifest_changed')
  if (!pressTimeCovers(body.at, draft)) throw new ManifestBindError(409, 'manifest_press_time')
}
