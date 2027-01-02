// The research library's whole documents, embedded in chunks (2026-12-03; migration
// 20261231090000_material_text_chunks.sql). api/_researchPassages.ts searches them.
//
// research_find ranks a document by full text over its first 200,000 characters, and no research text had a vector, so
// a long filing was found by its opening alone. Here every research text is cut into overlapping chunks from its first
// character to its last, and each chunk is embedded with Titan V2 on Control Center's fleet route (api/_fleet.ts,
// kind embed), newest research first, at most EMBED_MAX_CHUNKS_PER_RUN chunks a run, so the hourly sweep stays far
// inside this engine's $0.30 a day there. A chunk keeps where it starts and ends and its vector, never a copy of the
// words. Before the migration is applied the run finds the table missing, spends nothing and says so.
//
// The rules (chunkText, embedPending) are pure over a store and an embedder, so a test runs them on fakes.

import type { FleetEmbedResult } from './_fleet.js'
import { privateShas } from './_researchLibrary.js'

/** About 1,500 tokens a chunk: long enough to hold a paragraph and its number, short enough to stay specific. */
export const CHUNK_CHARS = 6_000
/** Each chunk repeats the end of the one before, so a sentence cut at a boundary is whole in one of them. */
export const CHUNK_OVERLAP = 500
/** Control Center takes at most 32 texts in one embed call. */
export const EMBED_BATCH = 32
/** The most chunks one run embeds: two calls, about 100,000 tokens, under a cent at Titan's price. */
export const EMBED_MAX_CHUNKS_PER_RUN = 64
/** The most texts one run reads whole while looking for chunks still to embed. */
export const EMBED_MAX_TEXTS_PER_RUN = 12
export const EMBED_DIMENSIONS = 1024
/** The kinds and roles research_find counts as research (20261202090000_research_find.sql); the same set here. */
export const RESEARCH_KINDS = ['research', 'corpus', 'note', 'paste'] as const
export const RESEARCH_ROLES = ['research', 'sources', 'corpus', 'notes'] as const

export interface Chunk { index: number; start: number; end: number; text: string }

/** The whole text in overlapping chunks of at most CHUNK_CHARS, each cut at the last whitespace before its limit when
 *  there is one in its second half. Every character is in at least one chunk. Pure. */
export function chunkText(text: string, size = CHUNK_CHARS, overlap = CHUNK_OVERLAP): Chunk[] {
  const out: Chunk[] = []
  if (!text.trim()) return out
  let start = 0
  while (start < text.length) {
    let end = Math.min(text.length, start + size)
    if (end < text.length) {
      const cut = text.lastIndexOf(' ', end)
      const nl = text.lastIndexOf('\n', end)
      const at = Math.max(cut, nl)
      if (at > start + size / 2) end = at
    }
    const piece = text.slice(start, end)
    if (piece.trim()) out.push({ index: out.length, start, end, text: piece })
    if (end >= text.length) break
    start = Math.max(end - overlap, start + 1)
  }
  return out
}

export interface ChunkRow { sha256: string; chunk_index: number; char_start: number; char_end: number; model: string; embedding: string }

export interface ChunkStore {
  /** False when the chunk table cannot be read (its migration not applied, the database down). */
  ready(): Promise<boolean>
  /** The research texts, newest first, each once: their sha256. */
  researchShas(limit: number): Promise<string[]>
  /** The research texts with a chunk still to embed, newest first (research_chunks_pending). Throws when unreadable. */
  pendingShas(limit: number): Promise<string[]>
  /** The chunk indexes already stored for these texts. */
  stored(shas: string[]): Promise<Map<string, Set<number>>>
  /** One text's words, or null when it cannot be read. */
  text(sha256: string): Promise<string | null>
  write(rows: ChunkRow[]): Promise<{ ok: boolean; error?: string }>
}

export type Embed = (input: string[], opts: { label?: string; dimensions?: 256 | 512 | 1024 }) => Promise<FleetEmbedResult>

export interface EmbedReport {
  ok: boolean
  /** Why nothing was embedded, when nothing could be: the table missing, the store unreadable. */
  skipped: string | null
  texts_read: number
  chunks_pending: number
  chunks_embedded: number
  calls: number
  cost_usd: number
  /** The route's refusal or the write's failure that stopped the run, if one did. */
  stopped: string | null
  /** Texts still holding chunks to embed after this run. */
  texts_left: number
}

/** pgvector's text literal for a vector, the form PostgREST takes. */
export const vectorLiteral = (v: number[]) => `[${v.join(',')}]`

/** Embeds the chunks still missing from the newest research texts, at most maxChunks, in calls of EMBED_BATCH, and
 *  writes each call's rows before the next. Stops at the first refusal (a daily cap, the monthly ceiling), a failed
 *  write, or the deadline, before a call it has no time for. `backfill` asks the database which texts still have chunks to
 *  embed, so every run moves on to older ones until none is left. Never throws. */
export async function embedPending(store: ChunkStore, embed: Embed, opts: { maxChunks?: number; maxTexts?: number; deadline?: number; now?: () => number; backfill?: boolean } = {}): Promise<EmbedReport> {
  const now = opts.now ?? Date.now
  const maxChunks = Math.max(0, Math.min(opts.maxChunks ?? EMBED_MAX_CHUNKS_PER_RUN, EMBED_MAX_CHUNKS_PER_RUN))
  const maxTexts = Math.max(0, Math.min(opts.maxTexts ?? EMBED_MAX_TEXTS_PER_RUN, EMBED_MAX_TEXTS_PER_RUN))
  const report: EmbedReport = { ok: true, skipped: null, texts_read: 0, chunks_pending: 0, chunks_embedded: 0, calls: 0, cost_usd: 0, stopped: null, texts_left: 0 }
  try {
    if (!(await store.ready())) return { ...report, ok: false, skipped: 'chunk_table_unavailable' }
    // Without backfill a run reads the newest texts whether or not they are done, so once maxTexts of them are it reaches
    // no older one: on 31 December 2026 that had left 1,052 of 1,218 research documents with no vector.
    const shas = opts.backfill ? await store.pendingShas(maxTexts) : await store.researchShas(200)
    if (!shas.length) return report
    const done = await store.stored(shas)
    const todo: { sha: string; chunk: Chunk }[] = []
    for (const sha of shas) {
      if (todo.length >= maxChunks || report.texts_read >= maxTexts) {
        // A text not read this run may still be complete; it is counted as left only when it has no chunk at all.
        if (!done.get(sha)?.size) report.texts_left++
        continue
      }
      const have = done.get(sha) || new Set<number>()
      const text = await store.text(sha)
      report.texts_read++
      if (!text) continue
      const missing = chunkText(text).filter(c => !have.has(c.index))
      report.chunks_pending += missing.length
      const room = maxChunks - todo.length
      for (const c of missing.slice(0, room)) todo.push({ sha, chunk: c })
      if (missing.length > room) report.texts_left++
    }
    for (let i = 0; i < todo.length; i += EMBED_BATCH) {
      if (opts.deadline !== undefined && now() >= opts.deadline) { report.stopped = 'out_of_time'; break }
      const batch = todo.slice(i, i + EMBED_BATCH)
      const res = await embed(batch.map(b => b.chunk.text), { label: 'research-library:chunks', dimensions: EMBED_DIMENSIONS })
      report.calls++
      if (res.ok === false) { report.stopped = res.error; report.ok = false; break }
      report.cost_usd += res.costUsd
      const rows: ChunkRow[] = batch.map((b, k) => ({
        sha256: b.sha, chunk_index: b.chunk.index, char_start: b.chunk.start, char_end: b.chunk.end,
        model: res.model || 'titan-embed-text-v2', embedding: vectorLiteral(res.vectors[k]),
      }))
      const w = await store.write(rows)
      if (!w.ok) { report.stopped = `write_failed: ${w.error || 'unknown'}`; report.ok = false; break }
      report.chunks_embedded += rows.length
    }
    report.cost_usd = Number(report.cost_usd.toFixed(6))
    return report
  } catch (e) {
    return { ...report, ok: false, stopped: String((e as Error)?.message || e).slice(0, 160) }
  }
}

type Db = { from(t: string): any; rpc(fn: string, args: Record<string, unknown>): PromiseLike<{ data: unknown; error: { message?: string } | null }> }

/** The store on the engine's database: research texts by the research_find rule, chunks in material_text_chunks. Neither
 *  list ever holds a private text, so none is sent to be embedded (research_chunks_pending leaves them out itself). */
export function supabaseChunkStore(db: Db): ChunkStore {
  return {
    async ready() {
      const { error } = await db.from('material_text_chunks').select('sha256').limit(1)
      return !error
    },
    async researchShas(limit) {
      const { data, error } = await db.from('piece_materials')
        .select('scope, material_key, version, kind, role, text_sha256, archived_at, added_at')
        .eq('storage', 'text').order('added_at', { ascending: false }).limit(limit * 4)
      if (error) throw new Error(`piece_materials: ${error.message || 'unreadable'}`)
      // The newest version of each material, never an archived one, of a research kind or role.
      const newest = new Map<string, { version: number; row: Record<string, unknown> }>()
      for (const r of (data || []) as Record<string, unknown>[]) {
        const key = `${r.scope}\u0000${r.material_key}`
        const v = Number(r.version) || 0
        if (!newest.has(key) || newest.get(key)!.version < v) newest.set(key, { version: v, row: r })
      }
      const shas: string[] = []
      const hidden = await privateShas(db)
      for (const { row } of newest.values()) {
        const research = (RESEARCH_KINDS as readonly string[]).includes(String(row.kind)) || (RESEARCH_ROLES as readonly string[]).includes(String(row.role))
        const sha = typeof row.text_sha256 === 'string' ? row.text_sha256 : null
        if (research && !row.archived_at && sha && !hidden.has(sha) && !shas.includes(sha)) shas.push(sha)
        if (shas.length >= limit) break
      }
      return shas
    },
    async pendingShas(limit) {
      const { data, error } = await db.rpc('research_chunks_pending', { p_limit: limit })
      if (error || !Array.isArray(data)) throw new Error(`research_chunks_pending: ${error?.message || 'unreadable'}`)
      return (data as { sha256: string }[]).map(r => r.sha256)
    },
    async stored(shas) {
      const out = new Map<string, Set<number>>()
      if (!shas.length) return out
      const { data, error } = await db.from('material_text_chunks').select('sha256, chunk_index').in('sha256', shas).limit(20_000)
      if (error) throw new Error(`material_text_chunks: ${error.message || 'unreadable'}`)
      for (const r of (data || []) as { sha256: string; chunk_index: number }[]) {
        if (!out.has(r.sha256)) out.set(r.sha256, new Set())
        out.get(r.sha256)!.add(Number(r.chunk_index))
      }
      return out
    },
    async text(sha) {
      const { data, error } = await db.from('material_texts').select('content').eq('sha256', sha).maybeSingle()
      return error || typeof data?.content !== 'string' ? null : data.content
    },
    async write(rows) {
      const { error } = await db.from('material_text_chunks').upsert(rows, { onConflict: 'sha256,chunk_index', ignoreDuplicates: true })
      return error ? { ok: false, error: String(error.message || 'insert failed').slice(0, 160) } : { ok: true }
    },
  }
}
