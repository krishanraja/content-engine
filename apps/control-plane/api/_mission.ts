// The North Star. Every reasoning path reads this first (api/_goals.ts
// prepends it to the canon block), and every agent-facing surface that names
// the mission derives it from here rather than restating it.
//
// MISSION and PURPOSE are Krish's own words, word for word from his ikigai, version 5 (ai-harness
// skills/krish-principles/references/ikigai-v5.md, sheet One Page). tests/control-plane/mission.test.ts holds them.
//
// Nothing here says who Mindmake is for or what it sells, and no prompt may. This file carried that buyer, that offer
// (its length and its price model) and Control Center's five jobs until 2026-12-21, long after Mindmake changed them:
// its canon is read live by its own growth engine, and Control Center took the same lines out on 2026-10-28.
//
// Pure module on purpose: no supabase import, so scripts and guards can load it without secrets.
//
// The publication (makeyourmindup) writes for its own reader (config/beat.json reader, through _beat.ts READER;
// _beat.ts imports only config and _curation, which imports only a type, so this module stays pure). Every path that
// generates publication content reads readerBlock(). Ruling (Krish, 2026-12-04): sliders replace the bans; the reader
// is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage.
// The reader was the creative industries from 2026-11-26.

import { READER } from './_beat.js'

export const MISSION =
  'Build the company that gives leaders their edge back before what is coming takes it, and sell it at scale with my name on it.'

export const PURPOSE =
  'I see what is coming before it is obvious and make it legible to people while it still counts.'

/** What the engine holds above memory and workflows. */
export const STANDARDS = [
  'Cited or silent: no number, name or claim ships without a source.',
  'Approval walls: drafts never send. Krish sends. No outbound tool has send authority.',
  'Public by default: every build is shown or announced the week it exists.',
] as const

/** The NORTH STAR block. Terse: it rides on every reasoning call. */
export function missionBlock(): string {
  return [
    'NORTH STAR (read this first):',
    `Mission: ${MISSION}`,
    `Purpose: ${PURPOSE}`,
    `The publication's reader: ${READER.audience_short}. Publication work is written for that reader.`,
    'Never describe what Mindmake sells, how long it takes or what it costs.',
    'Standards: ' + STANDARDS.join(' '),
  ].join('\n')
}

/** The publication's reader (config/beat.json reader, business leaders broadly since 2026-12-04), for every path
 *  that generates publication content: the weekly brief, its revisions and the production brief's default audience.
 *  The second line is labelled for what it is, the reader's want, not the North Star: docs/NORTH_STAR.md is Krish's
 *  alone and still quotes the 2026-11-26 line. */
export function readerBlock(): string {
  return [
    `WHO THIS IS FOR: ${READER.intro}`,
    `WHAT THEY WANT: ${READER.lines[0]}`,
    'Write for that reader. Name what it changes in how they run their business and how it makes or costs money, not for the industry in general. Cite a source for every claim about the world; a claim without a source is cut.',
  ].join('\n')
}
