import { createHash } from 'node:crypto'
import { readMaterials } from './_content.js'
import { privateShas } from './_researchLibrary.js'

// The one reader of a piece's working set, content_ideas.meta.materials, which every writer grounds on (docs/DRIVE.md, "Who
// may read what"). Private is decided by the words: a text or a link he has marked private anywhere in the store is not on
// any working set, whatever its entry there says. So whatever reads these entries to show them, to write from them or to
// judge a piece by them reads them here, and the writers, the board and the fact gate all see the same ones.

type Db = { from(table: string): any }
type Entry = { content?: unknown; url?: unknown }

/** The hash the store files an entry under: its words, or a link's address (board_capture_materials). */
const shaOf = (m: Entry) => createHash('sha256').update(String(m.content ?? '').trim() ? String(m.content) : String(m.url ?? '')).digest('hex')

/** These entries without the private ones. Throws when the labels cannot be read, so nothing is shown on a guess. */
export async function notPrivate<E extends Entry>(db: Db, entries: E[]): Promise<E[]> {
  if (!entries.length) return entries
  const hidden = await privateShas(db)
  return entries.filter(m => !hidden.has(shaOf(m)))
}

/** A read of content_ideas, one row or many, with each row's working set as it may be read. When the labels cannot be read,
 *  the read failed: `data` is null and `error` says so, and a caller stops there, because a piece taken as empty and saved
 *  back loses everything on it. A route that saves this meta back takes the private entry off the piece; the store still keeps it. */
export async function readWorkingSets<R extends { data: unknown; error: unknown }>(db: Db, read: PromiseLike<R>): Promise<R> {
  const r = await read
  const rows = (Array.isArray(r.data) ? r.data : [r.data]) as Array<{ meta?: Record<string, unknown> | null } | null>
  if (r.error || !rows.some(x => readMaterials(x?.meta).length)) return r
  try {
    const hidden = await privateShas(db)
    const open = rows.map(x => {
      const all = readMaterials(x?.meta), kept = all.filter(m => !hidden.has(shaOf(m)))
      return kept.length === all.length ? x : { ...x, meta: { ...x!.meta, materials: kept } }
    })
    return { ...r, data: Array.isArray(r.data) ? open : open[0] }
  } catch { return { ...r, data: null, error: { message: 'board_store_unavailable' } } }
}
