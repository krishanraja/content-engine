// The research library searched passage by passage (2026-12-31): one question over every document at once.
//
// research_find answers which documents match; this answers which passages do, so a session can read or cite the
// paragraph that holds the answer. Two searches feed it:
//   - by words, free: research_passage_docs picks the documents whose words match the question's rarest terms (the text
//     index already in the database for a document's first 200,000 characters and a second one for the rest, so every
//     word on file counts and an unembedded document is searched too), then each one is cut with the same
//     chunkText the embedder uses and its passages are ranked here (BM25).
//   - by meaning, one paid embedding of the question (Titan V2 on Control Center's fleet route, a fraction of a cent):
//     research_passages_near ranks the stored vectors. Only a caller that passes `embed` pays for it.
// The two lists are joined by reciprocal rank, so neither one's scale decides. Migration
// 20270103090000_research_passages.sql holds both database functions. The ranking is pure over a store, so a test and
// the retrieval check (scripts/eval/retrieval.ts) run it on documents in memory.

import { chunkText, EMBED_DIMENSIONS, vectorLiteral, type Embed } from './_researchChunks.js'
import { normalizeSpan } from './_gates.js'

export const PASSAGES_DEFAULT = 8
export const PASSAGES_MAX = 20
/** The documents one search reads whole. */
export const DOCS_READ = 24
/** The most passages one document may take of an answer, so a long filing never crowds out the others. */
export const PER_DOCUMENT = 3
const TERMS_MAX = 12

export interface ResearchDoc {
  material_id: string
  scope: string
  piece_id: string | null
  piece_title: string | null
  title: string
  sha256: string
  added_at: string
}
export interface NearChunk extends ResearchDoc { chunk_index: number; char_start: number; char_end: number; similarity: number }
export interface Passage extends ResearchDoc {
  chunk_index: number
  char_start: number
  char_end: number
  text: string
  found_by: ('words' | 'meaning')[]
}
/** A passage with where to read its document. */
export interface FoundText extends Passage {
  /** The whole document in the engine's own store. */
  link: string
  /** The page its words were copied from, when it was filed with one. */
  source_url: string | null
}
/** Which documents to search: Make Your Mind Up's (both null), one venture's shelf, or one research shelf. */
export interface Shelf { venture: string | null; shelf: string | null }

export interface PassageStore {
  docsByWords(terms: string[], limit: number, on: Shelf): Promise<ResearchDoc[]>
  chunksNear(vector: number[], model: string, limit: number, on: Shelf): Promise<NearChunk[]>
  texts(shas: string[]): Promise<Map<string, string>>
  /** The page each document was copied from, by material id, for those filed with one. */
  sources(ids: string[]): Promise<Map<string, string>>
}

export interface PassageSearch {
  passages: FoundText[]
  /** The whole text of every document read, by sha256. */
  texts: Map<string, string>
  searched_by: ('words' | 'meaning')[]
  /** Why the search by meaning was not used, when one was asked for. */
  meaning_error: string | null
  cost_usd: number
}

const STOP = new Set(('a about after all also am an and any are as at be been before being but by can could did do does doing down for from ' +
  'had has have having he her here him his how i if in into is it its just made make many may me might more most much must my no ' +
  'nor not of off on once one only or other our out over own s same she should since so some such t than that the their them then ' +
  'there these they this those through to too under until up us use used uses using very was we were what when where whether which ' +
  'while who whom whose why will with would you your').split(' '))

const words = (s: string) => normalizeSpan(s).toLowerCase().match(/[\p{L}\p{N}]+/gu) || []

/** A light English stem, the same for the question and the passage: plurals and the commonest verb endings. */
export function stem(w: string): string {
  if (w.length < 4 || /\d/.test(w)) return w
  const cut = w.replace(/ies$/, 'y').replace(/(?<=[^s])s$/, '').replace(/(?:ing|ed)$/, (end, at: number) => (at >= 3 ? '' : end))
  return cut.replace(/e$/, '').replace(/([^aeiouls])\1$/, '$1')
}

/** The words of a question worth searching for, each once, in its order. Empty when it holds none. */
export function questionTerms(question: string): string[] {
  return [...new Set(words(question).filter(w => !STOP.has(w) && (w.length > 1 || /\d/.test(w))))].slice(0, TERMS_MAX)
}

type Cut = Omit<Passage, 'found_by'>

/** Passages ranked by BM25 over the question's terms, best first; one holding none of them is left out. Pure. */
export function rankByWords(terms: string[], cuts: Cut[], limit: number): Cut[] {
  const want = [...new Set(terms.map(stem))]
  if (!want.length || !cuts.length) return []
  const counted = cuts.map(cut => {
    const seen = new Map<string, number>()
    // The title counts with every passage of its document: "it" in paragraph nine is what the title names.
    const all = [...words(cut.title), ...words(cut.text)]
    for (const w of all) { const s = stem(w); seen.set(s, (seen.get(s) || 0) + 1) }
    return { cut, seen, length: all.length }
  })
  const mean = counted.reduce((n, c) => n + c.length, 0) / counted.length || 1
  const weight = new Map(want.map(t => {
    const df = counted.filter(c => c.seen.has(t)).length
    return [t, Math.log(1 + (counted.length - df + 0.5) / (df + 0.5))]
  }))
  return counted.map(c => ({
    cut: c.cut,
    score: want.reduce((sum, t) => {
      const tf = c.seen.get(t) || 0
      return sum + weight.get(t)! * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * c.length / mean))
    }, 0),
  })).filter(c => c.score > 0).sort((a, b) => b.score - a.score).slice(0, limit).map(c => c.cut)
}

/** Ranked lists joined by reciprocal rank. The same words are kept once (a page fetched twice is two documents), and a
 *  document takes at most PER_DOCUMENT places. Pure. */
export function joinRanks(lists: { by: 'words' | 'meaning'; cuts: Cut[] }[], limit: number): Passage[] {
  const joined = new Map<string, { passage: Passage; score: number }>()
  for (const { by, cuts } of lists) {
    const inList = new Set<string>()
    let rank = 0
    for (const cut of cuts) {
      const key = normalizeSpan(cut.text)
      if (inList.has(key)) continue
      inList.add(key)
      const at = joined.get(key) || { passage: { ...cut, found_by: [] }, score: 0 }
      at.passage.found_by.push(by)
      at.score += 1 / (60 + ++rank)
      joined.set(key, at)
    }
  }
  const taken = new Map<string, number>()
  const out: Passage[] = []
  for (const { passage } of [...joined.values()].sort((a, b) => b.score - a.score)) {
    const n = taken.get(passage.sha256) || 0
    if (n >= PER_DOCUMENT) continue
    taken.set(passage.sha256, n + 1)
    out.push(passage)
    if (out.length >= limit) break
  }
  return out
}

/** The passages that best match a question. Pays for one embedding only when `embed` is given; when that is refused the
 *  search by words still answers and says why. A store that cannot be read throws, so it never reads as no match. */
export async function searchPassages(store: PassageStore, question: string, opts: { on: Shelf; limit?: number; embed?: Embed }): Promise<PassageSearch> {
  const limit = Math.max(1, Math.min(opts.limit ?? PASSAGES_DEFAULT, PASSAGES_MAX))
  // More than is asked for, so joining, repeats and the per-document limit still leave enough.
  const deep = limit * 4
  const out: PassageSearch = { passages: [], texts: new Map(), searched_by: ['words'], meaning_error: null, cost_usd: 0 }
  const terms = questionTerms(question)
  const docs = terms.length ? await store.docsByWords(terms, DOCS_READ, opts.on) : []
  let near: NearChunk[] = []
  if (opts.embed) {
    const made = await opts.embed([question], { label: 'research-library:ask', dimensions: EMBED_DIMENSIONS })
    if (made.ok === false) out.meaning_error = made.error
    else {
      out.cost_usd = made.costUsd
      near = await store.chunksNear(made.vectors[0], made.model, deep, opts.on)
      out.searched_by.push('meaning')
    }
  }
  const texts = out.texts = await store.texts([...new Set([...docs, ...near].map(d => d.sha256))])
  const byWords = docs.flatMap((doc): Cut[] => chunkText(texts.get(doc.sha256) || '')
    .map(c => ({ ...doc, chunk_index: c.index, char_start: c.start, char_end: c.end, text: c.text })))
  const byMeaning = near.flatMap(({ similarity: _similarity, ...n }): Cut[] => {
    const text = (texts.get(n.sha256) || '').slice(n.char_start, n.char_end)
    return text ? [{ ...n, text }] : []
  })
  const found = joinRanks([{ by: 'words', cuts: rankByWords(terms, byWords, deep) }, { by: 'meaning', cuts: byMeaning }], limit)
  const sources = await store.sources([...new Set(found.map(p => p.material_id))])
  out.passages = found.map(p => ({ ...p, link: `/api/content-ideas/store?op=read&id=${encodeURIComponent(p.material_id)}`, source_url: sources.get(p.material_id) ?? null }))
  return out
}

export type RpcDb = {
  rpc(fn: string, args: Record<string, unknown>): PromiseLike<{ data: unknown; error: { message?: string } | null }>
  from(t: string): any
}

const doc = (r: Record<string, unknown>): ResearchDoc => ({
  material_id: String(r.material_id), scope: String(r.scope), piece_id: (r.piece_id as string) ?? null,
  piece_title: (r.piece_title as string) ?? null, title: String(r.title), sha256: String(r.sha256), added_at: String(r.added_at),
})

/** The store on the engine's database. Every read that fails throws. */
export function supabasePassageStore(db: RpcDb): PassageStore {
  const rows = async (fn: string, args: Record<string, unknown>) => {
    const { data, error } = await db.rpc(fn, args)
    if (error || !Array.isArray(data)) throw new Error(`${fn}: ${error?.message || 'unreadable'}`)
    return data as Record<string, unknown>[]
  }
  return {
    async docsByWords(terms, limit, on) {
      return (await rows('research_passage_docs', { p_terms: terms, p_limit: limit, p_venture: on.venture, p_shelf: on.shelf })).map(doc)
    },
    async chunksNear(vector, model, limit, on) {
      const found = await rows('research_passages_near', { p_embedding: vectorLiteral(vector), p_model: model, p_limit: limit, p_venture: on.venture, p_shelf: on.shelf })
      return found.map(r => ({ ...doc(r), chunk_index: Number(r.chunk_index), char_start: Number(r.char_start), char_end: Number(r.char_end), similarity: Number(r.similarity) }))
    },
    async texts(shas) {
      if (!shas.length) return new Map()
      const { data, error } = await db.from('material_texts').select('sha256, content').in('sha256', shas)
      if (error || !Array.isArray(data)) throw new Error(`material_texts: ${error?.message || 'unreadable'}`)
      return new Map((data as { sha256: string; content: string }[]).map(r => [r.sha256, r.content]))
    },
    async sources(ids) {
      if (!ids.length) return new Map()
      const { data, error } = await db.from('piece_materials').select('id, url').in('id', ids)
      if (error || !Array.isArray(data)) throw new Error(`piece_materials: ${error?.message || 'unreadable'}`)
      return new Map((data as { id: string; url: string | null }[]).flatMap(r => (r.url ? [[r.id, r.url] as const] : [])))
    },
  }
}
