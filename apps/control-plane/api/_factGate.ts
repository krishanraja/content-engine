import { validCheck } from './_checkedTime.js'
import { FORECAST_RULE } from '../../../packages/contracts/src/whys.js'
// The fact gate.
//
// Krish, 2026-09-25, after the engine's first draft of piece 2 shrank Cisco's
// $900 million a year to "close to a million dollars" and gave Anthropic one
// model in 2024 when it sold three: "Stats and facts need to probably be passed
// through a separate verification gate using perplexity or something, we
// cannot afford even a chance of factual errors slipping in."
//
// So a piece cannot go to review, be approved or be published until every
// checkable claim in its exact current body has been verified, twice where it
// can be, by checkers that never saw the writer's reasoning:
//
//   1. On file. A model finds the claim in the sources the piece was written
//      from and must return the passage VERBATIM. The quote is then checked
//      against the source text in code, and every number in the claim must
//      appear in it. A paraphrase, or a quote the sources do not contain,
//      counts as not found. The model cannot vouch for a claim; only text can.
//   2. Independently. Perplexity checks the claim against the live web, with
//      citations. Without its key the Exa or Brave search is judged instead,
//      and with none of the three the gate cannot pass at all.
//
// A mechanical sweep backs up the model that lists the claims: every sentence
// is either checked or set aside as an opinion, analogy, scenario or labelled
// inference, and a sentence with a number is set aside only when it is a
// labelled scenario, guess or inference, and then flagged. A piece makes no
// prediction (Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys;
// get rid of everything that suggests predictions, calls, dated, odds or
// scores"), so a forecast on the piece's own account is checked like any other
// claim, never waved through as the piece's own prediction.
//
// The gate is honest about its limit. Two checkers that agree can both be
// wrong, so the claim table goes to Krish with each verdict, its quote and
// its link, and "one source" is said wherever there was one.

import { createHash } from 'node:crypto'
import { readMaterials, sanitizeVoice } from './_content.js'
import { stripMarkdownLinks } from './_text.js'
import { figuresCovered, markAmounts, missingFigures, numbersIn } from './_figures.js'
export { figuresCovered, numbersIn } from './_figures.js'

export type ClaimKind = 'number' | 'date' | 'quote' | 'attribution' | 'event' | 'name' | 'other' | 'unclassified'
export type OnFileVerdict = 'supported' | 'contradicted' | 'not_found'
export type IndependentVerdict = 'supported' | 'contradicted' | 'unclear' | 'unavailable'
export type ClaimVerdict = 'verified' | 'verified_on_file' | 'verified_web' | 'contradicted' | 'unverified'

export interface Claim {
  sentence: string
  claim: string
  kind: ClaimKind
}

export interface CheckedClaim extends Claim {
  /** primary: every passage is in a verbatim excerpt of the source itself,
   *  not only in a summary someone wrote of it. */
  on_file: { verdict: OnFileVerdict; quote: string | null; note: string | null; primary?: boolean }
  independent: { verdict: IndependentVerdict; evidence: string | null; url: string | null; checker: string | null; correct_value: string | null }
  verdict: ClaimVerdict
  /** When this verdict was earned on an earlier run and carried, unchanged,
   *  into this one (carryForward below): that run's time. */
  carried_from?: string
}

export interface FactCheck {
  version: 1
  ran_at: string
  body_hash: string
  independent_checker: string | null
  claims: CheckedClaim[]
  set_aside: Array<{ sentence: string; reason: string }>
  passed: boolean
  blocking: number
  single_source: number
  /** How many sentences the second look read, and how many it never answered
   *  (each of those stayed a claim). */
  second_look?: { sentences: number; unanswered: number; carried?: number }
  /** How many sentences kept the result an earlier run gave them, because
   *  their words and the piece's sources had not changed (carryForward). */
  carried?: number
  /** How many new claims this run left for the next one, because a run
   *  checks at most a fixed number of new claims (splitFresh). */
  unchecked?: number
  /** Lines Krish read and passed in his own words (guard G9, signOff below). */
  signed_off?: SignOff[]
}

// ── Krish signs off a line the checker could not match (guard G9) ──────────
//
// Krish, 2026-10-18, with nine lines of the Friday piece left blocking after
// four paid runs (an analogy, "last month", a ratio the checker would not
// divide): stop the paid runs and read them himself. A line he passes in his
// own words stops blocking, for this exact sentence only: change a word and it
// blocks again. His words are kept beside it, so the claim table shows who
// passed it and why. Nothing here calls a model.

export interface SignOff {
  sentence: string
  /** His words, as he said or wrote them. */
  said: string
  at: string
  decided_by: 'Krish'
  /** The checker's verdict he overruled, kept for the record. */
  verdict: ClaimVerdict
}

/** The failing claims his sign-offs do not cover. */
export function stillBlocking(fc: Pick<FactCheck, 'claims' | 'signed_off'>): CheckedClaim[] {
  const passed = new Set((fc.signed_off || []).map(s => sentenceKey(s.sentence)))
  return fc.claims.filter(c => c.verdict === 'contradicted' || (!PASSING.has(c.verdict) && !passed.has(sentenceKey(c.sentence))))
}

/** Adds his sign-off of named lines to a check. Each line must be one this
 *  check holds as blocking; anything else is refused, with the reason. */
export function signOff(
  fc: FactCheck,
  lines: Array<{ sentence: string; said: string }>,
  at = new Date().toISOString(),
): { ok: true; fact_check: FactCheck } | { ok: false; error: string } {
  if (!lines.length) return { ok: false, error: 'Name at least one line to sign off.' }
  const blocking = new Map(fc.claims.filter(c => !PASSING.has(c.verdict)).map(c => [sentenceKey(c.sentence), c]))
  const kept = new Map((fc.signed_off || []).map(s => [sentenceKey(s.sentence), s]))
  for (const line of lines) {
    const said = String(line?.said || '').trim()
    if (!said) return { ok: false, error: 'Each line needs his words in "said".' }
    const claim = blocking.get(sentenceKey(String(line?.sentence || '')))
    if (!claim) return { ok: false, error: `Not a blocking line of this check: "${String(line?.sentence || '').slice(0, 120)}"` }
    // Krish, 2026-10-18: a line the evidence contradicts is fixed, never
    // signed off. Only a line the checker could not match may be passed.
    if (fc.claims.some(c => c.verdict === 'contradicted' && sentenceKey(c.sentence) === sentenceKey(claim.sentence))) return { ok: false, error: `The sources contradict this line, so it cannot be signed off; change the line: "${claim.sentence.slice(0, 120)}"` }
    kept.set(sentenceKey(claim.sentence), { sentence: claim.sentence, said, at, decided_by: 'Krish', verdict: claim.verdict })
  }
  return { ok: true, fact_check: { ...fc, signed_off: [...kept.values()] } }
}

/** A new run keeps the sign-offs whose exact sentence still blocks in it. */
export function carrySignOffs(prior: FactCheck | undefined, next: FactCheck): FactCheck {
  const keys = new Set(next.claims.filter(c => !PASSING.has(c.verdict)).map(c => sentenceKey(c.sentence)))
  for (const claim of next.claims) if (claim.verdict === 'contradicted') keys.delete(sentenceKey(claim.sentence))
  const kept = (prior?.signed_off || []).filter(s => keys.has(sentenceKey(s.sentence)))
  return kept.length ? { ...next, signed_off: kept } : next
}

export const FACT_GATE_VERSION = 1 as const

/** Explicit human adjudication of a disputed verdict. Never changes the
 * automated check or carries across a new body, source set or checker run. */
export interface ManualFactReview {
  id: string
  sentence: string
  decided_by: 'Krish'
  said: string
  reason: string
  at: string
  body_hash: string
  run_at: string
  sources_hash: string
  original_claim: CheckedClaim
  evidence: { material_id: string; url: string; quote: string; content_hash: string }
}

export function reviewContradiction(meta: Record<string, any>, body: string, input: Record<string, unknown>, at = new Date().toISOString()):
  { ok: true; review: ManualFactReview } | { ok: false; error: string } {
  const fc = meta.fact_check as FactCheck | undefined
  if (!fc || fc.body_hash !== bodyHash(body) || input.expected_body_hash !== fc.body_hash || input.expected_run_at !== fc.ran_at || input.expected_sources_hash !== sourcesHash(meta))
    return { ok: false, error: 'The article, sources or checker run changed. Read the current evidence before reviewing.' }
  if (input.decided_by !== 'Krish' || typeof input.said !== 'string' || !input.said.trim() || typeof input.reason !== 'string' || !input.reason.trim())
    return { ok: false, error: 'Manual review requires Krish, his exact approval words, and the evidence-based reason.' }
  const matches = (Array.isArray(fc.claims) ? fc.claims : []).filter(c => c?.sentence === input.sentence && c?.verdict === 'contradicted'
    && (input.claim === undefined || c.claim === input.claim))
  if (matches.length > 1) return { ok: false, error: 'This sentence has more than one disputed claim. Name the exact claim being reviewed.' }
  const claim = matches[0]
  if (!claim) return { ok: false, error: 'Name one exact contradicted sentence from this checker run.' }
  const material = readMaterials(meta).find(m => m.id === input.material_id)
  const quote = typeof input.quote === 'string' ? input.quote.trim() : ''
  if (!material?.verbatim || !citationUrl(material.url) || !material.url?.startsWith('https://') || !quote
    || !material.content?.includes(quote) || !quoteHolds(quote, material.content, claim.claim))
    return { ok: false, error: 'Evidence must quote a filed HTTPS source verbatim and include the figures in this claim.' }
  const values = { sentence: claim.sentence, decided_by: 'Krish' as const, said: input.said.trim(), reason: input.reason.trim(), body_hash: fc.body_hash,
    run_at: fc.ran_at, sources_hash: sourcesHash(meta), original_claim: structuredClone(claim),
    evidence: { material_id: material.id, url: material.url, quote, content_hash: bodyHash(material.content) } }
  return { ok: true, review: { ...values, at, id: bodyHash(JSON.stringify(values)) } }
}

export function activeManualReviews(meta: Record<string, any>): ManualFactReview[] {
  const fc = meta.fact_check as FactCheck | undefined
  if (!fc || !Array.isArray(fc.claims) || !Array.isArray(meta.fact_manual_reviews)) return []
  return meta.fact_manual_reviews.filter((r: ManualFactReview) => {
    if (!r || r.decided_by !== 'Krish' || !validCheck(r.at) || typeof r.said !== 'string' || !r.said.trim()
      || typeof r.reason !== 'string' || !r.reason.trim() || !r.evidence || r.body_hash !== fc.body_hash || r.run_at !== fc.ran_at || r.sources_hash !== sourcesHash(meta)) return false
    const claim = fc.claims.find(c => c?.sentence === r.sentence && c?.verdict === 'contradicted'
      && JSON.stringify(c) === JSON.stringify(r.original_claim))
    const material = readMaterials(meta).find(m => m.id === r.evidence.material_id)
    return !!claim && material?.verbatim === true && material.url === r.evidence.url && citationUrl(material.url) && material.url.startsWith('https://')
      && typeof r.evidence.quote === 'string' && !!material.content?.includes(r.evidence.quote)
      && quoteHolds(r.evidence.quote, material.content, claim.claim) && bodyHash(material.content) === r.evidence.content_hash
  })
}

export function effectiveBlocking(meta: Record<string, any>): CheckedClaim[] {
  const reviewed = new Set(activeManualReviews(meta).map(r => JSON.stringify(r.original_claim)))
  return stillBlocking(meta.fact_check).filter(c => !reviewed.has(JSON.stringify(c)))
}
export const PASSING: ReadonlySet<ClaimVerdict> = new Set(['verified', 'verified_on_file', 'verified_web'])

/** The hash a check is pinned to. It is taken over the text as save-draft
 *  will store it (sanitizeVoice only swaps dashes for commas), so a checked
 *  draft stays checked through that save, and any change to a word or a
 *  number breaks the match. Until 2026-11-24 it read the number after "How
 *  sure we are:" as a placeholder; a piece makes no prediction now, so every
 *  number is hashed as written. */
export function bodyHash(body: string): string {
  const text = sanitizeVoice(String(body ?? '')).trim()
  return createHash('sha256').update(text).digest('hex')
}

/** Lowercase, straight quotes and apostrophes, no markdown emphasis or link
 *  syntax ("[2025 filing](https://...)" reads "2025 filing"), one space. */
export function norm(s: string): string {
  return stripMarkdownLinks(String(s || ''))
    .toLowerCase()
    .replace(/[‘’‛′]/g, "'")
    .replace(/[“”‟″]/g, '"')
    .replace(/[*_`]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

/** Sentences of a markdown body, headings left out. */
export function sentences(body: string): string[] {
  const out: string[] = []
  for (const block of String(body || '').split(/\n{2,}/)) {
    // Drop heading LINES, not blocks: a heading followed by text on the next
    // line is one block, and skipping it would hide that text from the sweep.
    const b = block.split('\n').filter(l => !/^\s*#{1,6}\s/.test(l)).join('\n').trim()
    if (!b) continue
    for (const s of b.replace(/\n/g, ' ').split(/(?<=[.!?]["”’)]?)\s+(?=["“‘(]?[A-Z0-9$£€])/)) {
      const t = s.trim()
      if (t) out.push(t)
    }
  }
  return out
}

/** A section label is not prose, but a headline can itself assert a
 *  count, price or percentage. Include those in every pass, from the free
 *  estimate to ledger reuse. Ignore outline numbering and the 5 Whys label. */
function factLines(body: string): string[] {
  const lines = sentences(body)
  for (const heading of String(body || '').matchAll(/^[ \t]*#{1,6}[ \t]+(.+)$/gm)) {
    const text = heading[1].trim().replace(/^(?:why\s+)?\d+[.):]\s+/i, '')
    const visible = norm(text)
    if (/^(?:(?:the )?5 whys\b\D*|(?:why\s+)?\d+[.)]?)$/.test(visible)) continue
    if (/(?<![\p{L}\d.-])[-−+]?\d/u.test(visible)) lines.push(text)
  }
  return lines
}

/** The heading a sentence sits under, so a line read on its own ("First sign:
 *  the model picker disappears") is read as part of THE FORKS, a scenario. */
export function sectionOf(body: string, sentence: string): string {
  const at = String(body || '').indexOf(String(sentence || '').slice(0, 60))
  if (at < 0) return ''
  const before = body.slice(0, at).split('\n').filter(l => /^\s*#{1,6}\s/.test(l))
  return before.length ? before[before.length - 1].replace(/^\s*#{1,6}\s*/, '').trim() : ''
}

/** Reads like something that has not happened yet, or like a labelled guess:
 *  the forward-looking word list, kept as an honesty check. A piece makes no
 *  prediction (Ruling, Krish, 2026-11-24), so a sentence this reads as a
 *  forecast is flagged in the reason it is set aside with, and one with a
 *  number in it is checked as a claim unless it is labelled (labelledAside):
 *  it is never set aside as the piece's own prediction. House rule R1 tells every writer "A guess is marked as a
 *  guess", so "our guess" is a label here too. */
export function readsAsForecast(sentence: string): boolean {
  return /\b(will|would|could|might|may|if|bet|call|forecast|predict|scenario|inference|guess|guesses|guessing|we think|our read|going to|\w+['’]ll|by (?:\d{1,2} )?(?:january|february|march|april|may|june|july|august|september|october|november|december)?\s*\d{4})\b/i.test(sentence)
}

/** A label written into the sentence itself ("Scenario one:", "Our guess:",
 *  "our read", "an inference"), the way house rule R1 asks a guess to be
 *  marked. Every word here is also in readsAsForecast. */
const LABEL = /\b(scenario|guess|guesses|guessing|inference|our read)\b/i
/** The reasons the lister and the second look give a labelled sentence. */
const LABEL_REASON = /\b(scenarios?|label+ed[_ ]inference)\b/i
/** A heading that marks its whole section as scenarios or labelled guesses:
 *  TIMELINE's forks and the "Where it goes" scenarios _judges/expand.ts asks for. */
const LABEL_SECTION = /\b(scenarios?|forks?|possible futures?|guess(?:es)?|inference|where (?:it|this) (?:goes|could go))\b/i

/** Whether a set-aside sentence is a labelled scenario, guess or inference,
 *  as R1, TIMELINE and _judges/expand.ts ask the writers for: labelled in its
 *  own words, or given a scenario or labelled_inference reason under a
 *  heading that labels the section. Such a sentence may carry a number and
 *  still be set aside, flagged. A forecast made on the piece's own account
 *  ("By 30 June 2027, X happens.") carries no label, so its number is checked
 *  as a claim. */
export function labelledAside(sentence: string, reason = '', section = ''): boolean {
  return LABEL.test(String(sentence || '')) || (LABEL_REASON.test(String(reason || '')) && LABEL_SECTION.test(String(section || '')))
}

/** What every set-aside reason with a number or a forecast in it carries, so
 *  the claim table flags it, and so the ledger can tell a set-aside settled
 *  under the 2026-11-24 rule from one settled before it. */
const LEGACY_MARK = 'a piece makes no prediction'
export const FORECAST_REVIEW = 'verify the premise, deadline, independent source and disproof'

/** The flag a set-aside sentence's reason starts with, or '' when it needs none. */
export function asideFlag(sentence: string): string {
  if (readsAsForecast(sentence)) return `reads as a forecast, ${FORECAST_REVIEW}; `
  if (/\d/.test(sentence)) return `labelled, with a number in it, ${FORECAST_REVIEW}; `
  return ''
}

/** A ledger entry settled before the 2026-11-24 rule that the rule would not
 *  settle the same way: set aside as a prediction, or a set-aside forecast
 *  with a number in it whose reason carries no flag. Such a sentence is read
 *  again, as if the ledger did not hold it. */
export function staleAside(sentence: string, entry: LedgerEntry | undefined): boolean {
  if (!entry || entry.status !== 'set_aside') return false
  const reason = String(entry.reason || '')
  if (reason.includes(LEGACY_MARK) || reason.includes(FORECAST_REVIEW)) return false
  return /\bprediction\b/i.test(reason) || (/\d/.test(sentence) && readsAsForecast(sentence))
}

/** The daily edition requires the figures in its visible copy on file,
 *  including the interpretation. Do not borrow from unrelated sentences. */
export function figuresOnFile(body: string, claims: CheckedClaim[]): boolean {
  return factLines(body).every(line => !/\d/.test(line) || figuresCovered(line, claims
    .filter(c => c?.on_file?.verdict === 'supported' && typeof c.on_file.quote === 'string' &&
      typeof c.sentence === 'string' && overlapping(c.sentence, [line]).length)
    .map(c => c.on_file.quote!)))
}

/** The free pre-check (Krish, 2026-10-15, on cutting the model bill: "if you
 *  are 110% sure this does not degrade the quality of the output"). Every
 *  stated sentence whose numbers, read by value as numbersIn reads them,
 *  appear in none of the sources on file. Such a number can only be borne out
 *  by the web check, and on 13 and 14 October 59 paid runs went round the
 *  same loop: run, learn a number was not on file as written, fix, run again.
 *  This reads no model and changes no verdict: the gate itself is untouched,
 *  so a session can fix or file before it pays for a run. A sentence that
 *  reads as a forecast is read like any other, as the gate reads it. */
export function numbersNotOnFile(body: string, meta: Record<string, any>): Array<{ sentence: string; numbers: string[] }> {
  const onFile = new Set(sourceBodies(sourcesText(meta || {})).flatMap(part =>
    numbersIn(stripMarkdownLinks(part).replace(/https?:\/\/\S+/gi, ' '))))
  const out: Array<{ sentence: string; numbers: string[] }> = []
  for (const s of factLines(body)) {
    const missing = [...new Set(numbersIn(stripMarkdownLinks(s)).filter(n => !onFile.has(n)))]
    if (missing.length) out.push({ sentence: s, numbers: missing })
  }
  return out
}

/** Where one source ends and the next begins in the text the checkers read. */
export const SOURCE_MARK = '### SOURCE: '

/** The most of the sources the checkers read. */
export const SOURCES_BUDGET = 120_000

/** Everything the piece was written from, as plain text the quotes must come
 *  from. Each source starts with SOURCE_MARK. A verbatim excerpt is headed by
 *  its URL alone: its title is the filer's words, and a date in it must not
 *  pass for the source's.
 *
 *  A research dive (dive-deeper, research-topic) is stored as
 *  `{ query, findings, citations, at }` in meta.deep_dives, and dive-deeper
 *  also files its findings as a `research` material. This read `question`
 *  and `sources`, which no writer stores, so a dive's question and its URLs
 *  never reached the checkers, and its findings came in twice, spending the
 *  budget twice (walk log F33). Each summary is now read once, under the
 *  names it is stored with; the older names are still read if a row has
 *  them. */
export function sourcesText(meta: Record<string, any>): string {
  return sourceParts(meta).join('\n\n').slice(0, SOURCES_BUDGET)
}

/** The filed sources (verbatim excerpts) that do not fit whole inside the
 *  SOURCES_BUDGET the checkers read, by title or page. A claim resting on one
 *  of them would read as not on file, so a paid run refuses until this is
 *  empty, and the free pre-check lists them. Since 2026-10-16 a piece keeps
 *  every filed source (_content.ts withMaterial), so the cut happens here or
 *  nowhere, and never silently. */
export function filedSourcesCut(meta: Record<string, any>): string[] {
  const seen = sourcesText(meta || {})
  return readMaterials(meta || {})
    .filter(m => m.verbatim === true && m.url && (m.content || '').trim())
    .filter(m => !seen.includes(`${SOURCE_MARK}verbatim excerpt from ${m.url}\n${m.content}`))
    .map(m => m.title || String(m.url))
}

/** Each source the checkers read, in order: a filed excerpt, a story, research, a dive. */
export function sourceParts(meta: Record<string, any>): string[] {
  const parts: string[] = []
  const materials = readMaterials(meta)
  for (const m of materials) {
    const body = m.kind === 'link' ? (m.url || '') : (m.content || '')
    if (body.trim()) parts.push(`${SOURCE_MARK}${m.verbatim && m.url ? `verbatim excerpt from ${m.url}` : (m.title || m.kind)}\n${body}`)
  }
  // Observatory links are a reporting assignment. Check the passages filed
  // from the originals and independent verification, never the seed headlines.
  const stories = meta.source_label !== 'AI Observatory' && Array.isArray(meta.adjacent_stories) ? meta.adjacent_stories : []
  for (const s of stories) parts.push(`${SOURCE_MARK}${s?.title || 'source'} (${s?.published_date_iso || 'undated'}) ${s?.url || ''}\n${s?.why_relevant || ''}\n${s?.summary || ''}`)
  const research = meta.research
  if (Array.isArray(research)) for (const r of research) parts.push(`${SOURCE_MARK}research\n${typeof r === 'string' ? r : `${r?.title || ''} ${r?.url || ''}\n${r?.summary || r?.text || ''}`}`)
  else if (typeof research === 'string') parts.push(`${SOURCE_MARK}research\n${research}`)
  const dives = Array.isArray(meta.deep_dives) ? meta.deep_dives : []
  for (const d of dives) {
    if (typeof d === 'string') { parts.push(`${SOURCE_MARK}deep dive\n${d}`); continue }
    const findings = String(d?.findings || d?.answer || '')
    if (diveOnFile(d, findings, materials)) continue
    const question = String(d?.query || d?.question || '')
    const links = Array.isArray(d?.citations) ? d.citations : Array.isArray(d?.sources) ? d.sources : []
    parts.push(`${SOURCE_MARK}deep dive${question ? `: ${question}` : ''}\n${findings}${links.length ? `\n\nSources:\n${links.join('\n')}` : ''}`)
  }
  return parts.filter(p => p && p.trim())
}

/** Whether a dive's findings are already on the piece as the material
 *  dive-deeper filed for it: the same time, or the same opening words. */
function diveOnFile(d: Record<string, any>, findings: string, materials: ReturnType<typeof readMaterials>): boolean {
  const head = findings.trim().slice(0, 200)
  return materials.some(m => m.kind === 'research' && (
    (typeof d?.at === 'string' && d.at === m.at) || (head.length >= 40 && String(m.content || '').trim().startsWith(head))
  ))
}

/** Only the verbatim excerpts: the sources' own words, not anyone's summary. */
export function primaryText(meta: Record<string, any>): string {
  return readMaterials(meta).filter(m => m.verbatim === true && citationUrl(m.url) && m.content)
    .map(m => `${SOURCE_MARK}verbatim excerpt from ${m.url}\n${m.content}`).join('\n\n')
}

/** The dated context above a passage in its own source: the headings and
 *  "Published" lines above it, nearest first, up to and including the first
 *  one that carries a year, and never past the source's start. A release note
 *  puts the date in the heading and the fact under it. */
export function datedContext(text: string, quote: string): string[] {
  const lines = String(text || '').split('\n')
  if (norm(quote).length < 12) return []
  const probe = passageWords(quote)
  const at = lines.findIndex(l => !l.startsWith(SOURCE_MARK) && sourceWords(l).includes(probe))
  if (at < 0) return []
  const out: string[] = []
  for (let i = at - 1; i >= 0; i--) {
    const l = lines[i]
    if (l.startsWith(SOURCE_MARK)) break
    if (!/^\s*#{1,6}\s/.test(l) && !/^\s*(published|updated)\b/i.test(l)) continue
    out.push(l.trim())
    if (/\b(19|20)\d{2}\b/.test(l)) break
  }
  return out
}

/** Strip generated source labels and URLs before checking excerpts. Each
 *  passage, including all its ellipsis fragments, belongs to one document. */
function sourceBodies(text: string): string[] {
  return String(text || '').split(/^### SOURCE: [^\n]*(?:\n|$)/gm).filter(Boolean)
}

/** A checker may drop the quotation marks around a term, rewrap a table
 *  or join paragraphs. A digit cannot join the number next to it. */
export function passageWords(s: string): string {
  return markAmounts(norm(s).replace(/["'`]/g, '')).replace(/\s+/g, '')
}

/** Bare URLs are useful references but never part of an exact quotation.
 *  Keep their position so the text on either side cannot be spliced. */
export function sourceWords(s: string): string {
  return passageWords(stripMarkdownLinks(s).replace(/https?:\/\/\S+/gi, '\x02'))
}

export function quotesFail(quotes: Array<string | null> | null, sourcesText: string, claim: string): string | null {
  return checkPassages(quotes, sourcesText, claim, sourceBodies(sourcesText).map(sourceWords))
}

/** Whether an on-file note says the checker's own passage did not hold: the words quotesFail returns, which the on-file
 *  check puts first in its note (fact-check.ts onFile). Tested against quotesFail itself, so the two cannot drift. */
export function quoteFailed(note: unknown): boolean {
  return typeof note === 'string' && /^(?:no passage long enough to trust|passage not found word for word in the sources|the passages do not carry )/.test(note)
}

function checkPassages(quotes: Array<string | null> | null, sourcesText: string, claim: string, src: string[]): string | null {
  // A passage too short to trust is dropped, never counted: one run failed a
  // correct claim because the checker added the heading "## GPT-5" as a
  // passage. Dropping one can only remove support, never add it.
  const list = (quotes || []).filter((q): q is string => typeof q === 'string' && norm(q).length >= 12).slice(0, 3)
  if (list.length === 0) return 'no passage long enough to trust'
  // Spacing is not wording. Checkers join paragraphs ("as 4o did.Altman
  // said", piece 2 run 15) and respace table rows ("| Output | $50.00 |",
  // run 14); the same words in the same order still hold.
  for (const q of list) {
    const words = passageWords(q)
    if (!src.some(text => inOrder(words, text))) return `passage not found word for word in the sources: "${q.slice(0, 80)}"`
  }
  // Numbers are read from the words a reader sees. A link's address is not
  // the passage: "[the filing](https://sec.gov/.../2025/68635.htm)" carries
  // neither 2025 nor 68635.
  let missing = missingFigures(claim, list)
  if (missing.length) missing = missingFigures(claim, [...list, ...datedContext(sourcesText, list[0])])
  return missing.length ? `the passages do not carry ${missing.join(', ')}` : null
}

/** A passage the checker shortened with an ellipsis holds only when every
 *  piece is in the sources, in order. The checkers do this ("We are working
 *  to ... enable ChatGPT"), and a whole quote with "..." is never verbatim. */
export function inOrder(passage: string, text: string): boolean {
  const pieces = passage.split(/\s*(?:\.\.\.|…)\s*/).map(p => p.trim()).filter(Boolean)
  if (!pieces.length) return false
  if (pieces.length > 1 && pieces.some(p => p.replace(/\x01/g, '').length < 8)) return false
  let from = 0
  for (const p of pieces) {
    const at = text.indexOf(p, from)
    if (at < 0) return false
    from = at + p.length
  }
  return true
}

/** True only when the quote really is in the sources and carries the claim's numbers. */
export function quoteHolds(quote: string | null, sourcesText: string, claim: string): boolean {
  return quotesFail([quote], sourcesText, claim) === null
}

/** The sweep's leftovers after a second look. A sentence the second look
 *  finds claims in is checked claim by claim. One it finds none in is set
 *  aside with its reason when it has no digits, or when it is a labelled
 *  scenario, guess or inference (labelledAside): a number is never waved
 *  through on a model's word, and since 2026-11-24 never as the piece's own
 *  forecast. A set-aside sentence that reads as a forecast or carries a
 *  number says so in its reason (asideFlag), so the claim table flags it.
 *  Anything the second look did not answer stays a claim, so a failed call
 *  fails closed. */
export function resolveLeftovers(
  leftovers: Claim[],
  answers: Array<{ i: number; claims: Array<{ claim: string; kind: string }>; reason: string }>,
  body = '',
): { claims: Claim[]; setAside: Array<{ sentence: string; reason: string }> } {
  const claims: Claim[] = []
  const setAside: Array<{ sentence: string; reason: string }> = []
  leftovers.forEach((l, i) => {
    const a = answers.find(x => x.i === i)
    if (!a) { claims.push(l); return }
    const found = (a.claims || []).filter(c => typeof c?.claim === 'string' && c.claim.trim())
    if (found.length) {
      for (const c of found) claims.push({ sentence: l.sentence, claim: c.claim.trim(), kind: (KIND_SET.has(c.kind) ? c.kind : 'other') as ClaimKind })
      if (!figuresCovered(l.sentence, found.map(c => c.claim))) claims.push(numberClaim(l.sentence))
      return
    }
    if (/\d/.test(l.sentence) && !labelledAside(l.sentence, a.reason, body ? sectionOf(body, l.sentence) : '')) { claims.push(l); return }
    setAside.push({ sentence: l.sentence, reason: `second look: ${asideFlag(l.sentence)}${String(a.reason || 'no factual claim').slice(0, 80)}` })
  })
  return { claims, setAside }
}

const KIND_SET = new Set(['number', 'date', 'quote', 'attribution', 'event', 'name', 'other'])

function numberClaim(sentence: string): Claim {
  return { sentence, claim: stripMarkdownLinks(sentence), kind: 'number' }
}

/** Every sentence is covered by a claim or an honoured set-aside; anything
 *  left over becomes a claim of its own, for the second look to read. Not only
 *  sentences with a number or a quotation: piece 2 said Anthropic sold "a
 *  small one, a middle one and a big one" in 2024, a fact with neither, and
 *  the lister missed it. */
export function sweep(body: string, claims: Claim[], setAside: Array<{ sentence: string; reason: string }>): {
  claims: Claim[]; setAside: Array<{ sentence: string; reason: string }>
} {
  const covered = (s: string, list: Array<{ sentence: string }>) => {
    const n = norm(s)
    return list.some(c => { const m = norm(c.sentence); return n === m || (m.length >= 12 && (n.includes(m) || m.includes(n))) })
  }
  // A set-aside with a number in it is honoured only when it is a labelled
  // scenario, guess or inference; an unlabelled one, a forecast on the piece's
  // own account included, is read again as a claim of its own.
  const honoured = setAside.filter(a => !/\d/.test(a.sentence) || labelledAside(a.sentence, a.reason, sectionOf(body, a.sentence)))
  const extra: Claim[] = []
  for (const s of factLines(body)) {
    if (covered(s, claims)) {
      if (/\d/.test(s) && !figuresCovered(s, claims.filter(c => overlapping(c.sentence, [s]).length).map(c => c.claim)))
        extra.push(numberClaim(s))
      continue
    }
    if (covered(s, honoured)) continue
    extra.push({ sentence: s, claim: s, kind: 'unclassified' })
  }
  return { claims: [...claims, ...extra], setAside: honoured }
}

/** What the second look reads: the sweep's unclassified sentences and the
 *  lister's set-asides, read again so waving a sentence through takes two
 *  readings that agree. */
export function leftoversOf(swept: { claims: Claim[]; setAside: Array<{ sentence: string; reason: string }> }): Claim[] {
  return [
    ...swept.claims.filter(c => c.kind === 'unclassified'),
    ...swept.setAside.map(a => ({ sentence: a.sentence, claim: a.sentence, kind: 'unclassified' as ClaimKind })),
  ]
}

/** One source is enough only when it is the source's own words. The engine's
 *  research on piece 2 listed GPT-6 Luna's Batch price as its standard price;
 *  a claim resting on that summary alone would have passed. So a claim found
 *  only in a summary needs the web to agree. */
export function combine(onFile: OnFileVerdict, independent: IndependentVerdict, primary = false): ClaimVerdict {
  if (onFile === 'contradicted' || independent === 'contradicted') return 'contradicted'
  if (onFile === 'supported' && independent === 'supported') return 'verified'
  if (onFile === 'supported' && primary) return 'verified_on_file'
  if (independent === 'supported') return 'verified_web'
  return 'unverified'
}

export function citationUrl(value: unknown): value is string {
  if (typeof value !== 'string' || !/^https?:\/\/[^\s/]+/i.test(value) || /\s/.test(value)) return false
  try { const u = new URL(value); return !!u.hostname && !u.username && !u.password } catch { return false }
}

// Read old passes with the same evidence requirements as a new check. Otherwise
// a retry keeps carrying the very verdict the editor needs to repair.
export function supportedClaim(c: CheckedClaim): boolean {
  if (!c || !PASSING.has(c.verdict) || typeof c.sentence !== 'string' || !c.sentence.trim()
      || typeof c.claim !== 'string' || !c.claim.trim()
      || !['supported', 'not_found'].includes(c.on_file?.verdict)
      || !['supported', 'unclear', 'unavailable'].includes(c.independent?.verdict)
      || combine(c.on_file.verdict, c.independent.verdict, c.on_file.primary === true) !== c.verdict) return false
  const file = c.on_file?.verdict === 'supported' && typeof c.on_file.quote === 'string' && !!c.on_file.quote.trim()
  const web = c.independent.verdict === 'supported' && citationUrl(c.independent.url) &&
    typeof c.independent.evidence === 'string' && !!c.independent.evidence.trim() && figuresCovered(c.claim, [c.independent.evidence])
  if (c.verdict === 'verified_on_file') return file && c.on_file.primary === true
  return c.verdict === 'verified_web' ? web : file && web
}

// Compare the fields that earned the verdict. A carry-forward may add a
// timestamp, and database JSON need not retain the original key order.
function evidenceKey(c: CheckedClaim): string {
  return JSON.stringify([c.sentence, c.claim, c.kind, c.verdict, c.on_file.verdict, c.on_file.primary,
    c.on_file.quote, c.independent.verdict, c.independent.checker, c.independent.url, c.independent.evidence])
}

function evidenceIntact(meta: Record<string, any>, body: string, fc: FactCheck, ledger?: FactLedger): boolean {
  const passing = fc.claims.filter(c => PASSING.has(c.verdict))
  if (!ledger) return passing.every(passageVerifier(meta))
  const present = new Set(passing.map(evidenceKey))
  const lines = factLines(body)
  for (const line of lines) {
    const entry = ledger.sentences[sentenceKey(line)]
    if (entry?.status === 'passed' && (!Array.isArray(entry.claims) || !entry.claims.length ||
        entry.claims.some(c => !supportedClaim(c) || !present.has(evidenceKey(c))))) return false
  }
  return passing.every(passageVerifier(meta))
}

// Normalise each source once per record. A quote may itself contain a
// table separator, so first try it whole before trying separate passages.
function passageVerifier(meta: Record<string, any>) {
  const all = sourcesText(meta), primary = primaryText(meta)
  const normal = sourceBodies(all).map(sourceWords), verbatim = sourceBodies(primary).map(sourceWords)
  return (c: CheckedClaim) => {
    if (c.on_file.verdict !== 'supported') return true
    const quote = c.on_file.quote!
    const text = c.on_file.primary === true ? primary : all
    const src = c.on_file.primary === true ? verbatim : normal
    if (!checkPassages([quote], text, c.claim, src)) return true
    const parts = quote.split(' | ')
    return parts.length >= 2 && parts.length <= 3 && !checkPassages(parts, text, c.claim, src)
  }
}

/** A failed passage must be checkable again. Never edit the stored ledger.
 *  Both the free estimate and the actual retry use this filtered copy. */
export function reusableLedger(meta: Record<string, any>, hash: string): FactLedger | undefined {
  const prior = meta.fact_ledger as FactLedger | undefined
  if (!usable(prior, hash, sourcePartHashes(meta))) return undefined
  const supported = passageVerifier(meta)
  const entries = Object.entries(prior.sentences).filter(([, entry]) =>
    entry?.status === 'set_aside' || (entry?.status === 'passed' && Array.isArray(entry.claims) &&
      entry.claims.length && entry.claims.every(c => supportedClaim(c) && supported(c))))
  return { ...prior, sentences: Object.fromEntries(entries) }
}

export function summarise(claims: CheckedClaim[], setAside: Array<{ sentence: string; reason: string }>, body: string, checker: string | null, at = new Date().toISOString()): FactCheck {
  const blocking = claims.filter(c => !PASSING.has(c.verdict)).length
  return {
    version: FACT_GATE_VERSION,
    ran_at: at,
    body_hash: bodyHash(body),
    independent_checker: checker,
    claims,
    set_aside: setAside,
    passed: !!checker && blocking === 0,
    blocking,
    single_source: claims.filter(c => c.verdict === 'verified_on_file' || c.verdict === 'verified_web').length,
  }
}

/** Whether a body may move on. The check must be of THIS body, and clean. */
// A plain shape rather than a union: this tsconfig runs with strict off, which
// widens `ok: true` to boolean and stops a union narrowing (see judge/ladder.ts).
export function gateStatus(meta: Record<string, any> | null, body: string, options: { requireSources?: boolean } = {}): { ok: boolean; reason: string | null } {
  if (meta?.observatory_withdrawn === true) return { ok:false, reason:'New reporting overturned this idea. Hold for editorial review.' }
  const fc = meta?.fact_check as FactCheck | undefined
  if (!fc || fc.version !== FACT_GATE_VERSION) return { ok: false, reason: 'The facts in this piece have not been checked yet. Run the fact check first.' }
  if (meta?.observatory_revision && !(Date.parse(fc.ran_at) >= Date.parse(meta.observatory_revision)))
    return { ok:false, reason:'New Observatory evidence arrived after this check. Recheck the current sources.' }
  if (fc.body_hash !== bodyHash(body)) return { ok: false, reason: 'The words changed after the fact check. Run it again on this version.' }
  // Old records may predate the ledger. Where evidence was pinned, use the
  // same additive-source rule as carryForward, including for signed lines.
  if (meta?.fact_ledger && !usable(meta.fact_ledger, sourcesHash(meta), sourcePartHashes(meta)))
    return { ok: false, reason: 'A source changed or was removed. Check the current evidence and run the fact check again.' }
  if (!fc.independent_checker) return { ok: false, reason: 'No independent fact checker was connected, so nothing can pass. Perplexity needs its key.' }
  if (!fc.passed && fc.unchecked && fc.unchecked === fc.blocking) return { ok: false, reason: `${fc.unchecked} claim${fc.unchecked === 1 ? ' is' : 's are'} still to check. Run the fact check again: what passed is kept.` }
  // Claims a run left unchecked are a count, never in claims, so a sign-off
  // can never cover one.
  if (!Array.isArray(fc.claims) || (fc.set_aside != null && !Array.isArray(fc.set_aside))
    || fc.claims.some(c => !c || typeof c.sentence !== 'string' || !c.sentence.trim()
      || !(PASSING.has(c.verdict) || c.verdict === 'unverified' || c.verdict === 'contradicted'))
    || !Number.isSafeInteger(fc.blocking) || fc.blocking < 0 || (fc.unchecked != null && (!Number.isSafeInteger(fc.unchecked) || fc.unchecked < 0))
    || (fc.signed_off != null && (!Array.isArray(fc.signed_off) || fc.signed_off.some(s => !s || s.decided_by !== 'Krish'
      || !validCheck(s.at) || s.verdict !== 'unverified' || typeof s.said !== 'string' || !s.said.trim()
      || typeof s.sentence !== 'string' || !s.sentence.trim()))))
    return { ok: false, reason: 'The fact record is incomplete. Run the check again.' }
  // Legacy summaries and the Hub can arrive without the source record.
  // When making a pack or attributing a passage, verify the actual text.
  const verifyPassages = options.requireSources || !!meta?.fact_ledger || !!readMaterials(meta).length
  if (fc.claims.some(c => PASSING.has(c.verdict) ? !supportedClaim(c) ||
      (!verifyPassages && c.on_file.verdict === 'supported' && !figuresCovered(c.claim, [c.on_file.quote!])) :
      c.verdict === 'unverified' && (c.independent?.verdict === 'contradicted' || c.on_file?.verdict === 'contradicted')) ||
      (verifyPassages && !evidenceIntact(meta, body, fc, meta.fact_ledger)))
    return { ok: false, reason: 'A checked claim has missing or conflicting evidence. Check the source and run the fact check again.' }
  if (fc.passed !== true && !fc.blocking && !fc.claims.some(c => !PASSING.has(c.verdict)))
    return { ok: false, reason: 'The fact record is incomplete. Run the check again.' }
  // A damaged summary must never hide an unresolved verdict, even if it still says passed.
  const remaining = effectiveBlocking(meta || {}).length + (fc.unchecked || 0)
  const left = fc.signed_off?.length || activeManualReviews(meta || {}).length ? remaining : Math.max(remaining, fc.blocking)
  if (left) return { ok: false, reason: `${left} claim${left === 1 ? '' : 's'} failed the fact check. Fix or cut them, then run it again, or Krish signs them off in his own words.` }
  // Compare the same cleaned text that bodyHash permits through save-draft.
  for (const line of factLines(sanitizeVoice(body))) {
    if (!/\d/.test(line)) continue
    const claims = fc.claims.filter(c => overlapping(sanitizeVoice(c.sentence), [line]).length)
    if (figuresCovered(line, claims.map(c => c.claim))) continue
    if (!claims.length && fc.set_aside?.some(a => a && typeof a.sentence === 'string' && typeof a.reason === 'string' &&
        overlapping(sanitizeVoice(a.sentence), [line]).length && labelledAside(line, a.reason, sectionOf(body, line)))) continue
    return { ok: false, reason: 'A figure in the article is missing from the checked claims. Check the source and run the fact check again.' }
  }
  return { ok: true, reason: null }
}

// ── A checked sentence keeps its result until it changes (walk log F52) ────
//
// Krish, 2026-10-02, on the work board, asked "Let a checked sentence keep its
// verdict until it changes?": "Yes, or cut the opinion lines". Piece 3 ran six
// checks (16, 7, 3, 4, 2 and 3 failing): the lister read a different handful of
// its commentary sentences as claims on each run, so rewording alone never
// settled it. Now a sentence that passed on an earlier run (every claim in it
// verified) or was set aside, and whose words and the piece's filed sources are
// unchanged since, keeps that result: a run checks only what changed or failed.
// The trade-off he accepted: a sentence wrongly passed once stays passed until
// its words change. A failed sentence is never carried, and any change to the
// sources or to the gate's version starts the ledger again, so new evidence is
// always checked in full.

export interface LedgerEntry {
  status: 'passed' | 'set_aside'
  /** The run that settled it. */
  at: string
  /** For a passed sentence, the claims that passed, as checked then. */
  claims?: CheckedClaim[]
  /** For a set-aside sentence, why. */
  reason?: string
}

export interface FactLedger {
  version: typeof FACT_GATE_VERSION
  /** sourcesHash() of the sources the entries were checked against. */
  sources_hash: string
  /** One hash per source part (sourcePartHashes()). A later run whose sources
   *  hold every one of these, plus new ones, keeps this ledger: filing a source
   *  adds evidence and takes none away, so a line that passed or was set aside
   *  stays so and only the rest are checked again (Krish, 2026-10-14: filing
   *  one source re-checked the whole piece, and lines that had passed failed). */
  source_parts?: string[]
  /** By sentenceKey(). */
  sentences: Record<string, LedgerEntry>
}

/** A sentence's identity: its words as norm() reads them. */
export function sentenceKey(sentence: string): string {
  return createHash('sha256').update(norm(sentence)).digest('hex').slice(0, 32)
}

/** The sources a verdict rests on. Any material added, removed or changed
 *  gives a new hash, and the ledger starts again. */
export function sourcesHash(meta: Record<string, any>): string {
  return createHash('sha256').update(sourcesText(meta || {})).digest('hex')
}

/** One short hash per source part, for source_parts. */
export function sourcePartHashes(meta: Record<string, any>): string[] {
  return sourceParts(meta || {}).map(p => createHash('sha256').update(p).digest('hex').slice(0, 24))
}

/** The body sentences a claim's or a set-aside's sentence covers. A lister's
 *  "sentence" can be part of one body sentence or run across two. */
function overlapping(sentence: string, bodySentences: string[]): string[] {
  const n = norm(sentence)
  if (!n) return []
  return bodySentences.filter(s => {
    const m = norm(s)
    // A short label such as "Guess one." is safe to settle when it is an
    // exact match. Only fuzzy containment needs the length floor that stops
    // tiny fragments from attaching themselves to unrelated sentences.
    if (m === n) return true
    return m.length >= 12 && (n.includes(m) || m.includes(n))
  })
}

/** The ledger's entry for a body sentence, or undefined when it holds none or
 *  holds one the 2026-11-24 rule would not settle the same way (staleAside). */
function entryFor(ledger: FactLedger, sentence: string): LedgerEntry | undefined {
  const entry = ledger.sentences[sentenceKey(sentence)]
  if (entry?.status === 'passed' && (!Array.isArray(entry.claims) || !entry.claims.length || !entry.claims.every(supportedClaim) ||
      !figuresCovered(sentence, entry.claims.map(c => c.claim)))) return undefined
  if (entry && !['set_aside', 'passed'].includes(entry.status)) return undefined
  return entry && !staleAside(sentence, entry) ? entry : undefined
}

function usable(ledger: FactLedger | null | undefined, hash: string, parts?: string[]): ledger is FactLedger {
  if (!ledger || ledger.version !== FACT_GATE_VERSION || !ledger.sentences ||
      typeof ledger.sentences !== 'object' || Array.isArray(ledger.sentences)) return false
  if (ledger.sources_hash === hash) return true
  // Only sources added since: every part the ledger was checked against is still there.
  if (!parts || !Array.isArray(ledger.source_parts) || !ledger.source_parts.length) return false
  const now = new Set(parts)
  return ledger.source_parts.every(p => now.has(p))
}

export interface FactLedgerCoverage {
  ledger_usable: boolean
  total_sentences: number
  reusable_sentences: number
  fresh_sentences: number
}

/** A no-model preflight for a paid rerun. It says how much of the exact body
 * already has a settled result against the exact current sources. Operators
 * can put a hard ceiling on fresh work before the first provider call. */
export function factLedgerCoverage(
  body: string,
  ledger: FactLedger | null | undefined,
  hash: string,
  parts?: string[],
): FactLedgerCoverage {
  const bodySentences = factLines(body)
  const ledgerUsable = usable(ledger, hash, parts)
  const reusable = ledgerUsable
    ? bodySentences.filter(s => !!entryFor(ledger, s)).length
    : 0
  return {
    ledger_usable: ledgerUsable,
    total_sentences: bodySentences.length,
    reusable_sentences: reusable,
    fresh_sentences: bodySentences.length - reusable,
  }
}

/**
 * This run's claims, split into those to check and those whose every sentence
 * is settled in the ledger. A settled sentence's result is carried once, with
 * the time it was earned: a passed sentence's claims as they were checked, a
 * set-aside sentence back among the set-asides with its reason.
 */
export function carryForward(
  body: string,
  claims: Claim[],
  setAside: Array<{ sentence: string; reason: string }>,
  ledger: FactLedger | null | undefined,
  hash: string,
  parts?: string[],
): { toCheck: Claim[]; carried: CheckedClaim[]; setAside: Array<{ sentence: string; reason: string }>; sentences: number } {
  if (!usable(ledger, hash, parts)) return { toCheck: claims, carried: [], setAside, sentences: 0 }
  const bodySentences = factLines(body)
  const toCheck: Claim[] = []
  const carried: CheckedClaim[] = []
  const aside = [...setAside]
  const done = new Set<string>()
  for (const c of claims) {
    const over = overlapping(c.sentence, bodySentences)
    const entries = over.map(s => ({ s, key: sentenceKey(s), entry: entryFor(ledger, s) }))
    if (!entries.length || entries.some(e => !e.entry)) { toCheck.push(c); continue }
    for (const { s, key, entry } of entries) {
      if (done.has(key)) continue
      done.add(key)
      if (entry.status === 'passed') {
        for (const x of entry.claims || []) {
          if (!carried.some(y => y.claim === x.claim && y.sentence === x.sentence)) carried.push({ ...x, carried_from: x.carried_from || entry.at })
        }
      } else if (!aside.some(a => norm(a.sentence) === norm(s))) {
        aside.push({ sentence: s, reason: `kept from ${entry.at}: ${entry.reason || 'set aside'}` })
      }
    }
  }
  return { toCheck, carried, setAside: aside, sentences: done.size }
}

/** The second look's leftovers, split before it runs (cost guard G4, docs/COST_GUARDS.md). A leftover whose
 *  every body sentence is already settled in a usable ledger needs no second reading: carryForward would carry
 *  that sentence's recorded result whatever the second look said, so asking costs money and changes no verdict.
 *  Krish, 2026-10-18, after four reruns of Friday's piece re-read every leftover each time: the guards must stop
 *  "huge cost outlays", and (2026-10-15) only "if you are 110% sure this does not degrade the quality". */
export function settledLeftovers(
  body: string,
  leftovers: Claim[],
  ledger: FactLedger | null | undefined,
  hash: string,
  parts?: string[],
): { settled: Claim[]; open: Claim[] } {
  if (!usable(ledger, hash, parts)) return { settled: [], open: leftovers }
  const bodySentences = factLines(body)
  const settled: Claim[] = []
  const open: Claim[] = []
  for (const l of leftovers) {
    const over = overlapping(l.sentence, bodySentences)
    if (over.length && over.every(s => !!entryFor(ledger, s))) settled.push(l)
    else open.push(l)
  }
  return { settled, open }
}

// ── Paid reruns: a ceiling per piece per day (cost guard G3) ───────────────
//
// Krish, 2026-10-18: "one for the upgrades to the engine that don't let me do things that are going to create
// huge cost outlays." Four reruns of Friday's piece cost $4.07 against an estimate of 20 cents, and 59 paid runs
// on 13 and 14 October went round run, fix one number, run again. Two paid runs a piece a day are free to start;
// a third needs his words (`said`), which are kept with the count.

export const PAID_RUNS_PER_DAY = 2

export interface FactRuns { day: string; count: number; said?: Array<{ at: string; said: string }> }

/** Why this paid run must wait, or null when it may go. */
export function rerunCeiling(meta: Record<string, any>, today: string, said: string): string | null {
  const runs = meta?.fact_runs as FactRuns | undefined
  const count = runs?.day === today ? runs.count : 0
  if (count < PAID_RUNS_PER_DAY || said.trim()) return null
  return `This piece has had ${count} paid fact checks today; a third needs Krish's words as "said" (cost guard G3). ` +
    'Use the free GET first: fix what its precheck lists, or ask him to sign off the lines it cannot match. No model was called.'
}

/** The count after a stored run. */
export function countRun(meta: Record<string, any>, today: string, at: string, said: string): FactRuns {
  const runs = meta?.fact_runs as FactRuns | undefined
  const same = runs?.day === today
  const words = [...(same ? runs?.said || [] : []), ...(said.trim() ? [{ at, said: said.trim().slice(0, 500) }] : [])]
  return { day: today, count: (same ? runs!.count : 0) + 1, ...(words.length ? { said: words } : {}) }
}

/** One run checks at most `max` new claims, so a first full pass stays
 *  inside the route's time limit. The rest wait for the next run, and every
 *  claim this run passes is carried then, so a long piece is checked in full
 *  across runs instead of being blocked for its length (walk log F57). */
export function splitFresh<T>(toCheck: T[], max: number): { now: T[]; later: number } {
  const now = toCheck.slice(0, Math.max(0, max))
  return { now, later: toCheck.length - now.length }
}

/** The ledger after a run: what it already held for sentences still in the
 *  body, and every sentence this run passed or set aside. A sentence with a
 *  failing claim is not added. */
export function settle(body: string, result: FactCheck, prior: FactLedger | null | undefined, hash: string, parts?: string[]): FactLedger {
  const bodySentences = factLines(body)
  const out: Record<string, LedgerEntry> = {}
  // A stale set-aside (staleAside) is not carried, so this run settles it afresh.
  if (usable(prior, hash, parts)) for (const s of bodySentences) {
    const v = entryFor(prior, s)
    if (v) out[sentenceKey(s)] = v
  }
  for (const s of bodySentences) {
    const key = sentenceKey(s)
    if (out[key]) continue
    const mine = result.claims.filter(c => overlapping(c.sentence, [s]).length > 0)
    if (mine.length) {
      if (mine.every(supportedClaim) && figuresCovered(s, mine.map(c => c.claim)))
        out[key] = { status: 'passed', at: result.ran_at, claims: mine }
      continue
    }
    const aside = result.set_aside.find(a => overlapping(a.sentence, [s]).length > 0)
    if (aside) out[key] = { status: 'set_aside', at: result.ran_at, reason: aside.reason }
  }
  return { version: FACT_GATE_VERSION, sources_hash: hash, ...(parts ? { source_parts: parts } : {}), sentences: out }
}

// ── The prompts ─────────────────────────────────────────────────────────────

export const EXTRACT_SYSTEM = [
  'You list the factual claims in a piece of writing so that each can be checked. You do not judge them.',
  'A claim is anything a reader could check as true or false: a number, price, percentage, date, a name with a role, a quotation, who said what, what a company did or released or wrote, what a document says, what happened when.',
  'Split compound sentences: one claim per checkable fact. Keep "sentence" as the EXACT sentence from the text, copied character for character, so it can be found again.',
  // Krish, 2026-10-13 (Wednesday's Muse scorecard): "I would literally do flash
  // comparisons of it against other tools on different criteria and rate them".
  'The writer\'s own scores, ratings, rankings and totals ("I give Muse a nine", "my scorecard", "I have Claude on 39") are opinion, never claims: set them aside with reason opinion. The facts quoted to justify a score are still claims.',
  'Not claims: opinions, jokes, analogies, labelled inference or guesses, and scenarios. List any such sentence that contains a number or a quotation under "set_aside" with its reason (scenario, labelled_inference, opinion, analogy), so nothing with a number goes unaccounted for.',
  FORECAST_RULE + ' A sentence that says what will happen is a claim when it reports what a named person or company said; one that forecasts on its own account goes under "set_aside" with reason forecast, so it is flagged.',
  'Return JSON only: {"claims":[{"sentence":"...","claim":"the single fact, stated plainly","kind":"number|date|quote|attribution|event|name|other"}],"set_aside":[{"sentence":"...","reason":"..."}]}',
].join('\n')

export const ON_FILE_SYSTEM = [
  'You check ONE claim against the sources below, which are the only evidence you may use. You never use your own knowledge.',
  'supported: the sources state it. Return the passage or passages that state it, each copied EXACTLY, character for character. Give up to three passages only when the fact is split across them (for example the date in a heading and the fact under it); together they must contain every number in the claim.',
  'contradicted: the sources say something different (a different number, date, name, speaker or meaning). Return the exact passage that contradicts it, and say what it says.',
  'not_found: the sources do not state it. A claim that is only implied, rounded, rescaled, or said by a different person is not_found or contradicted, never supported. Words put in someone\'s mouth must be their words.',
  'Copy passages whole: never shorten one with "...". Read a table by its column headings; a price table can list several lanes and context lengths side by side.',
  // Piece 3 (2026-09-30 to 2026-10-02, walk log F50): a PDF's Table 1, filed
  // as text, lost its grid. The reader twice read the wrong column for a true
  // score and called it not found or contradicted.
  'A table copied from a PDF loses its grid: a header line names the columns left to right, and each row gives its name and then its values in that same order. Count along the row to the column the claim names, and quote the whole row together with the header line.',
  'Return JSON only: {"verdict":"supported|contradicted|not_found","quotes":["exact passage", "..."],"note":"one line"}',
].join('\n')

export const SECOND_LOOK_SYSTEM = [
  'These sentences come from a piece of writing, and nobody has listed a factual claim in them yet. Each comes with the heading of the section it sits in: a sentence in a section about possible futures or scenarios describes a possible future unless it states something that has already happened.',
  'For each sentence, list every factual claim a reader could check as true or false: a number, a date, a quotation or who said something, what a company or person did, a definition presented as fact. One claim per fact, stated plainly.',
  'The writer\'s own score or rating of something ("I give it a nine", "my totals") is an opinion, never a claim.',
  'A scare quote, an analogy, a joke, a made-up example line, an opinion, a hypothetical or a description of a possible future is not a claim; for such a sentence return no claims and give the reason in a few words.',
  'What a company or person SAID they will do is a claim about what they said. A sentence that forecasts on its own account is not a claim: return no claims and give the reason forecast, so it is flagged. ' + FORECAST_RULE,
  'Return JSON only: {"answers":[{"i":0,"claims":[{"claim":"...","kind":"number|date|quote|attribution|event|name|other"}],"reason":"..."}]}',
].join('\n')

export const ENTAIL_SYSTEM = [
  'A fact checker quoted a source about a claim. Judge only from the quoted evidence, never from your own knowledge.',
  'states: the evidence, read on its own, states every part of the claim (each number, date, name and who said it), in the same meaning.',
  'conflicts: the evidence states something that cannot be true at the same time as the claim (a different number, date, speaker or meaning). A source that says less, or says nothing about part of the claim, does not conflict. A plan stated earlier ("we will soon begin") does not conflict with a later report that it happened, and a fact about one date does not conflict with a claim about another. When the claim is about what someone said or did on a stated date and the evidence carries no date, do not assume the evidence is from that date: a difference of stage (planned, begun, done) is neither.',
  // Piece 1, run 3 (2026-09-30): "Its own annual report puts the figure at
  // $68,635 million" (2025) was contradicted by "over $70 billion in TTM
  // revenue" (the twelve months to March 2026). Walk log F48.
  'Figures for different periods (a year, a quarter, a trailing twelve months) or different scopes do not conflict. When the claim names no period, do not assume it is the evidence\'s period: that is neither.',
  'neither: anything else.',
  'Return JSON only: {"answer":"states|conflicts|neither","why":"one line"}',
].join('\n')

export const INDEPENDENT_SYSTEM = [
  'You are a fact checker. Check ONE claim against reliable published sources. Be strict: supported only if a reliable source states it as written, including the numbers, dates and who said it.',
  'If a source states something different, the verdict is contradicted and correct_value says what the source says. If you cannot find it stated, the verdict is unclear.',
  'A figure for a different period (another year, a quarter, a trailing twelve months) or a different scope is not a contradiction: find the same period, or the verdict is unclear.',
  'Return JSON only: {"verdict":"supported|contradicted|unclear","evidence":"a short exact quote from the source","url":"the source URL","correct_value":"only when contradicted"}',
].join('\n')
