import { createHash, randomUUID } from 'node:crypto'
import { withMaterial, readMaterials, MaterialsFull, type Material } from './_content.js'
import { ideasNamed, namesIdea, researchDocs } from './board/_ideaResearch.js'
import { askedAs, groupOfAsker, type Asker } from './research-library/find.js'
import { notPrivate, readWorkingSets } from './_workingSet.js'
import { containsCommittedSecret } from '../../../scripts/secret-patterns.js'

// Board sessions and the piece materials store (docs/PUBLISH_BOARDS.md, "Sessions and materials";
// supabase/migrations/20261125093000_board_sessions_and_piece_store.sql).
//
// Krish, 2026-11-11: "If I copy a Claude prompt out of the content publish board ... that session should automatically
// update the board once it's done or as it's going. This system should be immune from multiple sessions working on
// stuff simultaneously and should have a rock-hard repository for everything it's drawing on. ... Even if I ran four
// separate sessions on one piece of content, it would know where everything was and then separately have a look at
// these two screen grabs."
//
// Every rule that keeps several sessions safe lives in the database functions, so it holds whichever door a write comes
// through (this file's routes, Control Centre's connector tools, scripts/post-pack/board_session.py):
//   - a report is one appended event, idempotent on the session's own key for it (a retry lands once);
//   - a field a session sets names the revision it read, and is refused when another landed first (set) or merged onto
//     it (append); nothing is overwritten silently;
//   - a material is kept by its sha256, every version side by side, archived and never deleted;
//   - presence is read from each session's latest lease, so nothing is updated in place.
// This file validates input, says who wrote, and moves bytes; it decides nothing the database does not check again.
//
// The piece's working set (content_ideas.meta.materials) stays what the writers ground on. A text or a link added to a
// piece goes there, guarded on the row's updated_at, and the capture trigger files it in the store in the same
// transaction; a file, a long corpus, a named version or a day with no piece goes to the store alone.

export const MATERIAL_KINDS = ['screenshot', 'image', 'pdf', 'corpus', 'research', 'paste', 'link', 'file', 'output', 'storyboard', 'note', 'video', 'audio', 'other'] as const
export type MaterialKind = (typeof MATERIAL_KINDS)[number]
export const REPORT_KINDS = ['start', 'progress', 'heartbeat', 'done', 'end', 'blocked'] as const
export type ReportKind = (typeof REPORT_KINDS)[number]
const DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'] as const

/** The most a text goes onto the working set with; longer stays in the store alone (the writers' own cap). */
export const WORKING_SET_MAX = 400_000
/** The most text the store keeps in one material (the database checks it too). */
export const STORE_TEXT_MAX = 2_000_000
/** The biggest file a session or the board files on a piece: every byte is read back and hashed before it counts. */
export const STORE_FILE_MAX = 64 * 1024 * 1024
const SIGNED_TTL = 300
// The library's bucket, its content-addressed keys (files/<sha256>.<ext>) and the types it takes, read when a file is
// moved: api/library/_library.ts opens the database client when it loads, which a pure caller (the view, a test) must not.
const library = () => import('./library/_library.js')
const UPLOAD_TTL_SECONDS = 2 * 60 * 60

export const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
export const SESSION_ID = /^[A-Za-z0-9][A-Za-z0-9._:-]{3,79}$/
const CLIENT_KEY = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,119}$/
const SHA256 = /^[a-f0-9]{64}$/
const FIELD = /^[a-z][a-z0-9_.-]{0,59}$/
const ROLE = /^[a-z][a-z_]{0,40}$/

type Body = Record<string, unknown>
const obj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const str = (v: unknown, max: number): string | null => (typeof v === 'string' && v.trim() ? v.trim().slice(0, max) : null)

export class StoreError extends Error { constructor(public status: number, message: string, public extra: Body = {}) { super(message) } }

// The narrow part of a Supabase client this file uses, so a test can run it against a real database.
type Result<T> = { data: T | null; error: { message?: string; code?: string } | null }
export interface StoreDb {
  rpc(fn: string, args: Record<string, unknown>): PromiseLike<Result<any>>
  from(table: string): any
  storage?: any
}

/** Where a write or a read lands: a piece, or a day of a week (with no piece yet), or the week itself. */
export type Scope = { piece_id: string; week?: undefined; day?: undefined } | { piece_id?: undefined; week: string; day: string | null }

export function parseScope(q: Body): Scope {
  const piece = typeof q.piece_id === 'string' ? q.piece_id : typeof q.piece === 'string' ? q.piece : ''
  if (piece) {
    if (!UUID.test(piece.toLowerCase())) throw new StoreError(400, 'invalid_piece')
    return { piece_id: piece.toLowerCase() }
  }
  const week = typeof q.week === 'string' ? q.week : ''
  const d = new Date(`${week}T00:00:00Z`)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(week) || isNaN(+d) || d.getUTCDay() !== 1) throw new StoreError(400, 'invalid_scope')
  const day = typeof q.day === 'string' && q.day ? q.day.toLowerCase().slice(0, 3) : null
  if (day && !(DAYS as readonly string[]).includes(day)) throw new StoreError(400, 'invalid_day')
  return { week, day }
}

/** Who wrote: a session on the engine key names itself (Claude Code by default); Control Centre's connector names the
 *  session it carries; anything else on his login is Krish. */
export function writerOf(bearer: boolean, body: Body): string {
  const named = str(body.by, 80)
  if (bearer) return named || 'Claude Code'
  if (body.via === 'control_center' && named) return named
  return 'Krish'
}

async function call<T = any>(db: StoreDb, fn: string, args: Record<string, unknown>): Promise<T> {
  const r = await db.rpc(fn, args)
  if (r.error) throw new StoreError(503, 'board_store_unavailable')
  return r.data as T
}
const refused = (r: Body): never => {
  const error = String(r.error || 'refused')
  const status = error === 'piece_not_found' || error === 'material_not_found' ? 404 : /conflict$/.test(error) ? 409 : error === 'rate_limited' ? 429 : 400
  throw new StoreError(status, error, r)
}

// ── sessions ──────────────────────────────────────────────────────────────────────────────────────────────────────────

export interface ReportInput {
  scope: Scope
  session_id: string
  client_key: string
  kind: ReportKind
  step?: string | null
  summary?: string | null
  detail?: Body | null
  surface?: string | null
  label?: string | null
  lease_seconds?: number | null
  fields?: Array<{ name: string; value: unknown; base_revision?: number | null; mode?: 'set' | 'append' }>
}

/** A report's input from a request body, refused with a reason when it is not one. */
export function parseReport(body: Body): ReportInput {
  const scope = parseScope(body)
  const session = typeof body.session_id === 'string' ? body.session_id.trim() : ''
  if (!SESSION_ID.test(session)) throw new StoreError(400, 'invalid_session', { hint: 'a session id is 4 to 80 letters, digits, dots, dashes, colons or underscores, chosen once and reused' })
  const kind = String(body.kind || '') as ReportKind
  if (!(REPORT_KINDS as readonly string[]).includes(kind)) throw new StoreError(400, 'invalid_kind', { kinds: REPORT_KINDS })
  // A report with no key of its own gets one from what it says, so the same report sent twice lands once.
  const given = typeof body.client_key === 'string' ? body.client_key.trim() : ''
  if (given && !CLIENT_KEY.test(given)) throw new StoreError(400, 'invalid_client_key')
  const summary = str(body.summary, 600)
  const step = str(body.step, 60)
  const client_key = given || `${kind}-${createHash('sha256').update(JSON.stringify([kind, step, summary, body.fields ?? null, body.detail ?? null])).digest('hex').slice(0, 32)}`
  const fields = Array.isArray(body.fields) ? body.fields : body.fields === undefined || body.fields === null ? [] : null
  if (!fields || fields.length > 10) throw new StoreError(400, 'invalid_fields')
  for (const f of fields) {
    if (!obj(f) || typeof f.name !== 'string' || !FIELD.test(f.name) || !('value' in f)) throw new StoreError(400, 'invalid_field')
    if (f.mode !== undefined && f.mode !== 'set' && f.mode !== 'append') throw new StoreError(400, 'invalid_field_mode')
    if ((f.mode ?? 'set') === 'set' && !Number.isSafeInteger(f.base_revision)) throw new StoreError(400, 'base_revision_required', { field: f.name })
  }
  const lease = body.lease_seconds === undefined || body.lease_seconds === null ? null : Number(body.lease_seconds)
  if (lease !== null && !(Number.isFinite(lease) && lease >= 60 && lease <= 14_400)) throw new StoreError(400, 'invalid_lease')
  const detail = obj(body.detail) ? body.detail : null
  if (detail && Buffer.byteLength(JSON.stringify(detail)) > 16_000) throw new StoreError(413, 'detail_too_large')
  return { scope, session_id: session, client_key, kind, step, summary, detail, surface: str(body.surface, 40), label: str(body.label, 120),
    lease_seconds: lease, fields: fields as ReportInput['fields'] }
}

export async function report(db: StoreDb, input: ReportInput, by: string): Promise<Body> {
  const r = await call<Body>(db, 'board_session_report', { p: { ...input.scope, ...input, scope: undefined, by } })
  if (!r || r.ok !== true) refused(r || {})
  return r
}

// ── materials ─────────────────────────────────────────────────────────────────────────────────────────────────────────

export interface MaterialInput {
  scope: Scope
  kind: MaterialKind
  title: string
  role?: string | null
  note?: string | null
  material_key?: string | null
  base_version?: number | null
  session_id?: string | null
  source: 'session' | 'board' | 'control_center' | 'upload' | 'backfill' | 'repo'
  source_ref?: string | null
}

function materialBase(body: Body, fallbackKind: MaterialKind): Omit<MaterialInput, 'source'> {
  const kind = (MATERIAL_KINDS as readonly string[]).includes(String(body.kind)) ? body.kind as MaterialKind : fallbackKind
  const role = str(body.role, 41)
  if (role && !ROLE.test(role)) throw new StoreError(400, 'invalid_role')
  const key = str(body.material_key, 200)
  const base = body.base_version === undefined || body.base_version === null ? null : Number(body.base_version)
  if (base !== null && !(Number.isSafeInteger(base) && base >= 0)) throw new StoreError(400, 'invalid_base_version')
  const session = str(body.session_id, 80)
  if (session && !SESSION_ID.test(session)) throw new StoreError(400, 'invalid_session')
  return { scope: parseScope(body), kind, title: str(body.title, 300) || '', role, note: str(body.note, 2000), material_key: key, base_version: base, session_id: session }
}
const sourceOf = (bearer: boolean, body: Body): MaterialInput['source'] =>
  bearer ? (body.source === 'repo' || body.source === 'backfill' ? body.source : 'session') : body.via === 'control_center' ? 'control_center' : 'board'

/** What a write says about who may read a material and where it came from (docs/DRIVE.md, "Who may read what"): its label,
 *  the id of its file in Drive and the date its author gave it. Each is optional, and one that is not usable is refused,
 *  never dropped. The database gives one with no label 'group', and keeps private private whatever a later write names. */
function labelOf(body: Body): { sharing: string | null; drive_file_id: string | null; original_date: string | null } {
  const one = (key: string, usable: RegExp, error: string) => {
    const v = body[key]
    if (v === undefined || v === null || v === '') return null
    if (typeof v !== 'string' || !usable.test(v)) throw new StoreError(400, error)
    return v
  }
  return { sharing: one('sharing', /^(shared|group|private)$/, 'invalid_sharing'), drive_file_id: one('drive_file_id', /^[A-Za-z0-9_-]{10,200}$/, 'invalid_drive_file'),
    original_date: one('original_date', /^\d{4}-\d{2}-\d{2}$/, 'invalid_original_date') }
}

// ── venture shelves (I-30) ───────────────────────────────────────────────────────────────────────────────────────────
//
// Research a venture paid for (a Heartside market, offer or partner) goes on that venture's own shelf, scope
// venture:<slug>, never on a Make Your Mind Up piece and never into his Drive research library (the mirror skips it).
// The shelf says where a document lives. Who may read it is its label's to say (docs/DRIVE.md, "Who may read what").
// The database checks the slug against venture_registry (active only) and refuses 'publication', whose research sits on
// its pieces and days (migration 20261203090000_research_venture_shelves.sql). This door also refuses a text that holds
// a key (scripts/secret-patterns.ts, the list check:no-secrets uses), an email address or a phone number: a shelf holds
// research, never a person's contact details or a credential.

export const VENTURE_SLUG = /^[a-z][a-z0-9_]{1,40}$/
const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/
const PHONE = [
  /(?:^|[^\w+])\+\d{1,3}[\s.-]?\(?\d{1,4}\)?(?:[\s.-]?\d{2,4}){2,4}(?!\d)/,
  /\(\d{3}\)\s?\d{3}[\s.-]\d{4}(?!\d)/,
  /(?<![\d.-])\d{3}[.-]\d{3}[.-]\d{4}(?![\d.-])/,
]

/** Why a text may not go on a venture shelf, or null when it may. */
export function shelfRefusal(...texts: Array<string | null | undefined>): 'holds_a_secret' | 'holds_an_email_address' | 'holds_a_phone_number' | null {
  for (const t of texts) {
    if (!t) continue
    if (containsCommittedSecret(t)) return 'holds_a_secret'
    if (EMAIL.test(t)) return 'holds_an_email_address'
    if (PHONE.some(r => r.test(t))) return 'holds_a_phone_number'
  }
  return null
}

/** The venture a write names, or null when it names none; refuses a malformed slug or one mixed with a piece or day. */
export function ventureOf(body: Body): string | null {
  if (body.venture === undefined || body.venture === null || body.venture === '') return null
  const v = typeof body.venture === 'string' ? body.venture.trim().toLowerCase() : ''
  if (!VENTURE_SLUG.test(v)) throw new StoreError(400, 'invalid_venture')
  if (body.piece_id || body.piece || body.week || body.day) throw new StoreError(400, 'venture_and_piece')
  if (v === 'publication') throw new StoreError(400, 'publication_files_on_its_pieces')
  return v
}

// ── research shelves (Rulings, Krish, 2026-12-03) ─────────────────────────────────────────────────────────────────────
//
// A registered research shelf apart from any venture: the book's (`shelf: 'book'`, krishanraja/ghostwriter), whose
// venture is Make Your Mind Up's own but whose research never sits on a piece. Same door and same refusals as a venture
// shelf; scope shelf:<slug>. The database checks the slug against research_shelves (active only) and refuses it beside a
// piece, a day or a venture (migration 20261230090000_research_book_shelf.sql); until that migration is applied, every
// shelf write is refused there, never filed loose.

/** The research shelf a write names, or null when it names none; refuses a malformed slug or one mixed with anything else. */
export function shelfOf(body: Body): string | null {
  if (body.shelf === undefined || body.shelf === null || body.shelf === '') return null
  const s = typeof body.shelf === 'string' ? body.shelf.trim().toLowerCase() : ''
  if (!VENTURE_SLUG.test(s)) throw new StoreError(400, 'invalid_shelf')
  if (body.piece_id || body.piece || body.week || body.day || body.venture) throw new StoreError(400, 'shelf_and_piece')
  return s
}

/** What stands in place of a private material's title for anyone but Krish. */
export const PRIVATE_TITLE = 'A private document, not shown here'

/** A private material for anyone but Krish: it is there, and nothing says what it is. */
const hidden = (m: Body): Body => ({ id: m.id, scope: m.scope, kind: m.kind, bytes: m.bytes, at: m.at ?? m.added_at, sharing: 'private', title: PRIVATE_TITLE, note: null })

/** Whether these words, this address or these bytes are marked private anywhere in the store. */
async function isPrivate(db: StoreDb, sha256: unknown): Promise<boolean> {
  const kept = await db.from('piece_materials').select('id').eq('sha256', sha256).eq('sharing', 'private').limit(1)
  if (kept.error) throw new StoreError(503, 'board_store_unavailable')
  return Boolean(kept.data?.length)
}

/** A material as an answer may carry it: all of it on his own sign-in (`his`), and a private one hidden from anyone else. */
const shown = (m: Body, his: boolean | undefined): Body => (m.sharing === 'private' && !his ? hidden(m) : m)

/** File one material. The database answers with the label that holds, private when the words are private anywhere. The row
 *  that leaves, the one filed or the one it conflicts with, is what this caller may see of it. */
async function put(db: StoreDb, p: Body, his: boolean): Promise<Body> {
  const r = await call<Body>(db, 'board_material_put', { p }) || {}
  for (const part of ['material', 'current']) if (obj(r[part])) r[part] = shown(r[part] as Body, his)
  if (r.ok !== true) refused(r)
  return r
}

/** A piece's meta and revision, its working set without what is private (_workingSet.ts). */
const readPiece = (db: StoreDb, pieceId: string) =>
  readWorkingSets(db, db.from('content_ideas').select('id,meta,updated_at').eq('id', pieceId).maybeSingle() as PromiseLike<Result<Body>>)

/** The piece's working set with one material added first, guarded on the row's updated_at so a write that lands in
 *  between (a making record, another session's paste) is read again and kept, never overwritten. Returns false when
 *  it could not get through; the caller then files the material in the store alone, so nothing is lost either way.
 *  Private words never join (`private`), and the lists these writes return hold none (_workingSet.ts). */
export async function addToWorkingSet(db: StoreDb, pieceId: string, material: Material, tries = 6): Promise<{ ok: true; materials: Material[] } | { ok: false; reason: string }> {
  const open = await notPrivate(db, [material]).catch(() => null)
  if (!open?.length) return { ok: false, reason: open ? 'private' : 'unavailable' }
  for (let i = 0; i < tries; i++) {
    const read = await readPiece(db, pieceId)
    if (read.error) return { ok: false, reason: 'unavailable' }
    if (!read.data) throw new StoreError(404, 'piece_not_found')
    const meta = (obj(read.data.meta) ? read.data.meta : {}) as Body
    let next: Material[]
    try { next = withMaterial(readMaterials(meta), material) } catch (e) {
      if (e instanceof MaterialsFull) return { ok: false, reason: 'materials_full' }
      throw e
    }
    const write = await db.from('content_ideas').update({ meta: { ...meta, materials: next }, updated_at: new Date().toISOString() })
      .eq('id', pieceId).eq('updated_at', read.data.updated_at).select('id')
    if (write.error) return { ok: false, reason: 'unavailable' }
    if (write.data?.length) return { ok: true, materials: next }
    await new Promise(r => setTimeout(r, 40 + Math.random() * 120 * (i + 1)))
  }
  return { ok: false, reason: 'busy' }
}

/** The working set with one material taken off, guarded the same way. The store keeps it (archive only). */
export async function removeFromWorkingSet(db: StoreDb, pieceId: string, materialId: string, tries = 6): Promise<{ ok: true; materials: Material[] } | { ok: false; reason: string }> {
  for (let i = 0; i < tries; i++) {
    const read = await readPiece(db, pieceId)
    if (read.error) return { ok: false, reason: 'unavailable' }
    if (!read.data) throw new StoreError(404, 'piece_not_found')
    const meta = (obj(read.data.meta) ? read.data.meta : {}) as Body
    const next = readMaterials(meta).filter(m => m.id !== materialId)
    const write = await db.from('content_ideas').update({ meta: { ...meta, materials: next }, updated_at: new Date().toISOString() })
      .eq('id', pieceId).eq('updated_at', read.data.updated_at).select('id')
    if (write.error) return { ok: false, reason: 'unavailable' }
    if (write.data?.length) return { ok: true, materials: next }
    await new Promise(r => setTimeout(r, 40 + Math.random() * 120 * (i + 1)))
  }
  return { ok: false, reason: 'busy' }
}

/** Any change to a piece's meta, guarded the same way as the working set: read the row, apply `patch` to the meta as it
 *  is now, write only if the row has not changed since the read, and read again when it has. A route that spends
 *  seconds on a model between its read and its write (deepen, dive-deeper, the investigation) uses this, so a write
 *  landing in between (a making record, a board press, another session) is kept, never overwritten. `patch` may throw
 *  (MaterialsFull): the caller answers it. */
export async function patchMeta(db: StoreDb, pieceId: string, patch: (meta: Body) => Body, tries = 6): Promise<{ ok: true; meta: Body } | { ok: false; reason: string }> {
  for (let i = 0; i < tries; i++) {
    const read = await readPiece(db, pieceId)
    if (read.error) return { ok: false, reason: 'unavailable' }
    if (!read.data) throw new StoreError(404, 'piece_not_found')
    const meta = patch((obj(read.data.meta) ? read.data.meta : {}) as Body)
    const write = await db.from('content_ideas').update({ meta, updated_at: new Date().toISOString() })
      .eq('id', pieceId).eq('updated_at', read.data.updated_at).select('id')
    if (write.error) return { ok: false, reason: 'unavailable' }
    if (write.data?.length) return { ok: true, meta }
    await new Promise(r => setTimeout(r, 40 + Math.random() * 120 * (i + 1)))
  }
  return { ok: false, reason: 'busy' }
}

/** patchMeta for what a route keeps on the piece beside an answer a model has already given (a chat, a review, a rewrite).
 *  The answer is what was asked for, so a record that could not be kept is said in the log and never fails it. */
export async function recordOnPiece(db: StoreDb, pieceId: string, what: string, patch: (meta: Body) => Body): Promise<void> {
  const saved = await patchMeta(db, pieceId, patch).catch((e: Error) => ({ ok: false as const, reason: e.message }))
  if (saved.ok === false) console.warn(`[piece store] the ${what} was not kept on ${pieceId}: ${saved.reason}`)
}

/** A text or a link on a piece or a day. A piece's text up to WORKING_SET_MAX (and any link) also joins the working set
 *  every writer grounds on; the capture trigger files it in the store in the same write. Everything else is the store's alone. */
export async function addText(db: StoreDb, body: Body, bearer: boolean, by: string): Promise<Body> {
  const shelf = shelfOf(body)
  if (shelf) return addToShelf(db, { shelf }, body, bearer, by)
  const venture = ventureOf(body)
  if (venture) return addToShelf(db, { venture }, body, bearer, by)
  const isLink = body.op === 'link' || (typeof body.url === 'string' && !body.content)
  const base = materialBase(body, isLink ? 'link' : 'corpus')
  const label = labelOf(body)
  const source = sourceOf(bearer, body)
  const content = typeof body.content === 'string' ? body.content : ''
  const url = typeof body.url === 'string' ? body.url.trim() : ''
  if (isLink) { if (!/^https?:\/\//.test(url) || url.length > 2000) throw new StoreError(400, 'invalid_url') }
  else if (!content.trim()) throw new StoreError(400, 'empty_material')
  else if (Buffer.byteLength(content) > STORE_TEXT_MAX) throw new StoreError(413, 'material_too_large')
  const title = base.title || (isLink ? hostOf(url) : firstLine(content))
  // A private text never joins the working set, which every writer reads, whether this call says it is private or the same
  // words are marked private somewhere else. One that names its Drive file or its date is the store's alone too, because an
  // entry on the working set has no place for them.
  const toWorkingSet = Boolean(base.scope.piece_id) && !base.material_key && (isLink || content.length <= WORKING_SET_MAX)
    && label.sharing !== 'private' && !label.drive_file_id && !label.original_date
    && !await isPrivate(db, createHash('sha256').update(isLink ? url : content).digest('hex'))
  if (toWorkingSet) {
    const id = randomUUID()
    const material = {
      id, kind: isLink ? 'link' : base.kind === 'research' ? 'research' : 'paste', title, content: isLink ? null : content, url: isLink ? url : null,
      bytes: isLink ? url.length : content.length, at: new Date().toISOString(), by,
      ...(base.role ? { role: base.role } : {}), ...(base.note ? { note: base.note } : {}), ...(base.session_id ? { session_id: base.session_id } : {}),
      ...(label.sharing ? { sharing: label.sharing } : {}),
      // The store's own kind (a corpus, a storyboard, a note), which the working set's four kinds cannot say.
      // A link keeps the kind it was filed with (research, a corpus): a research link is research (Krish, 2026-11-17).
      store_kind: base.kind, source,
    } as Material & Body
    const added = await addToWorkingSet(db, base.scope.piece_id!, material)
    const key = `meta:${id}`
    const filed = await call<Body>(db, 'board_overlay', { p_pieces: [base.scope.piece_id], p_week: null, p_all_versions: true, p_archived: true })
    const row = (Array.isArray(filed?.materials) ? filed.materials as Body[] : []).find(m => m.key === key)
    // The capture trigger filed it with the working set. When the working set could not take it (or the capture did
    // not run), it is filed in the store directly under the same key, so it is on record either way.
    const stored = row ? { ok: true, duplicate: false, material: shown(row, !bearer) } : await put(db, {
      piece_id: base.scope.piece_id, material_key: key, storage: isLink ? 'link' : 'text', content: isLink ? null : content, url: isLink ? url : null,
      kind: base.kind, role: base.role, title, note: base.note, source, source_ref: `meta.materials:${id}`, added_by: by, session_id: base.session_id, sharing: label.sharing,
    }, !bearer)
    return { ...stored, working_set: added.ok === true ? 'added' : added.reason }
  }
  const stored = await put(db, {
    ...base.scope, material_key: base.material_key, ...(base.base_version !== null ? { base_version: base.base_version } : {}),
    storage: isLink ? 'link' : 'text', content: isLink ? null : content, url: isLink ? url : null, kind: base.kind, role: base.role, title, note: base.note,
    source, source_ref: str(body.source_ref, 500), added_by: by, session_id: base.session_id, ...label,
  }, !bearer)
  return { ...stored, working_set: 'store_only', ...await carriedOn(db, base.scope, base.note) }
}

/** A text or a link on a venture's shelf or a research shelf: the store alone (no piece, no working set, no Drive copy). A
 *  text may name the address it came from (`url`), which is kept beside it and checked like the rest. */
async function addToShelf(db: StoreDb, on: { venture: string } | { shelf: string }, body: Body, bearer: boolean, by: string): Promise<Body> {
  const isLink = body.op === 'link' || (typeof body.url === 'string' && !body.content)
  const kind = (MATERIAL_KINDS as readonly string[]).includes(String(body.kind)) ? body.kind as MaterialKind : isLink ? 'link' : 'research'
  const role = str(body.role, 41)
  if (role && !ROLE.test(role)) throw new StoreError(400, 'invalid_role')
  const session = str(body.session_id, 80)
  if (session && !SESSION_ID.test(session)) throw new StoreError(400, 'invalid_session')
  const base = body.base_version === undefined || body.base_version === null ? null : Number(body.base_version)
  if (base !== null && !(Number.isSafeInteger(base) && base >= 0)) throw new StoreError(400, 'invalid_base_version')
  const label = labelOf(body)
  const content = typeof body.content === 'string' ? body.content : ''
  const url = typeof body.url === 'string' ? body.url.trim() : ''
  if ((isLink || url) && (!/^https?:\/\//.test(url) || url.length > 2000)) throw new StoreError(400, 'invalid_url')
  if (!isLink && !content.trim()) throw new StoreError(400, 'empty_material')
  if (!isLink && Buffer.byteLength(content) > STORE_TEXT_MAX) throw new StoreError(413, 'material_too_large')
  const title = str(body.title, 300) || (isLink ? hostOf(url) : firstLine(content))
  const note = str(body.note, 2000)
  const why = shelfRefusal(isLink ? null : content, url, title, note)
  if (why) throw new StoreError(422, why)
  const stored = await put(db, {
    ...on, material_key: str(body.material_key, 200), ...(base !== null ? { base_version: base } : {}),
    storage: isLink ? 'link' : 'text', content: isLink ? null : content, url: url || null, kind, role, title, note,
    source: sourceOf(bearer, body), source_ref: str(body.source_ref, 500), added_by: by, session_id: session, ...label,
  }, !bearer)
  return { ...stored, working_set: 'store_only', shelf: 'shelf' in on ? `shelf:${on.shelf}` : `venture:${on.venture}` }
}

/** A file's extension and the type the library allows for it, or a refusal. */
export async function fileType(name: unknown): Promise<{ ext: string; contentType: string }> {
  const { LIBRARY_CONTENT_TYPES } = await library()
  const ext = typeof name === 'string' ? (name.toLowerCase().match(/\.([a-z0-9]{1,8})$/)?.[1] || '') : ''
  const contentType = LIBRARY_CONTENT_TYPES[ext]
  if (!contentType) throw new StoreError(400, 'file_type_not_allowed', { allowed: Object.keys(LIBRARY_CONTENT_TYPES) })
  return { ext, contentType }
}
const kindOfFile = (contentType: string, name: string): MaterialKind =>
  contentType.startsWith('image/') ? (/screen[\s_-]?(shot|grab)|capture/i.test(name) ? 'screenshot' : 'image')
    : contentType === 'application/pdf' ? 'pdf' : contentType.startsWith('video/') ? 'video' : contentType.startsWith('audio/') ? 'audio'
    : contentType.startsWith('text/') || contentType === 'application/json' ? 'corpus' : 'file'

async function fileRequest(body: Body) {
  const sha = typeof body.sha256 === 'string' ? body.sha256.toLowerCase() : ''
  if (!SHA256.test(sha)) throw new StoreError(400, 'invalid_sha256')
  const bytes = Number(body.bytes)
  if (!Number.isSafeInteger(bytes) || bytes < 1) throw new StoreError(400, 'invalid_bytes')
  if (bytes > STORE_FILE_MAX) throw new StoreError(413, 'file_too_large', { max_bytes: STORE_FILE_MAX })
  const name = str(body.name, 200) || ''
  const { ext, contentType } = await fileType(name)
  const { LIBRARY_BUCKET, libraryObjectKey } = await library()
  return { sha, bytes, name, ext, contentType, objectKey: libraryObjectKey(sha, ext), bucket: LIBRARY_BUCKET }
}

async function pieceExists(db: StoreDb, scope: Scope) {
  if (!scope.piece_id) return
  const r = await db.from('content_ideas').select('id').eq('id', scope.piece_id).maybeSingle()
  if (r.error) throw new StoreError(503, 'board_store_unavailable')
  if (!r.data) throw new StoreError(404, 'piece_not_found')
}

/** Step one of a file: where to put its bytes (or nothing to send when the library already holds them). */
export async function uploadUrl(db: StoreDb, body: Body): Promise<Body> {
  const scope = parseScope(body)
  const f = await fileRequest(body)
  await pieceExists(db, scope)
  const bucket = db.storage.from(f.bucket)
  const info = await bucket.info(f.objectKey)
  if (!info.error && info.data) {
    const size = info.data.size ?? info.data.metadata?.size
    if (size === f.bytes) return { ok: true, object_key: f.objectKey, content_type: f.contentType, upload: null }
    throw new StoreError(409, 'stored_bytes_differ')
  }
  const signed = await bucket.createSignedUploadUrl(f.objectKey, { upsert: false })
  if (signed.error || !signed.data?.signedUrl) throw new StoreError(503, 'upload_unavailable')
  return { ok: true, object_key: f.objectKey, content_type: f.contentType,
    upload: { method: 'PUT', url: signed.data.signedUrl, headers: { 'Content-Type': f.contentType }, expires_at: new Date(Date.now() + UPLOAD_TTL_SECONDS * 1000).toISOString() } }
}

type Fetcher = (url: string, init?: { signal?: AbortSignal; redirect?: 'error' }) => Promise<{ ok: boolean; body: ReadableStream<Uint8Array> | null }>

/** Step two: read every byte back, check its size and sha256, then file it. A file that does not match is refused. */
export async function confirmFile(db: StoreDb, body: Body, bearer: boolean, by: string, fetcher: Fetcher = fetch as unknown as Fetcher): Promise<Body> {
  const base = materialBase(body, 'file')
  const label = labelOf(body)
  const f = await fileRequest(body)
  await pieceExists(db, base.scope)
  const link = await db.storage.from(f.bucket).createSignedUrl(f.objectKey, SIGNED_TTL)
  if (link.error || !link.data?.signedUrl) throw new StoreError(409, 'file_not_uploaded')
  const response = await fetcher(link.data.signedUrl, { signal: AbortSignal.timeout(120_000), redirect: 'error' })
  if (!response.ok || !response.body) throw new StoreError(409, 'file_not_uploaded')
  // The MD5 beside the sha256, read in the same pass: the asset library keeps both for a file it files into his Drive
  // (_postFolder.ts fileToPostFolder), so the bytes are read once.
  const hash = createHash('sha256'); const md5 = createHash('md5'); let n = 0
  const reader = response.body.getReader()
  try {
    for (;;) {
      const { value, done } = await reader.read(); if (done) break
      n += value.byteLength
      if (n > f.bytes) throw new StoreError(409, 'file_size_mismatch')
      hash.update(value); md5.update(value)
    }
  } finally { await reader.cancel().catch(() => undefined) }
  if (n !== f.bytes) throw new StoreError(409, 'file_size_mismatch')
  if (hash.digest('hex') !== f.sha) throw new StoreError(409, 'file_hash_mismatch')
  const kind = (MATERIAL_KINDS as readonly string[]).includes(String(body.kind)) ? base.kind : kindOfFile(f.contentType, f.name)
  const stored = await put(db, {
    ...base.scope, material_key: base.material_key, ...(base.base_version !== null ? { base_version: base.base_version } : {}),
    storage: 'bucket', sha256: f.sha, bytes: f.bytes, object_key: f.objectKey, content_type: f.contentType, kind, role: base.role,
    title: base.title || f.name, note: base.note, source: sourceOf(bearer, body), source_ref: str(body.source_ref, 500), added_by: by, session_id: base.session_id, ...label,
  }, !bearer)
  return { ...stored, md5: md5.digest('hex'), ...await carriedOn(db, base.scope, base.note) }
}

// ── research filed before its idea had a piece ─────────────────────────────────────────────────────

/** The research filed on a day or the week for an idea, put on its piece (Krish, 2026-12-22: "Ensure that each piece and
 *  its ideas show all of the research"; docs/PUBLISH_BOARDS.md, "Research on an idea"). An off-day idea has no piece until
 *  he approves it, so its documents wait on the day, each naming it (board/_ideaResearch.ts); the moment it has a record
 *  they join the record's working set, which every writer grounds on and every read of the piece lists, and the capture
 *  trigger files them in the store in the same write. Each keeps its title, note, filer and time, and its day's own id as
 *  its key, so carrying again changes nothing; the day keeps its copy. Its label goes with it, and a private one is never
 *  carried: it stays where he put it. `weeks` are the boards the idea has been on. Never throws: his Approve never waits
 *  on it, and the next read of the piece carries what this one could not. */
export async function carryResearch(db: StoreDb, pieceId: string, from: { item: string; weeks: Array<string | null | undefined>; slug?: string | null }): Promise<{ carried: number; on_file: number; left: number }> {
  const none = { carried: 0, on_file: 0, left: 0 }
  if (!UUID.test(pieceId)) return none
  try {
    const here = new Map<string, Body>(), there = new Set<string>()
    for (const week of new Set(from.weeks.filter((w): w is string => typeof w === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(w)))) {
      const seen = await call<Body>(db, 'board_overlay', { p_pieces: [pieceId], p_week: week, p_all_versions: false, p_archived: false })
      for (const d of researchDocs(seen as { materials?: unknown[] })) {
        if (d.where === 'piece') { if (d.sha256) there.add(d.sha256) }
        else if (d.sha256 && namesIdea(d.ideas, { doc_id: from.item, pieces: [pieceId], slug: from.slug })) here.set(d.id, { sha256: d.sha256 })
      }
    }
    const ids = [...here].filter(([, d]) => !there.has(String(d.sha256))).map(([id]) => id)
    if (!ids.length) return { ...none, on_file: here.size }
    const rows = await db.from('piece_materials').select('id,kind,role,title,note,sha256,bytes,content_type,storage,text_sha256,object_key,url,source,added_by,added_at,session_id,sharing').in('id', ids)
    if (rows.error) throw new StoreError(503, 'board_store_unavailable')
    const docs = (rows.data as Body[] || []).filter((d, i, all) => all.findIndex(x => x.sha256 === d.sha256) === i).sort((a, b) => String(a.added_at || '').localeCompare(String(b.added_at || '')))
    const shas = docs.filter(d => d.storage === 'text').map(d => d.text_sha256)
    const texts = shas.length ? await db.from('material_texts').select('sha256,content').in('sha256', shas) : { data: [], error: null }
    if (texts.error) throw new StoreError(503, 'board_store_unavailable')
    const words = new Map((texts.data as Body[] || []).map(t => [t.sha256, String(t.content ?? '')]))
    const entries: Array<Material & Body> = [], alone: Body[] = []
    for (const d of docs) {
      const content = d.storage === 'text' ? words.get(d.text_sha256) ?? '' : null
      if (d.storage === 'text' && !content) continue
      if (d.storage === 'bucket' || (content && content.length > WORKING_SET_MAX)) { alone.push({ ...d, content }); continue }
      entries.push({ id: String(d.id), kind: d.storage === 'link' ? 'link' : d.kind === 'research' ? 'research' : 'paste', title: String(d.title), content, url: d.storage === 'link' ? String(d.url) : null,
        bytes: content ? content.length : String(d.url || '').length, at: String(d.added_at || new Date().toISOString()), by: String(d.added_by || 'Claude Code'),
        ...(d.role ? { role: d.role } : {}), ...(d.note ? { note: d.note } : {}), ...(d.session_id ? { session_id: d.session_id } : {}), ...(d.sharing ? { sharing: d.sharing } : {}), store_kind: d.kind, source: d.source } as Material & Body)
    }
    let carried = 0
    if (entries.length) {
      const write = await patchMeta(db, pieceId, meta => ({ ...meta, materials: entries.reduce<Material[]>((ms, m) => (ms.some(x => x.id === m.id) ? ms : withMaterial(ms, m)), readMaterials(meta)) }))
      if (write.ok) carried += entries.length
    }
    // A file, or a text longer than the working set takes, is the store's alone, as it would be filed on the piece itself.
    for (const d of alone) {
      await put(db, { piece_id: pieceId, material_key: `meta:${d.id}`, storage: d.storage, content: d.content, ...(d.storage === 'bucket' ? { sha256: d.sha256, bytes: d.bytes, object_key: d.object_key, content_type: d.content_type } : {}),
        kind: d.kind, role: d.role, title: d.title, note: d.note, source: d.source, source_ref: `piece_materials:${d.id}`, added_by: d.added_by, session_id: d.session_id, added_at: d.added_at, sharing: d.sharing }, true)
      carried++
    }
    return { carried, on_file: here.size, left: docs.length - carried }
  } catch (e) {
    console.error('[piece store] research not carried', pieceId, e instanceof Error ? e.message : 'error')
    return { ...none, left: 1 }
  }
}

/** A document filed on a day after his Approve gave its idea a record is on the record too, at once: the records of the
 *  week's off-day posts that its note names, and any piece it names by id. What it could not do is said and never fails
 *  the filing. */
async function carriedOn(db: StoreDb, scope: Scope, note: string | null): Promise<Body> {
  const named = scope.week ? ideasNamed(note) : []
  if (!named.length) return {}
  try {
    const r = await db.from('content_ideas').select('id,link:meta->offday_link').eq('meta->offday_link->>week', scope.week).limit(60)
    if (r.error) return {}
    const to = new Map<string, string>(named.filter(n => UUID.test(n)).map(n => [n, n]))
    for (const x of (r.data as Body[] || [])) {
      const item = obj(x.link) && typeof x.link.item === 'string' ? x.link.item : null
      if (item && namesIdea(named, { doc_id: item, pieces: [String(x.id)] })) to.set(String(x.id).toLowerCase(), item)
    }
    const on: string[] = []
    for (const [piece, item] of to) if ((await carryResearch(db, piece, { item, weeks: [scope.week] })).carried) on.push(piece)
    return on.length ? { on_pieces: on } : {}
  } catch { return {} }
}

/** Archive one material. On the engine key a private one is answered as not there, as its read is, and stays as it was. */
export async function archive(db: StoreDb, id: string, bearer: boolean, by: string, reason: string | null): Promise<Body> {
  if (!UUID.test(id)) throw new StoreError(400, 'invalid_material')
  if (bearer) {
    const m = await db.from('piece_materials').select('sha256').eq('id', id).maybeSingle()
    if (m.error) throw new StoreError(503, 'board_store_unavailable')
    if (!m.data || await isPrivate(db, m.data.sha256)) throw new StoreError(404, 'material_not_found')
  }
  const r = await call<Body>(db, 'board_material_archive', { p_id: id, p_by: by, p_reason: reason }) || {}
  if (r.ok !== true) refused(r)
  return { ...r, material: shown(r.material as Body, !bearer) }
}

// ── reads ─────────────────────────────────────────────────────────────────────────────────────────────────────────────

const mondayOf = (date: string) => { const d = new Date(`${date}T00:00:00Z`); d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7)); return d.toISOString().slice(0, 10) }
const dayOf = (date: string) => DAYS[(new Date(`${date}T00:00:00Z`).getUTCDay() + 6) % 7]

/** Everything on record for a piece (or a day): its materials, its day's and its week's, who is working on it and what
 *  each said, the latest value of each field, and the newest reports. Reading a piece first files anything on its
 *  working set the store does not hold yet, so a capture that ever failed heals on the next read. `his` is true on his own
 *  sign-in; for anyone else a private material is listed as being there, with nothing that says what it is. */
export async function listing(db: StoreDb, scope: Scope, opts: { all?: boolean; archived?: boolean; his?: boolean } = {}): Promise<Body> {
  let week = scope.week ?? null, day = scope.day ?? null, piece: Body | null = null
  if (scope.piece_id) {
    const r = await db.from('content_ideas').select('id,idea,scheduled_for,lane_slot,meta').eq('id', scope.piece_id).maybeSingle()
    if (r.error) throw new StoreError(503, 'board_store_unavailable')
    if (!r.data) throw new StoreError(404, 'piece_not_found')
    const scheduled = typeof r.data.scheduled_for === 'string' ? r.data.scheduled_for.slice(0, 10) : null
    week = scheduled ? mondayOf(scheduled) : null; day = scheduled ? dayOf(scheduled) : null
    piece = { id: r.data.id, idea: r.data.idea, scheduled_for: scheduled, series: r.data.lane_slot ?? null, week, day }
    const working = obj(r.data.meta) && Array.isArray(r.data.meta.materials) ? r.data.meta.materials : []
    // An off-day post's record reads the research its idea was filed with; what his Approve could not carry comes now.
    const link = obj(r.data.meta) && obj(r.data.meta.offday_link) ? r.data.meta.offday_link : null
    if (link && typeof link.item === 'string') await carryResearch(db, scope.piece_id, { item: link.item, weeks: [str(link.week, 10)] })
    if (working.length) await db.rpc('board_capture_materials', { p_piece: scope.piece_id, p_materials: working, p_source: 'meta.materials' })
  }
  const all = await call<Body>(db, 'board_overlay', { p_pieces: scope.piece_id ? [scope.piece_id] : [], p_week: week, p_all_versions: Boolean(opts.all), p_archived: Boolean(opts.archived) })
  const dayScope = week ? `day:${week}/${day ?? 'week'}` : null
  const weekScope = week ? `day:${week}/week` : null
  const mine = (s: unknown) => s === scope.piece_id || s === dayScope || s === weekScope
  const materials = (Array.isArray(all?.materials) ? all.materials as Body[] : []).filter(m => mine(m.scope)).map(m => ({
    ...shown(m, opts.his),
    where: m.scope === scope.piece_id ? 'piece' : m.scope === weekScope ? 'week' : 'day',
    read: `/api/content-ideas/store?op=read&id=${m.id}`,
  }))
  const sessions = (Array.isArray(all?.sessions) ? all.sessions as Body[] : []).filter(s => mine(s.scope))
  const fields: Record<string, Body> = {}
  for (const f of (Array.isArray(all?.fields) ? all.fields as Body[] : []).filter(x => x.scope === (scope.piece_id ?? dayScope))) fields[String(f.name)] = f
  const events = (Array.isArray(all?.events) ? all.events as Body[] : []).filter(e => mine(e.scope))
  return { ok: true, as_of: all?.as_of ?? new Date().toISOString(), piece, scope: scope.piece_id ?? dayScope, week, day,
    working: sessions.filter(s => s.state === 'working' || s.state === 'blocked').length, sessions, materials, fields, events }
}

/** Who is reading a material by its id: Krish on his own sign-in, a caller on the engine key that names nobody, or the
 *  project that says it is asking. */
export type Reader = 'his' | 'engine' | Asker

/** Whether this reader may have this material. His own sign-in reads everything. Nobody else reads private bytes, whichever
 *  place they are filed in, and a named project (in `group`) reads only what is shared or lives in its own knowledge group,
 *  which is the group a search finds it in (migration 20270104090000, research_group_of_home). */
async function mayRead(db: StoreDb, m: Body, reader: Reader, group: string): Promise<boolean> {
  if (reader === 'his') return true
  if (await isPrivate(db, m.sha256)) return false
  if (reader === 'engine' || m.sharing === 'shared') return true
  return await call<string | null>(db, 'research_group_of_home', { p_venture: m.shelf ? null : m.venture || 'publication', p_shelf: m.shelf ?? null }) === group
}

/** One material's bytes: a text as JSON, a link as its address, a file as a short signed link. What a reader may not have
 *  is answered as not there. An answer to a project repeats who asked, as a search does. */
export async function readMaterial(db: StoreDb, id: string, reader: Reader = 'his'): Promise<{ kind: 'text'; body: Body } | { kind: 'redirect'; url: string; body: Body }> {
  if (!UUID.test(id)) throw new StoreError(400, 'invalid_material')
  const asked = typeof reader === 'string' ? { group: '' } : await groupOfAsker(db, reader)
  if ('error' in asked) throw new StoreError(asked.status, asked.error)
  const asker = typeof reader === 'string' ? {} : { asker: askedAs(reader, asked.group) }
  const r = await db.from('piece_materials').select('id,scope,piece_id,week,day,material_key,version,kind,role,title,note,sha256,bytes,content_type,storage,text_sha256,object_key,url,added_by,added_at,archived_at,sharing,venture,shelf').eq('id', id).maybeSingle()
  if (r.error) throw new StoreError(503, 'board_store_unavailable')
  if (!r.data || !await mayRead(db, r.data as Body, reader, asked.group)) throw new StoreError(404, 'material_not_found')
  const m = r.data as Body
  const about = { id: m.id, title: m.title, kind: m.kind, role: m.role, note: m.note, version: m.version, key: m.material_key, sha256: m.sha256, bytes: m.bytes, content_type: m.content_type, added_by: m.added_by, at: m.added_at, archived_at: m.archived_at, sharing: m.sharing }
  if (m.storage === 'text') {
    const t = await db.from('material_texts').select('content').eq('sha256', m.text_sha256).maybeSingle()
    if (t.error || !t.data) throw new StoreError(503, 'board_store_unavailable')
    return { kind: 'text', body: { ok: true, ...asker, material: about, content: t.data.content } }
  }
  if (m.storage === 'link') return { kind: 'redirect', url: String(m.url), body: { ok: true, ...asker, material: about, url: m.url } }
  const name = `${String(m.title).replace(/[^\w .-]+/g, '_').slice(0, 80) || 'material'}.${String(m.object_key).split('.').pop()}`
  const signed = await db.storage.from((await library()).LIBRARY_BUCKET).createSignedUrl(String(m.object_key), SIGNED_TTL, { download: name })
  if (signed.error || !signed.data?.signedUrl) throw new StoreError(503, 'board_file_unavailable')
  return { kind: 'redirect', url: signed.data.signedUrl, body: { ok: true, ...asker, material: about, url: signed.data.signedUrl, expires_in: SIGNED_TTL } }
}

function hostOf(u: string) { try { return new URL(u).hostname.replace(/^www\./, '') } catch { return u.slice(0, 60) } }
function firstLine(s: string) { return (s.split('\n').map(x => x.replace(/^#+\s*/, '').trim()).find(Boolean) || 'Pasted material').slice(0, 120) }
