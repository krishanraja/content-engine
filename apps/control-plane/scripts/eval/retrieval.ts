// How often does the research search bring back the right passage?
//
//   cd apps/control-plane
//   npx tsx scripts/eval/retrieval.ts                          # free: the public test set, in memory, no network
//   npx tsx scripts/eval/retrieval.ts --live --set <file>      # free: your own questions, on the real library, by words
//   npx tsx scripts/eval/retrieval.ts --live --set <file> --meaning   # the same with meaning (one paid embedding a question)
//
// The public set (cases/retrieval.json) asks about pages already committed to this repository. It runs the code the
// route runs, except that the database's choice of documents is done here in memory by the same rule
// (memoryStore.docsByWords mirrors research_passage_docs; tests/research-passages-db.mjs checks the SQL itself).
// A set for the real library has the same `questions` shape and stays out of this public repository. Live runs read
// GET /api/research-library/ask on ENGINE_OPERATOR_TOKEN, at the live engine; --meaning is refused there unless
// RESEARCH_ASK is on. Only ids and ranks are printed, never a passage.
import { createHash } from 'node:crypto'
import { readdirSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { normalizeSpan } from '../../api/_gates.js'
import { questionTerms, searchPassages, stem, PASSAGES_DEFAULT, type PassageStore, type ResearchDoc } from '../../api/_researchPassages.js'
import { loadEnv, requireEnv } from './_env.js'

const ENGINE = 'https://content-engine-flame-nu.vercel.app'

export interface Question { id: string; question: string; right: string[] }
export interface RetrievalSet { corpus?: string[]; questions: Question[] }
export interface Result { id: string; rank: number | null }

const fold = (s: string) => normalizeSpan(s).toLowerCase()

/** The place of the first passage holding any of the right words, from 1, or null. */
export function rankOfRight(q: Question, passages: { text: string }[]): number | null {
  const right = q.right.map(fold)
  const at = passages.findIndex(p => { const t = fold(p.text); return right.some(r => t.includes(r)) })
  return at < 0 ? null : at + 1
}

export function summarise(results: Result[]) {
  const within = (k: number) => results.filter(r => r.rank !== null && r.rank <= k).length
  return {
    questions: results.length, first: within(1), top3: within(3), top8: within(PASSAGES_DEFAULT),
    mean_reciprocal_rank: Number((results.reduce((n, r) => n + (r.rank ? 1 / r.rank : 0), 0) / (results.length || 1)).toFixed(3)),
    missed: results.filter(r => r.rank === null).map(r => r.id),
  }
}

/** Documents in memory behind the same store the route uses. docsByWords is research_passage_docs' rule. */
export function memoryStore(docs: { title: string; content: string }[]): PassageStore {
  const held = docs.map(d => ({
    doc: { material_id: d.title, scope: 'memory', piece_id: null, piece_title: null, title: d.title, sha256: createHash('sha256').update(d.content).digest('hex'), added_at: '' } satisfies ResearchDoc,
    content: d.content,
    has: new Set((`${d.title} ${normalizeSpan(d.content)}`.toLowerCase().match(/[\p{L}\p{N}]+/gu) || []).map(stem)),
  }))
  return {
    async docsByWords(terms, limit) {
      const want = [...new Set(terms.map(stem))]
      const df = new Map(want.map(t => [t, held.filter(h => h.has.has(t)).length]))
      return held.map(h => ({ doc: h.doc, score: want.reduce((n, t) => n + (h.has.has(t) ? Math.log(1 + held.length / df.get(t)!) : 0), 0) }))
        .filter(h => h.score > 0).sort((a, b) => b.score - a.score).slice(0, limit).map(h => h.doc)
    },
    async chunksNear() { return [] },
    async sources() { return new Map() },
    async texts(shas) { return new Map(held.filter(h => shas.includes(h.doc.sha256)).map(h => [h.doc.sha256, h.content])) },
  }
}

export function corpusOf(set: RetrievalSet, root: string) {
  return (set.corpus || []).flatMap(dir => readdirSync(join(root, dir)).filter(f => f.endsWith('.txt')).sort()
    .map(f => ({ title: f.replace(/\.txt$/, ''), content: readFileSync(join(root, dir, f), 'utf8') })))
}

export async function runInMemory(set: RetrievalSet, root: string): Promise<Result[]> {
  const store = memoryStore(corpusOf(set, root))
  const out: Result[] = []
  for (const q of set.questions) out.push({ id: q.id, rank: rankOfRight(q, (await searchPassages(store, q.question, { on: { venture: null, shelf: null } })).passages) })
  return out
}

async function runLive(set: RetrievalSet, meaning: boolean): Promise<Result[]> {
  loadEnv()
  requireEnv(['ENGINE_OPERATOR_TOKEN'])
  const out: Result[] = []
  for (const q of set.questions) {
    const url = new URL('/api/research-library/ask', ENGINE)
    url.searchParams.set('q', q.question)
    if (meaning) url.searchParams.set('meaning', '1')
    const r = await fetch(url, { headers: { authorization: `Bearer ${process.env.ENGINE_OPERATOR_TOKEN}` } })
    const j = await r.json().catch(() => null) as { ok?: boolean; error?: string; passages?: { text: string }[]; meaning_error?: string | null } | null
    // A failed read is never counted as a miss.
    if (!j?.ok || !j.passages || j.meaning_error) throw new Error(`${q.id}: ${j?.error || j?.meaning_error || `http ${r.status}`}`)
    out.push({ id: q.id, rank: rankOfRight(q, j.passages) })
  }
  return out
}

async function main(argv: string[]) {
  const live = argv.includes('--live')
  const at = argv.indexOf('--set')
  if (live && at < 0) throw new Error('--live needs --set <file>: the public set asks about pages the real library may not hold')
  if (argv.includes('--meaning') && !live) throw new Error('--meaning needs --live: the public set runs without a model call')
  const root = resolve(import.meta.dirname, '../../../..')
  const file = at >= 0 ? resolve(argv[at + 1] || '') : resolve(import.meta.dirname, 'cases/retrieval.json')
  const set = JSON.parse(readFileSync(file, 'utf8')) as RetrievalSet
  const results = live ? await runLive(set, argv.includes('--meaning')) : await runInMemory(set, root)
  for (const r of results) console.log(`${(r.rank === null ? 'missed' : `place ${r.rank}`).padEnd(9)} ${r.id}`)
  const s = summarise(results)
  const pct = (n: number) => `${n} of ${s.questions} (${Math.round(100 * n / (s.questions || 1))}%)`
  console.log(`\nThe right passage came first for ${pct(s.first)}, in the first 3 for ${pct(s.top3)}, in the first ${PASSAGES_DEFAULT} for ${pct(s.top8)}. Mean reciprocal rank ${s.mean_reciprocal_rank}.`)
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv.slice(2)).catch(e => { console.error(String((e as Error).message || e)); process.exit(1) })
}
