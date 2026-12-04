// _beat: who the publication is for, and whether a story is on the beat.
//
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
// of bucket shares, set by him and versioned, steers every stage. His words: "business leaders broadly, sliders
// replace the bans, go. I dont want a smallest step first, I want this built out fully".
//
// Until that ruling this file refused stories by topic: a safety and hack tier (NEVER_BEAT), config/beat.json's avoid
// list (governance, regulation, compliance, policy, security, privacy, breaches), an enterprise rule, the pool's
// governance and security lanes, and an event rule (OFF_BEAT) that dropped a launch, a release or a funding round
// unless it carried a money sentence or a focus-sector word. Each adjustment to those lists undid an earlier one,
// which is what he asked to stop. They are retired. Their words are now the cues of the buckets in
// config/curation-mix.json (policy holds governance, regulation, security, safety and breaches; capabilities holds
// launches, releases and benchmarks; creativity holds the creative industries), one classifier tags every idea
// (_curationMix.ts), and his shares decide how many of each kind reach the board. A bucket at 0 is what a ban used to be.
//
// So onTeardownBeat no longer asks "is this topic allowed"; it asks "does the mix in force give this story's bucket
// any share". With the defaults that keeps every bucket but policy, and the moment he slides policy up a regulation
// story is on the beat with no code change here.
//
// One test here is not a topic ban and stays: the Follow the money series asks for a second-order economic mechanism
// ("the event is never the story"), so moneyMechanism says whether a text names money, labour or a market. It is a
// series-fit test the radar and the creator-post lane use for that one series only, never an intake filter.
//
// Deliberately dependency-free so it can be checked without booting Supabase (scripts/check-teardown-beat.ts). Its
// imports are plain data (config/beat.json, config/lens.json) and _curationMix.ts, which imports only a type.

import beat from '../../../config/beat.json' with { type: 'json' }
import lens from '../../../config/lens.json' with { type: 'json' }
import type { SupabaseClient } from '@supabase/supabase-js'
import { CURATION, classify, defaultMix, readMix, type CurationTag, type Mix } from './_curationMix.js'

/**
 * Second-order economic substance: money, labour or a market. The Follow the money series' fit test
 * (moneyMechanism), never a topic filter.
 *
 * The price term is prefix-tolerant (`\w*pric...`) so "repriced" matches: "GPT-5.5 launch quietly repriced the whole
 * agent market" is a money story, and was dropped before 2026-09-09 because `priced?` missed it.
 */
export const ON_BEAT =
  /\b(\w*pric(e|ed|es|ing)|margin|unit econom|cost per|cost to serve|revenue|monetis|monetiz|subsidy|subsidis|subsidiz|charge[sd]?|billing|seat|per.seat|contract value|churn|retention|headcount|layoff|redundanc|hiring|labou?r|job(s)?|role(s)?|wage|salary|procurement|budget|spend|capex|opex|P&L|gross margin|take rate|commission|positioning|competitive|market share|business model)/i

interface BeatRow { keywords: readonly string[] }

/** One keyword row as a regex alternative: escaped, a trailing * matches any
 *  ending, and a space or hyphen between words matches either. */
function keywordSource(keyword: string): string {
  const stem = keyword.trim().toLowerCase()
  const prefix = stem.endsWith('*')
  const words = (prefix ? stem.slice(0, -1) : stem)
    .split(/[\s-]+/)
    .filter(Boolean)
    .map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  return words.length ? words.join('[\\s-]+') + (prefix ? '\\w*' : '') : ''
}

/** Whole-word, case-blind regex over every keyword in some config rows. */
export function keywordRegex(rows: readonly BeatRow[], flags = 'i'): RegExp {
  const alts = rows.flatMap(r => r.keywords).map(keywordSource).filter(Boolean)
  return new RegExp(`\\b(?:${alts.join('|')})\\b`, flags)
}

/** The economics of AI (config/beat.json economics_keywords): its keywords, and a money or share figure. */
export const ECONOMICS_BEAT = keywordRegex([beat.economics_keywords])
export const ECONOMICS_FIGURE = new RegExp(beat.economics_keywords.figure_pattern, 'i')

/**
 * Who the publication is for (config/beat.json reader): business leaders broadly, in any sector, since the
 * 2026-12-04 ruling above. One wording, read by the relevance filter, the reader and paying-reader (key buyer) judges,
 * the mission block, the hub's prompts and the humour check.
 */
export const READER = beat.reader

/** The shares a caller passes: a whole Mix, or just its shares. */
export type MixShares = Pick<Mix, 'shares'> | Record<string, number>

function sharesOf(mix?: MixShares | null): Record<string, number> {
  if (!mix) return defaultMix().shares
  const shares = (mix as Pick<Mix, 'shares'>).shares
  return shares && typeof shares === 'object' ? shares : (mix as Record<string, number>)
}

/** Where the mix a caller used came from: his save or the defaults read from the engine, or the defaults because the
 *  read failed (`unread`), as scripts/post-pack/curation.py read_mix labels it. */
export type MixSource = 'engine' | 'default' | 'unread'

/**
 * The mix in force for a step that must still run when the mix cannot be read (an investigation, the shift detector):
 * his latest save, else the defaults, and on a failed read the defaults labelled `unread` so the caller can say so.
 * A step that shows or saves the mix uses readMix, which throws instead.
 */
export async function mixInForce(db: SupabaseClient, venture = 'publication'): Promise<Mix & { source: MixSource }> {
  try {
    const mix = await readMix(db, venture)
    return { ...mix, source: mix.decided_by === 'Krish' ? 'engine' : 'default' }
  } catch {
    return { ...defaultMix(venture), source: 'unread' }
  }
}

/** The classifier's tag for a headline and its supporting sentence. */
export function beatTag(headline: string, sentence?: string | null): CurationTag {
  return classify({ title: headline, body: sentence || '' })
}

/**
 * True when a story's bucket has a share above 0 in the mix passed in, else in the default mix. A story the
 * classifier cannot place (no cue at all) is on the beat: its topic is not a reason to refuse it, and the fill never
 * gives it a bucket's slot anyway.
 */
export function onTeardownBeat(headline: string, numberSentence?: string | null, mix?: MixShares | null): boolean {
  const tag = beatTag(headline, numberSentence)
  if (!tag.bucket) return true
  return (sharesOf(mix)[tag.bucket] ?? 0) > 0
}

/** Why a story is off the beat, in plain words, or null when it is on. */
export function offBeatReason(headline: string, numberSentence?: string | null, mix?: MixShares | null): string | null {
  if (onTeardownBeat(headline, numberSentence, mix)) return null
  const tag = beatTag(headline, numberSentence)
  const label = CURATION.buckets.find(b => b.id === tag.bucket)?.label ?? tag.bucket
  return `its bucket (${label}) is at 0 in the curation mix`
}

/**
 * The Follow the money series' fit test: the text names a second-order economic mechanism (money, labour or a
 * market: ON_BEAT, the economics keywords or a money figure). "The event is never the story": a launch with a
 * repricing sentence passes, a bare launch does not. A series-fit test, never a topic ban.
 */
export function moneyMechanism(headline: string, sentence?: string | null): boolean {
  const text = `${headline} ${sentence || ''}`
  return ON_BEAT.test(text) || ECONOMICS_BEAT.test(text) || ECONOMICS_FIGURE.test(text)
}

/** The beat as a block for a model's system prompt: the reader, the tone, the lens and the curation mix's buckets,
 *  built from config/beat.json and config/curation-mix.json so the prompt and the selection read one source. Given a
 *  mix, each bucket carries its share and the version it came from; given none (an intake prompt, where shares never
 *  bite), it names the buckets and says the mix decides at selection, so it never claims a version it did not read. */
export function beatPromptBlock(mix?: (Partial<Mix> & Pick<Mix, 'shares'>) | null): string {
  const words = beat.his_words[0]
  let mixLines: string[]
  if (mix) {
    const shares = sharesOf(mix)
    const buckets = CURATION.buckets.map(b => `${b.label} ${shares[b.id] ?? 0}%`).join('; ')
    const zero = CURATION.buckets.filter(b => (shares[b.id] ?? 0) === 0).map(b => b.label)
    const sectorIds = Array.isArray(mix.sectors) ? mix.sectors : []
    const sectors = CURATION.sectors.filter(s => sectorIds.includes(s.id)).map(s => s.label)
    const version = typeof mix.version === 'number' ? mix.version : 0
    const who = mix.decided_by === 'Krish' ? 'set by Krish' : 'the defaults'
    mixLines = [
      `The curation mix in force (version ${version}, ${who}): ${buckets}.`,
      zero.length ? `A bucket at 0% (${zero.join(', ')}) gets no place on the board until Krish slides it up.` : '',
      sectors.length ? `Sectors he is weighting: ${sectors.join(', ')}.` : 'Every sector is in bounds; none is weighted.',
    ]
  } else {
    mixLines = [
      `Every story falls in one bucket of the curation mix: ${CURATION.buckets.map(b => b.label).join('; ')}. Krish's shares decide how many of each reach the board, at selection, never here.`,
    ]
  }
  return [
    'THE BEAT',
    `The reader: ${READER.audience_short}. ${READER.intro}`,
    beat.tone,
    // Businesses first, and under the hood (Ruling, Krish, 2026-11-27; config/lens.json).
    lens.line,
    ...mixLines,
    'Never return no_angle for a signal because of its topic: return it only when there is no angle for the reader.',
    `The model piece: "${beat.model_piece.title}". ${beat.model_piece.why}`,
    words ? `His words (${words.at.slice(0, 10)}): "${words.said}"` : '',
  ].filter(Boolean).join('\n')
}
