// Which research on file belongs to which idea (docs/PUBLISH_BOARDS.md, "Research on an idea"; contract 1.41.0).
//
// Krish, 2026-12-22: "Store the research in the library, in the right place. Ensure that each piece and its ideas show
// all of the research." Until then every idea's read sheet said nothing was on file: the week model never looked, a
// publishing day's idea is not scheduled so its piece's materials were not read, and an off-day idea has no piece at
// all, so nothing tied a filed document to it.
//
// One link, from a field every filing door already has: the material's note. A line of it reads `idea: <id>`, the id the
// board gives the idea (off-tue-geminimac, mon-1), or several with commas. A document filed on a piece belongs to that
// piece with no line at all. The day inside an off-day id never decides it (off-tue-x and off-thu-x are one idea), so a
// document stays with its idea when he moves the idea to another day. A document that names an idea the week's board
// does not have, or names none, is listed under its day by the model (research_loose), never dropped.
//
// What counts as research is the research library's own rule (_researchLibrary.ts), less the text a card shows somewhere
// else (a script, the narrative lock, the article, his own notes), so what an idea lists is what his Drive's library holds.
import { LIBRARY_KINDS, LIBRARY_ROLES } from '../_researchLibrary.js'

type Body = Record<string, unknown>
const obj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)

/** One research document as the view carries it. Its whole text is GET /api/content-ideas/store?op=read&id=<id>. */
export interface ResearchDoc {
  id: string
  title: string
  kind: string
  /** The note's own words on one line, without its idea line; null when it says nothing else. */
  note: string | null
  at: string | null
  by: string
  size: number
  /** Where it is filed: on a piece, on a day of the week, or on the week. */
  where: 'piece' | 'day' | 'week'
  /** The day it is filed on (mon..sun); null for a piece's or the week's. */
  day: string | null
  /** The ideas its note names, as written there in small letters. */
  ideas: string[]
}
/** A document with what the view does not carry: its scope (the piece id, or day:<Monday>/<day|week>), hash and store. */
export interface FiledDoc extends ResearchDoc { scope: string; sha256: string | null; storage: string; role: string | null }

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/
/** An id as the board writes one: small letters and digits, with dots, dashes, underscores or colons inside. */
const ID = /^[a-z0-9][a-z0-9_.:-]{0,79}$/
const BOARD_ID = /^(off-(mon|tue|wed|thu|fri|sat|sun)-.+|(mon|tue|wed|thu|fri|sat|sun)-\d+|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/
const DAY_SCOPE = /^day:(\d{4}-\d{2}-\d{2})\/(mon|tue|wed|thu|fri|sat|sun|week)$/
const IDEA_LINE = /^[ \t]*ideas?[ \t]*:[ \t]*(.*)$/i
/** The most documents one card lists: far above what a piece ever holds, so none is dropped in practice. */
export const DOCS_MAX = 200

/** A note's lines. A shell that sent a backslash and an n where it meant a new line still files a readable note. */
const linesOf = (note: string): string[] => note.replace(/\\n/g, '\n').split(/\r?\n/)

/** The ideas a note names: every `idea: <id>` line, several ids with commas. A line of ordinary words after `idea:` names
 *  nothing, so an old note that happens to start that way is not read as an id. */
export function ideasNamed(note: unknown): string[] {
  if (typeof note !== 'string') return []
  const out: string[] = []
  for (const line of linesOf(note)) {
    const m = IDEA_LINE.exec(line)
    if (!m) continue
    for (const part of m[1].split(/[,;]/)) {
      const words = part.trim().split(/\s+/).filter(Boolean)
      const id = (words[0] ?? '').replace(/^["'`<([]+|["'`>)\].:]+$/g, '').toLowerCase()
      if (!ID.test(id) || (words.length > 1 && !BOARD_ID.test(id) && !words[1].startsWith('('))) continue
      if (!out.includes(id)) out.push(id)
    }
  }
  return out.slice(0, 20)
}

/** The first line of a note that ties a document to its idea, for the scripts and prompts that write one. */
export const ideaLine = (ids: string | string[]): string => `idea: ${(Array.isArray(ids) ? ids : [ids]).map(x => x.trim().toLowerCase()).join(', ')}`

/** What the note says besides its idea line, on one line and whole (the store keeps 2,000 characters of a note): a
 *  document's weakest point stands at the end of its note, and half of it would mislead. */
export function noteWords(note: unknown): string | null {
  if (typeof note !== 'string') return null
  const t = linesOf(note).filter(l => !(IDEA_LINE.test(l) && ideasNamed(l).length)).join(' ').replace(/\s+/g, ' ').trim()
  return t || null
}

/** An off-day id without its day: the idea is the same one on any day. */
export const bareIdea = (id: string): string => id.toLowerCase().replace(/^off-(mon|tue|wed|thu|fri|sat|sun)-/, '')

/** The roles of the texts a card shows in a place of their own, never as research (docs/PUBLISH_BOARDS.md, "Roles the piece
 *  sheet reads"). A role this list does not know is shown: a document is never hidden for a word nobody listed. */
const OWN_PLACE = new Set(['article', 'written_edition', 'script', 'krish_notes', 'narrative_lock', 'production_plan', 'plan_scene', 'storyboard', 'proof', 've_asset', 'krish_got', 'show_receipt', 'caption', 'captions', 'thumbnail', 'mock',
  'word_clock', 'word_editor', 'word_edit'])

/** Whether a material is research, by the research library's rule: a research kind or a research role. */
export function isResearch(m: { kind?: unknown; role?: unknown }): boolean {
  const kind = String(m.kind || ''), role = String(m.role || '')
  if (kind === 'research' || (LIBRARY_ROLES as readonly string[]).includes(role)) return true
  return (LIBRARY_KINDS as readonly string[]).includes(kind) && !OWN_PLACE.has(role)
}

/** Every research document in an overlay, newest first. Never a private one: these go onto idea sheets, into the prompts
 *  he copies and onto the next record, and a private document stays where he put it (docs/DRIVE.md, "Who may read what"). */
export function researchDocs(overlay: { materials?: unknown[] } | null | undefined): FiledDoc[] {
  const out: FiledDoc[] = []
  for (const m of overlay?.materials ?? []) {
    if (!obj(m) || !m.id || !m.scope || m.archived_at || m.sharing === 'private' || !isResearch(m)) continue
    const scope = String(m.scope), day = DAY_SCOPE.exec(scope)
    if (!day && !UUID.test(scope)) continue
    out.push({
      id: String(m.id), title: String(m.title || 'Untitled').replace(/\s+/g, ' ').trim() || 'Untitled', kind: String(m.kind || 'other'), note: noteWords(m.note),
      at: typeof m.at === 'string' ? m.at : null, by: String(m.added_by || ''), size: Number(m.bytes) || 0,
      where: !day ? 'piece' : day[2] === 'week' ? 'week' : 'day', day: day && day[2] !== 'week' ? day[2] : null, ideas: ideasNamed(m.note),
      scope, sha256: typeof m.sha256 === 'string' ? m.sha256 : null, storage: String(m.storage || 'text'), role: typeof m.role === 'string' ? m.role : null,
    })
  }
  return newestFirst(out)
}
const newestFirst = (xs: FiledDoc[]): FiledDoc[] => [...xs].sort((a, b) => String(b.at || '').localeCompare(String(a.at || '')) || a.title.localeCompare(b.title))

/** The document as the view carries it. */
export const shownDoc = (d: FiledDoc): ResearchDoc => ({ id: d.id, title: d.title, kind: d.kind, note: d.note, at: d.at, by: d.by, size: d.size, where: d.where, day: d.day, ideas: d.ideas })

/** An idea or an item on the board, as a document may name it. */
export interface IdeaRef {
  /** Its document id on the week's board (mon-1, off-tue-x), or null for a piece no option offers. */
  doc_id: string | null
  /** The piece it is, and the record an off-day post got when he approved it. */
  pieces: Array<string | null | undefined>
  /** The short name a pool idea had before it was on a board (its option's `slug`), so research filed then still finds it. */
  slug?: string | null
}

/** Whether a document's note names this idea. `ids` are the document ids the week's board holds: an id that is exactly one
 *  of them is that idea and no other; one that is not is matched without its day, so a moved idea keeps its research. */
export function namesIdea(ideas: string[], ref: IdeaRef, ids: ReadonlySet<string> = new Set()): boolean {
  const own = ref.doc_id?.toLowerCase() ?? null, slug = ref.slug?.trim().toLowerCase() || null
  const pieces = ref.pieces.filter((x): x is string => Boolean(x)).map(x => x.toLowerCase())
  return ideas.some(n => {
    if (UUID.test(n)) return pieces.includes(n)
    if (n === own) return true
    if (ids.has(n)) return false
    return bareIdea(n) === slug || (own !== null && own.startsWith('off-') && bareIdea(n) === bareIdea(own))
  })
}

/** The pieces behind a week's ideas (a publishing day's option is its piece; an off-day option may name one), so their
 *  materials are read with the week's: an idea he has not approved is on no day, and its research was never read. Pure. */
export function ideaPieces(ideas: Body | null): string[] {
  const out = new Set<string>()
  for (const group of ['days', 'offdays']) {
    const g = ideas && obj(ideas[group]) ? ideas[group] as Body : {}
    for (const list of Object.values(g)) for (const o of Array.isArray(list) ? list : []) {
      if (!obj(o)) continue
      for (const v of [o.id, o.piece_id]) { const id = String(v ?? '').toLowerCase(); if (UUID.test(id)) out.add(id) }
    }
  }
  return [...out]
}

/** The off-day ideas on this week's board that began on another week's (last week's unanswered templates, _carryTemplates.ts;
 *  an item he moved, offday_items origin_week), with that week: their research is filed there. Pure. */
export function fromOtherWeeks(week: string, ideas: Body | null, items: Array<{ week: string | null; day: string | null; origin_week: string; option_id: string; state: string }> | null): Array<{ doc_id: string; week: string }> {
  const out = new Map<string, string>()
  const off = ideas && obj(ideas.offdays) ? ideas.offdays as Body : {}
  for (const [day, list] of Object.entries(off)) for (const o of Array.isArray(list) ? list : [])
    if (obj(o) && typeof o.carried_from === 'string' && o.carried_from !== week) out.set(`off-${day}-${String(o.id)}`, o.carried_from)
  for (const r of items ?? []) if (r.week === week && r.day && r.origin_week && r.origin_week !== week && (r.state === 'offered' || r.state === 'approved')) out.set(`off-${r.day}-${r.option_id}`, r.origin_week)
  return [...out].map(([doc_id, w]) => ({ doc_id, week: w }))
}

/** What the model is given: everything on file for the week and its pieces, and, for an idea from another week's board, what
 *  that week holds for it (null when that week could not be read, so the card says it could not be read, never "none"). */
export interface ResearchInputs { docs: FiledDoc[]; elsewhere: Record<string, FiledDoc[] | null> }

/** The week's research, sorted onto its ideas. Pure. */
export interface WeekResearch {
  /** Every document for an idea: the ones on its piece, and the day's and the week's that name it; newest first, the same
   *  text once (the piece's own copy, when it is on both). */
  of(ref: IdeaRef): FiledDoc[]
  /** For a card on a day: the same, and the day's documents that name no idea at all. */
  onCard(ref: IdeaRef, day: string): FiledDoc[]
  /** The ids of the day's and the week's documents that belong to other ideas, so a card never lists them as its own. */
  others(ref: IdeaRef): Set<string>
  /** Whether everything that could hold a document for it was read. */
  read(ref: IdeaRef): boolean
  /** The day's and the week's documents no card shows: each names an idea the board does not have, or none. */
  loose(shown: ResearchDoc[]): FiledDoc[]
}

/** `ids` are the document ids of every option on the week's board. */
export function weekResearch({ docs, elsewhere }: ResearchInputs, ids: Iterable<string>): WeekResearch {
  const known = new Set([...ids].map(x => x.toLowerCase()))
  const onPiece = docs.filter(d => d.where === 'piece'), around = docs.filter(d => d.where !== 'piece')
  const of = (ref: IdeaRef): FiledDoc[] => {
    const pieces = new Set(ref.pieces.filter(Boolean).map(x => String(x).toLowerCase()))
    return once([...onPiece.filter(d => pieces.has(d.scope)), ...around.filter(d => namesIdea(d.ideas, ref, known)), ...(ref.doc_id ? elsewhere[ref.doc_id] ?? [] : [])])
  }
  return {
    of,
    onCard: (ref, day) => once([...of(ref), ...around.filter(d => d.day === day && !d.ideas.length)]),
    others: ref => new Set(around.filter(d => d.ideas.length && !namesIdea(d.ideas, ref, known)).map(d => d.id)),
    read: ref => !ref.doc_id || elsewhere[ref.doc_id] !== null,
    loose: shown => {
      const seen = new Set(shown.map(d => d.id)), text = new Set(docs.filter(d => seen.has(d.id) && d.sha256).map(d => d.sha256))
      return once(around.filter(d => !seen.has(d.id) && !(d.sha256 && text.has(d.sha256))))
    },
  }
}

/** One of each text, newest first: a document on both its day and its piece is listed once, as the piece's. */
function once(xs: FiledDoc[]): FiledDoc[] {
  const by = new Map<string, FiledDoc>()
  for (const d of xs) {
    const key = d.sha256 ?? d.id, had = by.get(key)
    if (!had || (had.where !== 'piece' && d.where === 'piece')) by.set(key, d)
  }
  return newestFirst([...by.values()]).slice(0, DOCS_MAX)
}

/** The prompt's lines for a session that writes: every research document on file for the item by id and title. Empty when
 *  there is none, so a prompt never says it was given research it was not. */
export function researchLines(docs: ResearchDoc[] | null | undefined): string {
  if (!docs?.length) return ''
  const one = (d: ResearchDoc) => `- ${d.id}: ${d.title.slice(0, 160)} (${d.kind}${d.at ? `, filed ${d.at.slice(0, 10)}` : ''})`
  return `Research on file for it, newest first (${docs.length}). Read every one whole before you write a word, with read_piece_material on the Control Center connector `
    + '(or board_session.py PIECE read <id>), and take every number, name, date and quote from it, with the source it gives. What none of it holds is left out or asked, never filled in from memory:\n'
    + `${docs.slice(0, 60).map(one).join('\n')}${docs.length > 60 ? `\n- and ${docs.length - 60} more, listed by get_piece_board` : ''}\n\n`
}
