// Receipts: the fact gate's checked quotes, ready to put on screen.
//
// Krish, 2026-09-25, on an Instagram ad he liked: "I really like this
// Instagram ad, the way it's designed and styled. I think it's really
// impactful." Its proof panels show the real thing (the tweet, the price
// table) above the presenter, with one highlight on the line that matters.
// The engine already holds that proof for every piece: the fact gate keeps,
// for each claim, the source's own words it found the claim in. A receipt is
// one of those passages, with where it came from, so a Short, a carousel or a
// web edition can show the source instead of asserting it.
//
// Only what passed, and only words a source actually said: a receipt's quote
// is a passage the gate found verbatim in a source on file. The web
// checker's evidence is its own rendering of a page and is never shown as a
// quote. Nothing here is written by a model.

import { citationUrl, figuresCovered, inOrder, norm, passageWords, quoteHolds, sourceWords, supportedClaim, type CheckedClaim, type FactCheck } from './_factGate.js'
import { stripMarkdownLinks } from './_text.js'
import type { Material } from './_content.js'

export interface Receipt {
  /** The piece's own sentence this receipt proves. */
  sentence: string
  /** The source's own words, one passage, verbatim, as the gate found them. */
  quote: string
  /** The same words with the page's markup taken out (link syntax, bold
   *  marks, optional section headings), for putting on screen. */
  display: string
  words: number
  /** Short enough to read on a phone screen in a beat (30 words or fewer). */
  fits_screen: boolean
  /** Under six words: a table cell or a dateline ("Output $0.50"), proof that
   *  needs its table or page around it on screen. */
  fragment: boolean
  source: { title: string | null; url: string | null }
  /** Checked against the source on file and on the web, or on file only. */
  checked: 'twice' | 'on_file'
  /** The passage came from the source's own text, not a summary of it. */
  primary: boolean
  kind: CheckedClaim['kind']
}

const SCREEN_WORDS = 30
const FRAGMENT_WORDS = 6

/** Keep the original heading when dropping it would leave an empty or
 *  misleading excerpt. The original Markdown remains available in quote. */
export function displayText(quote: string, required = ''): string {
  const clean = (s: string) => stripMarkdownLinks(s).replace(/\*\*|__|`/g, '').replace(/\s+/g, ' ').trim()
  const short = clean(quote.replace(/^\s*#{1,6}\s+.*$/gm, ' '))
  return short && figuresCovered(required, [short]) ? short : clean(quote.replace(/^\s*#{1,6}\s+/gm, ''))
}

/** Prefer one complete passage, otherwise take the shortest visible proof
 *  of this particular claim in a sentence with several separate facts. */
function bestPassage(c: CheckedClaim) {
  const passages = String(c.on_file.quote || '').split(' | ').map(p => p.trim()).filter(p => norm(p).length >= 12)
  const split = /\d/.test(displayText(c.claim)) && figuresCovered(c.claim, [c.sentence])
  for (const required of split ? [c.sentence, c.claim] : [c.sentence]) {
    const best = passages.map(quote => ({ quote, display: displayText(quote, required) }))
      .filter(p => p.display && figuresCovered(c.claim, [p.display]) && figuresCovered(required, [p.display]))
      .sort((a, b) => a.display.length - b.display.length)[0]
    if (best) return best
  }
  return null
}

/** Trace the whole passage. Corrected sources can share a long opening.
 *  Normalise each material once for all claims in this read. */
function sourceLookup(materials: Material[]) {
  const indexed = materials.filter(m => m.content && (!m.verbatim || citationUrl(m.url))).map(m => ({ m, words: sourceWords(m.content!) }))
  return (passage: string): Material | undefined => {
    const words = passageWords(passage)
    const matches = indexed.filter(item => inOrder(words, item.words)).map(item => item.m)
    return matches.find(m => m.verbatim && m.url) || matches.find(m => m.url) || matches[0]
  }
}

export function receipts(fc: FactCheck | null | undefined, materials: Material[]): Receipt[] {
  if (fc?.passed !== true || !Array.isArray(fc.claims)) return []
  const out: Receipt[] = []
  const sourceOf = sourceLookup(materials)
  for (const c of fc.claims) {
    if (!supportedClaim(c) || c.on_file.verdict !== 'supported') continue
    const passage = bestPassage(c)
    if (!passage) continue
    const { quote, display } = passage
    const m = sourceOf(quote)
    // Agreement with a fact is not attribution of these exact words.
    const webAgrees = c.independent.verdict === 'supported' && quoteHolds(quote, c.independent.evidence!, '')
    const url = m?.url || (webAgrees ? c.independent.url : null) || null
    if (!url && !m?.title) continue // a receipt with no source is an assertion
    const words = display.split(/\s+/).filter(Boolean).length
    out.push({
      sentence: c.sentence,
      quote,
      display,
      words,
      fits_screen: words <= SCREEN_WORDS,
      fragment: words < FRAGMENT_WORDS,
      source: { title: m?.title || null, url },
      checked: c.verdict === 'verified' ? 'twice' : 'on_file',
      primary: c.on_file.primary === true,
      kind: c.kind,
    })
  }
  return out
}
