// A document cut into whole sentences, each an exact slice of it (2026-12-31).
//
// The answer over many documents (api/_researchAnswer.ts) shows sentences exactly as filed, so a cut in the wrong place is
// the one way it could change what a source says: "about $1." for "about $1.5 million", or half of a quotation. So a cut is
// made only where the end of a sentence is plain, and in any doubt the larger piece is kept:
//   - after . ! or ? with white space and then a capital letter, and never after a short or known abbreviation, an initial, the
//     number of a part ("Item 1.", "Note 3."), an ellipsis, or straight after a closing quotation mark (who said it may follow);
//   - never inside quotation marks or brackets, across paragraphs too when the quotation runs on. A mark with no partner
//     holds the rest of its paragraph (or, for a closing one, the start) together;
//   - never inside a list, a block quotation or a table, nor between one and the line that leads into it;
//   - before a "#" heading, and never between that heading and the sentence under it.
// A paragraph that ends without a full stop therefore runs into the next one. Marks written as codes ("&quot;") are not
// seen as marks. Pure.

export interface Sentence { start: number; end: number; text: string }

const SHORT = new Set(('mr mrs ms mx dr prof sr jr st rev hon gen col capt lt sgt gov sen rep pres supt maj adm cmdr messrs esq inc ltd llc plc corp co cos bros ' +
  'assn dept div univ intl natl govt est approx appx ca vs etc al no nos vol vols pp para paras sec secs fig figs ch art arts ed eds min max avg ' +
  'jan feb mar apr jun jul aug sep sept oct nov dec mon tue tues wed thu thur thurs fri sat sun ave blvd rd hwy ft lb lbs oz in mil bil tr bn mn tn ' +
  'assoc asst exec comm commr commn admin amer educ tech elec corpn coop consol conf cong dist dir econ eng engr exch fed indus insp inst invest lieut ' +
  'legis mem metro org prelim proc prod prop publ reg sci secy serv soc supp surg temp transp treas util vet ' +
  'incl excl ext tel ref refs ser suppl ver viz cf op cit ibid pt pts mt phd calif mass penn conn ariz colo tex wash minn wis ill ind mich ' +
  'okla tenn ala ark dak del fla ida kans kan mont neb nebr nev ore oreg wyo miss').split(' '))

/** Whether the word a full stop follows may be shortened, so that the stop may not end a sentence. */
function mayBeShort(token: string): boolean {
  const word = token.replace(/^[^\p{L}\p{N}\p{Sc}]+/u, '').split(/[-–—/(]/).at(-1)!
  if (!/[\p{L}\p{N}]/u.test(word)) return true
  if (!/^[\p{L}.'’&]+$/u.test(word)) return false
  return word.includes('.') || word.length === 1 || SHORT.has(word.toLowerCase()) || !/[aeiouy\u0080-\uffff]/i.test(word) || (word.length <= 3 && /^\p{Lu}/u.test(word))
}

/** Text that ends in the number of a named part, which its title often follows: "Item 1A. Risk Factors". */
const PART_NUMBER = /(?<!\p{L})(?:item|note|section|version|part|chapter|article|exhibit|appendix|schedule|table|figure|rule|step)s?\s+(?:\d[\d.]*[a-z]?|[ivxlc]+)$/iu

type Range = [from: number, to: number]

/** How far a mark or bracket with no partner is followed. Some files have no paragraphs, and one stray mark would otherwise
 *  hold a whole filing together. A quotation longer than this is cut like other text past it. */
const REACH = 6_000

const space = (c: string | undefined) => c === undefined || /\s/.test(c)
const LIST_LINE = /^[ \t]*(?:(?:[-*•‣◦·–—+]|\(?(?:\d{1,3}|[A-Za-z]|[ivxIVX]{1,5})[.)])[ \t]|[>|])/

/** The stretches no cut may fall inside, in order of where they start. */
function heldTogether(text: string): Range[] {
  const out: Range[] = []
  const breaks = [...text.matchAll(/\n[ \t\r]*\n/g)].map(m => m.index)
  const paragraphs: Range[] = [0, ...breaks].map((from, i) => [from, breaks[i] ?? text.length])

  // Quotations in double marks. A mark's side is read from what stands beside it, so one missing mark never turns the rest inside out.
  let open: { at: number; paragraph: number; depth: number; low: boolean; closed: number } | null = null
  // One that is not closed holds what it can reach, and at least to the last closing mark it met.
  const unclosed = (o: { at: number; paragraph: number; closed: number }) => out.push([o.at, Math.max(o.closed, Math.min(paragraphs[o.paragraph]![1], o.at + REACH))])
  // Brackets and single marks stay inside a paragraph, except a single-marked quotation whose next one opens with the mark again.
  let singleFrom = -1
  for (const [n, [from, to]] of paragraphs.entries()) {
    const first = from + (text.slice(from, to).match(/^\s*/)?.[0].length ?? 0)
    const brackets: number[] = []
    let single = -1
    let lastSingle = -1
    // An apostrophe and a closing mark look the same, so a quotation is taken to run to the last one before the next opens.
    const endSingle = (paragraphEnds: boolean) => {
      if (single < 0) return
      const closed = lastSingle > single
      const at = single === first && singleFrom >= 0 ? singleFrom : single
      out.push([at, closed ? lastSingle + 1 : Math.min(to, single + REACH)])
      singleFrom = paragraphEnds && !closed ? at : -1
    }
    for (let i = from; i < to; i++) {
      const c = text[i]!
      if ('([「『'.includes(c)) brackets.push(i)
      else if (')]」』'.includes(c)) { const at = brackets.pop(); if (at !== undefined && !brackets.length) out.push([at, i + 1]) }
      else if ('"“”„«»'.includes(c)) {
        if (open && i - open.at > REACH) { unclosed(open); open = null }
        const before = text[i - 1]
        const after = text[i + 1]
        const opens: boolean = c === '„' || c === '«' ? true : c === '”' || c === '»' ? false : c === '“' ? !(open?.low && !space(before))
          : space(before) !== space(after) ? space(before) : /[([*_—–-]/.test(before ?? '') || (space(before) && !open)
        if (opens) {
          if (!open) open = { at: i, paragraph: n, depth: 1, low: c === '„', closed: 0 }
          else if (open.paragraph === n) open.depth++
          else if (i === first) { open.paragraph = n; open.depth = 1 }
          else { unclosed(open); open = { at: i, paragraph: n, depth: 1, low: c === '„', closed: 0 } }
        } else if (!open) out.push([Math.max(from, i - REACH), i + 1])
        else if (--open.depth <= 0) { out.push([open.at, i + 1]); open = null }
        else open.closed = i + 1
      } else if (c === '‘' || c === "'" || c === '’') {
        const inWord = /[\p{L}\p{N}]/u.test(text[i + 1] ?? '')
        if (c === '‘' || (c === "'" && inWord && !/[\p{L}\p{N}]/u.test(text[i - 1] ?? ''))) { endSingle(false); single = i }
        else if (single >= 0 && i - single <= REACH && !inWord && !space(text[i - 1])) lastSingle = i
      }
    }
    for (const b of brackets) out.push([b, Math.min(to, b + REACH)])
    endSingle(true)
  }
  if (open) unclosed(open)

  // Lists with the line that leads into them, and headings with what they head.
  // An item runs on until a line that ends in a full stop or a blank one, and a few lines later the list may still go on.
  let list: { from: number; to: number; ended: boolean; since: number } | null = null
  let at = 0
  let lastWord = 0
  for (const line of text.split('\n')) {
    const end = at + line.length
    const blank = !line.trim()
    const item = LIST_LINE.test(line)
    if (item) list = { from: list?.from ?? lastWord, to: end, ended: false, since: 0 }
    else if (list && blank) list.ended = true
    else if (list && !list.ended) list.to = end
    else if (list && ++list.since > 3) { out.push([list.from, list.to]); list = null }
    if (list && /[.!?]["”’')\]]*\s*$/.test(line)) list.ended = true
    if (/^#{1,6}\s/.test(line)) {
      const next = text.slice(end, end + 400).search(/\S/)
      out.push([at, next < 0 ? text.length : end + next + 1])
    }
    if (!blank) lastWord = at + line.trimEnd().length - 1
    at = end + 1
  }
  if (list) out.push([list.from, list.to])
  return out.sort((a, b) => a[0] - b[0])
}

/** The text in whole sentences. Each is a slice of it, in order, and between them lies only white space. */
export function splitSentences(text: string): Sentence[] {
  const held = heldTogether(text)
  const ends: number[] = []
  for (const m of text.matchAll(/[.!?]+|\n(?=#{1,6}\s)/g)) {
    const at = m.index
    if (m[0] === '\n') { ends.push(at); continue }
    let end = at + m[0].length
    while (/["”’'»“*_)\]]/.test(text[end] ?? '')) end++
    // A closing mark may be followed by who said it, so only a new paragraph ends the sentence there.
    const quoted = /["”’'»“]/.test(text.slice(at + m[0].length, end))
    for (;;) { const note = text.slice(end, end + 5).match(/^\[\d{1,3}\]/); if (!note) break; end += note[0].length }
    if (!space(text[end])) continue
    let next = end
    while (next < text.length && space(text[next])) next++
    if (next < text.length && !/^[*_"“„‘'«([]*\p{Lu}/u.test(text.slice(next, next + 12))) continue
    if (quoted && !/\n[ \t\r]*\n/.test(text.slice(end, next))) continue
    const lead = text.slice(Math.max(0, at - 40), at)
    const word = lead.match(/\S*$/)![0]
    if (m[0][0] === '.' ? m[0].length > 1 || mayBeShort(word) || PART_NUMBER.test(lead) : /^\p{Lu}/u.test(word)) continue
    ends.push(end)
  }
  const out: Sentence[] = []
  const push = (from: number, to: number) => {
    const piece = text.slice(from, to)
    const start = from + piece.length - piece.trimStart().length
    if (piece.trim()) out.push({ start, end: start + piece.trim().length, text: piece.trim() })
  }
  let start = 0
  let k = 0
  let reach = 0
  for (const end of ends) {
    while (k < held.length && held[k]![0] < end) reach = Math.max(reach, held[k++]![1])
    if (end < reach) continue
    push(start, end)
    start = end
  }
  push(start, text.length)
  return out
}
