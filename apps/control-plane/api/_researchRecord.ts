// The research-record/1 block: the Observatory reader's own rules, and the checks that hold a model's answer to the
// document it read. Pure: nothing here calls a model or reads a store.
//
// A record goes into an evidence store that never forgets, so a model's answer is never trusted. fromAnswers keeps only
// what the document itself shows: a quote is in it word for word, a figure is in its quote, a web address, a name and a
// whole date are in the document, a theme is on the list. What is not there is left out and counted. A record with no
// source or no claim left is refused.
//
// checkRecord and readRecord are a port of ai-observatory src/research/record.ts, which reads the block. The two must
// agree, or a record passes here and is set aside there: tests/control-plane/research-records.test.ts runs the same
// examples as that repository's own test.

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

export function isDay(v: unknown): v is string {
  return typeof v === 'string' && /^\d{4}-\d\d-\d\d$/.test(v) && Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v
}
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

const flat = (s: string) => s.replace(/\s+/g, ' ').trim()
/** Words alone: no bold, no code marks, straight quotation marks, plain dashes and single spaces. A quote is compared on
 *  its words, because a model copies "**$4.1 billion**" as "$4.1 billion" and writes its own kind of dash. */
const plainly = (s: string) => flat(s.replace(/[*`\u0000-\u0008\u200b-\u200d\ufeff]/g, '').replace(/[\u2018\u2019\u201a\u2032]/g, "'").replace(/[\u201c\u201d\u201e\u2033]/g, '"').replace(/[\u2010-\u2015\u2212]/g, '-'))
const LETTER = /[\p{L}\p{N}]/u
const SCALE: Record<string, number> = { thousand: 1e3, k: 1e3, million: 1e6, mn: 1e6, m: 1e6, billion: 1e9, bn: 1e9, b: 1e9, trillion: 1e12, tn: 1e12 }
const FIGURE = /(\d[\d,]*(?:\.\d+)?)(?:[\s-]*(thousand|million|billion|trillion|bn|mn|tn|m|b|k)(?![\p{L}\p{N}]))?/giu
/** What may not follow a quote that ends in a figure: more of the figure, or its scale. */
const FIGURE_GOES_ON = /^(?:[.,]?\d|[\s-]*(?:thousand|million|billion|trillion|bn|mn|tn|m|b|k)(?![\p{L}\p{N}])|\s*(?:%|per ?cent))/iu
const ADDRESS_GOES_ON = /^(?:\/?[\w%&=#?~+@-]|\/\/|[.,:;!*'()]+[\w%/])/
const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const MONTH = '(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\.?'

const times = (a: number, b: number) => Number((a * b).toPrecision(15))
const inFull = (m: RegExpMatchArray) => times(Number(m[1].replace(/,/g, '')), SCALE[(m[2] ?? '').toLowerCase()] ?? 1)
/** Every figure in full: "$4.1 billion" is 4,100,000,000 and never 4.1. */
const figuresIn = (text: string): number[] => [...text.matchAll(FIGURE)].map(inFull)
/** What a unit multiplies its figure by: "usd billion" by a billion. A scale after "per" belongs to the unit. */
const scaleOf = (unit: string): number => unit.toLowerCase().split(/\bper\b|\//)[0].split(/[^a-z]+/).reduce((n, w) => (w.length > 1 ? n * (SCALE[w.replace(/s$/, '')] ?? 1) : n), 1)

const PERCENT = /^\s*(?:%|per ?cent)/i
/** How a quote shows each currency. Any other code must be in the quote itself. */
const MONEY: Record<string, RegExp> = { USD: /\busd\b|(?<![a-z])(?:us)?\$|dollar/i, EUR: /€|\beur|\beuros?\b/i, GBP: /£|\bgbp\b|\bpounds?\b|sterling/i, JPY: /¥|\bjpy\b|\byen\b/i, CNY: /¥|\bcny\b|\brmb\b|yuan|renminbi/i, INR: /₹|\binr\b|rupee/i }
/** Whether a quote holds this figure: the value in the unit's scale, a percentage as one, and money in its currency. */
function quoted(quote: string, value: number, unit: string, currency: string | null): boolean {
  const full = times(value, scaleOf(unit)), percent = /%|per ?cent/i.test(unit)
  const money = [currency ?? '', ...unit.split(/[^A-Za-z]+/)].map(w => w.toUpperCase()).filter((w, i) => w && (i === 0 || MONEY[w]))
  return [...quote.matchAll(FIGURE)].some(m => inFull(m) === full && PERCENT.test(quote.slice(m.index + m[0].length)) === percent)
    && money.every(code => (MONEY[code] ?? new RegExp(`\\b${code.replace(/[^A-Z]/g, '')}\\b`, 'i')).test(quote))
}

/** Every whole date a text writes out: 2026-10-20, 20 October 2026 or October 20, 2026. */
function daysIn(text: string): Set<string> {
  const out = new Set<string>()
  const add = (y: string, m: number, d: string) => { const day = `${y}-${String(m).padStart(2, '0')}-${d.padStart(2, '0')}`; if (isDay(day)) out.add(day) }
  const month = (m: string) => MONTHS.indexOf(m.toLowerCase()) + 1
  for (const m of text.matchAll(/(?<!\d)((?:19|20)\d\d)[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)/g)) add(m[1], Number(m[2]), m[3])
  for (const m of text.matchAll(new RegExp(`(?<!\\d)(\\d{1,2})(?:st|nd|rd|th)?(?: of)? ${MONTH},? ((?:19|20)\\d\\d)(?!\\d)`, 'gi'))) add(m[3], month(m[2]), m[1])
  for (const m of text.matchAll(new RegExp(`\\b${MONTH} (\\d{1,2})(?:st|nd|rd|th)?,? ((?:19|20)\\d\\d)(?!\\d)`, 'gi'))) add(m[3], month(m[1]), m[2])
  return out
}

/** Whether the text has these words whole, never the middle of a longer word or figure. */
function holds(text: string, phrase: string): boolean {
  if (!phrase) return false
  const first = LETTER.test(phrase[0]), last = LETTER.test(phrase[phrase.length - 1])
  for (let at = text.indexOf(phrase); at >= 0; at = text.indexOf(phrase, at + 1)) {
    const before = text.slice(Math.max(0, at - 2), at), after = text.slice(at + phrase.length, at + phrase.length + 12)
    const cutBefore = first && (LETTER.test(before.slice(-1)) || (/^\d/.test(phrase) && /\d[.,]$/.test(before)))
    const cutAfter = last && (LETTER.test(after[0] ?? '') || (/\d$/.test(phrase) && FIGURE_GOES_ON.test(after)))
    if (!cutBefore && !cutAfter) return true
  }
  return false
}

/** Why something was left out, and how many times. Counts only: never a word of the document. */
export type Dropped = Partial<Record<'quotes' | 'figures' | 'links' | 'dates' | 'themes' | 'names' | 'format' | 'parts', number>>
type Part = Omit<ResearchRecord, 'id' | 'title' | 'week' | 'day' | 'series' | 'idea_id' | 'researched_at' | 'bucket' | 'links_to' | 'question' | 'answer'> & { question: string | null; answer: string | null }

/** One document, ready to be asked what it holds. */
export function documentOf(text: string) {
  const plain = plainly(text), whole = flat(text), lower = plain.toLowerCase(), figures = new Set(figuresIn(plain)), days = daysIn(plain)
  return {
    quote: (q: string) => q.split(' ').length >= 3 && holds(plain, q),
    name: (n: string) => holds(lower, n.toLowerCase()),
    figures: (said: string) => figuresIn(said).every(f => figures.has(f)),
    day: (d: string) => days.has(d),
    year: (d: string) => figures.has(Number(d.slice(0, 4))),
    link: (url: string) => {
      if (!/^https?:\/\/\S+$/i.test(url) || url.length > 2048) return false
      const bare = url.replace(/\/+$/, '')
      for (let at = whole.indexOf(bare); at >= 0; at = whole.indexOf(bare, at + 1)) if (!ADDRESS_GOES_ON.test(whole.slice(at + bare.length, at + bare.length + 8))) return true
      return false
    },
  }
}
type Document = ReturnType<typeof documentOf>

/** What one answer says that the document shows. Everything else is left out and counted in `dropped`. */
function checkedPart(doc: Document, raw: Obj, dropped: Dropped): Part {
  const off = (why: keyof Dropped): null => { dropped[why] = (dropped[why] ?? 0) + 1; return null }
  const own = (v: unknown): string | null => (typeof v === 'string' ? plainly(v) || null : null)
  /** The model's own words: kept when every figure in them is in the document. */
  const said = (v: unknown): string | null => { const s = own(v); return !s ? null : doc.figures(s) ? s : off('figures') }
  const quote = (v: unknown): string | null => { const s = own(v); return !s ? null : doc.quote(s) ? s : off('quotes') }
  const name = (v: unknown): string | null => { const s = own(v); return !s ? null : doc.name(s) ? s : off('names') }
  const link = (v: unknown): string | null => { const s = words(v); return !s ? null : doc.link(s) ? s : off('links') }
  /** A whole date counts only when the document writes it out. A period or an as-of day may be worked out from "the third
   *  quarter of 2026", so there the year must be in the document. */
  const date = (v: unknown, written = true): string | null => { const s = words(v); return !s ? null : isDay(s) && (written ? doc.day(s) : doc.year(s)) ? s : off('dates') }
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
  return {
    question: said(raw.question),
    // A sentence of the answer with a figure the document does not have is left out of it.
    answer: (own(raw.answer) ?? '').split(/(?<=[^.\s]{2}[.!?]) (?=\p{Lu})/u).flatMap(s => said(s) ?? []).join(' ') || null,
    sectors: list(raw.sectors).flatMap(s => own(s) ?? []).filter(s => s.length <= 40),
    themes: [...new Set(list(raw.themes).flatMap(t => among(THEMES, t) ?? off('themes') ?? []))],
    sources,
    claims: each(raw.claims, (c): RClaim | null => {
      const text = said(c.text), kind = among(CLAIM_KINDS, c.kind), from = cited(c.sources)
      if (!text || !quote(c.quote)) return null
      if (!kind) return off('format')
      // "Verified" is two sites that say it. One site is one source, and none is none, whatever the answer calls it.
      const sites = new Set(from.map(s => site.get(s))).size
      const status = c.status === 'disputed' ? 'disputed' : sites > 1 && c.status === 'verified' ? 'verified' : sites ? 'single_source' : 'unverified'
      return { id: '', text, kind, status, sources: from, as_of: date(c.as_of, false), counter: said(c.counter) }
    }),
    numbers: each(raw.numbers, (n): RNumber | null => {
      const q = quote(n.quote), entity = name(n.entity), from = source(n.source), unit = own(n.unit), metric = said(n.metric), currency = own(n.currency), basis = among(BASES, n.basis)
      if (!q || !entity || !from) return null
      if (!unit || !metric || !basis || typeof n.value !== 'number') return off('format')
      if (!quoted(q, n.value, unit, currency)) return off('figures')
      return { id: '', entity, metric, value: n.value, unit, currency, period_start: date(n.period_start, false), period_end: date(n.period_end, false), basis, source: from, quote: q }
    }),
    entities: each(raw.entities, (e): REntity | null => { const n = name(e.name); return n ? { name: n, kind: among(ENTITY_KINDS, e.kind), role: said(e.role) } : null }),
    events: each(raw.events, (e): REvent | null => {
      const day = date(e.date), what = said(e.what), from = source(e.source)
      return day && what && from ? { date: day, what, entities: list(e.entities).flatMap(x => name(x) ?? []), source: from } : null
    }),
    relationships: each(raw.relationships, (e): RRelation | null => {
      const from = name(e.from), to = name(e.to), kind = among(RELATION_KINDS, e.kind), by = source(e.source), q = quote(e.quote)
      return from && to && by && q ? (kind ? { from, to, kind, since: date(e.since), source: by, quote: q } : off('format')) : null
    }),
    whys: each(raw.whys, (w): RWhy | null => {
      const why = said(w.why), answer = said(w.answer), status = among(WHY_STATUS, w.status)
      const evidence = each(w.evidence, e => { const q = quote(e.quote), by = source(e.source); return q && by ? { source: by, quote: q } : null })
      return why && answer && status && (evidence.length || status === 'open') ? { n: 0, why, answer, status, evidence, counter: said(w.counter) } : null
    }),
    counter_evidence: each(raw.counter_evidence, (c): RCounter | null => { const text = said(c.text); return text ? { text, sources: cited(c.sources), strength: among(STRENGTHS, c.strength) } : null }),
    open_questions: list(raw.open_questions).flatMap(q => said(q) ?? []),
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

export type Accepted = { ok: true; record: ResearchRecord & { schema: typeof RECORD_SCHEMA }; dropped: Dropped } | { ok: false; why: string; dropped: Dropped }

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
  // The last look is the reader's own, at the document as it will be served.
  return readRecord(text + blockOf(record)).status === 'ok' ? { ok: true, record, dropped } : no('the_reader_refuses_it')
}
