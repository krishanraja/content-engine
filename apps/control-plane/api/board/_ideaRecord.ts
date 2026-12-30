// The engine's record (one content_ideas row) of an idea he approves on the ideas board, and the words it holds.
// docs/PUBLISH_BOARDS.md, "The ideas gate". An idea may be proposed under a fresh UUID the engine holds nothing for:
// nothing is written, and no paid relevance call is made, until he approves it. His Approve then makes the record from the
// option's own words, under the id the option names, and puts it on its day: a publishing day's idea (_presses.ts
// placePick, _seriesMoves.ts replacePick) and an off-day piece he records (_presses.ts placeOffday) alike, through the one
// makeRecord here.
//
// A record that was made earlier can hold other words than the ones he approved: a card is corrected and keeps its id, or
// the row was written from a longer text. His Approve brings it up to the approved words (newWords), and what was there
// stays under meta.words_were with its date. Only a record nothing has been made from yet: never one on a day, in the
// draft, published or buried.
//
// Nothing here sets a day or decides anything: the row is made with no day, and the ideas gate in the database
// (content_ideas_board_gate) still answers for the placing.

import type { SupabaseClient } from '@supabase/supabase-js'
import { canonicalUrl, contentHash, titleNorm } from '../_text.js'
import { classify, metaTag } from '../_curationMix.js'
import { cutSoWhat, optionSha } from './_gate.js'

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const oneLine = (v: unknown, cap: number): string | null => (typeof v === 'string' ? v.trim().replace(/\s+/g, ' ').slice(0, cap).trim() || null : null)

/** How much of an idea and of its so what a record holds, as POST /api/content-ideas cuts them. */
const IDEA_MAX = 500, THESIS_MAX = 2000

/** What a record says: the idea in one plain line, what it means (the option's so what), and where it comes from. */
export interface RecordWords { idea: string; thesis: string | null; source_url: string | null }

/** The headline a story leads with ("Headline: ... Hook: ..."), or null when it names none. */
export function headlineOf(story: unknown): string | null {
  const m = typeof story === 'string' ? /Headline:\s*(.+?)(?:\s+Hook:|$)/.exec(story) : null
  return m ? oneLine(m[1], 200) : null
}

/** The first web address an option gives as its source. */
function sourceUrl(o: Body): string | null {
  const urls = [o.source, ...(Array.isArray(o.sources) ? o.sources : [])].map(s => (isObj(s) ? s.url : s))
  const url = urls.find(u => typeof u === 'string' && /^https?:\/\/[^\s"<>]+$/.test(u.trim())) as string | undefined
  return url ? url.trim().slice(0, 2000) : null
}

/** An option's words as its record carries them: the pitch's headline, else the headline its story leads with, else its so
 *  what, else its story. The option may be the one on the board or the words a press carried. Null when it has none. */
export function recordWords(o: Body): RecordWords | null {
  const idea = oneLine(isObj(o.pitch) ? o.pitch.headline : null, IDEA_MAX) ?? headlineOf(o.story) ?? oneLine(o.so_what, IDEA_MAX) ?? oneLine(o.story, IDEA_MAX)
  return idea ? { idea, thesis: oneLine(o.so_what, THESIS_MAX), source_url: sourceUrl(o) } : null
}

/** The columns the words fill: what POST /api/content-ideas fills from words alone. Its embedding is a model's, so it is
 *  left out. `canonical_url` is one idea's only (a unique index), so another idea on the same source must never refuse his
 *  Approve: the address goes in source_url. */
function wordColumns(w: RecordWords, now: string) {
  const source_snippet = (w.thesis ?? w.idea).slice(0, 280)
  return {
    columns: { idea: w.idea, thesis: w.thesis, source_snippet, title_norm: titleNorm(w.idea), content_hash: contentHash(source_snippet) },
    curation: metaTag(classify({ title: w.idea, body: w.thesis }), new Date(now)),
  }
}

/** Makes the record under the id the board names: seeded, as every idea row starts, with the option's own words and no
 *  day. True when it is there: made here, or by another press a moment ago. */
export async function makeRecord(db: SupabaseClient, id: string, w: RecordWords, now: string): Promise<boolean> {
  const { columns, curation } = wordColumns(w, now)
  const made = await db.from('content_ideas').insert({
    id, ...columns, ...(w.source_url ? { source_url: w.source_url } : {}), source_type: 'week_research', source_captured_at: now,
    state: 'seeded', origin: 'agent', distribution: [], confidence: 0, meta: { curation },
  }).select('id')
  return !made.error || /duplicate key/i.test(String(made.error.message || ''))
}

/** The columns newWords reads, beside the ones a caller reads for itself. */
export const WORD_COLUMNS = 'idea, thesis, source_url, canonical_url, source_snippet, body, state, scheduled_for, buried_at, published_at, meta'

/** Whether a record's words may still change: nothing has been made from it, and it is on no day. */
export function wordsOpen(row: Body): boolean {
  return ['seeded', 'researching'].includes(String(row.state)) && !row.scheduled_for && !row.buried_at && !row.published_at && !oneLine(row.body, 1)
}

/** Whether a record's idea is the option's own so what and story, whole, as one text: how an ideas run records one (POST
 *  /api/content-ideas `raw_text`, cut at IDEA_MAX). It says the approved words already. */
function holdsWhole(row: Body, o: Body): boolean {
  const has = oneLine(row.idea, IDEA_MAX) ?? ''
  const all = [o.so_what, o.story].map(x => oneLine(x, 10_000)).filter(Boolean).join(' ')
  return has !== '' && (has === all || (has.length > IDEA_MAX - 20 && all.startsWith(has)))
}

/** What brings a record up to the words of the option he approved, or null when it already says them. A thing the option
 *  does not give (no so what, no source) is left as it is. The words that were there are kept, dated, in meta.words_were,
 *  oldest first. */
export function newWords(row: Body, option: Body, now: string): Body | null {
  const w = recordWords(option)
  if (!w) return null
  const had = { idea: oneLine(row.idea, IDEA_MAX), thesis: oneLine(row.thesis, THESIS_MAX), source_url: oneLine(row.source_url, 2000) }
  const moved = Boolean(w.source_url) && canonicalUrl(w.source_url) !== canonicalUrl(had.source_url)
  const same = w.idea === had.idea && (!w.thesis || w.thesis === had.thesis)
  if ((same && !moved) || (holdsWhole(row, option) && !(moved && had.source_url))) return null
  const meta = isObj(row.meta) ? row.meta : {}
  const { columns, curation } = wordColumns({ ...w, thesis: w.thesis ?? had.thesis }, now)
  const were = { at: now, idea: row.idea ?? null, thesis: row.thesis ?? null, source_url: row.source_url ?? null, canonical_url: row.canonical_url ?? null,
    source_snippet: row.source_snippet ?? null, curation: meta.curation ?? null }
  // Keep the cited archive record alongside the approved copy. Its IDs and
  // later corrections still matter after the headline and thesis change.
  if (meta.source_label === 'AI Observatory' && typeof row.source_snippet === 'string') columns.source_snippet = row.source_snippet
  return { ...columns, ...(moved ? { source_url: w.source_url, canonical_url: null } : {}),
    meta: { ...meta, curation, words_were: [...(Array.isArray(meta.words_were) ? meta.words_were : []), were] } }
}

/** Where a press's idea has been, and its place there: from his Ideas for Later, the board it was last on first
 *  (from_week, from_pick), then the week he pressed on. */
function boardsOf(week: string, press: Body): Array<{ week: string; item: string }> {
  const { from_week, from_pick } = press
  const later = typeof from_week === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(from_week) && typeof from_pick === 'string' && from_pick ? [{ week: from_week, item: from_pick }] : []
  return [...later, { week, item: String(press.pick || '') }]
}

/** How long his Approve waits for the board's file. */
const BOARD_WAIT_MS = 6000

/** The option behind an Approve, from its board's ideas.json: the one with its id whose words are the words he approved
 *  (option_sha256). Null when the file cannot be read in time, when it has no such idea, or when its words have changed
 *  since he saw them: his Approve is then for the words the press carries. Never throws. */
export async function approvedOption(ideas: (week: string) => Promise<Body | null>, week: string, press: Body): Promise<Body | null> {
  let timer: ReturnType<typeof setTimeout> | undefined
  const board = await Promise.race([
    Promise.resolve().then(() => ideas(boardsOf(week, press)[0].week)).catch(() => null),
    new Promise<null>(done => { timer = setTimeout(() => done(null), BOARD_WAIT_MS) }),
  ])
  clearTimeout(timer)
  const days = isObj(board) && isObj(board.days) ? board.days : {}
  const id = String(press.idea_id || '').toLowerCase()
  const sha = typeof press.option_sha256 === 'string' ? press.option_sha256 : optionSha({ so_what: press.so_what, story: press.story })
  return Object.values(days).flatMap(list => (Array.isArray(list) ? list.filter(isObj) : []))
    .find(o => String(o.id || '').toLowerCase() === id && optionSha({ so_what: cutSoWhat(o.so_what), story: String(o.story || o.so_what || '') }) === sha) ?? null
}

/** The research filed for an idea while it had no record goes onto it with his Approve (docs/PUBLISH_BOARDS.md, "Research
 *  on an idea"): call it once the record exists. Carrying again changes nothing, and it never throws. */
export async function takeResearch(db: SupabaseClient, week: string, press: Body, option: Body | null): Promise<void> {
  const { carryResearch } = await import('../_pieceStore.js')
  for (const on of boardsOf(week, press))
    await carryResearch(db as never, String(press.idea_id).toLowerCase(), { item: on.item, weeks: [on.week], slug: typeof option?.slug === 'string' ? option.slug : null })
}
