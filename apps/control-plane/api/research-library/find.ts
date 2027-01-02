import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine } from '../_auth.js'

// GET /api/research-library/find?q=<words>[&limit=1..50], on the engine key (or Krish's cookie).
//
// Research found before it is paid for (I-16, 14 Nov 2026). Every piece's research is already in the piece materials
// store and mirrored to makeyourmindup > 6 Research library (docs/DRIVE.md, "The research library"); Krish,
// 2026-11-11: "one of the most important prospects that we have over time is connecting the dots on historical data".
// Before a session pays for a web search, an Apify run or a research call, it asks here what an earlier piece already
// found. The database function research_find (migration 20261202090000_research_find.sql) does the search: the newest
// version of each research, corpus, note or paste text, never an archived one, ranked by English full text, with a short
// snippet. Read only: it writes nothing, spends nothing and moves no bytes. The full text is read from the store by its
// material id (GET /api/content-ideas/[id]/materials).
//
// q takes the web-search forms: plain words, "a phrase", or, -not.
//
// Filters (OPEN-ITEMS D3; Ruling, Krish, 2026-11-14), each optional: since=<YYYY-MM-DD> (added on or after),
// kinds=research,corpus,note,paste (any of), fresh=1 (added in the last 90 days) or fresh=0 (older), venture=<slug>
// (another venture's own shelf, I-30; absent or publication is Make Your Mind Up's). The answer says what it searched
// and shelf_size, how many research items that shelf holds, so an empty shelf reads differently from no match.
//
// shelf=<slug> searches one registered research shelf instead (the book's, 'book', krishanraja/ghostwriter; Rulings,
// Krish, 2026-12-03), never beside a venture. It goes to research_find_on_shelf and research_size_of_shelf (migration
// 20261230090000_research_book_shelf.sql); an unknown or inactive shelf answers 404 unknown_shelf, and a shelf search
// never falls back to Make Your Mind Up's: before that migration is applied it says the index is unavailable.
//
// asker=<venture> or asker_shelf=<slug> says who is asking, and searches everything that asker may be given in one call:
// its own research, its knowledge group's, and what is labelled shared anywhere (Ruling, Krish, 2027-01-02: CTRL,
// mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such"). One of the two,
// never both, and never beside venture or shelf. It goes to research_find_for and research_reach_of (migration
// 20270104090000_research_knowledge_groups.sql). The answer repeats the asker with its group, counts what was searched,
// and says of each result where it lives, whether it is the asker's own, its group's or shared, and its source. An asker
// nobody knows answers 404 unknown_asker. A private text is never returned by any search here, with an asker or without.
// Three more words go with an asker, and only with one:
//   asker=none            a caller that speaks for no venture: shared items only, and the answer's asker is all null.
//   asked_from=<venture>  which venture the caller itself is, when it asks as another one. The two must be in one group, or
//                         the answer is 403 other_group: CTRL, mind/make and Make Your Mind Up may speak for each other,
//                         and nobody else may.
//   only_shelf=<slug>     only what is on that shelf, cut before the limit. It never widens what the asker may be given. The
//                         answer repeats it; an unknown shelf answers 404 unknown_shelf. `searched` still counts everything
//                         the asker may be given.

export const FIND_KINDS = ['research', 'corpus', 'note', 'paste'] as const
export const FRESH_DAYS = 90
const VENTURE = /^[a-z][a-z0-9_]{1,40}$/

const freshOf = (at: unknown) => typeof at === 'string' && Date.now() - Date.parse(at) <= FRESH_DAYS * 86_400_000

/** What a caller that speaks for no venture asks as. */
const NO_VENTURE = 'none'

/** Who is asking: a venture ('none' for no venture), or a research shelf asking for itself (the book). Exactly one is set.
 *  `from` is the venture the caller itself is, when it says so. */
export interface Asker { venture: string | null; shelf: string | null; from?: string }

export interface FindQuery { q: string; limit: number; since: string | null; kinds: string[] | null; fresh: boolean | null; venture: string | null; shelf?: string; asker?: Asker; only_shelf?: string }

export const FIND_LIMIT_DEFAULT = 10
export const FIND_LIMIT_MAX = 50
const QUERY_MAX = 300

export interface FindHit {
  material_id: string
  scope: string
  piece_id: string | null
  piece_title: string | null
  week: string | null
  day: string | null
  kind: string
  role: string | null
  title: string
  version: number
  sha256: string
  bytes: number
  added_at: string
  rank: number
  snippet: string
  venture: string | null
  fresh: boolean
}

/** One result for an asker: where it lives, whose it is to that asker, and where it came from. */
export interface AskedHit extends FindHit {
  shelf: string | null
  sharing: 'shared' | 'group'
  knowledge_group: string
  relation: 'own' | 'group' | 'shared'
  home: 'piece' | 'day' | 'venture' | 'shelf'
  home_slug: string
  home_label: string
  url: string | null
  source_ref: string | null
  drive_file_id: string | null
  original_date: string | null
}

type Db = { rpc(fn: string, args: Record<string, unknown>): PromiseLike<{ data: unknown; error: { message?: string } | null }> }

const first = (v: unknown) => (Array.isArray(v) ? v[0] : v)

/** Who a request says is asking: null when it names nobody, 'invalid' when it names both or neither properly. A name left
 *  blank is invalid, so a caller that could not work out who it is never gets the answer of a search with no asker. */
export function askerOf(raw: Record<string, unknown>): Asker | null | 'invalid' {
  const [venture, shelf, from] = [raw.asker, raw.asker_shelf, raw.asked_from].map(first).map(v => (v === undefined ? null : String(v).trim().toLowerCase()))
  if (venture === null && shelf === null) return from === null ? null : 'invalid'
  const only = venture === null ? shelf : shelf === null ? venture : ''
  if (!VENTURE.test(only ?? '') || (from !== null && (!VENTURE.test(from) || from === NO_VENTURE))) return 'invalid'
  return { venture, shelf, ...(from ? { from } : {}) }
}

/** The knowledge group this asker is in, '' for no venture, or the answer that refuses it. A caller that says which venture
 *  it is speaks only for one in its own group; anyone may ask as no venture. */
export async function groupOfAsker(db: Db, asker: Asker): Promise<{ group: string } | { status: number; error: string }> {
  const group = (p_venture: string | null, p_shelf: string | null) => db.rpc('research_group_of_asker', { p_venture, p_shelf })
  const [asked, own] = await Promise.all([group(asker.venture, asker.shelf), asker.from ? group(asker.from, null) : null])
  if (asked.error || own?.error) return { status: 503, error: 'research_index_unavailable' }
  if (typeof asked.data !== 'string' || (own && typeof own.data !== 'string')) return { status: 404, error: 'unknown_asker' }
  if (own && asked.data && asked.data !== own.data) return { status: 403, error: 'other_group' }
  return { group: asked.data }
}

/** Who asked, as an answer repeats it. */
export const askedAs = (a: Asker, group: string) => ({ venture: a.venture === NO_VENTURE ? null : a.venture, shelf: a.shelf, group: group || null })

/** The query, limit and filters, or null when any is unusable. */
export function parseFindQuery(query: unknown): FindQuery | null {
  const raw = (query && typeof query === 'object' ? query : {}) as Record<string, unknown>
  const q = first(raw.q)
  if (typeof q !== 'string') return null
  const text = q.replace(/[\u0000-\u001f]+/g, ' ').trim()
  if (text.length < 2 || text.length > QUERY_MAX) return null
  let limit = FIND_LIMIT_DEFAULT
  const rawLimit = first(raw.limit)
  if (rawLimit !== undefined) {
    if (typeof rawLimit !== 'string' || !/^[0-9]{1,2}$/.test(rawLimit)) return null
    limit = Number(rawLimit)
    if (limit < 1 || limit > FIND_LIMIT_MAX) return null
  }
  let since: string | null = null
  const rawSince = first(raw.since)
  if (rawSince !== undefined && rawSince !== '') {
    if (typeof rawSince !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(rawSince)) return null
    const d = new Date(`${rawSince}T00:00:00Z`)
    if (isNaN(+d) || d.toISOString().slice(0, 10) !== rawSince) return null
    since = rawSince
  }
  let kinds: string[] | null = null
  const rawKinds = first(raw.kinds)
  if (rawKinds !== undefined && rawKinds !== '') {
    if (typeof rawKinds !== 'string') return null
    const list = [...new Set(rawKinds.split(',').map(k => k.trim().toLowerCase()).filter(Boolean))]
    if (!list.length || list.some(k => !(FIND_KINDS as readonly string[]).includes(k))) return null
    kinds = list
  }
  let fresh: boolean | null = null
  const rawFresh = first(raw.fresh)
  if (rawFresh !== undefined && rawFresh !== '') {
    if (rawFresh === '1' || rawFresh === 'true') fresh = true
    else if (rawFresh === '0' || rawFresh === 'false') fresh = false
    else return null
  }
  const asker = askerOf(raw)
  if (asker === 'invalid') return null
  // A shelf to keep to that is blank, badly spelled or named with no asker is refused, never searched without.
  const only = first(raw.only_shelf) === undefined ? null : String(first(raw.only_shelf)).trim().toLowerCase()
  if (only !== null && (!asker || !VENTURE.test(only))) return null
  if (asker) return first(raw.venture) || first(raw.shelf) ? null : { q: text, limit, since, kinds, fresh, venture: null, asker, ...(only ? { only_shelf: only } : {}) }
  let venture: string | null = null
  const rawVenture = first(raw.venture)
  if (rawVenture !== undefined && rawVenture !== '') {
    if (typeof rawVenture !== 'string' || !VENTURE.test(rawVenture.trim().toLowerCase())) return null
    venture = rawVenture.trim().toLowerCase()
    if (venture === 'publication') venture = null
  }
  const rawShelf = first(raw.shelf)
  if (rawShelf !== undefined && rawShelf !== '') {
    if (typeof rawShelf !== 'string' || !VENTURE.test(rawShelf.trim().toLowerCase())) return null
    // One shelf at a time: a research shelf is never searched beside a venture's.
    if (rawVenture !== undefined && rawVenture !== '') return null
    return { q: text, limit, since, kinds, fresh, venture, shelf: rawShelf.trim().toLowerCase() }
  }
  return { q: text, limit, since, kinds, fresh, venture }
}

export function createFindHandler(getDb: () => Promise<Db>) {
  return async function handler(req: VercelRequest, res: VercelResponse) {
    if (guardEngine(req, res, ['GET'])) return
    res.setHeader('Cache-Control', 'no-store')
    const parsed = parseFindQuery(req.query)
    if (!parsed) return res.status(400).json({ ok: false, error: 'invalid_query' })
    const db = await getDb()
    const { q, limit, since, kinds, fresh, venture, shelf, asker, only_shelf } = parsed
    if (asker) {
      const who = { p_asker_venture: asker.venture, p_asker_shelf: asker.shelf }
      const [asking, found, reach, size] = await Promise.all([
        groupOfAsker(db, asker),
        db.rpc('research_find_for', { p_query: q, p_limit: limit, p_since: since, p_kinds: kinds, p_fresh: fresh, ...who, p_only_shelf: only_shelf ?? null }),
        db.rpc('research_reach_of', who),
        only_shelf ? db.rpc('research_size_of_shelf', { p_shelf: only_shelf }) : null,
      ])
      if ('error' in asking) return res.status(asking.status).json({ ok: false, error: asking.error, asker: { venture: asker.venture, shelf: asker.shelf } })
      const counts = (Array.isArray(reach.data) ? reach.data[0] : undefined) as { own: unknown; in_group: unknown; shared: unknown } | undefined
      // Never a narrower search in its place, and never an empty answer for one that did not run.
      if (found.error || reach.error || size?.error || !Array.isArray(found.data) || !counts) return res.status(503).json({ ok: false, error: 'research_index_unavailable' })
      if (size && (size.data === null || size.data === undefined)) return res.status(404).json({ ok: false, error: 'unknown_shelf', shelf: only_shelf })
      const hits = (found.data as AskedHit[]).map(h => ({ ...h, rank: Number(h.rank), bytes: Number(h.bytes) }))
      return res.status(200).json({
        ok: true, q, venture: null, asker: askedAs(asker, asking.group), ...(only_shelf ? { only_shelf } : {}),
        searched: { since, kinds, fresh, fresh_days: FRESH_DAYS, own: Number(counts.own), group: Number(counts.in_group), shared: Number(counts.shared) },
        count: hits.length, hits,
      })
    }
    if (shelf) {
      const [found, size] = await Promise.all([
        db.rpc('research_find_on_shelf', { p_query: q, p_limit: limit, p_since: since, p_kinds: kinds, p_fresh: fresh, p_shelf: shelf }),
        db.rpc('research_size_of_shelf', { p_shelf: shelf }),
      ])
      if (found.error || size.error || !Array.isArray(found.data)) return res.status(503).json({ ok: false, error: 'research_index_unavailable' })
      if (size.data === null || size.data === undefined) return res.status(404).json({ ok: false, error: 'unknown_shelf', shelf })
      const hits = (found.data as FindHit[]).map((h) => ({ ...h, rank: Number(h.rank), bytes: Number(h.bytes), venture: null, fresh: Boolean(h.fresh) }))
      return res.status(200).json({
        ok: true, q, venture: null, shelf, searched: { since, kinds, fresh, fresh_days: FRESH_DAYS },
        shelf_size: Number(size.data), count: hits.length, hits,
      })
    }
    const [found, size] = await Promise.all([
      db.rpc('research_find', { p_query: q, p_limit: limit, p_since: since, p_kinds: kinds, p_fresh: fresh, p_venture: venture }),
      db.rpc('research_shelf_size', { p_venture: venture }),
    ])
    const unfiltered = !since && !kinds && fresh === null && !venture
    const rows = found.data
    // Before migration 20261203100000 is applied the six-argument search does not exist: an unfiltered search falls
    // back to the first one (Make Your Mind Up, no filters), with the shelf size unknown, never guessed.
    if ((found.error || !Array.isArray(rows)) && unfiltered) {
      const old = await db.rpc('research_find', { p_query: q, p_limit: limit })
      if (!old.error && Array.isArray(old.data)) {
        const hits = (old.data as FindHit[]).map((h) => ({ ...h, rank: Number(h.rank), bytes: Number(h.bytes), venture: null, fresh: freshOf(h.added_at) }))
        return res.status(200).json({ ok: true, q, venture: 'publication', searched: { since, kinds, fresh, fresh_days: FRESH_DAYS }, shelf_size: null, count: hits.length, hits })
      }
    }
    // An unreadable library is never an empty one: either read failing fails the answer.
    if (found.error || !Array.isArray(rows) || size.error || size.data === null || size.data === undefined) {
      return res.status(503).json({ ok: false, error: 'research_index_unavailable' })
    }
    const hits = (rows as FindHit[]).map((h) => ({ ...h, rank: Number(h.rank), bytes: Number(h.bytes), venture: h.venture ?? null, fresh: Boolean(h.fresh) }))
    return res.status(200).json({
      ok: true, q, venture: venture ?? 'publication', searched: { since, kinds, fresh, fresh_days: FRESH_DAYS },
      shelf_size: Number(size.data), count: hits.length, hits,
    })
  }
}

export default createFindHandler(async () => (await import('../_supabase.js')).supabase as unknown as Db)
