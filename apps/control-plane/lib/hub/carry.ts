import { dayMs, sectors, type Story } from './types.js'
import { inEnglish } from './feeds.js'
import { admitted, storyPlace } from './regions.js'

/** How long a story stays in the edition after the day it was printed, and how many any one industry keeps. */
export const CARRY_DAYS = 7
export const PER_INDUSTRY = 2

/**
 * The week's stories that carry into today's edition (Ruling, Krish, 2026-12-04: "not a daily refresh", "half the
 * industry chips dont work"): the previous edition's stories under CARRY_DAYS old by their own date, none already printed
 * fresh today, filling each industry up to PER_INDUSTRY counting today's fresh stories, newest and best first, and never
 * past `room`. Each keeps its own date and its quotes, so the site's dates stay true.
 */
export function carryForward(previous: Story[], fresh: Story[], date: string, room: number): Story[] {
  const today = Date.parse(date + 'T00:00:00Z')
  const seen = new Set(fresh.flatMap(s => [s.id, s.url]))
  const count = new Map(sectors.map(s => [s.key, fresh.filter(f => f.subsector === s.key).length]))
  const out: Story[] = []
  const recent = previous
    .filter(s => !seen.has(s.id) && !seen.has(s.url))
    // A story printed before the English rule (4 Dec 2026) is held to it too.
    .filter(s => inEnglish({ title: s.headline, summary: s.dek, outlet: s.source }))
    // And to the market rule of 11 Dec 2026 (regions.ts): a story from or about anywhere but the United States, the
    // United Kingdom and Australia is not carried.
    .filter(s => admitted(storyPlace(s)))
    .filter(s => { const t = Date.parse(s.date + 'T00:00:00Z'); return Number.isFinite(t) && today - t < CARRY_DAYS * dayMs && t <= today })
    .sort((a, b) => b.date.localeCompare(a.date) || (b.curation ?? 0) - (a.curation ?? 0))
  for (const s of recent) {
    if (out.length >= room) break
    const n = count.get(s.subsector) ?? 0
    if (n >= PER_INDUSTRY) continue
    count.set(s.subsector, n + 1)
    seen.add(s.id); seen.add(s.url)
    out.push(s)
  }
  return out
}
