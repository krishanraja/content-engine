import type { SupabaseClient } from '@supabase/supabase-js'
import CONFIG from '../../../../config/growth-week-package.json' with { type: 'json' }
import { atOrAfter } from '../_checkedTime.js'
import { canonical } from './_contracts.js'
import { ManifestBindError, pressTimeCovers, readDrafts, type Draft } from './_manifest.js'
import { offdayPieceId } from './_offdayPiece.js'
import { yesByDay, type YesRow } from './_yes.js'
import { readWorkingSets } from '../_workingSet.js'

// His final yes on an off-day post he does not record (docs/PUBLISH_BOARDS.md, "The final yes on an off-day post"). Built
// and switched off: it is held for Krish's go (config/growth-week-package.json, offday_final_yes). Once it is on:
// Approving the option approves an idea; the files are made later, so that press cannot cover them. Once the post's
// draft manifest is filed (_manifest.ts), its card offers Approve for publish. The press is saved on the option's own
// record, queue/off-<day>-<option>, as its `mock` side: verdict approve, sha256 the draft's, and `shown` naming the
// draft and the piece. A mock side with no manifest in `shown` is the older answer on a sketch and covers no files.

type Body = Record<string, unknown>
/** One switch of config/growth-week-package.json: on only with Krish's own words, however few, and their day beside it. */
export interface Switch { enabled: boolean; ruling: string | null }
/** The day of the words that turned a switch on, or null while it is off. */
export function switchedOnFrom(s: Switch | null | undefined): string | null {
  const day = s?.enabled === true ? /^Krish, (\d{4}-\d{2}-\d{2}): \s*\S/.exec(String(s.ruling ?? ''))?.[1] : undefined
  return day && Number.isFinite(Date.parse(`${day}T00:00:00Z`)) ? day : null
}
/** The day from which this press counts, or null while the board neither offers nor binds it. Built and switched off:
 *  docs/PUBLISH_BOARDS.md holds it for his go. */
export const finalYesFrom = (c: { offday_final_yes?: Switch } = CONFIG as { offday_final_yes: Switch }): string | null => switchedOnFrom(c.offday_final_yes)

const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)

export interface FilesYes { state: 'waiting' | 'approved' | 'changed'; at: string | null }

/** Every Undo of a day of the week he ever pressed. A later yes on the same day writes over the Undo in the board's
 *  documents, so they are read from its history, which keeps every press. Throws when it cannot be read. */
export async function readUndos(db: SupabaseClient, week: string): Promise<YesRow[]> {
  const r = await db.from('board_history').select('doc_id,body,updated_by').eq('week', week).eq('collection', 'picks').eq('body->>approved', 'false')
    .order('updated_at', { ascending: false }).limit(500)
  if (r.error || !Array.isArray(r.data)) throw new Error('board_history_unreadable')
  return r.data as YesRow[]
}

/** Whether his press on the option covers exactly this draft. It counts only from the day the switch was turned on, so
 *  an answer saved before he said yes to this press never becomes one. Any Undo of the day made at or after it takes it
 *  back for good: a later yes for the day does not bring it back, and the files need a new press. `picks` holds the
 *  week's day answers and its Undos (readUndos). */
export function filesYes(option: unknown, draft: Draft, picks: YesRow[], day: string, from: string): FilesYes {
  const mock = isObj(option) && isObj(option.mock) ? option.mock : null
  const shown = mock && isObj(mock.shown) ? mock.shown : null
  if (!mock || mock.verdict !== 'approve' || !shown || typeof shown.manifest_sha256 !== 'string') return { state: 'waiting', at: null }
  if (!atOrAfter(mock.at, `${from}T00:00:00Z`)) return { state: 'waiting', at: null }
  if (picks.some(row => { const answer = yesByDay([row])[day]; return answer?.approved === false && atOrAfter(answer.at, mock.at) })) return { state: 'waiting', at: null }
  const bound = mock.sha256 === draft.sha256 && shown.manifest_sha256 === draft.sha256 && shown.piece_id === draft.piece_id && pressTimeCovers(mock.at, draft)
  return bound ? { state: 'approved', at: String(mock.at) } : { state: 'changed', at: null }
}

/** The `mock` side his Approve for publish saves for this draft. */
export const filesSide = (draft: Draft): Body => ({ verdict: 'approve', words: null, sha256: draft.sha256,
  shown: { manifest_sha256: draft.sha256, piece_id: draft.piece_id, files: draft.assets.length } })

/** Whether a press body answers on finished files, and with which verdict. */
export function filesVerdict(body: unknown): string | null {
  const mock = isObj(body) && isObj(body.mock) ? body.mock : null
  return mock && isObj(mock.shown) && typeof mock.shown.manifest_sha256 === 'string' && typeof mock.verdict === 'string' ? mock.verdict : null
}

/** Refuses an Approve for publish on an off-day post that names anything but its draft as it stands now. The same answer
 *  carried along by another press on the option is left as it was. */
export async function checkFilesBind(db: SupabaseClient, week: string, id: string, body: Body): Promise<void> {
  if (filesVerdict(body) !== 'approve') return
  const mock = body.mock as Body, shown = mock.shown as Body
  const held = await db.from('board_documents').select('body').eq('week', week).eq('collection', 'queue').eq('doc_id', id).maybeSingle()
  if (held.error) throw new ManifestBindError(503, 'board_store_unavailable')
  const was = held.data && isObj(held.data.body) ? held.data.body.mock : null
  if (isObj(was) && canonical(was) === canonical(mock)) return
  if (!isObj(body.idea) || body.idea.verdict !== 'approve') throw new ManifestBindError(409, 'idea_not_approved')
  const pieceId = String(shown.piece_id || '')
  const row = await readWorkingSets(db, db.from('content_ideas').select('id, body, meta, scheduled_for, buried_at, state').eq('id', pieceId).maybeSingle())
  if (row.error) throw new ManifestBindError(503, 'board_store_unavailable')
  const piece = row.data as Body | null
  const link = piece && isObj(piece.meta) && isObj(piece.meta.offday_link) ? piece.meta.offday_link : null
  if (!piece || (pieceId !== offdayPieceId(week, id, null) && !(link?.week === week && link.item === id))) throw new ManifestBindError(409, 'not_this_post')
  let draft: Draft | undefined
  try { draft = (await readDrafts(db, [piece], true)).get(pieceId) } catch { throw new ManifestBindError(503, 'board_store_unavailable') }
  if (!draft) throw new ManifestBindError(409, 'manifest_not_found')
  if (mock.sha256 !== draft.sha256 || shown.manifest_sha256 !== draft.sha256) throw new ManifestBindError(409, 'manifest_changed')
  if (!pressTimeCovers(mock.at, draft)) throw new ManifestBindError(409, 'manifest_press_time')
}
