// Numeric checks that can be made without asking another model. A match
// does not establish meaning. Both checkers still read the whole sentence.
import { stripMarkdownLinks } from './_text.js'

const NUMBER = /(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?/g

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
}
const currencies: Record<string, string> = { usd: '$', gbp: '£', eur: '€' }

/** Keep explicit units and the next words, if any. Avoid treating a
 *  version (GPT-5), a range (2025-26) or a link address as a signed fact. */
function figures(input: string): Figure[] {
  const text = stripMarkdownLinks(input).toLowerCase().replace(/https?:\/\/\S+/g, ' ').replace(/[*_`]/g, '')
  const out: Figure[] = []
  for (const match of text.matchAll(NUMBER)) {
    const at = match.index!
    const before = text.slice(Math.max(0, at - 14), at)
    const prefix = before.match(/(?:^|[^\p{L}\d])([-−+])?\s*(\$|€|£|usd|gbp|eur)?\s*([-−+])?\s*$/u)
    const negative = /[-−]/.test((prefix?.[1] || '') + (prefix?.[3] || ''))
    const currency = prefix?.[2] || ''
    const after = text.slice(at + match[0].length, at + match[0].length + 76).trimStart()
    const scale = after.match(/^(?:%|(?:per cent|percent|percentage|thousand|million|billion|trillion|mn|bn)\b)/)?.[0] || ''
    const words = after.slice(scale.length).trimStart().match(/^\p{L}+(?:\s+\p{L}+)?/u)?.[0] || ''
    // If the same label is present under a different value, the matching
    // digits elsewhere cannot rescue it. Paraphrases may share no label.
    const label = words.split(/\s+(?:and|or|at|of|for|to|on|with|from|in|by|is|are)$/)[0]!
    out.push({ value: (negative ? '-' : '') + decimal(match[0]), currency: currencies[currency] || currency,
      scale: scales[scale] || scale, label: label.length > 2 ? label : '' })
  }
  return out
}

/** A compound sentence can use several independent excerpts, in any order. */
export function missingFigures(line: string, passages: string[]): string[] {
  const required = figures(line)
  if (!required.length) return []
  const found = passages.flatMap(figures)
  return required.filter(want => {
    const named = want.label && found.some(f => f.label === want.label)
    return !found.some(f => f.value === want.value && f.scale === want.scale &&
      (!want.currency || f.currency === want.currency) && (!named || f.label === want.label))
  }).map(f => f.value)
}

export function figuresCovered(line: string, passages: string[]): boolean {
  return missingFigures(line, passages).length === 0
}
