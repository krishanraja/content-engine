// What a sentence says and what the words it rests on say, side by side: figures, money, dates, names and addresses.
// Pure. api/_researchRecord.ts holds a model's answer to its document with it.
//
// One rule runs through it: words that can be read two ways prove nothing. A line left out costs little, and a false one
// stays in the evidence for good.

const ESCAPE = /\\(?=[\p{P}\p{S}])/gu
const flat = (s: string) => s.replace(/\s+/g, ' ').trim()
/** Words alone: no bold, no code marks, no escapes, straight quotation marks, plain dashes and single spaces. Words are
 *  compared this way, because a model copies "**$4.1 billion**" as "$4.1 billion" and writes its own kind of dash. */
export const plainly = (s: string) => flat(s.replace(ESCAPE, '').replace(/[*`\u0000-\u0008\u200b-\u200d\ufeff]/g, '').replace(/[\u2018\u2019\u201a\u2032]/g, "'").replace(/[\u201c\u201d\u201e\u2033]/g, '"').replace(/[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]/g, '-'))

export function isDay(v: unknown): v is string {
  return typeof v === 'string' && /^\d{4}-\d\d-\d\d$/.test(v) && Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v
}

// ── Figures ─────────────────────────────────────────────────────────────────────────────────────────────────────────

const SCALE: Record<string, number> = { thousand: 1e3, k: 1e3, million: 1e6, mn: 1e6, m: 1e6, billion: 1e9, bn: 1e9, b: 1e9, trillion: 1e12, tn: 1e12, t: 1e12 }
const CODES = new Set('USD EUR GBP JPY CNY INR AUD CAD CHF SEK NOK DKK NZD SGD HKD KRW TWD BRL ZAR ILS AED SAR PLN MXN'.split(' '))
const CURRENCIES: [RegExp, string][] = [
  [/^(?:usd?)?\$$|^(?:(?:us|u\.s\.|american) )?dollars?$/i, 'USD'], [/^€$|^euros?$/i, 'EUR'], [/^£$|^(?:british )?pounds?$/i, 'GBP'],
  [/^(?:japanese )?yen$/i, 'JPY'], [/^(?:chinese )?(?:yuan|renminbi)$|^rmb$/i, 'CNY'], [/^₹$|^(?:indian )?rupees?$/i, 'INR'],
]
const MONEY_WORD = '(?:[Dd]ollars?|[Ee]uros?|[Pp]ounds?|[Yy]en|[Yy]uan|[Rr]enminbi|[Rr]upees?)'
/** The code of a currency, or the words themselves for one that is not known or is not clear: ¥ is yen or yuan, and "9
 *  million Australian dollars" is not in dollars. */
const codeOf = (said: string): string => CURRENCIES.find(([as]) => as.test(said))?.[1] ?? (CODES.has(said.toUpperCase()) ? said.toUpperCase() : said.toLowerCase())

const SCALED = /^(?:[ -]?(thousand|million|billion|trillion|bn|mn|tn)s?|([kmbt]))(?![\p{L}\p{N}])/iu
const PERCENT = /^ ?(?:%|per ?cent(?!\p{L}))/iu
const POINTS = /^(?:[ -]?percentage[ -]points?| ?pp)(?!\p{L})/iu
const MONEY_BEFORE = /(?:(?<![\p{L}\p{N}])([A-Z]{3}) ?|((?:(?<![\p{L}\p{N}])[A-Z]{1,3})?\p{Sc}) ?)$/u
const MONEY_AFTER = new RegExp(`^[ -]?(?:((?:[\\p{L}.]+ |\\p{Lu}\\p{L}+ \\p{Lu}\\p{L}+ )?${MONEY_WORD})|([A-Z]{3})|(\\p{Sc}))(?![\\p{L}\\p{N}])`, 'u')
/** A date in figures is one thing and not three, and neither is "12 000" two. */
const DIGITS = /(?:19|20)\d\d([-/.])\d{1,2}\1\d{1,2}(?!\d)|(?<![\d.,])\d{1,3}(?: \d{3})+(?!\d)|\d+(?:[.,]\d+)*/g
const NUMBER = /^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$/

/** A figure where it stands: from its sign or currency to its scale, percent sign or currency. Two figures are the same
 *  when their keys are: the value in full with its sign, and what it is counted in. */
interface Figure { from: number; to: number; key: string; unit: string; scaled: boolean; dash: boolean }
const times = (a: number, b: number) => Number((a * b).toPrecision(15))
const keyOf = (value: number, unit: string) => `${value} ${unit}`

function figuresIn(text: string): Figure[] {
  const out = [...text.matchAll(DIGITS)].map((m): Figure => {
    let from = m.index, to = from + m[0].length, unit = '', negative = false
    const after = (re: RegExp) => { const f = re.exec(text.slice(to, to + 48)); if (f) to += f[0].length; return f }
    const before = (re: RegExp) => { const f = re.exec(text.slice(Math.max(0, from - 16), from)); if (f) from -= f[0].length; return f }
    /** A minus follows a space, a bracket or a currency sign. After a letter or a figure it is a dash: GPT-5, 5-10%. */
    const minus = () => { if (before(/(?<![\p{L}\p{N}%).-])-$|(?<!\p{L})(?:minus|negative) $/iu)) negative = true }
    if (m[1]) return { from, to, key: m[0], unit: 'date', scaled: false, dash: false }
    const scale = after(SCALED), by = scale ? SCALE[(scale[1] ?? scale[2]).toLowerCase()] : 1
    if (after(POINTS)) unit = 'points'
    else if (after(PERCENT)) unit = '%'
    minus()
    const lead = before(MONEY_BEFORE), code = lead?.[1]
    if (code && !CODES.has(code)) from += lead[0].length
    else if (lead) { unit = codeOf(code ?? lead[2]); minus() }
    if (!unit || unit === 'USD') {
      const at = to, tail = after(MONEY_AFTER)
      if (tail?.[2] && !CODES.has(tail[2])) to = at
      // "300 pounds" alone may be a weight.
      else if (tail) unit = /^pounds?$/i.test(tail[1] ?? '') ? 'pounds' : codeOf(tail[1] ?? tail[2] ?? tail[3])
    }
    const dash = text[from - 1] === '-'
    if (dash) from--
    const size = NUMBER.test(m[0]) ? times(Number(m[0].replace(/,/g, '')), by) : NaN
    let key = Number.isNaN(size) ? `${m[0]} ${by} ${unit}` : keyOf(negative ? -size : size, unit)
    // The 3 of Q3 and the 100 of A100 belong to a name, and count nothing.
    const name = /\p{L}$/u.exec(text.slice(Math.max(0, from - 2), from))
    if (name) key = `${name[0]}${key}`
    // Alone in brackets an amount may be a loss, as accounts write one, or an aside. A year is a year.
    if (!negative && text[from - 1] === '(' && text[to] === ')' && !(!unit && by === 1 && size >= 1900 && size <= 2100)) { key = `(${key}`; from--; to++ }
    return { from, to, key, unit, scaled: by > 1, dash }
  })
  // The two ends of a range, "5-10%" or "$5 to $10 million", are neither of them a figure on their own.
  for (const [i, b] of out.entries()) {
    const a = out[i - 1]
    if (!a || a.unit === 'date' || b.unit === 'date') continue
    const join = b.dash && a.to === b.from ? '-' : /^ ?(-|to|through|and|or) ?$/.exec(text.slice(a.to, b.from))?.[1]
    if (!join) continue
    const range = join === '-' ? !a.unit || a.unit === b.unit : !a.unit ? !['and', 'or'].includes(join) || !!b.unit || b.scaled : a.unit === b.unit && !a.scaled && b.scaled
    if (!range) continue
    a.to = b.from
    a.key += '..'
    b.key = `..${b.key}`
  }
  return out
}

/** What a unit multiplies its figure by: "usd billion" by a billion. A scale after "per" belongs to the unit. */
const headOf = (unit: string): string => unit.split(/\bper\b|\//i)[0]
const scaleOf = (unit: string): number => headOf(unit).toLowerCase().split(/[^a-z]+/).reduce((n, w) => (w.length > 1 ? n * (SCALE[w.replace(/s$/, '')] ?? 1) : n), 1)
/** The currency a unit names, or null: "billion euros", "€ billion" and "eur billion" are all EUR. */
function moneyIn(unit: string): string | null {
  const head = flat(headOf(unit).replace(/\b(?:thousand|million|billion|trillion|bn|mn|tn)s?\b/gi, ' '))
  const m = new RegExp(`(?:\\p{L}[\\p{L}.]* )*${MONEY_WORD}(?!\\p{L})|[A-Za-z]{0,3}\\p{Sc}`, 'u').exec(head)
  return m ? codeOf(m[0]) : head.split(/[^A-Za-z]+/).map(w => w.toUpperCase()).find(w => CODES.has(w)) ?? null
}

/** The currency of a figure these words hold just as it is given ('' for one that is not money), or null when they do
 *  not: another value, sign, scale or currency, or a percent sign on one side only. What a unit counts besides ("halls",
 *  "a month") must come after the figure, before the next one: "300 people in 42 towns" is not 300 towns. */
export function measured(on: Ground, value: number, unit: string, currency: string | null): string | null {
  const share = /percentage[ -]points?|\bpp\b/i.test(unit) ? 'points' : /%|per ?cent/i.test(unit) ? '%' : ''
  const named = moneyIn(unit), given = currency ? moneyIn(currency) ?? currency : null, money = named ?? given ?? ''
  if ((named && given && named !== given) || (share && money) || (money && !CODES.has(money))) return null
  const full = times(value, scaleOf(unit)), as = share || money
  const after = on.figures.get(keyOf(full, as)) ?? (full < 0 && /\b(?:loss|losses|deficit)\b/i.test(on.text) ? on.figures.get(`(${keyOf(-full, as)}`) : undefined)
  if (after === undefined) return null
  const near = new Set(wordsIn(after).map(stem))
  return wordsIn(unit.toLowerCase()).every(w => LITTLE.has(w) || AMOUNT.test(w) || CODES.has(w.toUpperCase()) || near.has(stem(w))) ? money : null
}

// ── Dates ───────────────────────────────────────────────────────────────────────────────────────────────────────────

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const MONTH = '(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?!\\p{L})\\.?'
const MONTH_NAME = new RegExp(`^${MONTH}$`, 'iu')
const YEAR = '((?:19|20)\\d\\d)(?!\\d)'
const IN_FIGURES = /(?<!\d)((?:19|20)\d\d)[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)/g
const DAY_FIRST = new RegExp(`(?<!\\d)(\\d{1,2})(?:st|nd|rd|th)?(?: of)? ${MONTH},? ${YEAR}`, 'giu')
const MONTH_FIRST = new RegExp(`(?<!\\p{L})${MONTH} (\\d{1,2})(?:st|nd|rd|th)?,? ${YEAR}`, 'giu')
const MONTH_ALONE = new RegExp(`(?<!\\p{L})${MONTH},?(?: of)? ${YEAR}`, 'giu')

/** Every whole date a text writes out (2026-10-20, 20 October 2026 or October 20, 2026), and every month of a year. */
function datesIn(text: string): Set<string> {
  const out = new Set<string>(), two = (n: string | number) => String(n).padStart(2, '0'), month = (m: string) => MONTHS.indexOf(m.slice(0, 3).toLowerCase()) + 1
  const add = (y: string, m: number, d: string) => { const day = `${y}-${two(m)}-${two(d)}`; if (isDay(day)) out.add(day).add(day.slice(0, 7)) }
  for (const m of text.matchAll(IN_FIGURES)) add(m[1], Number(m[2]), m[3])
  for (const m of text.matchAll(DAY_FIRST)) add(m[3], month(m[2]), m[1])
  for (const m of text.matchAll(MONTH_FIRST)) add(m[3], month(m[1]), m[2])
  for (const m of text.matchAll(MONTH_ALONE)) out.add(`${m[2]}-${two(month(m[1]))}`)
  return out
}
const QUARTER_EDGE = /-(?:01-01|03-31|04-01|06-30|07-01|09-30|10-01|12-31)$/
/** Whether a text gives this day as a date or as an edge of a period: written out, or the first or last day of a month it
 *  names with its year, or of a quarter of a year it names. */
export function givesPeriod(on: Ground, day: string): boolean {
  if (on.dates.has(day)) return true
  const edge = day.endsWith('-01') || new Date(Date.parse(day) + 86_400_000).getUTCDate() === 1
  return edge && (on.dates.has(day.slice(0, 7)) || (QUARTER_EDGE.test(day) && on.years.has(day.slice(0, 4))))
}

// ── Web addresses ───────────────────────────────────────────────────────────────────────────────────────────────────

const bare = (url: string) => url.replace(/\/+$/, '')
/** The web addresses a text gives, whole, by the address without its last slash. The full stop or bracket of the sentence
 *  around one is not part of it, and one the text itself cuts short with dots is left out. */
function addressesIn(text: string): Map<string, string> {
  const out = new Map<string, string>()
  for (const [said] of text.replace(ESCAPE, '').matchAll(/https?:\/\/[^\s<>"`|\\^{}\u2018-\u201f\u00ab\u00bb\u3000-\u303f\uff00-\uffef]+/gi)) {
    const open = { ')': 0, ']': 0 }
    let end = 0
    for (; end < said.length; end++) {
      const c = said[end]
      if (c === '(') open[')']++
      else if (c === '[') open[']']++
      else if ((c === ')' || c === ']') && --open[c] < 0) break
    }
    const url = said.slice(0, end)
    if (!/(?:\.\.|\u2026)$/.test(url) && url.length <= 2048) { const whole = url.replace(/[.,;:!?'*]+$/, ''); if (/^https?:\/\/[^/]*\p{L}/iu.test(whole)) out.set(bare(whole), whole) }
  }
  return out
}

// ── Names and words ─────────────────────────────────────────────────────────────────────────────────────────────────

/** Words that say nothing of their own. */
const LITTLE = new Set(`a an the and or but nor so yet if then than that this these those there here it its he she his her hers they their them we our us you your i me my
  who whom whose which what when where why how is are was were be been being am has have had do does did can could will would shall should must to of in on at by for from
  with into onto over under about above below between among through during before after since until while because as also only just both each every all any some many most much
  more less few other another such same own very one ones per via up down out off again still already now according within across against toward towards too`.split(/\s+/))
const AMOUNT = new RegExp(`^(?:zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|trillions?|bn|mn|tn|dozens?|half|halves|percent|percentage|cent|points?|pp|${MONEY_WORD})$`, 'i')
const COUNT = 'zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|trillions?|dozens?|half|halves|thirds|quarters|fifths|tenths|twice|doubl(?:e|ed|es|ing)|tripl(?:e|ed|es|ing)|(?:one|a) (?:third|quarter|fifth|tenth)(?= of)'
/** Figures written in words, each with what it counts in: "ninety nine billion dollars", "two thirds". */
const IN_WORDS = new RegExp(`\\b(?:(?:one|${COUNT}) (?:and |a )?)*(?:${COUNT})(?: (?:per ?cent|percentage points?|dollars?|euros?|pounds?|yen|yuan|rupees?))?\\b`, 'g')
const spoken = (s: string) => ` ${s.toLowerCase().replace(/[^\p{L}\p{N}#]+/gu, ' ').trim()} `

export const RISE = /\b(?:rose|ris(?:e|es|en|ing)|grew|grow\w*|increas\w*|gain\w*|jump\w*|climb\w*|surg\w*|soar\w*|higher|expan\w*)\b|(?<![-\w])up(?![-\w])/i
export const FALL = /\b(?:f[ae]ll(?:s|en|ing)?|down|declin\w*|drop\w*|decreas\w*|los(?:s|ses|t|e|es|ing)|lower\w*|shr[aiu]nk\w*|cut(?:s|ting)?|reduc\w*|slump\w*|plung\w*|slid\w*|deficits?)\b/i
export const DENIAL = /\b(?:not|no|never|none|nobody|nothing|neither|nor|without|cannot|den(?:y|ies|ied|ying)|yet to|refus\w*|fail(?:s|ed)? to)\b|n't\b/i
/** Not known to be so. "May" with a capital is a month. */
export const UNSURE = /\b(?:may|[Mm]ight|[Cc]ould|[Ww]ould|[Ii]f|[Pp]ropos(?:es|ed|al)|[Rr]eportedly|[Rr]umou?red|[Aa]lleged(?:ly)?|[Ii]n talks|[Cc]onsider(?:s|ing)|[Hh]op(?:es|ing) to|[Ll]ikely|[Pp]ossibl[ey]|[Pp]erhaps)\b/
/** Not known, or not done yet: a sentence that leaves this out tells a plan or a rumour as a fact. */
export const HEDGE = new RegExp(`${UNSURE.source}|\\b(?:[Ww]ill|[Ee]xpect(?:s|ed|ing)?|[Pp]lan(?:s|ned|ning)? to|[Ff]orecast(?:s|ed)?|[Pp]rojected|[Tt]argets?|[Aa]im(?:s|ed|ing)? to|[Ii]ntend(?:s|ed)? to|[Ss]et to)\\b`)
const TURNS = [RISE, FALL, DENIAL, UNSURE, HEDGE]

const wordsIn = (s: string) => s.match(/\p{L}+/gu) ?? []
const stem = (w: string) => w.replace(/(?<=\p{L}{3})(?:ing|ed|es|e|s)$/u, '').replace(/(.)\1$/u, '$1').replace(/y$/, 'i')

/** In small letters and just as long: one capital, the dotted I, would otherwise become two characters. */
const small = (s: string) => s.replace(/\u0130/g, 'i').toLowerCase()

/** The words something rests on: one quote, or the whole document. */
export interface Ground {
  text: string; dates: Set<string>; years: Set<string>; stems: Set<string>; lower: Set<string>; spoken: string
  /** Each figure by its key, with the words that come after it. */
  figures: Map<string, string>
  /** Each word as it is written, and where it first stands. */
  written: Map<string, number>
  /** Whether the text has these words whole, never the middle of a longer word or a part of a figure. */
  holds(phrase: string, anyCase?: boolean): boolean
  link(url: string): string | null
}
/** Takes words already made plain; `raw` is the text they came from, for its addresses. */
export function groundOf(text: string, raw = text): Ground {
  const figures = figuresIn(text), low = small(text), links = addressesIn(raw), LETTER = /[\p{L}\p{N}]/u
  const written = new Map([...text.matchAll(/[\p{L}\p{N}]+/gu)].reverse().map(m => [m[0], m.index]))
  const keys = new Map<string, string>()
  for (const [i, f] of figures.entries()) keys.set(f.key, `${keys.get(f.key) ?? ''} ${low.slice(f.to, Math.min(f.to + 60, figures[i + 1]?.from ?? low.length))}`)
  return {
    text, figures: keys, dates: datesIn(text), years: new Set([...text.matchAll(/(?<![\d.,]|\p{Sc})(?:19|20)\d\d(?!\d|[.,]\d|%)/gu)].map(m => m[0])),
    written, lower: new Set([...written.keys()].map(w => w.toLowerCase())), stems: new Set(wordsIn(low).map(stem)), spoken: spoken(text),
    holds(phrase, anyCase = false) {
      const where = anyCase ? low : text, said = anyCase ? small(phrase) : phrase
      if (!said) return false
      for (let at = where.indexOf(said); at >= 0; at = where.indexOf(said, at + 1)) {
        const end = at + said.length
        if (LETTER.test(said[0]) && LETTER.test(where[at - 1] ?? '')) continue
        if (LETTER.test(said[said.length - 1]) && LETTER.test(where[end] ?? '')) continue
        if (!figures.some(f => (f.from < at && f.to > at) || (f.from < end && f.to > end))) return true
      }
      return false
    },
    link: url => links.get(bare(url)) ?? null,
  }
}

export type Fault = 'figures' | 'dates' | 'names' | 'sense'
/** Why a sentence does not rest on these words, or null when it does.
 *
 *  Every figure, date and name in it must be there as it is written, in digits or in words, and of its other words more
 *  than half. Next to a whole document one of them may always be the sentence's own. Next to a quote it may not turn the
 *  words round either: names in another order, a rise that is a fall, a denial or a plan told as done. A question is held
 *  to its figures, dates and names alone. */
export function fault(said: string, on: Ground, as: 'quote' | 'document' | 'question' | 'measure'): Fault | null {
  const figures = figuresIn(said)
  if (figures.some(f => !on.figures.has(f.key))) return 'figures'
  const words = figures.reduceRight((s, f) => `${s.slice(0, f.from)} # ${s.slice(f.to)}`, said)
  if ([...spoken(words).matchAll(IN_WORDS)].some(m => !on.spoken.includes(` ${m[0]} `))) return 'figures'
  if ([...datesIn(said)].some(d => !on.dates.has(d))) return 'dates'
  const names = new Set<string>()
  let own = 0, shared = 0
  for (const m of said.matchAll(/[\p{L}\p{N}]+/gu)) {
    const w = m[0], low = w.toLowerCase(), little = LITTLE.has(low) && /^\p{Lu}?\p{Ll}*$/u.test(w)
    if (/\p{Lu}/u.test(w) && !little) {
      // The first word of a sentence has a capital whatever it is.
      const opens = /(?:^|[.!?]["')\]]* )["'(]*$/.test(said.slice(0, m.index))
      if (!(opens ? on.lower.has(low) || on.stems.has(stem(low)) : on.written.has(w))) return 'names'
      if (!on.written.has(low) && !MONTH_NAME.test(w)) names.add(w)
      if (!opens || !on.written.has(low)) continue
    }
    if (little || low.length < 3 || /\p{N}/u.test(w) || AMOUNT.test(w) || TURNS.some(t => t.test(w)) || said.startsWith("'t", m.index + w.length)) continue
    own++
    if (on.stems.has(stem(low))) shared++
  }
  if (as === 'question') return null
  if (as === 'quote') {
    const [rise, fall, denial, unsure, hedge] = TURNS.map(t => ({ said: said.split(t).length - 1, on: on.text.split(t).length - 1 })), places = [...names].map(w => on.written.get(w) ?? -1)
    if (places.some((at, i) => at >= 0 && at < Math.max(...places.slice(0, i), -1))) return 'sense'
    if ((rise.said && !rise.on) || (fall.said && !fall.on) || denial.said !== denial.on || unsure.said < unsure.on || hedge.said < hedge.on) return 'sense'
    // "Sales rose and costs fell" does not say which of them a sentence with one of the two words may speak of.
    if (rise.on && fall.on && !rise.said !== !fall.said) return 'sense'
    if (figures.some(f => f.unit === '%') && (rise.on || fall.on) && !rise.said && !fall.said) return 'sense'
  }
  return !own || shared * 2 > own || (as === 'document' && own - shared <= 1) ? null : 'sense'
}
