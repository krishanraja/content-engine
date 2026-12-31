// Numeric checks that can be made without asking another model. A match
// does not establish meaning. Both checkers still read the whole sentence.
import { stripMarkdownLinks } from './_text.js'

const NUMBER = /(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?/g

// Keep an amount intact even when the passage starts or ends on it. The
// sign may precede either the currency or the digits. Version identifiers
// and ranges (GPT-5, 2025-26) have no leading minus.
const AMOUNT = new RegExp(
  String.raw`(?:(?<![\p{L}\d])(?<sign>[-−+])\s*)?(?:(?<currency>us\$|[$€£]|usd|gbp|eur)\s*(?<inner>[-−+])?\s*)?` +
  String.raw`(?<digits>${NUMBER.source})(?<scale>\s*(?:%|(?:per cent|percent|percentage|thousand|million|billion|trillion|mn|bn)\b)|[kmbt]\b)?`,
  'giu',
)

/** Mark complete quantities before whitespace is folded for verbatim
 *  comparison. Then 24 cannot match a slice of 124, -24, 24% or 24.99.
 *  Separate adjacent table cells stay separate too. */
export function markAmounts(text: string): string {
  return text.replace(/\x01/g, '').replace(AMOUNT, '\x01$&\x01')
}

/** Read 10,000.00 as 10000, without rounding large counts to a JS float. */
function decimal(raw: string): string {
  const [whole, fraction] = raw.replace(/,/g, '').split('.')
  const tail = fraction?.replace(/0+$/, '')
  return whole!.replace(/^0+(?=\d)/, '') + (tail ? '.' + tail : '')
}

/** The free search for missing numbers is intentionally by value only. */
export function numbersIn(s: string): string[] {
  return (String(s || '').match(NUMBER) || []).map(decimal)
}

interface Figure {
  value: string
  currency: string
  scale: string
  label: string
}

const scales: Record<string, string> = {
  'per cent': '%', percent: '%', percentage: '%', mn: 'million', bn: 'billion',
  k: 'thousand', m: 'million', b: 'billion', t: 'trillion',
}
const currencies: Record<string, string> = { 'us$': '$', usd: '$', gbp: '£', eur: '€' }

/** Keep explicit units and the next words, if any. Avoid treating a
 *  version (GPT-5), a range (2025-26) or a link address as a signed fact. */
function figures(input: string): Figure[] {
  const text = stripMarkdownLinks(input).toLowerCase().replace(/https?:\/\/\S+/g, ' ').replace(/[*_`]/g, '')
  const out: Figure[] = []
  for (const match of text.matchAll(AMOUNT)) {
    const { sign = '', currency = '', inner = '', digits, scale = '' } = match.groups!
    const negative = /[-−]/.test(sign + inner)
    const end = match.index! + match[0].length
    const words = text.slice(end, end + 76).trimStart().match(/^\p{L}+(?:\s+\p{L}+)?/u)?.[0] || ''
    // If the same label is present under a different value, the matching
    // digits elsewhere cannot rescue it. Paraphrases may share no label.
    const label = words.split(/\s+(?:and|or|at|of|for|to|on|with|from|in|by|is|are)$/)[0]!
    out.push({ value: (negative ? '-' : '') + decimal(digits!), currency: currencies[currency] || currency,
      scale: scales[scale.trim()] || scale.trim(), label: label.length > 2 ? label : '' })
  }
  return out
}

const UNITS = ['two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen']
const TENS = ['twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
const ONES = ['one', ...UNITS.slice(0, 8)]
// A second reading, only for a figure missing as written. It accepts a few whole forms and nothing else: when a phrase
// could say another number, the figure stays missing and the story is refused. A list of exceptions was tried first,
// and a reviewer found 100 false figures it let through, then 96 in the first narrow version (31 December 2026). So a
// new form is added only with an attack on it. Still passed: a sum "for the year" told as a sum a month.
const SMALL = [...TENS, ...ONES, ...UNITS, 'zero', 'nought', 'oh'].join('|')
const BIG = 'hundreds?|thousands?|millions?|billions?|trillions?|dozens?'
const PARTS = 'half|halves|thirds?|quarters?|fifths?|sixths?|sevenths?|eighths?|ninths?|tenths?|hundredths?'
const MEASURE = 'hours?|minutes?|seconds?|days?|weeks?|months?|years?|feet|foot|inches|miles?|metres?|meters?|pounds?|stone'
/** The words a count may follow. "Phase two trials", "every five homes" and "all but two" are not counts of the thing. */
const BEFORE = 'had|have|the|their|her|our|for|from|to|in|at|on|by|with|of|and|or|nearly|about|around|almost|only|just|over|under|least|most|than|up|into|across|after|within|some|roughly|another|all|these|those|other|last|next|first|past|be|hire|cut|add|open|build|lose|take|make|create|employ|run|buy|sell|launch|close|shut|spent|sold|built|won|lost|bought|made|took|ran|grew|fell|rose|fall|rise|grow|up|down|held|found|sent|gave|got|won|put|set|let'
/** A whole count in words that no number word, sign, decimal or ratio stands beside. */
const COUNT = new RegExp(String.raw`(?<!\b(?:${SMALL}|${BIG}|point|minus|negative)(?:,|\s+(?:and|or))?[\s-]+|\b(?:minus|negative),?\s+(?:\p{L}+\s+){1,2})` +
  String.raw`(?<!(?:\b(?:${SMALL})|\d)\s+(?:\p{L}+\s+)?(?:in|out\s+of|of)\s+(?:\p{L}+\s+)?)(?<![\p{L}\d.–-])` +
  String.raw`(?<=(?:^|[^\p{L}\s]\s*|\b(?:\p{L}+(?:ed|s|ing)|${BEFORE})\s+))(?<!\b(?:${MEASURE})(?:,|\s+and)?\s+)` +
  String.raw`(?:(?<tens>${TENS.join('|')})(?:[\s-](?<one>${ONES.join('|')}))?|(?<unit>${UNITS.join('|')}))` +
  String.raw`(?![\p{L}\d–-]|,?\s+(?:${SMALL}|hundreds?|dozens?|point|${PARTS})\b|\s+(?:in|out\s+of)\s+(?:\p{L}+\s+)?(?:${SMALL}|\d)` +
  String.raw`|\s+and\s+(?:an?|${SMALL})[\s-]+(?:${PARTS})\b|\s+(?:${BIG}),?\s+(?:and\s+)?(?:an?\s+)?(?:${SMALL}|half\b|\d)|\s+per\s?cent(?:age)?[\s-]+points?\b|\s+(?:${MEASURE})(?:,|\s+and)?\s+(?:${SMALL}|\d)|\s+(?:per\s)?\p{L}+\s+(?:below\b|and\s+an?\s+(?:half|quarter)\b))`, 'giu')
/** "5-8%", or "by 5 to 8 per cent". "May 4 to 5.25%" and "under 25 to 14%" are not ranges of a percentage. */
const RANGE = new RegExp(String.raw`(?<=\b(?:by|between|from|of|to|about|around|roughly|rose|fell|grew|rise|fall|grow|up|down)\s+)(?<!\b(?:minus|negative)\s+\p{L}+\s+)(${NUMBER.source})[-–](${NUMBER.source})\s*(?:%|per\s?cent\b)(?![\s-]+points?\b)` +
  String.raw`|(?<=\b(?:by|between|from)\s+)(${NUMBER.source})\s+(?:to|and)\s+(${NUMBER.source})\s*(?:%|per\s?cent\b)(?![\s-]+points?\b)`, 'gu')
/** "invest 5 billion euros in the plant". What stands on each side is listed, so "Canadian dollars", "5 dollars a month",
 *  "12 500 euros" and a weight in pounds are never read as this sum. */
const CURRENCY_AFTER = new RegExp(String.raw`(?<=\p{Ll}\s+)(?<!\b(?:${SMALL}|${BIG}|mn|bn|point|minus|negative)(?:\s+\p{L}+){0,2}\s+|\d\s*(?:mn|bn)\s+)` +
  String.raw`(?!(?:19|20)\d\d\s+(?:dollars|euros|pounds))(?!\d{1,3}\.\d{3}\b)(${NUMBER.source})(\s*(?:thousand|million|billion|trillion|mn|bn)\b)?\s+(dollars|euros|pounds\s+sterling)\b` +
  String.raw`(?=\s*(?:$|[.;:!?](?!\d)|,\s(?=(?:the|it|its|they|which|while|up|down|from|with|after|as|all|according|making)\b)|\s(?:to|for|on|from|by|at|this|last|after|as|with|in\s+(?:the|its|a|an|all|cash|new|total|funding)(?!\s+\p{Lu}))\b))`, 'gu')
const SIGNS: Record<string, string> = { d: '$', e: '€', p: '£' }

/** HK$1,500 million is not $1.5 billion. */
const FOREIGN = new RegExp(String.raw`(?<!\p{L})(?!US\$)\p{L}+\$\s*${NUMBER.source}(?:\s*(?:thousand|million|billion|trillion|mn|bn|[kmbt])\b)?`, 'giu')
/** "45k users" counts people. "4K cameras", "401k plans" and "5K races" do not. */
const BARE_K = new RegExp(String.raw`(?<![\d.,$€£])${NUMBER.source}k\b(?!\s+(?:\p{L}+\s+)?(?:users|customers|subscribers|members|followers|people|employees|staff|workers|jobs|downloads|visitors|homes|companies|developers)\b)`, 'giu')
/** The same passage with those few forms written the way the desk writes them. A range is read only when the line gives
 *  both its ends: "raised by 5 to 10%" never carries 5% alone. */
function deskForms(text: string, percents: Set<string>): string {
  return text.replace(FOREIGN, ' ').replace(BARE_K, ' ').replace(COUNT, (...m) => {
    if (/\p{Lu}/u.test(m[0]) && /[\p{L},]\s+$/u.test((m.at(-2) as string).slice(0, m.at(-3) as number))) return m[0]
    const { tens, one, unit } = m.at(-1) as Record<string, string | undefined>
    return String(unit ? UNITS.indexOf(unit.toLowerCase()) + 2 : (TENS.indexOf(tens!.toLowerCase()) + 2) * 10 + (one ? ONES.indexOf(one.toLowerCase()) + 1 : 0))
  }).replace(RANGE, (all: string, a?: string, b?: string, c?: string, d?: string) =>
    percents.has(decimal((a ?? c)!)) && percents.has(decimal((b ?? d)!)) && Number(decimal((a ?? c)!)) < Number(decimal((b ?? d)!)) ? `${a ?? c}% to ${b ?? d}%` : all)
    .replace(CURRENCY_AFTER, (_, digits: string, worth: string | undefined, word: string) => SIGNS[word[0]!.toLowerCase()] + digits + (worth ?? ''))
}

const ZEROS: Record<string, number> = { thousand: 3, million: 6, billion: 9, trillion: 12 }
/** 1.5 million and 1,500,000 are one amount. Moved as text, so nothing is rounded. */
function whole(f: Figure): Figure {
  const zeros = ZEROS[f.scale]
  if (!zeros) return f
  const [, sign, int, tail = ''] = f.value.match(/^(-?)(\d+)(?:\.(\d+))?$/)!
  const digits = int! + tail.slice(0, zeros).padEnd(zeros, '0') + (tail.length > zeros ? '.' + tail.slice(zeros) : '')
  return { ...f, scale: '', value: sign + decimal(digits) }
}

function notAmong(required: Figure[], found: Figure[]): Figure[] {
  return required.filter(want => {
    const named = want.label && found.some(f => f.label === want.label)
    return !found.some(f => f.value === want.value && f.scale === want.scale &&
      (!want.currency || f.currency === want.currency) && (!named || f.label === want.label))
  })
}

const NO_THING = new Set(['and', 'the', 'for', 'from', 'with', 'into', 'over', 'out', 'per', 'are', 'was', 'were', 'has', 'had', 'have', 'will', 'more', 'less', 'than', 'this', 'last', 'that', 'its', 'after', 'before', 'since', 'during', 'about'])
const PLURAL = /^(?:\p{L}+[^su\P{L}]s|people|staff|men|women|children)$/u
/** The noun counted. "New", "square" and "straight" do not name it, so there both words must agree, and so must a scale of degrees. */
const thing = (f: Figure) => {
  const [first = '', second = ''] = f.label.split(/\s/)
  if (first.length < 3 || NO_THING.has(first) || /^(?:dollars|euros)$/.test(first)) return ''
  return PLURAL.test(first) && first !== 'degrees' ? first : second ? f.label : first === 'degrees' ? first : ''
}

/** A compound sentence can use several independent excerpts, in any order. A figure missing as written is looked for
 *  once more in the desk's own forms: "5 billion euros" carries €5bn. There a percentage needs a percentage, a sum
 *  needs its own currency, and any other count needs the same thing counted: "forty people" carries 40 people. */
export function missingFigures(line: string, passages: string[]): string[] {
  const required = figures(line)
  if (!required.length) return []
  const missing = notAmong(required, passages.flatMap(figures))
  if (!missing.length) return []
  const percents = new Set(required.filter(f => f.scale === '%').map(f => f.value))
  const again = passages.flatMap(p => figures(deskForms(p, percents))).map(whole)
  return missing.filter(figure => {
    const want = whole(figure)
    if (want.scale === '%' || want.currency) return notAmong([want], again).length > 0
    return !thing(want) || !again.some(f => f.value === want.value && f.scale === want.scale && !f.currency && thing(f) === thing(want))
  }).map(f => f.value)
}

export function figuresCovered(line: string, passages: string[]): boolean {
  return missingFigures(line, passages).length === 0
}
