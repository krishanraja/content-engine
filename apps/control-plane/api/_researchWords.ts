// What a sentence says and what the words it rests on say, side by side: figures, money, dates, names and addresses.
// Pure. api/_researchRecord.ts holds a model's answer to its document with it.
//
// One rule runs through it: words that can be read two ways prove nothing. A line left out costs little, and a false one
// stays in the evidence for good. So nothing here weighs how alike two sentences are. A sentence is a sentence of the
// document, or a whole clause of one (restsOn). A figure belongs to the measure and the name it stands beside (measures).
// Anything else is left out.

const ESCAPE = /\\(?=[\p{P}\p{S}])/gu
const flat = (s: string) => s.replace(/\s+/g, ' ').trim()
/** Words alone: no bold, no code marks, no escapes, straight quotation marks, plain dashes and single spaces. Words are
 *  compared this way, because a model copies "**$4.1 billion**" as "$4.1 billion" and writes its own kind of dash. */
export const plainly = (s: string) => flat(s.replace(ESCAPE, '').replace(/[*`\u0000-\u0008\u200b-\u200d\ufeff]/g, '').replace(/[\u2018\u2019\u201a\u2032]/g, "'").replace(/[\u201c\u201d\u201e\u2033]/g, '"').replace(/[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]/g, '-'))

export function isDay(v: unknown): v is string {
  return typeof v === 'string' && /^\d{4}-\d\d-\d\d$/.test(v) && Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v
}

// ── Words that turn a sentence ─────────────────────────────────────────────────────────────────────────────────────

const UP = 'rose|ris(?:e|es|en|ing)|grew|grow\\w*|increas\\w*|gain\\w*|jump\\w*|climb\\w*|surg\\w*|soar\\w*|higher|expan\\w*|doubl\\w*|tripl\\w*|up'
const DOWN = 'f[ae]ll(?:s|en|ing)?|declin\\w*|drop\\w*|decreas\\w*|lower\\w*|shr[aiu]nk\\w*|cut(?:s|ting)?|reduc\\w*|slump\\w*|plung\\w*|slid\\w*|down'
const turning = (words: string) => new RegExp(`(?<![-\\w])(?:${words})(?![-\\w])`, 'i')
const RISE = turning(UP), FALL = turning(DOWN)
const DENIAL = /\b(?:not|no|never|none|nobody|nothing|neither|nor|without|cannot|den(?:y|ies|ied|ying)|yet to|refus\w*|fail(?:s|ed)? to|false|untrue|wrong|hardly|scarcely)\b|n't\b/i
/** Not known to be so. "May" with a capital is a month. */
export const UNSURE = /\b(?:may|[Mm]ight|[Cc]ould|[Ww]ould|[Ii]f|[Uu]nless|[Pp]ropos(?:es|ed|al)|[Rr]eportedly|[Rr]umou?r\w*|[Aa]llege\w*|[Aa]ccus\w*|[Ii]n talks|[Cc]onsider(?:s|ing)|[Hh]op(?:es?|ed|ing) (?:to|for)|[Ww]ants?|[Ss]eeks?|[Ss]eeking|[Bb]ids?|[Oo]ffer(?:s|ed)? (?:to|for)|[Ll]ikely|[Pp]ossibl[ey]|[Pp]erhaps|[Pp]robably|[Aa]pparently|[Cc]laim(?:s|ed)?|[Bb]eliev\w*|[Ss]uspect\w*|[Ff]ear(?:s|ed)?|[Dd]oubt\w*)\b/
/** Not known, or not done yet: a sentence that leaves this out tells a plan or a rumour as a fact. */
const HEDGES = new RegExp(`${UNSURE.source}|\\b(?:[Ww]ill|[Ee]xpect(?:s|ed|ing)?|[Pp]lan(?:s|ned|ning)?|[Ff]orecast(?:s|ed)?|[Pp]roject(?:s|ed|ions?)|[Ee]stimat\\w*|[Gg]uidance|[Tt]arget(?:s|ed|ing)?|[Aa]im(?:s|ed|ing)? (?:to|for)|[Ii]ntend(?:s|ed)?|[Ss]et to|[Dd]ue to|[Aa]gree(?:s|d)? to|[Ss]cheduled|[Pp]ledg\\w*|[Pp]romis\\w*|[Cc]ommit(?:s|ted)?|[Gg]oing to|[Aa]bout to)\\b`, 'g')
const HEDGE = new RegExp(HEDGES.source)
/** Over, or never come to anything. A year "ended 31 December" and a price that "dropped to $5" are neither. */
const ENDED = /\b(?:collapsed|(?<!(?:year|months?|quarter|half|weeks?|period) )ended|reject\w*|block(?:s|ed|ing)?|scrap(?:s|ped|ping)?|dropp(?:ed|ing)(?! (?:to|by|from|\p{Sc}?\d))|former|formerly|terminated|cancel\w*|abandon\w*|withdr[ae]w\w*|until|divest\w*|(?:sold|sells?|selling) (?:its|his|her|their|the|a|all)(?: \p{L}+){0,2} (?:stake|shares|holding|interest)s?)\b/iu
/** Somebody's word for it. */
const TOLD = /\b(?:said|says?|saying|told|tells?|according to|argu(?:es?|ed|ing)|call(?:s|ed)|describ\w*|thinks?|thought|wr(?:ote|ites?)|warn\w*|insist\w*|admit\w*|myth|idea)\b/i
/** Whether words say that something is not so, or no longer. */
export const isOver = (s: string) => DENIAL.test(s) || ENDED.test(s)
/** Whether words say that something is still to come, or is not known. */
const isHedged = (s: string) => HEDGE.test(s)
/** Whether a figure is only hoped for, expected or rumoured: by what stands before it, or after it in the same breath. */
export const isAhead = (on: Ground, f: Figure) => isHedged(on.seen.slice(0, f.to) + on.seen.slice(f.to).split(/ (?:and|but|while|although|though) /)[0])
/** Whether words are somebody's doubt, or tell of what is over. */
export const isDoubted = (s: string) => UNSURE.test(s) || ENDED.test(s)
/** Whether words are a plain statement of what is so. */
export const isPlain = (s: string) => !isOver(s) && !isHedged(s)
/** Whether words may be cut away without a sentence saying more than it did. */
const mayGo = (s: string) => isPlain(s) && !TOLD.test(s) && !/\b(?:only|except|excluding|apart from|other than|assuming|provided|pending|subject to)\b/i.test(s)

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
/** 2024 alone, with nothing it counts in. */
const isYear = (f: Figure) => /^(?:19|20)\d\d $/.test(f.key)
/** Ends where "from 3 to 5" is two figures and not a range: after what moved, or moved from. */
const MOVED = new RegExp(`\\b(?:${UP}|${DOWN}|rais\\w*|mov\\w*|went|chang\\w*)(?:(?: by| about| another)* ?| [^.;]*\\bfrom (?:about )?)$`, 'i')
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
    // The 3 of Q3, the 100 of A100 and the 3 of 3rd count nothing.
    const name = /\p{L}$/u.exec(text.slice(Math.max(0, from - 2), from)) ?? /^(?:st|nd|rd|th)(?!\p{L})/iu.exec(text.slice(to, to + 3))
    if (name) key = `${name[0]}${key}`
    // Alone in brackets an amount may be a loss, as accounts write one, or an aside. A year is a year.
    if (!negative && text[from - 1] === '(' && text[to] === ')' && !(!unit && by === 1 && size >= 1900 && size <= 2100)) { key = `(${key}`; from--; to++ }
    return { from, to, key, unit, scaled: by > 1, dash }
  })
  // The two ends of a range, "5-10%" or "between $5 million and $10 million", are neither of them a figure on their own.
  // What moved "from $3 to $5" or "5% to $4 billion" is two figures, and so are a year and the figure after it.
  for (const [i, b] of out.entries()) {
    const a = out[i - 1]
    if (!a || a.unit === 'date' || b.unit === 'date' || (isYear(a) && !isYear(b))) continue
    const join = b.dash && a.to === b.from ? '-' : /^ ?(-|to|through|and|or) ?$/.exec(text.slice(a.to, b.from))?.[1], lead = text.slice(Math.max(0, a.from - 200), a.from)
    if (!join) continue
    const like = !a.unit || a.unit === b.unit
    const range = join === '-' || (['and', 'or'].includes(join) ? /\b[Bb]etween (?:about )?$/.test(lead) || (a.unit ? !a.scaled && b.scaled : !!b.unit || b.scaled) : !MOVED.test(lead))
    if (!like || !range) continue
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

/** Words beside a figure that make it a limit or a part, so that it is not the figure of anything by itself. */
const LIMIT = /\b(?:(?:less|more|fewer|greater|lower|higher|better|rather) than|at (?:least|most|best)|up to|as (?:much|many|little|few|high|low) as|nearly|almost|over|under|above|below|beyond|exceed\w*|close to|approach\w*|surpass\w*|past|top(?:s|ped)|another|additional|extra|further|first|last|next|(?:maxi|mini)mum of) (?:about |an? )?$/i
const LIMIT_AFTER = /^(?:\+|-plus| or (?:more|less|fewer|so)\b| at (?:least|most)\b| (?:more|less|fewer|higher|lower|extra)\b)/i
const PACE = /^ ?(?:an?|per|each|every|\/) ?(hours?|hr|days?|weeks?|wk|months?|mo|quarters?|years?|yr)(?!\p{L})/iu
/** A figure given to be compared with: it is of another day, which only a date of its own names. */
const COMPARED = /\b(?:from|against|versus|than|compared (?:with|to))(?: about| around)? $/i, EARLIER = /^[^,;.]{0,24}\b(?:year|quarter|month|week|decade)s? (?:before|earlier|ago)\b/i

/** What a name may be said to do after an "and". */
const ACTS = 'is|are|was|were|has|have|had|does|do|did|will|would|can|could|may|might|says?|said|plans?|expects?|wants?'
/** Where one clause ends and the next begins, as far as a figure is concerned. */
const BREAK = /[;:()|"]|, | - |[.!?](?= |$)|\b(?:but|while|whereas|because|with|as|after|before|which|who|where|that|since|when|so|although|though)\b/gi
/** What an "and" that begins a new clause is followed by. "Lamps and bulbs" and "Lampworks and Copperfield" are one. */
const NEW_CLAUSE = new RegExp(`^ (?:it|its|they|their|${ACTS}|\\p{Lu}\\p{L}+)\\b`, 'u')
function breaksIn(text: string, after: 'a figure' | 'words', before: 'a figure' | 'words'): { from: number; to: number }[] {
  const ands = [...text.matchAll(/\band\b/g)].filter(m => {
    const next = text.slice(m.index + 3)
    return after === 'a figure' && before === 'a figure' ? /^(?: \S+)?(?: about)? ?$/.test(next) || (NEW_CLAUSE.test(next) && !/\p{Lu}\p{L}* $/u.test(text.slice(0, m.index)))
      : NEW_CLAUSE.test(next) && !(/^ \p{Lu}/u.test(next) && /\p{Lu}\p{L}* $/u.test(text.slice(0, m.index)))
  })
  // "Profit of $2 billion on revenue of $9 billion" is two measures.
  return [...text.matchAll(BREAK), ...ands, ...text.matchAll(/\bon(?= (?:[\p{Ll}-]+ ){1,3}of (?:about )?$)/gu)].map(m => ({ from: m.index, to: m.index + m[0].length })).sort((a, b) => a.from - b.from)
}

/** Whether two figures are of one measure: "from $3 billion in 2024 to $4 billion in 2025", "fell 5% to $4 billion",
 *  "$9 billion, up 11%", "$9 billion in 2025 and $4 billion in 2024". The text has its dates blanked out. */
function together(on: Ground, a: Figure, b: Figure): boolean {
  const text = on.undated(), gap = flat(text.slice(a.to, b.from)), counted = /^(?!(?:in|at|for|during|to|from|by|and|up|down|against|versus|compared)\b)\p{Ll}+(?= )/u.exec(gap)?.[0]
  if (counted && !text.slice(b.to).startsWith(` ${counted}`)) return false
  const join = counted ? gap.slice(counted.length + 1) : gap, dated = (f: Figure) => on.spans().some(s => s.from >= f.to && s.to <= (on.figures().find(x => x.from >= f.to)?.from ?? text.length))
  return /^(?:(?:in|at|during|for)(?: the)? ?)?(?:,? ?(?:up |down )?(?:to|from|against|versus|compared (?:with|to))|, (?:up|down)(?: by)?)(?: about| around)?$/i.test(join) || (/^(?:in|at|during) and(?: about| around)?$/i.test(join) && a.unit === b.unit && dated(a) && dated(b))
}

/** The clause around a figure, without its dates: the words before it and after it, up to a break or to the figure of
 *  another measure. Null when nothing tells it from the next one: "revenue and profit were $9 billion and $2 billion". */
function clauseOf(on: Ground, f: Figure): { from: number; to: number } | null {
  const all = on.figures(), text = on.undated(), i = all.indexOf(f)
  const bare = (a?: Figure, b?: Figure) => !!a && !!b && /^ ?,? ?(?:(?:and|or) ?)?(?:about ?)?$/.test(text.slice(a.to, b.from)) && !a.key.endsWith('..')
  if (bare(all[i - 1], f) || bare(f, all[i + 1])) return null
  let lo = i, hi = i
  while (lo && together(on, all[lo - 1], all[lo])) lo--
  while (hi < all.length - 1 && together(on, all[hi], all[hi + 1])) hi++
  const start = lo ? all[lo - 1].to : 0, end = all[hi + 1]?.from ?? text.length
  const lead = breaksIn(text.slice(start, all[lo].from), lo ? 'a figure' : 'words', 'a figure').at(-1), tail = breaksIn(text.slice(all[hi].to, end), 'a figure', hi < all.length - 1 ? 'a figure' : 'words')[0]
  return { from: start + (lead?.to ?? 0), to: tail ? all[hi].to + tail.from : end }
}

/** What a figure is: the level of something, or how far it rose or fell. The words right beside it tell: "rose 5% to $4
 *  billion" is a rise of 5% and a level of $4 billion. Null when they do not. */
function turnOf(on: Ground, f: Figure, clause: { from: number; to: number }): 'rise' | 'fall' | 'level' | null {
  const text = on.undated(), before = `${flat(text.slice(0, f.from))} `, after = text.slice(f.to)
  const moved = (words: string, nouns: string) => new RegExp(`(?<![-\\p{L}])(?:${words})(?: (?:in|of)(?: [\\p{L}'-]+){1,4}(?= (?:of|by|was|is) ))?(?: (?:by|of|was|is|were|about|around|roughly|some|an?))* $`, 'iu').test(before) || new RegExp(`^(?: (?!of|in|up|down)\\p{Ll}+)? (?:${nouns})(?!\\p{L})`, 'iu').test(after)
  if (moved(DOWN, 'fall|drop|decline|decrease|reduction|cuts?|slump|plunge')) return 'fall'
  if (moved(UP, 'rise|increase|growth|gain|jump|climb|surge|expansion')) return 'rise'
  const around = text.slice(clause.from, f.from) + after.slice(0, Math.max(0, clause.to - f.to)).split(/[,\d]/)[0]
  return /\b(?:to|at|from|reach\w*|hit|total\w*)(?: (?:about|around|roughly|some|an?|just))* $/i.test(before) || !(RISE.test(around) || FALL.test(around)) ? 'level' : null
}

/** What may stand beside a figure and need not be in its metric. */
const PLAIN = new Set(`had has have made makes reported reports posted posts recorded booked earned earns generated generates reached reaches reach hit stood totalled totaled amounted came took takes runs operates accounted accounts signed
  last year years yearly month months monthly quarter quarters annual annually total number amount count level figure sum overall full now company firm group ai earlier ago`.split(/\s+/))
/** What a metric may add to the words beside its figure. */
const MEASURING = new Set('share number total amount count size rate level proportion percentage value figure sum annual'.split(' '))
const PART = /\b(?:share|proportion|portion|part|percentage|percent|per cent|stake|%)/i

/** The figure that these words give for this measure of this name, just as it is stated, and its currency ('' for what is
 *  not money). Otherwise why not: another value, sign, scale or currency, a limit ("less than $5 billion") or a pace ("$5
 *  a month") that the answer leaves out; another name; or a measure whose words do not stand beside the figure. Every
 *  word beside it must be in the metric, the unit or the name, so that a share of revenue is never revenue. */
export function measures(on: Ground, said: { entity: string; metric: string; value: number; unit: string; currency: string | null }): { figure: Figure; currency: string } | Fault {
  const { entity, metric, value, unit, currency } = said
  const share = /percentage[ -]points?|\bpp\b/i.test(unit) ? 'points' : /%|per ?cent/i.test(unit) ? '%' : ''
  const named = moneyIn(unit), given = currency ? moneyIn(currency) ?? currency : null, money = named ?? given ?? ''
  if ((named && given && named !== given) || (share && money) || (money && !CODES.has(money))) return 'figures'
  const full = times(value, scaleOf(unit)), key = keyOf(full, share || money), loss = full < 0 && /\b(?:loss|losses|deficit)\b/i.test(on.seen) ? `(${keyOf(-full, share || money)}` : key
  const names = namesIn(on, [entity]), ours = new Set(wordsOf(entity).map(w => w.toLowerCase())), stems = (s: string) => telling(s).filter(w => !ours.has(w.toLowerCase())).map(w => stem(w.toLowerCase()))
  const inMetric = stems(metric), counted = stems(unit), turns = RISE.test(metric) === FALL.test(metric) ? null : RISE.test(metric) ? 'rise' : 'fall'
  const needed = telling(metric).filter(w => !ours.has(w.toLowerCase()) && !MEASURING.has(w.toLowerCase())).map(w => stem(w.toLowerCase()))
  let why: Fault = 'figures'
  for (const f of on.figures().filter(f => f.key === key || f.key === loss)) {
    const before = on.seen.slice(0, f.from), after = on.seen.slice(f.to), pace = PACE.exec(after)?.[1]
    if (LIMIT.test(before) || LIMIT_AFTER.test(after) || (pace && !new RegExp(`\\b${pace.slice(0, 2)}`, 'i').test(`${unit} ${metric}`))) continue
    const clause = clauseOf(on, f)
    if (!clause) { why = 'sense'; continue }
    // The name nearest before the figure is the one it is about, unless the metric names it. Further back than the clause
    // there may be only one.
    const earlier = names.filter(n => n.to <= f.from && (n.is || !metric.includes(on.seen.slice(n.from, n.to)))), near = earlier.filter(n => n.from >= clause.from), later = names.find(n => n.from >= f.to)
    if (near.length ? near.at(-1)!.is !== entity : earlier.length ? earlier.some(n => n.is !== entity) : !(later?.is === entity && later.to <= clause.to && /\b(?:at|of|by|for|from|in) (?:the )?$/.test(on.seen.slice(0, later.from)))) { why = 'names'; continue }
    why = 'sense'
    const text = names.filter(n => n.is === entity).reduce((t, n) => t.slice(0, n.from) + ' '.repeat(n.to - n.from) + t.slice(n.to), on.undated())
    const around = `${text.slice(clause.from, f.from)} ${text.slice(f.to, clause.to)}`, beside = telling(around), hedges = wordsOf((around.match(HEDGES) ?? []).join(' ')), here = new Set(beside.map(w => stem(w.toLowerCase())))
    if (beside.some(w => !PLAIN.has(w.toLowerCase()) && !hedges.includes(w) && !inMetric.includes(stem(w.toLowerCase())) && !counted.includes(stem(w.toLowerCase())))) continue
    if (!needed.every(w => here.has(w)) || (!needed.length && !turns)) continue
    // "300 people" counts people. Where nothing counted follows the figure, its unit may stand before it: "staff: 300".
    const follows = telling(/^(?:(?! (?:in|at|for|from|to|by|on|across|among|per|of|and|or) ).)*/.exec(text.slice(f.to, clause.to))![0]).map(w => stem(w.toLowerCase()))
    if (!counted.every(w => MEASURING.has(w) || (follows.length ? follows : [...here]).includes(w))) { why = 'figures'; continue }
    const turn = turnOf(on, f, clause)
    if (!turn || (turn === 'level' ? RISE.test(metric) || FALL.test(metric) : turn !== turns)) continue
    if (share === '%' && /^ of\b/.test(after) && !PART.test(metric) && !/ of /.test(unit)) continue
    if (turn === 'level' && (COMPARED.test(before) || EARLIER.test(after)) && !dateOf(on, f)) continue
    return { figure: f, currency: money }
  }
  return why
}

// ── Dates ───────────────────────────────────────────────────────────────────────────────────────────────────────────

const MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
const MONTH = '(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?!\\p{L})\\.?'
const MONTH_NAME = new RegExp(`^${MONTH}$`, 'iu')
const YEAR = '((?:19|20)\\d\\d)(?!\\d)'
const A_YEAR = /(?<![\d.,]|\p{Sc})(?:19|20)\d\d(?!\d|[.,]\d|%)/gu
/** A date where it stands, by its first and last day: a day, a month, a quarter, a half or a year. */
export interface Span { from: number; to: number; start: string; end: string }
const two = (n: string | number) => String(n).padStart(2, '0')
const monthOf = (m: string) => MONTHS.indexOf(m.slice(0, 3).toLowerCase()) + 1
const lastDay = (y: string, m: number) => new Date(Date.UTC(Number(y), m, 0)).toISOString().slice(0, 10)
const day = (y: string, m: number, d: string): [string, string] => [`${y}-${two(m)}-${two(d)}`, `${y}-${two(m)}-${two(d)}`]
const months = (y: string, first: number, last: number): [string, string] => [`${y}-${two(first)}-01`, lastDay(y, last)]
/** The longest ways of writing a date first. */
const DATES: [RegExp, (m: RegExpExecArray) => [string, string]][] = [
  [/(?<!\d)((?:19|20)\d\d)[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)/g, m => day(m[1], Number(m[2]), m[3])],
  [new RegExp(`(?<!\\d)(\\d{1,2})(?:st|nd|rd|th)?(?: of)? ${MONTH},? ${YEAR}`, 'giu'), m => day(m[3], monthOf(m[2]), m[1])],
  [new RegExp(`(?<!\\p{L})${MONTH} (\\d{1,2})(?:st|nd|rd|th)?,? ${YEAR}`, 'giu'), m => day(m[3], monthOf(m[1]), m[2])],
  [new RegExp(`(?<!\\p{L})${MONTH},?(?: of)? ${YEAR}`, 'giu'), m => months(m[2], monthOf(m[1]), monthOf(m[1]))],
  [new RegExp(`\\b(?:(?:q([1-4])|(first|second|third|fourth)[ -]quarter)|(?:h([12])|(first|second)[ -]half))(?: of)?,? ${YEAR}`, 'giu'), m => {
    const nth = (said: string) => ['first', 'second', 'third', 'fourth'].indexOf(said.toLowerCase()) + 1, size = m[1] || m[2] ? 3 : 6
    const n = Number(m[1] ?? m[3] ?? nth(m[2] ?? m[4]))
    return months(m[5], (n - 1) * size + 1, n * size)
  }],
  [A_YEAR, m => [`${m[0]}-01-01`, `${m[0]}-12-31`]],
]
/** A year that does not say when in it, or is not a calendar year. */
const VAGUE = /\b(?:early|late|mid|since|before|after|until|end of|start of|beginning of|spring|summer|autumn|winter|fiscal(?: year)?|fy)[ -]?(?:of )?$/i

/** Every date a text writes out, in order. "Between January 2024 and March 2025" is one. */
function spansIn(text: string): Span[] {
  let left = text
  const found: Span[] = []
  for (const [as, read] of DATES) left = left.replace(as, (said, ...rest) => {
    const at = rest.find((x): x is number => typeof x === 'number')!, [start, end] = read(Object.assign([said, ...rest.slice(0, rest.indexOf(at))], { index: at, input: left }) as RegExpExecArray)
    if (isDay(start) && !VAGUE.test(text.slice(Math.max(0, at - 40), at))) found.push({ from: at, to: at + said.length, start, end })
    return ' '.repeat(said.length)
  })
  found.sort((a, b) => a.from - b.from)
  return found.flatMap((s, i) => {
    const joins = (a: Span | undefined, b: Span | undefined) => !!a && !!b && a.start < b.start && /^(?: (?:and|to|through|until) | ?- ?)$/.test(text.slice(a.to, b.from)) && (/ (?:to|until) | ?- ?$/.test(text.slice(a.to, b.from)) || /\b[Bb]etween $/.test(text.slice(0, a.from)))
    return joins(found[i - 1], s) ? [] : joins(s, found[i + 1]) ? [{ ...s, to: found[i + 1].to, end: found[i + 1].end }] : [s]
  })
}
/** A date that what was said before it is only measured from. */
const MEASURED_FROM = /\b(?:from|than|since|against|versus|over|before|after|until|compared (?:with|to))\b/i

/** The date that belongs to a figure: the first after it and before the next figure, else the one before it. Null when
 *  the words name a date and none of them belongs to it, undefined when they name none. */
export function dateOf(on: Ground, f: Figure): Span | null | undefined {
  if (!on.dated()) return undefined
  const all = on.figures(), i = all.indexOf(f), next = all[i + 1]?.from ?? on.seen.length, last = all[i - 1]?.to ?? 0
  const after = on.spans().find(s => s.from >= f.to && s.to <= next), before = on.spans().filter(s => s.from >= last && s.to <= f.from)
  // "Rose to 26% from 20% in 2025" does not say when it was 20%.
  if (after) return MEASURED_FROM.test(on.seen.slice(f.to, after.from)) || (i && !before.length && COMPARED.test(on.seen.slice(0, f.from))) ? null : after
  return before.length === 1 && !MEASURED_FROM.test(on.seen.slice(last, before[0].from)) && !MEASURED_FROM.test(on.seen.slice(before[0].to, f.from)) ? before[0] : null
}
/** The date nearest to a stretch of the words, a whole day before a longer date, or null when two are as near. */
export function dateNear(on: Ground, at: { from: number; to: number }): Span | null {
  const far = (s: Span) => Math.max(0, s.from - at.to, at.from - s.to) + (s.start === s.end ? 0 : 0.5), [a, b] = [...on.spans()].sort((x, y) => far(x) - far(y))
  return a && (!b || far(a) < far(b)) ? a : null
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
  more less few other such same own very one ones per via out off again still already now within across against toward towards too around roughly s t`.split(/\s+/))
const AMOUNT = new RegExp(`^(?:hundreds?|thousands?|millions?|billions?|trillions?|bn|mn|tn|percent|percentage|cent|points?|pp|${MONEY_WORD})$`, 'i')
const ROOTS: Record<string, string> = { spent: 'spend', paid: 'pay', sold: 'sell', sale: 'sell', sales: 'sell', built: 'build', bought: 'buy', held: 'hold', lent: 'lend', fell: 'fall', fallen: 'fall', rose: 'rise', risen: 'rise', grew: 'grow', grown: 'grow', won: 'win', made: 'make' }
/** What a word has in common with its other forms: invested and investment, employs and employees, people who are paid. */
const stem = (w: string) => (ROOTS[w] ?? w).replace(/(?<=\p{L}{3})(?:ations?|ions?|ments?|ees?|als?|ing|ed|es|e|s)$/u, '').replace(/(.)\1$/u, '$1').replace(/y$/, 'i')
const wordsOf = (s: string): string[] => s.match(/\p{L}+/gu) ?? []
/** The words of a text that tell something: no little ones, no amounts, no months, nothing that rises or falls. */
const telling = (s: string) => wordsOf(s).filter(w => w.length > 1 && !(LITTLE.has(w.toLowerCase()) && !/^\p{Lu}{2,}$/u.test(w)) && !AMOUNT.test(w) && !CODES.has(w.toUpperCase()) && !MONTH_NAME.test(w) && !RISE.test(w) && !FALL.test(w))
/** In small letters and just as long: one capital, the dotted I, would otherwise become two characters. */
export const small = (s: string) => s.replace(/\u0130/g, 'i').toLowerCase()

interface Stretch { from: number; to: number }
/** One stretch of a document that something rests on. Each part is worked out when it is first asked for, because a long
 *  document has thousands of sentences and few of them are ever looked at. */
export interface Ground {
  text: string
  /** The same words, just as long, with the web addresses blanked out: an address says nothing. */
  seen: string
  /** The figures that count something: no year, no date, no number that belongs to a name. */
  figures(): Figure[]
  spans(): Span[]
  /** Whether it names any year at all, even one that no date can be read from. */
  dated(): boolean
  undated(): string
  words(): (Stretch & { word: string })[]
  /** The same words in small letters, to pass over a sentence that lacks one. */
  lexicon(): Set<string>
  stems(): string[]
}
const later = <T>(make: () => T) => { let got: { it: T } | null = null; return () => (got ??= { it: make() }).it }
const blank = (text: string, at: Stretch[]) => at.reduce((t, s) => t.slice(0, s.from) + ' '.repeat(s.to - s.from) + t.slice(s.to), text)
export function groundOf(text: string): Ground {
  const seen = text.replace(/https?:\/\/[^\s)\]>"]+/gi, m => ' '.repeat(m.length)), spans = later(() => spansIn(seen))
  const words = later(() => [...text.matchAll(/[\p{L}\p{N}]+(?:[-'.,/&][\p{L}\p{N}]+)*|[^\s\p{L}\p{N}]/gu)].map(m => ({ word: m[0], from: m.index, to: m.index + m[0].length })))
  return {
    text, seen, spans, words,
    figures: later(() => figuresIn(seen).filter(f => f.unit !== 'date' && !isYear(f) && !/^\p{L}/u.test(f.key) && !spans().some(s => s.from < f.to && f.from < s.to))),
    dated: later(() => seen.search(A_YEAR) >= 0), undated: later(() => blank(seen, spans())),
    lexicon: later(() => new Set(words().map(w => small(w.word)))),
    stems: later(() => wordsOf(small(seen)).map(stem)),
  }
}

/** The names in a text, each whole: a run of words with capitals, or one of those asked for where it stands by itself.
 *  "Lampworks" in "Lampworks Norway" is another name. */
export function namesIn(on: Ground, asked: string[]): (Stretch & { is: string | null })[] {
  const text = on.undated(), runs: (Stretch & { is: string | null })[] = []
  for (const m of text.matchAll(/[\p{L}\p{N}]*\p{Lu}[\p{L}\p{N}]*(?:[-.&'][\p{L}\p{N}]+)*/gu)) {
    const word = m[0].replace(/'s$/, ''), from = m.index, to = from + word.length, last = runs.at(-1)
    if ((LITTLE.has(word.toLowerCase()) && /^\p{Lu}\p{Ll}*$/u.test(word)) || MONTH_NAME.test(word)) continue
    if (last && /^ (?:& )?$/.test(text.slice(last.to, from))) last.to = to
    else runs.push({ from, to, is: null })
  }
  const low = small(text)
  for (const name of asked) for (let at = low.indexOf(small(name)); name && at >= 0; at = low.indexOf(small(name), at + 1)) {
    const to = at + name.length, over = runs.filter(r => r.from < to && at < r.to)
    if (!over.length || over.some(r => r.from < at || r.to > to)) continue
    runs.splice(runs.indexOf(over[0]), over.length, { from: at, to, is: name })
  }
  return runs
}

// ── Sentences ───────────────────────────────────────────────────────────────────────────────────────────────────────

export const SENTENCE = /(?<=[^.\s]{2}[.!?]["')\]]*)(?<!\b(?:Inc|Ltd|Corp|Co|Mr|Mrs|Ms|Dr|St|vs|No|approx|est|Jr|Sr|Prof|Gen|Sen|Rep|Fig|al)\.) (?=["'([]*[\p{Lu}\p{N}])/u
export const sentencesOf = (text: string): Ground[] => text.split(SENTENCE).filter(Boolean).map(groundOf)

/** Words that begin another clause, so that the one before them is whole. */
const JOINT = '(?:but|while|because|although|though)'
const ENDS = new RegExp(`^(?:[.!]*["')\\]]*$|;|,? (?:${JOINT}|which|who|where)\\b|, (?:and|after|before|as|up|down|against|compared|more|less|led|an? (?:day|week|month|year) (?:after|before)|\\p{L}+(?:ing|ed))\\b)`, 'u')
const BEGINS = new RegExp(`(?:[;:]|, and|,? ${JOINT}) $`)
/** The same name goes on to do or to be something else, which says nothing about the first thing. */
const GOES_ON = new RegExp(`^ and (?:${ACTS})\\b`)
/** How a clause opens that holds only there or then, or only if something else does. */
const ONLY_THERE = /^(?:in|at|for|among|across|outside|within|under|on|with|unlike|like|by|when|while|although|though)\b/i
const ASIDE = /^(?:an?|the|which|who|whose|where|based|founded|owned|led|including)$/
/** A sentence that opens with one of these does not say whom it speaks of. */
const NAMELESS = /^["'(]*(?:it|its|they|their|he|his|she|her|this|these|that|those|we|our|i|my|both|such|the (?:company|firm|group|former|latter|same))\b/i

/** Where a sentence stands in a sentence of the document, or null when it says anything else. It is that sentence or a
 *  whole clause of it, word for word. Only what stands in brackets, an aside between two commas, and the figure that
 *  another one rose or fell from may be left out of the middle. So may the day of an event, which has a place of its own.
 *  Nothing that is left out may deny it, doubt it, put it off, end it or give it as somebody's word. */
function cutOf(said: string, on: Ground, event = false, a = spoken(said)): Stretch | null {
  const b = on.words(), part = (from: number, to: number) => on.seen.slice(b[from]?.from ?? on.seen.length, b[to]?.from ?? on.seen.length)
  // A question states nothing.
  if (a.length < 2 || (on.seen.includes('?') && !said.includes('?'))) return null
  /** Where the sentence may go on from here: right here, or after brackets or an aside of up to thirty words. */
  const ways = new Map<number, number[]>(), onward = (j: number): number[] => ways.get(j) ?? ways.set(j, from(j)).get(j)!
  const from = (j: number): number[] => {
    const shut: Record<string, string> = { '(': ')', '[': ']' }, out = [j], close = shut[b[j]?.word]
    if (close) {
      let open = 0
      for (let k = j; k < b.length; k++) if (b[k].word === b[j].word) open++; else if (b[k].word === close && --open === 0) { if (mayGo(part(j, k))) out.push(...onward(k + 1)); break }
    } else if (b[j]?.word === ',' && (ASIDE.test(b[j + 1]?.word ?? '') || /^, or \p{Sc}?\d/u.test(on.seen.slice(b[j].from)))) {
      for (let k = j + 2; k < Math.min(b.length, j + 30); k++) if (b[k].word === ',') { if (!mayGo(part(j, k))) break; out.push(k, k + 1) }
    } else if (event && /^on$/i.test(b[b[j]?.word === ',' ? j + 1 : j]?.word ?? '')) {
      const day = on.spans().find(s => s.from === b[b[j].word === ',' ? j + 2 : j + 1]?.from && s.start === s.end), k = day ? b.findIndex(w => w.from >= day.to) : -1
      if (day) out.push(...onward(k < 0 ? b.length : k), ...(b[k]?.word === ',' ? [k + 1] : []))
    } else if (b[j]?.word === 'from') {
      // "Rose from $3 billion in 2024 to $4 billion" is "rose to $4 billion" too.
      const k = b.findIndex((w, i) => i > j && w.word === 'to')
      if (k > 0 && figuresIn(part(j, k)).length && !/,/.test(part(j, k).replace(/\d,\d/g, '')) && figuresIn(part(k, k + 3)).length) out.push(k)
    }
    return out
  }
  const same = (i: number, j: number) => a[i] === b[j]?.word || (b[j] !== undefined && (i === 0 || j === 0) && small(a[i]) === small(b[j].word))
  /** The places that were tried and led nowhere, so that no sentence takes long however often its words repeat. */
  const dead = new Set<number>()
  const read = (i: number, j: number): number | null => {
    const at = i * (b.length + 1) + j
    if (dead.has(at)) return null
    if (i === a.length) { if (onward(j).some(k => ends(k))) return j } else for (const k of onward(j)) if (same(i, k)) { const end = read(i + 1, k + 1); if (end !== null) return end }
    dead.add(at)
    return null
  }
  const ends = (j: number) => {
    const rest = on.text.slice(b[j - 1].to)
    if (GOES_ON.test(rest)) return !isOver(part(j, b.length))
    return mayGo(part(j, b.length)) && (ENDS.test(rest) || (/(?:19|20)\d\d$/.test(said.replace(/\W+$/, '')) && /^ and (?:about )?(?!(?:19|20)\d\d\b)[\p{Sc}\d]/u.test(rest)))
  }
  for (let j = 0; j < b.length; j++) {
    const head = on.seen.slice(0, b[j].from)
    if (!same(0, j) || !(onward(0).includes(j) || (BEGINS.test(head) && mayGo(head) && !ONLY_THERE.test(head) && !(head.endsWith(': ') && /\p{Lu}/u.test(head.slice(1)))))) continue
    const end = read(1, j + 1)
    if (end !== null) return { from: b[j].from, to: b[end - 1].to }
  }
  return null
}
/** The words a sentence is compared by, without the full stop that closes it. */
const spoken = (said: string) => groundOf(said.replace(/[.!]+(["')\]]*)$/, '$1')).words().map(w => w.word)

/** The sentence of the document that a sentence rests on, and where in it, or null. */
export function restsOn(said: string, sentences: Ground[], event = false): { on: Ground; at: Stretch } | null {
  const all = spoken(said), low = all.map(small)
  if (!NAMELESS.test(said)) for (const on of sentences) { const at = low.every(w => on.lexicon().has(w)) ? cutOf(said, on, event, all) : null; if (at) return { on, at } }
  return null
}

type Fault = 'figures' | 'dates' | 'names' | 'sense'
/** What is wrong with a sentence that rests on no sentence of these words: a figure, a date or a name they do not have,
 *  or what it says. An ordinary word that opens it, such as "Mostly", is not a name. */
export function faultIn(said: string, on: Ground): Fault {
  const own = groundOf(said), keys = new Set(on.figures().map(f => f.key)), words = new Set(wordsOf(on.seen))
  if (own.figures().some(f => !keys.has(f.key))) return 'figures'
  if (own.spans().some(s => !on.spans().some(x => x.start === s.start && x.end === s.end))) return 'dates'
  return wordsOf(said).some((w, i) => /\p{Lu}/u.test(w) && !LITTLE.has(w.toLowerCase()) && !words.has(w) && (i > 0 || !(words.has(w.toLowerCase()) || /ly$/.test(w)))) ? 'names' : 'sense'
}

/** Whether a question takes for granted only what one sentence says: its words are there in the same order, and what the
 *  sentence denies, doubts or puts off, the question does too. */
export function asks(question: string, on: Ground): boolean {
  const here = on.stems()
  let at = 0
  for (const w of wordsOf(question)) {
    if (LITTLE.has(w.toLowerCase()) && !/^\p{Lu}{2,}$/u.test(w)) continue
    at = here.indexOf(stem(small(w)), at) + 1
    if (!at) return false
  }
  const own = groundOf(question), keys = on.figures().map(f => f.key), by = (s: string) => /\bby\b/i.test(s)
  return own.figures().every(f => keys.includes(f.key)) && own.spans().every(s => on.spans().some(x => x.start === s.start && x.end === s.end)) && (!own.dated() || own.spans().length > 0)
    && [DENIAL, HEDGE, ENDED].every(t => t.test(question) === t.test(on.seen)) && by(question) === by(on.seen) && !(RISE.test(on.seen) && FALL.test(on.seen) && RISE.test(question) !== FALL.test(question))
}

// ── The document ────────────────────────────────────────────────────────────────────────────────────────────────────

/** A quote is at least three words, and at most 40 in two sentences. */
const FEWEST = 3, MOST = 40
/** More characters than this without a full stop are no sentence, in a document or in an answer that repeats itself. */
export const RUN_ON = 2_000
export interface Document extends Ground {
  sentences: Ground[]
  /** Whether the text has these words whole, in any case, never the middle of a longer word. */
  holds(phrase: string): boolean
  /** The whole sentence or two that a quote stands in, which is what the lines resting on it are held to: half a sentence
   *  can say what the whole does not. A quote from a longer sentence must be a whole clause of it. Null for words that are
   *  not in the document, too few or too many, or run on from one paragraph to the next. */
  quote(said: string): Ground | null
  link(url: string): string | null
}

/** The paragraphs, headings, list items and table rows of a text, each on its own. */
function blocksIn(raw: string): string[] {
  const out: string[] = []
  let open = false
  for (const line of raw.split(/\r?\n/)) {
    if (!line.trim() || /^\s*[-=_*]{3,}\s*$/.test(line)) { open = false; continue }
    if (open && !/^\s*(?:[#|>]|(?:[-*+\u2022]|\d{1,2}[.)])\s)/.test(line)) out[out.length - 1] += ` ${line}`
    else out.push(line.replace(/^\s*(?:#+|[-*+>\u2022]|\d{1,2}[.)])\s+/, ''))
    open = !/^\s*[#|]/.test(line)
  }
  return out.map(plainly).filter(Boolean)
}

export function documentOf(raw: string): Document {
  const blocks = blocksIn(raw).map(sentencesOf), sentences = blocks.flat(), links = addressesIn(raw)
  let end = 0
  const places = blocks.flatMap((b, block) => b.map(on => { const from = end; end += on.text.length + 1; return { on, block, from, to: end - 1 } }))
  const text = sentences.map(s => s.text).join(' '), low = small(text), LETTER = /[\p{L}\p{N}]/u
  const find = (phrase: string, where: string): number => {
    for (let at = phrase ? where.indexOf(phrase) : -1; at >= 0; at = where.indexOf(phrase, at + 1)) {
      const split = (i: number) => LETTER.test(where[i - 1] ?? '') && LETTER.test(where[i] ?? '')
      if (!split(at) && !split(at + phrase.length)) return at
    }
    return -1
  }
  const long = (s: string) => s.split(' ').length
  return {
    ...groundOf(text), sentences: sentences.filter(s => s.text.length <= RUN_ON),
    holds: phrase => find(small(phrase), low) >= 0,
    quote(said) {
      // A model closes its quote with a full stop where the document has a web address first.
      const at = long(said) >= FEWEST && long(said) <= MOST ? find(said.replace(/\.$/, ''), text) : -1
      const over = at < 0 ? [] : places.filter(p => p.from < at + said.length && at < p.to), whole = over.map(p => p.on.text).join(' ')
      if (!over.length || over.length > 2 || over.some(p => p.on.text.length > RUN_ON) || over[0].block !== over.at(-1)!.block) return null
      return long(whole) <= MOST ? groundOf(whole) : over.length === 1 && cutOf(said, over[0].on) ? groundOf(said) : null
    },
    link: url => links.get(bare(url)) ?? null,
  }
}
