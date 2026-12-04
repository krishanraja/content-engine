import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest'
import beat from '../../config/beat.json' with { type: 'json' }

// The publication's reader. Ruling (Krish, 2026-12-04): sliders replace the
// bans; the reader is business leaders broadly, and one curation mix of bucket
// shares, set by him and versioned, steers every stage. His words: "business
// leaders broadly, sliders replace the bans, go. I dont want a smallest step
// first, I want this built out fully".
//
// These tests changed meaning that day. They held the 2026-11-26 reader (the
// creative, arts, music, entertainment, media and sports industries, the North
// Star line he approved with "I approve the lines") as the config's only line.
// Now they hold the widened reader: business leaders broadly in every prompt
// that reads the row, the 2026-11-26 line kept whole as retired (and still the
// line docs/NORTH_STAR.md quotes, which only he changes), the old "ANYTHING
// about AI" keep rule and the thirty-day buyer still gone, and the buyer test
// still recorded and not enforced.

const RETIRED = 'By December 2027, makeyourmindup is the publication the creative, arts, music, entertainment, media and sports industries pay to read on what AI is doing to how their work makes money. 50,000 people who make the calls or make the work read it, and the publication is worth owning on its own.'
const RULING_WORDS = 'business leaders broadly, sliders replace the bans, go. I dont want a smallest step first, I want this built out fully'

vi.mock('../../apps/control-plane/api/_supabase.js', () => ({
  supabase: { rpc: async () => ({ error: null }) },
}))

let sent: any[] = []
beforeEach(() => {
  sent = []
  vi.stubGlobal('fetch', async (_url: string, init: any) => {
    sent.push(JSON.parse(init.body))
    return { ok: true, status: 200, json: async () => ({ content: [{ text: '[]' }], usage: {} }) }
  })
})
afterEach(() => { vi.unstubAllGlobals() })

async function systemPrompt(): Promise<string> {
  const { classifyRelevance } = await import('../../apps/control-plane/api/_relevance.js')
  await classifyRelevance([{ id: '1', title: 'x' }], { apiKey: 'k' })
  return sent[0].system
}

describe('the reader row', () => {
  it('names business leaders broadly, from 2026-12-07, with his words and the date', () => {
    expect(beat.reader.lines).toHaveLength(1)
    expect(beat.reader.lines[0]).toContain('business leaders broadly')
    expect(beat.reader.from).toBe('2026-12-07')
    expect(beat.from).toBe('2026-12-07')
    expect(beat.reader.audience_short).toMatch(/^Business leaders broadly, in any sector/)
    expect(beat.reader.his_words.some(w => w.at === '2026-12-04' && w.said === RULING_WORDS)).toBe(true)
    expect(beat.his_words[0]).toMatchObject({ at: '2026-12-04', said: RULING_WORDS })
  })

  it('keeps the retired 2026-11-26 line whole, and the words he approved it with', () => {
    expect(beat.reader.retired_lines).toEqual([{ from: '2026-11-26', until: '2026-12-07', line: RETIRED }])
    expect(beat.reader.his_words.some(w => w.at === '2026-11-26' && w.said === 'I approve the lines')).toBe(true)
  })

  it('holds no topic ban: the avoid list, enterprise rule, pool lanes, focus sectors and office ban are gone', () => {
    for (const key of ['avoid', 'avoid_not_when', 'enterprise', 'pool_categories_off_beat', 'focus_sectors', 'focus_not_when']) {
      expect((beat as Record<string, unknown>)[key], key).toBeUndefined()
    }
    expect((beat.offdays as Record<string, unknown>).office_keywords).toBeUndefined()
    expect((beat.offdays.refusals as Record<string, unknown>).office).toBeUndefined()
  })

  it('keeps the buyer test recorded and not enforced', () => {
    expect(beat.reader.buyer_test.enforced).toBe(false)
  })

  it('writes the reader without an em dash or an exclamation mark', () => {
    const text = JSON.stringify(beat)
    expect(text).not.toMatch(/[—–]/)
    expect(JSON.stringify(beat.reader)).not.toContain('!')
  })

  it('carries the economics keywords and a figure pattern that compiles', async () => {
    expect(beat.economics_keywords.keywords).toEqual(expect.arrayContaining(['paid', 'royalt*', 'licens*', 'deal', 'revenue*']))
    const { ECONOMICS_BEAT, ECONOMICS_FIGURE } = await import('../../apps/control-plane/api/_beat.js')
    expect(ECONOMICS_BEAT.test('the label paid its artists royalties')).toBe(true)
    expect(ECONOMICS_FIGURE.test('a £40m licensing deal')).toBe(true)
    expect(ECONOMICS_FIGURE.test('a UK number two')).toBe(false)
  })
})

describe('the relevance filter reads the new reader', () => {
  it('no longer keeps anything about AI, or adtech on its own terms', async () => {
    const system = await systemPrompt()
    expect(system).not.toContain('ANYTHING about AI')
    expect(system).not.toContain('IN-BOUNDS')
    expect(system).not.toContain('commercial leader')
    expect(system).not.toContain('thirty days')
  })

  it('carries the keep line, the media line, the intro and the buyer test from config', async () => {
    const system = await systemPrompt()
    expect(system).toContain(beat.reader.intro)
    expect(system).toContain(beat.reader.keep_line)
    expect(system).toContain(beat.reader.media_line)
    expect(system).toContain(beat.reader.buyer_test.line)
    expect(system).toContain(beat.reader.buyer_test.unsure_line)
    expect(system).toContain('business leaders broadly, in any sector')
    expect(system).not.toContain('people who make the calls or make the work')
  })
})

describe('the reader and buyer judges read the new reader', () => {
  it('panel-v4, with the same judge keys', async () => {
    // Bumped with the reader on 2026-12-04, so a verdict cached against the old reader is judged again.
    const { ROSTER_VERSION, IDEA_JUDGES } = await import('../../apps/control-plane/api/_judges/roster.js')
    expect(ROSTER_VERSION).toBe('panel-v4')
    const keys = IDEA_JUDGES.map(j => j.key)
    expect(keys).toEqual(expect.arrayContaining(['reader', 'buyer']))
  })

  it('the rubrics come from the reader row and the retired reader is gone', async () => {
    const { IDEA_JUDGES } = await import('../../apps/control-plane/api/_judges/roster.js')
    const reader = IDEA_JUDGES.find(j => j.key === 'reader')!
    const buyer = IDEA_JUDGES.find(j => j.key === 'buyer')!
    expect(reader.rubric).toBe(beat.reader.judges.reader.rubric)
    expect(buyer.rubric).toBe(beat.reader.judges.buyer.rubric)
    // Ruling, Krish, 2026-11-26: kept as the paying reader, recorded with the date; the flag asking him is gone.
    expect(buyer.label).toBe('Paying reader')
    expect(buyer.question).toContain('pay for this')
    expect(buyer.rubric).toContain('forward it to their boss')
    expect(buyer.rubric).toContain('free news they already saw')
    expect((beat.reader.judges.buyer as Record<string, unknown>).flag).toBeUndefined()
    expect(beat.reader.judges.buyer.ruling.at).toBe('2026-11-26')
    expect(beat.reader.judges.buyer.widened.at).toBe('2026-12-04')
    expect(buyer.question).toBe('Would a business leader pay for this?')
    for (const j of [reader, buyer]) {
      const all = `${j.question} ${j.rubric} ${j.evidence}`
      expect(all).not.toMatch(/thirty|commercial leader|\bhire/i)
      expect(all).not.toContain('five to fifty million')
      expect(all).toContain('business')
      expect(all).not.toContain('creative, arts, music, entertainment, media')
    }
  })

  it('the curation idea judge asks what any reader could make, try or change, not only a creative one', async () => {
    const { CURATION_JUDGES } = await import('../../apps/control-plane/api/_judges/roster.js')
    const idea = CURATION_JUDGES.find(j => j.key === 'idea')!
    expect(idea.question).toBe('Does this give a reader something they could make, try or change in their own work or business?')
    expect(idea.rubric).toContain('business leader in any sector')
    expect(idea.question).not.toContain('creative reader')
  })
})
