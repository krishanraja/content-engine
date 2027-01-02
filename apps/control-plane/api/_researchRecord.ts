// The research-record/1 block: the Observatory reader's own rules, and the checks that hold a model's answer to the
// document it read. Pure: nothing here calls a model or reads a store.
//
// A record goes into an evidence store that never forgets, so a model's answer is never trusted. fromAnswers keeps only
// what the document itself shows. A quote is in the document word for word. A claim, a figure, an event, a relationship,
// a cause and a piece of counter-evidence each rest on a quote of their own, and that quote holds their names, figures
// and dates and most of their other words. Everything else (the question, the answer, a role, an open question) is held
// to the whole document, a web address is one the document gives, and a theme is on the list. What is not there is left
// out and counted. A record with no source or no claim left is refused. api/_researchWords.ts compares the words.
//
// This is not proof that a sentence is right: no plain code can show that words mean what the sentence says. The quote of
// each kept line is stored beside the record (research_records.quotes) for the person who reads the trial.
//
// checkRecord and readRecord are a port of ai-observatory src/research/record.ts, which reads the block. The two must
// agree, or a record passes here and is set aside there: tests/control-plane/research-records.test.ts runs the same
// examples as that repository's own test.

import { DENIAL, FALL, fault, givesPeriod, groundOf, HEDGE, isDay, measured, plainly, RISE, UNSURE, type Ground } from './_researchWords.js'

export const RECORD_SCHEMA = 'research-record/1'
/** The theme ids of ai-observatory config/research-themes.json, version research-themes/1. */
export const THEMES = [
  'who-funds-the-build', 'chips-and-compute', 'energy-and-places', 'price-of-ai', 'lab-money', 'own-the-stack', 'agents-at-work',
  'cost-of-checking', 'measuring-value', 'jobs-and-skills', 'hiring-and-applications', 'build-or-buy', 'anyone-can-build',
  'how-software-is-priced', 'ads-in-assistants', 'front-door', 'search-and-traffic', 'buying-by-ai', 'content-rights', 'creators',
  'music', 'film-tv-games', 'design-tools', 'voice-and-video', 'robots', 'open-models', 'small-business', 'big-company-adoption',
  'how-people-use-ai', 'learning', 'health', 'science-and-discovery', 'public-mood', 'ai-building-ai', 'truth-and-knowledge',
  'deals-and-people', 'nations', 'good-news',
] as const
export const SOURCE_TYPES = ['primary', 'reporting', 'analysis', 'data', 'filing', 'paper', 'forum'] as const
export const CLAIM_KINDS = ['fact', 'inference', 'forecast', 'opinion'] as const
export const CLAIM_STATUS = ['verified', 'single_source', 'disputed', 'unverified'] as const
export const BASES = ['observed', 'company_statement', 'estimate', 'commitment', 'forecast'] as const
export const ENTITY_KINDS = ['company', 'product', 'person', 'government', 'institution', 'group'] as const
export const RELATION_KINDS = ['invests_in', 'supplies', 'buys_from', 'competes_with', 'owns', 'regulates', 'sues', 'partners_with', 'finances', 'hires_from', 'licenses_to'] as const
export const WHY_STATUS = ['documented', 'inferred', 'open'] as const
export const STRENGTHS = ['strong', 'some', 'weak'] as const

type Obj = Record<string, unknown>
type One<T extends readonly string[]> = T[number]
export interface RSource { id: string; url: string; title: string | null; publisher: string | null; published: string | null; type: One<typeof SOURCE_TYPES> | null; accessed: string | null; quote: string | null }
export interface RClaim { id: string; text: string; kind: One<typeof CLAIM_KINDS>; status: One<typeof CLAIM_STATUS>; sources: string[]; as_of: string | null; counter: string | null }
export interface RNumber { id: string; entity: string; metric: string; value: number; unit: string; currency: string | null; period_start: string | null; period_end: string | null; basis: One<typeof BASES>; source: string; quote: string | null }
export interface REntity { name: string; kind: One<typeof ENTITY_KINDS> | null; role: string | null }
export interface REvent { date: string; what: string; entities: string[]; source: string }
export interface RRelation { from: string; to: string; kind: One<typeof RELATION_KINDS>; since: string | null; source: string; quote: string | null }
export interface RWhy { n: number; why: string; answer: string; status: One<typeof WHY_STATUS>; evidence: { source: string; quote: string }[]; counter: string | null }
export interface RCounter { text: string; sources: string[]; strength: One<typeof STRENGTHS> | null }
export interface RWatch { signal: string; why: string | null; check_by: string; source_url: string | null }
export interface ResearchRecord {
  id: string; title: string; week: string | null; day: string | null; series: string | null; idea_id: string | null; researched_at: string
  question: string; answer: string; bucket: string | null; sectors: string[]; themes: string[]
  sources: RSource[]; claims: RClaim[]; numbers: RNumber[]; entities: REntity[]; events: REvent[]; relationships: RRelation[]
  whys: RWhy[]; counter_evidence: RCounter[]; open_questions: string[]; watch: RWatch[]; links_to: string[]
}
export interface Aside { where: string; what: string }
export type RecordRead =
  | { status: 'ok'; record: ResearchRecord; aside: Aside[] }
  | { status: 'no_block' }
  | { status: 'bad_block'; reason: string }

const words = (v: unknown): string | null => (typeof v === 'string' && v.trim() ? v.trim() : null)
const list = (v: unknown): unknown[] => (Array.isArray(v) ? v : [])
const obj = (v: unknown): Obj => (v && typeof v === 'object' ? v as Obj : {})
const among = <T extends readonly string[]>(options: T, v: unknown): One<T> | null => ((options as readonly unknown[]).includes(v) ? v as One<T> : null)

export function isStamp(v: unknown): v is string {
  return typeof v === 'string' && isDay(v.slice(0, 10)) && /^.{10}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,9})?(?:Z|[+-](?:0\d|1[0-4]):[0-5]\d)$/.test(v) && Number.isFinite(Date.parse(v))
}
const stamp = (v: string): string => new Date(Date.parse(v)).toISOString().replace(/\.000Z$/, 'Z')

// ── The reader's rules, as ai-observatory has them ──────────────────────────────────────────────────────────────────

const BLOCK = /^[ \t]*```+[ \t]*json[ \t]+research-record[ \t]*\n([\s\S]*?)^[ \t]*```+[ \t]*$/gm
const INLINE = /(?<!`)(`{1,2}|`{4,})(?!`).*?(?<!`)\1(?!`)/g
const SIGNS = [/^[ \t>]*(?:```|~~~).*research-record/im, /(?:^[ \t>]*|[{,]\s*)"schema"\s*:\s*"research-record\//m]

/** Checks one parsed block. A part that breaks the format is set aside and the rest is kept. */
export function checkRecord(raw: unknown): RecordRead {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return { status: 'bad_block', reason: 'the block is not an object' }
  const r = raw as Obj
  if (r.schema !== RECORD_SCHEMA) return { status: 'bad_block', reason: `the block's schema is ${JSON.stringify(r.schema) ?? 'missing'}, not ${RECORD_SCHEMA}` }
  const id = words(r.id), title = words(r.title), question = words(r.question), answer = words(r.answer)
  if (!id || !/^[A-Za-z0-9][A-Za-z0-9._-]{2,118}$/.test(id)) return { status: 'bad_block', reason: 'the block has no usable id' }
  if (!title || !question || !answer) return { status: 'bad_block', reason: 'the block has no title, question or answer' }
  if (!isStamp(r.researched_at)) return { status: 'bad_block', reason: 'researched_at is not a moment with a zone' }
  const aside: Aside[] = []
  const off = (where: string, what: string) => { aside.push({ where, what }) }
  const day = (v: unknown, where: string): string | null => {
    if (v === null || v === undefined || v === '') return null
    if (isDay(v)) return v
    if (isStamp(v)) return (v as string).slice(0, 10)
    off(where, `${JSON.stringify(v)} is not a whole date, so the date is left empty`)
    return null
  }
  const strings = (v: unknown, where: string) => list(v).flatMap(x => { const s = words(x); if (!s) off(where, 'an entry is not words'); return s ? [s] : [] })

  const sources: RSource[] = [], ids = new Set<string>()
  for (const [i, x] of list(r.sources).entries()) {
    const s = obj(x), sid = words(s.id), url = words(s.url)
    if (!sid || !url) { off(`source ${sid ?? i + 1}`, 'has no id or web address'); continue }
    if (ids.has(sid)) { off(`source ${sid}`, 'the id is used twice; the first is kept'); continue }
    const type = among(SOURCE_TYPES, s.type)
    if (!type) off(`source ${sid}`, `type ${JSON.stringify(s.type) ?? 'missing'} is not one of the seven, so its grade is left empty`)
    ids.add(sid)
    sources.push({ id: sid, url, title: words(s.title), publisher: words(s.publisher), published: day(s.published, `source ${sid} published`), type, accessed: day(s.accessed, `source ${sid} accessed`), quote: words(s.quote) })
  }
  const known = (v: unknown, where: string): string | null => {
    const s = words(v)
    if (s && ids.has(s)) return s
    off(where, `names source ${JSON.stringify(v) ?? 'nothing'}, which the record does not list`)
    return null
  }

  const claims: RClaim[] = []
  for (const [i, x] of list(r.claims).entries()) {
    const c = obj(x), cid = words(c.id) ?? `c${i + 1}`, text = words(c.text), kind = among(CLAIM_KINDS, c.kind), status = among(CLAIM_STATUS, c.status)
    if (!text || !kind || !status) { off(`claim ${cid}`, 'has no text, kind or status the format knows'); continue }
    if (claims.some(o => o.id === cid)) { off(`claim ${cid}`, 'the id is used twice; the first is kept'); continue }
    claims.push({ id: cid, text, kind, status, sources: [...new Set(list(c.sources).flatMap(s => known(s, `claim ${cid}`) ?? []))], as_of: day(c.as_of, `claim ${cid} as_of`), counter: words(c.counter) })
  }
  const numbers: RNumber[] = []
  for (const [i, x] of list(r.numbers).entries()) {
    const n = obj(x), nid = words(n.id) ?? `n${i + 1}`, entity = words(n.entity), metric = words(n.metric), unit = words(n.unit), basis = among(BASES, n.basis)
    if (typeof n.value !== 'number' || !Number.isFinite(n.value)) { off(`number ${nid}`, 'has no figure'); continue }
    if (!entity || !metric || !unit || !basis) { off(`number ${nid}`, 'has no subject, measure, unit or basis the format knows'); continue }
    const source = known(n.source, `number ${nid}`)
    if (!source) continue
    let start = day(n.period_start, `number ${nid} period_start`), end = day(n.period_end, `number ${nid} period_end`)
    if (start && end && start > end) { off(`number ${nid}`, `its period ends (${end}) before it starts (${start}), so no period is used`); start = end = null }
    numbers.push({ id: nid, entity, metric, value: n.value, unit, currency: words(n.currency), period_start: start, period_end: end, basis, source, quote: words(n.quote) })
  }
  const entities: REntity[] = []
  for (const [i, x] of list(r.entities).entries()) {
    const e = obj(x), name = words(e.name), kind = among(ENTITY_KINDS, e.kind)
    if (!name || !/[\p{L}\p{N}]/u.test(name)) { off(`entity ${i + 1}`, 'has no name'); continue }
    if (!kind) off(`entity ${name}`, `kind ${JSON.stringify(e.kind) ?? 'missing'} is not one of the six, so it is left empty`)
    entities.push({ name, kind, role: words(e.role) })
  }
  const events: REvent[] = []
  for (const [i, x] of list(r.events).entries()) {
    const e = obj(x), what = words(e.what)
    if (!what || !isDay(e.date)) { off(`event ${i + 1}`, 'has no words or no whole date'); continue }
    const source = known(e.source, `event ${i + 1}`)
    if (source) events.push({ date: e.date, what, entities: strings(e.entities, `event ${i + 1}`), source })
  }
  const relationships: RRelation[] = []
  for (const [i, x] of list(r.relationships).entries()) {
    const e = obj(x), from = words(e.from), to = words(e.to), kind = among(RELATION_KINDS, e.kind)
    if (!from || !to || !kind) { off(`relationship ${i + 1}`, 'has no from, to or kind the format knows'); continue }
    const source = known(e.source, `relationship ${i + 1}`)
    if (source) relationships.push({ from, to, kind, since: day(e.since, `relationship ${i + 1} since`), source, quote: words(e.quote) })
  }
  const whys: RWhy[] = []
  for (const [i, x] of list(r.whys).entries()) {
    const w = obj(x), why = words(w.why), said = words(w.answer), status = among(WHY_STATUS, w.status)
    const n = typeof w.n === 'number' && Number.isInteger(w.n) ? w.n : i + 1
    if (!why || !said || !status) { off(`why ${n}`, 'has no question, answer or status the format knows'); continue }
    if (whys.some(o => o.n === n)) { off(`why ${n}`, 'the number is used twice; the first is kept'); continue }
    const evidence: RWhy['evidence'] = []
    for (const y of list(w.evidence)) {
      const e = obj(y), source = known(e.source, `why ${n}`), quote = words(e.quote)
      if (source && quote) evidence.push({ source, quote })
      else if (source) off(`why ${n}`, `the evidence from ${source} has no quote`)
    }
    whys.push({ n, why, answer: said, status, evidence, counter: words(w.counter) })
  }
  const counter_evidence: RCounter[] = []
  for (const [i, x] of list(r.counter_evidence).entries()) {
    const c = obj(x), text = words(c.text)
    if (!text) { off(`counter-evidence ${i + 1}`, 'has no words'); continue }
    counter_evidence.push({ text, sources: [...new Set(list(c.sources).flatMap(s => known(s, `counter-evidence ${i + 1}`) ?? []))], strength: among(STRENGTHS, c.strength) })
  }
  const watch: RWatch[] = []
  for (const [i, x] of list(r.watch).entries()) {
    const w = obj(x), signal = words(w.signal)
    if (!signal || !isDay(w.check_by)) { off(`watch item ${i + 1}`, 'has no signal or no whole check_by date'); continue }
    watch.push({ signal, why: words(w.why), check_by: w.check_by, source_url: words(w.source_url) })
  }
  const themes = [...new Set(strings(r.themes, 'themes'))].filter(t => {
    if (among(THEMES, t)) return true
    off('themes', `${t} is not in research-themes/1`)
    return false
  })
  const used = ['schema', 'id', 'title', 'week', 'day', 'series', 'idea_id', 'researched_at', 'question', 'answer', 'bucket', 'sectors', 'themes', 'sources', 'claims', 'numbers', 'entities', 'events', 'relationships', 'whys', 'counter_evidence', 'open_questions', 'watch', 'links_to']
  for (const k of Object.keys(r)) if (!used.includes(k)) off(k, 'is not a field of the format')
  return { status: 'ok', aside, record: {
    id, title, week: day(r.week, 'week'), day: words(r.day), series: words(r.series), idea_id: words(r.idea_id), researched_at: stamp(r.researched_at), question, answer, bucket: words(r.bucket),
    sectors: [...new Set(strings(r.sectors, 'sectors'))], themes, sources, claims, numbers, entities, events, relationships, whys, counter_evidence, open_questions: strings(r.open_questions, 'open questions'), watch, links_to: [...new Set(strings(r.links_to, 'links_to'))],
  } }
}

/** The record in a document: ok, none there, or there and not usable. Two are not usable, damaged or not. */
export function readRecord(markdown: string): RecordRead {
  const plain = markdown.replace(/\r\n/g, '\n'), found = [...plain.matchAll(BLOCK)].map(m => m[1])
  if (found.length > 1) return { status: 'bad_block', reason: `${found.length} research-record blocks where one is meant` }
  const rest = plain.replace(BLOCK, '').replace(INLINE, '')
  if (SIGNS.some(s => s.test(rest))) return { status: 'bad_block', reason: 'a research-record block is there, but it is cut short, not closed or labelled another way' }
  if (!found.length) return { status: 'no_block' }
  let raw: unknown
  try { raw = JSON.parse(found[0]) } catch { return { status: 'bad_block', reason: 'the block is not valid JSON' } }
  return checkRecord(raw)
}

/** A record as the block that closes a document: the words research_records_for answers with. */
export const blockOf = (record: unknown): string => `\n\n\`\`\`json research-record\n${JSON.stringify(record)}\n\`\`\`\n`

// ── A model's answer held to the document ───────────────────────────────────────────────────────────────────────────

/** Why something was left out, and how many times. Counts only: never a word of the document. `sense` is a sentence that
 *  says something else than the words it rests on. */
export type Dropped = Partial<Record<'quotes' | 'figures' | 'links' | 'dates' | 'themes' | 'names' | 'sense' | 'format' | 'parts', number>>
type Part = Omit<ResearchRecord, 'id' | 'title' | 'week' | 'day' | 'series' | 'idea_id' | 'researched_at' | 'bucket' | 'links_to' | 'question' | 'answer' | 'claims' | 'events'>
  & { question: string | null; answer: string | null; claims: (RClaim & { quote: string })[]; events: (REvent & { quote: string })[] }

/** One document, ready to be asked what it holds. */
export const documentOf = (text: string): Ground => groundOf(plainly(text), text)
/** Whether these are words of the document, three at least, and neither end cuts a word or a figure in two. */
export const isQuote = (doc: Ground, q: string): boolean => q.split(' ').length >= 3 && doc.holds(q)

/** The words that say each kind of relationship, and for those with two sides that differ, the words after which the
 *  first side is named last: "Lampworks, owned by Copperfield". */
const SAYS: Record<One<typeof RELATION_KINDS>, [says: RegExp, turned?: RegExp]> = {
  invests_in: [/\b(?:invest|stake|shares? in|back(?:s|ed|ing|er)|fund|rais|put .* into)/i, /\b(?:by|from)\b/i],
  supplies: [/\b(?:suppl|sell|sold|provid|deliver|ship|mak(?:es|ing)|made|build|built)/i, /\b(?:by|from)\b/i],
  buys_from: [/\b(?:buy|bought|purchas|order|paid|pay|rent|leas|customer|spen[dt])/i, /\bby\b/i],
  competes_with: [/\b(?:compet|rival|against|versus)/i],
  owns: [/\b(?:own(?:s|ed|er|ing)?\b|acqui|subsidiar|parent|majority|takeover|took over)/i, /\bby\b/i],
  regulates: [/\b(?:regulat|fin(?:es|ed|ing)\b|rule[sd]?\b|ban|approv|licen[sc]|investigat|order)/i, /\bby\b/i],
  sues: [/\b(?:su(?:e[sd]?|ing)\b|lawsuit|court|complaint|litigation)/i, /\bby\b/i],
  partners_with: [/\b(?:partner|together|alliance|jointly|joint venture|team|agreement|deal|work(?:s|ed|ing)? with)/i],
  finances: [/\b(?:financ|lend|lent|loan|borrow|fund|credit|debt|back(?:s|ed|ing|er))/i, /\b(?:by|from)\b/i],
  hires_from: [/\b(?:hir|poach|recruit|join|left)/i, /\bby\b/i],
  licenses_to: [/\blicen[sc]/i, /\b(?:by|from)\b/i],
}
/** Whether a quote says that one side stands in this relationship to the other, and not the other way round. */
function relates(quote: string, from: string, to: string, kind: One<typeof RELATION_KINDS>): boolean {
  const [says, turned] = SAYS[kind], low = quote.toLowerCase(), a = low.indexOf(from.toLowerCase()), b = low.indexOf(to.toLowerCase())
  if (a === b || !says.test(quote) || DENIAL.test(quote) || HEDGE.test(quote)) return false
  return !turned || (a < b) !== turned.test(quote.slice(Math.min(a, b), Math.max(a, b)))
}

/** What one answer says that the document shows. Everything else is left out and counted in `dropped`. */
function checkedPart(doc: Ground, raw: Obj, dropped: Dropped): Part {
  const off = (why: keyof Dropped): null => { dropped[why] = (dropped[why] ?? 0) + 1; return null }
  const own = (v: unknown): string | null => (typeof v === 'string' ? plainly(v) || null : null)
  /** The model's own words, held to the quote they rest on, or to the whole document. */
  const said = (v: unknown, on: Ground = doc, as: Parameters<typeof fault>[2] = on === doc ? 'document' : 'quote'): string | null => {
    const s = own(v), why = s && fault(s, on, as)
    return why ? off(why) : s
  }
  const quote = (v: unknown): string | null => { const s = own(v); return !s ? null : isQuote(doc, s) ? s : off('quotes') }
  /** A quote something rests on, so one that is missing is counted too. */
  const basis = (v: unknown): Ground | null => { const s = own(v); return s && isQuote(doc, s) ? groundOf(s) : off('quotes') }
  const name = (v: unknown, on: Ground = doc): string | null => { const s = own(v); return !s ? null : on.holds(s, true) ? s : off('names') }
  const link = (v: unknown): string | null => { const s = words(v); return !s ? null : doc.link(s) ?? off('links') }
  /** A whole date counts only when it is written out. */
  const date = (v: unknown, on: Ground = doc): string | null => { const s = words(v); return !s ? null : isDay(s) && on.dates.has(s) ? s : off('dates') }
  /** A period or an as-of day may be the edge of a month, a quarter or a year that the document names. */
  const period = (v: unknown): string | null => { const s = words(v); return !s ? null : isDay(s) && givesPeriod(doc, s) ? s : off('dates') }
  const each = <T>(v: unknown, read: (o: Obj) => T | null): T[] => list(v).flatMap(x => read(obj(x)) ?? [])
  const site = new Map<string, string>()

  const sources = each(raw.sources, (s): RSource | null => {
    const id = words(s.id), url = link(s.url)
    if (!id || !url || site.has(id)) return null
    site.set(id, url.toLowerCase().replace(/^https?:\/\/(?:www\.)?/, '').split(/[/?#:]/)[0])
    return { id, url, title: name(s.title), publisher: name(s.publisher), published: date(s.published), type: among(SOURCE_TYPES, s.type), accessed: null, quote: quote(s.quote) }
  })
  const cited = (v: unknown) => [...new Set(list(v).flatMap(s => words(s) ?? []))].filter(s => site.has(s))
  const source = (v: unknown): string | null => { const s = words(v); return s && site.has(s) ? s : off('links') }
  /** Every company the answer names, so that one's figure is never given to another. */
  const companies = [...list(raw.entities).flatMap(e => (obj(e).kind === 'company' ? own(obj(e).name) ?? [] : [])), ...list(raw.numbers).flatMap(n => own(obj(n).entity) ?? []), ...list(raw.relationships).flatMap(e => [own(obj(e).from) ?? [], own(obj(e).to) ?? []].flat())]
  const alike = (a: string, b: string) => { const [x, y] = [a.toLowerCase(), b.toLowerCase()]; return x.includes(y) || y.includes(x) }
  return {
    question: said(raw.question, doc, 'question'),
    // A sentence of the answer that the document does not bear out is left out of it.
    answer: (own(raw.answer) ?? '').split(/(?<=[^.\s]{2}[.!?]) (?=\p{Lu})/u).flatMap(s => said(s) ?? []).join(' ') || null,
    sectors: list(raw.sectors).flatMap(s => own(s) ?? []).filter(s => s.length <= 40),
    themes: [...new Set(list(raw.themes).flatMap(t => among(THEMES, t) ?? off('themes') ?? []))],
    sources,
    claims: each(raw.claims, c => {
      const on = basis(c.quote), text = on && said(c.text, on), kind = among(CLAIM_KINDS, c.kind), from = cited(c.sources)
      if (!on || !text) return null
      if (!kind) return off('format')
      // "Verified" is two sites that say it. One site is one source, and none is none, whatever the answer calls it. What
      // may be so, or is said to be so, is settled by no number of them.
      const sites = new Set(from.map(s => site.get(s))).size
      const status = c.status === 'disputed' ? 'disputed' : !sites || (kind === 'fact' && UNSURE.test(text)) ? 'unverified' : sites > 1 && c.status === 'verified' ? 'verified' : 'single_source'
      return { id: '', text, kind, status, sources: from, as_of: period(c.as_of), counter: said(c.counter), quote: on.text }
    }),
    numbers: each(raw.numbers, (n): RNumber | null => {
      const on = basis(n.quote), entity = on && name(n.entity, on), from = entity && source(n.source), unit = own(n.unit), metric = own(n.metric), how = among(BASES, n.basis)
      if (!on || !entity || !from) return null
      if (!unit || !metric || !how || typeof n.value !== 'number') return off('format')
      const money = measured(on, n.value, unit, own(n.currency))
      if (money === null) return off('figures')
      if (companies.some(c => !alike(c, entity) && on.holds(c, true) && !metric.toLowerCase().includes(c.toLowerCase()))) return off('names')
      // "Revenue fell 5%" is not revenue of 5%, nor growth of 5%, and a figure that is only expected was not observed.
      const turns = FALL.test(on.text) !== FALL.test(metric) || (/%|per ?cent/i.test(unit) && RISE.test(on.text) !== RISE.test(metric))
      if (turns || DENIAL.test(on.text) || (how === 'observed' && HEDGE.test(on.text))) return off('sense')
      if (!said(metric, on, 'measure')) return null
      return { id: '', entity, metric, value: n.value, unit, currency: money || null, period_start: period(n.period_start), period_end: period(n.period_end), basis: how, source: from, quote: on.text }
    }),
    entities: each(raw.entities, (e): REntity | null => { const n = name(e.name); return n ? { name: n, kind: among(ENTITY_KINDS, e.kind), role: said(e.role) } : null }),
    events: each(raw.events, e => {
      const on = basis(e.quote), day = on && date(e.date, on), what = on && day && said(e.what, on), from = what && source(e.source)
      return on && day && what && from ? { date: day, what, entities: list(e.entities).flatMap(x => name(x, on) ?? []), source: from, quote: on.text } : null
    }),
    relationships: each(raw.relationships, (e): RRelation | null => {
      const on = basis(e.quote), from = on && name(e.from, on), to = on && from && name(e.to, on), by = to && source(e.source), kind = among(RELATION_KINDS, e.kind)
      if (!on || !from || !to || !by) return null
      if (!kind) return off('format')
      return relates(on.text, from, to, kind) ? { from, to, kind, since: date(e.since, on), source: by, quote: on.text } : off('sense')
    }),
    whys: each(raw.whys, (w): RWhy | null => {
      const why = said(w.why, doc, 'question'), status = among(WHY_STATUS, w.status)
      const evidence = each(w.evidence, e => { const on = basis(e.quote), by = source(e.source); return on && by ? { source: by, quote: on.text } : null })
      if (!why || !status) return null
      if (!evidence.length && status !== 'open') return off('quotes')
      const answer = said(w.answer, evidence.length ? groundOf(evidence.map(e => e.quote).join(' | ')) : doc)
      return answer ? { n: 0, why, answer, status, evidence, counter: said(w.counter) } : null
    }),
    counter_evidence: each(raw.counter_evidence, (c): RCounter | null => {
      const on = basis(c.quote), text = on && said(c.text, on)
      return text ? { text, sources: cited(c.sources), strength: among(STRENGTHS, c.strength) } : null
    }),
    open_questions: list(raw.open_questions).flatMap(q => said(q, doc, 'question') ?? []),
    watch: each(raw.watch, (w): RWatch | null => {
      const signal = said(w.signal), by = date(w.check_by)
      return signal && by ? { signal, why: said(w.why), check_by: by, source_url: link(w.source_url) } : null
    }),
  }
}

/** The parts of one long document as one: a page is one source however many parts cite it, and nothing is said twice. */
function joined(parts: Part[]): Part {
  const ids = new Map<string, string>(), sources: RSource[] = []
  const renamed = parts.map(p => {
    const to = new Map<string, string>()
    for (const s of p.sources) {
      const key = s.url.replace(/\/+$/, '')
      if (!ids.has(key)) { ids.set(key, `s${ids.size + 1}`); sources.push({ ...s, id: ids.get(key)! }) }
      to.set(s.id, ids.get(key)!)
    }
    const id = (s: string) => to.get(s)!
    return {
      ...p,
      claims: p.claims.map(c => ({ ...c, sources: [...new Set(c.sources.map(id))] })), numbers: p.numbers.map(n => ({ ...n, source: id(n.source) })),
      events: p.events.map(e => ({ ...e, source: id(e.source) })), relationships: p.relationships.map(e => ({ ...e, source: id(e.source) })),
      whys: p.whys.map(w => ({ ...w, evidence: w.evidence.map(e => ({ ...e, source: id(e.source) })) })), counter_evidence: p.counter_evidence.map(c => ({ ...c, sources: [...new Set(c.sources.map(id))] })),
    }
  })
  const all = <T>(pick: (p: Part) => T[], key: (x: T) => string): T[] => {
    const seen = new Set<string>()
    return renamed.flatMap(pick).filter(x => { const k = key(x).toLowerCase(); return !seen.has(k) && seen.add(k) })
  }
  /** The three labels that most parts name, so a long document has no more of them than a short one. */
  const most = (pick: (p: Part) => string[]): string[] => {
    const named = new Map<string, number>()
    for (const label of parts.flatMap(p => [...new Set(pick(p))])) named.set(label, (named.get(label) ?? 0) + 1)
    return [...named].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([label]) => label)
  }
  // The first part that answers speaks for the document: a research document opens with its answer.
  const first = renamed.find(p => p.question && p.answer)
  return {
    question: first?.question ?? null, answer: first?.answer ?? null, sources,
    sectors: most(p => p.sectors), themes: most(p => p.themes),
    claims: all(p => p.claims, c => c.text).map((c, i) => ({ ...c, id: `c${i + 1}` })),
    numbers: all(p => p.numbers, n => [n.entity, n.metric, n.value, n.unit, n.period_end].join('|')).map((n, i) => ({ ...n, id: `n${i + 1}` })),
    entities: all(p => p.entities, e => e.name), events: all(p => p.events, e => `${e.date}|${e.what}`),
    relationships: all(p => p.relationships, e => `${e.from}|${e.to}|${e.kind}`),
    whys: all(p => p.whys, w => w.why).map((w, i) => ({ ...w, n: i + 1 })),
    counter_evidence: all(p => p.counter_evidence, c => c.text), open_questions: all(p => p.open_questions, q => q), watch: all(p => p.watch, w => w.signal),
  }
}

/** `quotes` is the quote each kept claim (c1), figure (n1), event (e1) and relationship (r1) rests on. The record itself
 *  has no place for a claim's or an event's. */
export type Accepted = { ok: true; record: ResearchRecord & { schema: typeof RECORD_SCHEMA }; quotes: Record<string, string>; dropped: Dropped } | { ok: false; why: string; dropped: Dropped }

/** One record from a model's answers about the parts of a text, or why there is none. What is known about the document
 *  (its id, its title, its date) is given here and never taken from an answer. */
export function fromAnswers(text: string, answers: unknown[], about: { id: string; title: string; researched_at: string }): Accepted {
  const dropped: Dropped = {}, doc = documentOf(text)
  const said = joined(answers.map(a => checkedPart(doc, obj(a), dropped)))
  const no = (why: string): Accepted => ({ ok: false, why, dropped })
  if (!said.sources.length) return no('no_source_left')
  if (!said.claims.length) return no('no_claim_left')
  if (!said.question || !said.answer) return no('no_answer_left')
  const read = checkRecord({ schema: RECORD_SCHEMA, ...about, week: null, day: null, series: null, idea_id: null, bucket: null, links_to: [], ...said })
  if (read.status !== 'ok') return no('the_reader_refuses_it')
  if (read.aside.length) dropped.format = (dropped.format ?? 0) + read.aside.length
  const record = { schema: RECORD_SCHEMA, ...read.record } as const
  const numbered = (letter: string, of: { quote: string | null }[]) => of.map((x, i) => [`${letter}${i + 1}`, x.quote ?? ''])
  const quotes = Object.fromEntries([...numbered('c', said.claims), ...numbered('n', said.numbers), ...numbered('e', said.events), ...numbered('r', said.relationships)])
  // The last look is the reader's own, at the document as it will be served.
  return readRecord(text + blockOf(record)).status === 'ok' ? { ok: true, record, quotes, dropped } : no('the_reader_refuses_it')
}
