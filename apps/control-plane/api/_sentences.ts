// A document cut into whole sentences, each an exact slice of it (2026-12-31).
//
// The answer over many documents (api/_researchAnswer.ts) shows sentences exactly as filed, so a cut in the wrong place is
// the one way it could change what a source says: "about $1." for "about $1.5 million", or half of a quotation. So a cut is
// made only where the end of a sentence is plain, and in any doubt the larger piece is kept:
//   - after . ! or ? with white space and then a capital letter, and never after a short or known abbreviation, an initial, the
//     number of a part ("Item 1.", "Note 3."), an ellipsis, or straight after a closing quotation mark (who said it may follow);
//   - never inside quotation marks or brackets, across paragraphs too when the quotation runs on. A mark with no partner
//     holds the rest of its paragraph (or, for a closing one, the start) together;
//   - never inside a short list, a block quotation or a short table, nor between one and the line that leads into it. A list
//     or a table past LIST_KEEP is cut between its items, and every item after the first carries the words it stands under
//     (`under`: the line that leads into the list, or that line and the table's header row), because "- Contoso lost $4
//     million." means the opposite under "These are false:". Where those words cannot be told, it stays whole;
//   - before and after a block between ``` marks, which stays whole: it holds code or data;
//   - before a "#" heading, and never between that heading and the sentence under it.
// A paragraph that ends without a full stop therefore runs into the next one. Marks written as codes ("&quot;") are not
// seen as marks. Pure.

export interface Sentence {
  start: number
  end: number
  text: string
  /** For an item cut from a long list or table: the words it stands under, as the document has them. Always show them with it. */
  under?: string
}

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

/** A list or a table up to this long stays whole. */
const LIST_KEEP = 600
/** The words a list stands under are shown whole or the list is not cut. */
const UNDER_MAX = 1_000

const space = (c: string | undefined) => c === undefined || /\s/.test(c)
const LIST_LINE = /^[ \t]*(?:(?:[-*•‣◦·–—+]|\(?(?:\d{1,3}|[A-Za-z]|[ivxIVX]{1,5})[.)])[ \t]|[>|])/

/** Items of one list or table that stand under the same words. */
interface ItemGroup { under: Range; items: number[]; to: number; cuts: number[] }

/** The stretches no cut may fall inside, in order of where they start, and the long lists that are cut between their items. */
function heldTogether(text: string): { held: Range[]; groups: ItemGroup[]; fences: number[] } {
  const out: Range[] = []
  const groups: ItemGroup[] = []
  const fences: number[] = []
  let fence = -1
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
  // A part is the items under one lead: a line of its own among the items, or one that ends in a colon, starts another.
  type Line = { at: number; end: number; indent: number; row: string }
  type Part = { under: Range; lines: Line[] }
  let list: { from: number; to: number; ended: boolean; since: number; parts: Part[]; quote: boolean } | null = null
  const close = () => {
    if (!list) return
    const { from, to, parts, quote } = list
    list = null
    const cut = to - from > LIST_KEEP && !quote ? parts.filter(p => p.lines.length).map((p): ItemGroup | null => {
      const table = p.lines[0]!.row.startsWith('|')
      if (table !== p.lines.every(l => l.row.startsWith('|')) && table) return null
      const top = Math.min(...p.lines.map(l => l.indent))
      if (p.lines[0]!.indent !== top) return null
      const lines = p.lines.filter(l => l.indent === top)
      // A table's header row, and the line of dashes under it, stand over every other row.
      const head = table ? (/^\|?[\s:|-]+$/.test(lines[1]?.row ?? '') ? 2 : 0) : 0
      if (table && !head) return null
      const under: Range = [p.under[0], head ? lines[head - 1]!.end : p.under[1]]
      const said = text.slice(...under).trim()
      return said && said.length <= UNDER_MAX ? { under, items: lines.slice(head).map(l => l.at), to, cuts: [] } : null
    }) : [null]
    if (cut.some(g => !g)) { out.push([from, to]); return }
    cut.forEach((g, i) => {
      g!.to = cut[i + 1]?.under[0] ?? to
      // The line that leads into another list never joins the item before it.
      g!.cuts = [...(i ? [g!.under[0]] : []), ...g!.items.slice(1)]
      const last = text.slice(0, g!.to).trimEnd().length
      if (!g!.items.length) { out.push([g!.under[0], g!.to]); return }
      // What leads into the list stays with its first item.
      g!.items.forEach((at, k) => out.push([k ? at : i ? g!.under[0] : Math.min(from, g!.under[0]), g!.items[k + 1] ? g!.items[k + 1]! - 1 : last]))
      groups.push(g!)
    })
  }
  let at = 0
  let lastWord = 0
  let paragraph = 0
  let afterBlank = true
  for (const line of text.split('\n')) {
    const end = at + line.length
    const blank = !line.trim()
    const mark = /^```/.test(line)
    if (mark || fence >= 0) {
      if (fence < 0) { close(); fence = at; fences.push(at) } else if (mark) { out.push([fence, end]); fences.push(end); fence = -1 }
      ;[lastWord, paragraph, afterBlank, at] = [end, end + 1, true, end + 1]
      continue
    }
    const item = LIST_LINE.test(line)
    const heading = /^#{1,6}\s/.test(line)
    if (heading) close()
    if (!blank && !item && (afterBlank || heading)) paragraph = at
    if (item) {
      list ??= { from: lastWord, to: end, ended: false, since: 0, parts: [{ under: [Math.min(paragraph, at), at], lines: [] }], quote: false }
      const part = list.parts.at(-1)!
      if (!part.lines.length) part.under[1] = at
      const row = line.trim()
      part.lines.push({ at, end, indent: line.length - line.trimStart().length, row })
      list.quote ||= row.startsWith('>')
      Object.assign(list, { to: end, ended: false, since: 0 })
    } else if (list && blank) list.ended = true
    else if (list) {
      if (/^\S/.test(line) && (list.ended || /:["”*_]*\s*$/.test(line)) && list.parts.at(-1)!.lines.length) list.parts.push({ under: [at, end], lines: [] })
      if (!list.ended) list.to = end
      else if (++list.since > 3) close()
    }
    if (list && /[.!?]["”’')\]]*\s*$/.test(line)) list.ended = true
    if (heading) {
      const next = text.slice(end, end + 400).search(/\S/)
      out.push([at, next < 0 ? text.length : end + next + 1])
    }
    if (!blank) lastWord = at + line.trimEnd().length - 1
    afterBlank = blank
    at = end + 1
  }
  close()
  if (fence >= 0) out.push([fence, text.length])
  return { held: out.sort((a, b) => a[0] - b[0]), groups, fences }
}

/** The text in whole sentences. Each is a slice of it, in order, and between them lies only white space. */
export function splitSentences(text: string): Sentence[] {
  // Marks and brackets inside a block of code or data pair with nothing outside it. The mask changes no length.
  const { held, groups, fences } = heldTogether(text.replace(/^```[\s\S]*?^```/gm, b => b.replace(/["“”„«»‘’'()[\]「」『』]/g, 'x')))
  const ends: number[] = [...groups.flatMap(g => g.cuts), ...fences]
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
  ends.sort((a, b) => a - b)
  const out: Sentence[] = []
  const push = (from: number, to: number) => {
    const piece = text.slice(from, to)
    const start = from + piece.length - piece.trimStart().length
    if (!piece.trim()) return
    while (g < groups.length && groups[g]!.to <= start) g++
    const group = groups[g]
    const under = group && group.items.length > 1 && start >= group.items[1]! ? { under: text.slice(...group.under).trim() } : {}
    out.push({ start, end: start + piece.trim().length, text: piece.trim(), ...under })
  }
  let start = 0
  let g = 0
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
