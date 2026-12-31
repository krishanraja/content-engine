// Is a claim held by its quote? (2026-12-31)
//
// The answer over many documents (api/_researchAnswer.ts) shows a claim only when this says yes. Two earlier versions
// listed what to refuse (names not in the quote, then figures, then figures in words), and wrong claims passed through
// whatever the list had left out. This one says what may be shown and refuses the rest, so a word or number it has
// never heard of ("umpteen", another script) is refused without a rule of its own:
//
//   1. Each clause of the claim is one unbroken run of a clause of the quote. It starts where that clause starts, or
//      after its "said", and stops only at the clause's end or before a word such as "in" or "by".
//   2. Only LINK_WORDS and SAYING may be added or left out along the way. They say nothing of who, what or how many.
//   3. A number is one word, read whole with its sign, currency, scale and per cent, in digits or in words, into one
//      normal form ("twenty-one" and "21" are 21, "$9.2bn" is "$9.2 billion", "third" and "3rd" are 3o). What cannot be
//      read keeps its own spelling, so only itself matches it.
//   4. A word with a capital is a name, and has its capital in the quote too.
//   5. A clause that denies or hedges ("not", "may") holds no claim that leaves that out.
//   6. One thing may be added: the one name of the sentences before, in front of a sentence that names nobody.
//
// It proves that the claim says what a stretch of its quote says, not that the stretch is the whole story: a sentence
// around it can change the meaning. It refuses most true claims put in other words than the quote's.
// tests/control-plane/research-claims.test.ts counts how many false claims it shows and how many true ones it refuses.

import { forMatch } from './_claimReader.js'

/** The only words a claim may add to its quote, or leave out of it. */
export const LINK_WORDS = ['the', 'a', 'an', 'its', 'their'] as const
const LINK = new Set<string>(LINK_WORDS)
const SAYING = new Set(['said', 'says', 'say', 'reported', 'reports', 'announced', 'that'])
/** A claim may stop before one of these. Before anything else it could stop half way: "twenty", "€40", "Fabrikam". */
const STOP_BEFORE = new Set(['in', 'on', 'for', 'with', 'by', 'to', 'from', 'at', 'since', 'after', 'before', 'during', 'until', 'which', 'who', 'that'])
const CLAUSE = new Set(['and', 'but', 'while', 'whereas', 'then'])
const DENIES = /^(?:not|no|never|none|nobody|nothing|neither|nor|without|cannot|denied|may|might|could|would|should|.*n't)$/

const ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ')
const TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split(' ')
const ORDINALS = 'zeroth first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth'.split(' ')
const cardinal = new Map([...ONES.map((w, i) => [w, i] as const), ...TENS.map((w, i) => [w, (i + 2) * 10] as const)])
const ordinal = new Map([...ORDINALS.map((w, i) => [w, i] as const), ...TENS.map((w, i) => [w.replace(/y$/, 'ieth'), (i + 2) * 10] as const)])
const NUMBER_WORD = /^(?:hundred|thousand|million|billion|trillion|dozen)s?$|^(?:once|twice|thrice|double|doubled|triple|tripled|half|halves|halved|quarter|quarters|tens|thirds|\w+(?:fths|xths|nths|hths)|\w+fold)$/
const FRACTION = /^(?:half|quarter|third)$/

interface Word { key: string; number?: string[]; capital?: boolean; title?: boolean; breakBefore?: boolean; stopBefore?: boolean }
interface Item extends Word { clause: number; sentence: number }

/** The words of a text in order, a number's parts marked as such. */
function words(text: string): Word[] {
  const spaced = forMatch(text).replace(/(?<!\p{N})[*_`]|[*_`](?!\p{N})/gu, '').replace(/⁄/g, '/')
    .replace(/(?<!\d)—|—(?!\d)/g, ' , ').replace(/\s*\b(?:per cent|percent)\b/gi, ' %').replace(/(?<=\p{N})\s*%/gu, ' %').replace(/(\p{Sc})\s+(?=\p{N})/gu, '$1')
  const out: Word[] = []
  let broken = true
  let stopped = false
  const push = (w: Word) => { out.push({ ...w, breakBefore: broken, stopBefore: stopped }); broken = stopped = false }
  for (const chunk of spaced.split(' ')) {
    const [, lead, body, trail] = chunk.match(/^([^\p{L}\p{N}\p{S}%&@#\-–−]*)(.*?)([^\p{L}\p{N}\p{S}%&@#]*)$/su)!
    const core = /^[-–−]+(?![\d\p{Sc}])/u.test(body) ? '' : body
    if (/[,;:.(\[]/.test(lead) || (body && !core)) broken = true
    if (core === '%') push({ key: '%', number: ['%'] })
    else if (/\p{N}/u.test(core)) {
      // A number alone in brackets can be a loss in accounts, so it is not read as the bare number.
      const whole = (lead.endsWith('(') && trail.startsWith(')') && !/\p{L}/u.test(core) ? `(${core})` : core).replace(/[–−]/g, '-').replace(/'s$/, '')
      const [, digits, rest] = whole.match(/^(\d[\d,]*(?:\.\d+)?)-(\p{L}[\p{L}-]*)$/u) ?? [, whole, '']
      push({ key: digits!, number: readDigits(digits!) })
      for (const w of rest!.split('-').filter(Boolean)) push(plain(w))
    } else for (const w of core.split(/[-–−/]/).filter(Boolean)) push(plain(w))
    if (/[,;:.!?)\]…]/.test(trail) || (!core && trail)) broken = true
    if (/[;.!?]/.test(trail)) stopped = true
  }
  return out
}

function plain(raw: string): Word {
  const bare = raw.replace(/'s$/i, '')
  const key = bare.toLowerCase()
  const isNumber = cardinal.has(key) || ordinal.has(key) || NUMBER_WORD.test(key) || /^[IVXLC]{2,}$/.test(bare)
  return { key, number: isNumber ? [key] : undefined, capital: !isNumber && /[\p{Lu}\p{Lt}\p{Lo}]/u.test(bare), title: /^\p{Lu}[^\p{Lu}]*$/u.test(bare) }
}

/** "$9.2bn" is $9.2 and billion; "3rd" is 3o; anything else with a digit in it ("Q3", "10-15", "1/2") is left as it is. */
function readDigits(s: string): string[] {
  const nth = s.match(/^(\d+)(?:st|nd|rd|th)$/i)
  if (nth) return [`${nth[1]}o`]
  const m = s.match(/^([-+]?)((?:us)?\p{Sc})?([-+]?)(\d+|\d{1,3}(?:,\d{3})+)(\.\d+)?(bn|mn|tn|[kmbt])?$/iu)
  // "5m" alone may be metres.
  if (!m || (m[6]?.length === 1 && !m[2])) return [s]
  const scale = { k: 'thousand', m: 'million', b: 'billion', t: 'trillion' }[(m[6] ?? '')[0]?.toLowerCase() ?? '']
  return [m[1]! + (m[2] ?? '').toLowerCase().replace('us', '') + m[3] + m[4]!.replace(/,/g, '') + (m[5] ?? ''), ...(scale ? [scale] : [])]
}

/** One normal form for the parts of one number. Words up to 999 become digits; the rest keep their order and spelling. */
function normalForm(parts: string[]): string {
  const out: string[] = []
  let sum: number | null = null
  let room = 0
  const flush = () => { if (sum !== null) out.push(String(sum)); sum = null; room = 0 }
  for (const p of parts) {
    const n = cardinal.get(p) ?? ordinal.get(p)
    if (n !== undefined) {
      if (!(sum !== null && n > 0 && n < room)) { flush(); sum = 0 }
      sum = (sum ?? 0) + n
      room = n >= 20 ? 10 : 0
      if (ordinal.has(p)) { const nth = `${sum}o`; sum = null; flush(); out.push(nth) }
    } else if (p === 'hundred' && sum !== null && sum > 0 && sum < 100) { sum *= 100; room = 100 } else { flush(); out.push(p.replace(/^(thousand|million|billion|trillion)s$/, '$1')) }
  }
  flush()
  return out.join(' ')
}

/** Words with each whole number as one item, and the clause every item is in. */
function read(text: string): Item[] {
  const ws = words(text)
  const out: Item[] = []
  let clause = 0
  let sentence = 0
  for (let i = 0; i < ws.length; i++) {
    const w = ws[i]!
    // Between two names a comma or "and" is a list: what is said of both may not be true of one.
    const list = !w.stopBefore && out.at(-1)?.capital && (w.capital || (CLAUSE.has(w.key) && ws[i + 1]?.capital))
    if ((w.breakBefore || CLAUSE.has(w.key)) && !list && !(CLAUSE.has(out.at(-1)?.key ?? '') && !w.stopBefore)) clause++
    if (w.stopBefore) sentence++
    if (!w.number) { out.push({ ...w, clause, sentence }); continue }
    const parts = [...w.number]
    for (;;) {
      const [a, b, c] = [ws[i + 1], ws[i + 2], ws[i + 3]]
      if (a?.number && !a.breakBefore) { parts.push(...a.number); i += 1 }
      // "a hundred and twenty", "10 to 15", "nine and a half"
      else if (/^(?:and|to|or)$/.test(a?.key ?? '') && !a!.breakBefore && b?.number && !b.breakBefore) {
        parts.push(...(a!.key === 'and' && /^(?:hundred|thousand)$/.test(parts.at(-1)!) ? [] : [a!.key]), ...b.number)
        i += 2
      }
      else if (a?.key === 'and' && !a.breakBefore && /^(?:a|one)$/.test(b?.key ?? '') && FRACTION.test(c?.key ?? '')) { parts.push('and', c!.key); i += 3 }
      else break
    }
    out.push({ key: normalForm(parts), number: parts, clause, sentence })
  }
  return out
}

const isLink = (w: Item) => LINK.has(w.key) && !w.capital

/** Whether a run of a claim's words is a run of the quote's from its first word on, and stops where it may. */
function runs(claim: Item[], held: Item[]): boolean {
  let j = 0
  for (const w of claim) {
    while (j < held.length && held[j]!.key !== w.key && (isLink(held[j]!) || SAYING.has(held[j]!.key))) j++
    const h = held[j]
    // "Revenue rose" may open a claim whose quote says "revenue rose", but "Target" is not "the target".
    const opens = w === claim[0] && w.title && !LINK.has(held[j - 1]?.key ?? '')
    if (h?.key === w.key && !!h.number === !!w.number && (!w.capital || h.capital || opens)) j++
    else return false
  }
  return j === held.length || STOP_BEFORE.has(held[j]!.key)
}

/** Whether the quote holds the claim. Pure. */
export function holds(claim: string, quote: string): boolean {
  const held = read(quote)
  const said = read(claim)
  // The capital that opens a sentence makes no name of "The". "IT" is one.
  for (const w of [...said, ...held]) if (w.title && LINK.has(w.key)) w.capital = false
  const parts = [...new Set(held.map(w => w.clause))].map(c => held.filter(w => w.clause === c))

  const drawn = (words: Item[], part: Item[], opening: boolean): boolean => {
    const joins = CLAUSE.has(words[0]!.key)
    if (joins && words[0]!.key !== part[0]!.key) return false
    const claimed = words.slice(joins ? 1 : 0).filter(w => !isLink(w))
    const from = part.slice(CLAUSE.has(part[0]!.key) ? 1 : 0)
    if (!claimed.length) return false
    if (part.some(h => DENIES.test(h.key) && !h.capital && !words.some(w => w.key === h.key))) return false
    if (held.some(h => h.sentence === part[0]!.sentence && /^(?:if|unless)$/.test(h.key) && !said.some(w => w.key === h.key))) return false
    // After "said" or "said that", never after "untrue that" or "falsely said".
    const starts = [0, ...from.flatMap((h, k) => SAYING.has(h.key) && h.key !== 'that' && !/ly$/.test(from[k - 1]?.key ?? '') ? [k + 1] : [])]
    if (starts.some(k => runs(claimed, from.slice(k)))) return true
    // "Northwind signed a lease. The lease is worth $9." holds "The Northwind lease is worth $9."
    const sentence = part[0]!.sentence
    const before = held.filter(w => w.sentence < sentence && w.capital)
    const size = before.length
    const one = size > 0 && before.every((w, k) => !k || held.indexOf(w) === held.indexOf(before[k - 1]!) + 1)
    return opening && one && held.find(w => w.sentence === sentence) === part[0] && LINK.has(part[0]!.key) && !held.some(w => w.sentence === sentence && w.capital)
      && claimed.length > size && before.every((w, k) => claimed[k]!.capital && claimed[k]!.key === w.key) && runs(claimed.slice(size), from)
  }

  // The claim's clauses follow one another as the quote's do.
  let at: number[] = []
  for (const [n, clause] of [...new Set(said.map(w => w.clause))].entries()) {
    const words = said.filter(w => w.clause === clause)
    at = parts.flatMap((part, k) => (!n || at.includes(k - 1)) && drawn(words, part, !n) ? [k] : [])
    if (!at.length) return false
  }
  return said.length > 0
}
