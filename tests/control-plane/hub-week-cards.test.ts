import { beforeEach, describe, expect, it, vi } from 'vitest'
import { bodyHash } from '../../apps/control-plane/api/_factGate'

// What this week means for you (Krish, 2026-12-03: "Nobody cares about share prices, they care about what that means
// for them"): one card per industry, chosen for money, carried forward, and checked against its own checked story.
const io = vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
  return { model: vi.fn(), facts: vi.fn() }
})
vi.mock('../../apps/control-plane/api/_content.js', async load => ({ ...await load<object>(), callClaude: io.model }))
vi.mock('../../apps/control-plane/api/content-ideas/[id]/fact-check.js', () => ({ checkSourcedBody: io.facts }))

import { moneyScore, weekCards, writeCard, type WeekCard } from '../../apps/control-plane/lib/hub/weekCards'
import type { Story } from '../../apps/control-plane/lib/hub/types'

const story = (id: string, subsector: string, headline: string, dek = 'A plain account.', why = 'It changes the work.', date = '2026-12-02', curation = 7): Story => ({
  id, subsector, date, source: 'Example Outlet', url: 'https://example.org/' + id, headline, dek, why, curation,
  companies: [], tickers: [], coverage: 1, image: { kind: null, url: null } })
const card = (over: Partial<WeekCard>): WeekCard => ({ subsector: 'music', story_id: 'old', date: '2026-11-30', headline: 'Old',
  change: 'A change.', you: 'If you make music, it changes.', source: 'Example Outlet', url: 'https://example.org/old', money: 2, written_on: '2026-11-30', ...over })
const supported = (body: string) => ({ version: 1, body_hash: bodyHash(body), passed: true, independent_checker: 'fixture', blocking: 0,
  claims: [{ sentence: body, claim: body, on_file: { verdict: 'supported', primary: true, quote: body }, verdict: 'verified_on_file' }] })

beforeEach(() => {
  io.model.mockReset()
  io.facts.mockReset()
  io.facts.mockImplementation(async (body: string) => supported(body))
})

describe('choosing the week\'s story for each industry', () => {
  it('scores money: who gets paid, what it costs, who wins', () => {
    expect(moneyScore(story('a', 'music', 'Label signs AI licensing deal worth $5 million'))).toBeGreaterThan(2)
    expect(moneyScore(story('b', 'music', 'A singer talks about a new album'))).toBe(0)
  })

  it('writes a card for the industry\'s most money-heavy story, and none for an industry with no money in its stories', async () => {
    const write = vi.fn(async (s: Story) => card({ subsector: s.subsector, story_id: s.id, date: s.date, money: moneyScore(s) }))
    const items = [story('quiet', 'music', 'A singer talks about a new album'), story('paid', 'music', 'Streaming service will pay royalties on AI tracks'),
      story('none', 'sport', 'A match was played')]
    const cards = await weekCards(items, [], '2026-12-03', write)
    expect(cards.map(c => [c.subsector, c.story_id])).toEqual([['music', 'paid']])
    expect(write).toHaveBeenCalledTimes(1)
  })

  it('keeps a card under seven days old unless a story with more money replaces it, and drops it once it is a week old', async () => {
    const write = vi.fn(async (s: Story) => card({ story_id: s.id, date: s.date, money: moneyScore(s) }))
    const kept = await weekCards([story('small', 'music', 'Label raises prices')], [card({ money: 9 })], '2026-12-03', write)
    expect(kept.map(c => c.story_id)).toEqual(['old'])
    expect(write).not.toHaveBeenCalled()
    const replaced = await weekCards([story('big', 'music', 'Label pays $10 million in royalties and fees under a new licensing deal')], [card({ money: 1 })], '2026-12-03', write)
    expect(replaced.map(c => c.story_id)).toEqual(['big'])
    expect(await weekCards([], [card({ date: '2026-11-26' })], '2026-12-03', write)).toEqual([])
  })

  it('keeps the old card when the new one cannot be written', async () => {
    const cards = await weekCards([story('big', 'music', 'Label pays $10 million in royalties and fees')], [card({ money: 1 })], '2026-12-03', async () => null)
    expect(cards.map(c => c.story_id)).toEqual(['old'])
  })
})

describe('writing a card', () => {
  const tidal = story('tidal', 'music', 'Tidal moves to purge fully AI-generated tracks',
    'Starting 9 December, Tidal will remove all wholly AI-generated songs and block new uploads.', 'It is the first outright ban by a major streaming service.')
  const answer = (change: string | null, you: string | null) => io.model.mockResolvedValue(JSON.stringify({ change, you }))

  it('keeps a clean line the story supports, checked against the story itself', async () => {
    answer('From 9 December, Tidal will remove wholly AI-generated songs and block new uploads.',
      'If you release music made entirely with AI, it stops being available on Tidal from that date.')
    const c = await writeCard(tidal, 'Music', '2026-12-03')
    expect(c).toMatchObject({ subsector: 'music', story_id: 'tidal', written_on: '2026-12-03', source: 'Example Outlet' })
    expect(io.facts).toHaveBeenCalledWith(expect.stringContaining('If you release music'), tidal.url, expect.stringContaining(tidal.dek))
    expect(io.model.mock.calls[0][0].agent).toBe('hub-week-card')
  })

  it('drops a line that preaches, does not start "If you", has a dash, or that the story does not support', async () => {
    for (const [change, you] of [
      ['Tidal will remove AI songs.', 'If you make music, you should move to another service.'],
      ['Tidal will remove AI songs.', 'Musicians lose a platform for AI work.'],
      ['Tidal will remove AI songs — all of them.', 'If you make AI music, it comes down.'],
      [null, null],
    ] as const) {
      answer(change, you)
      expect(await writeCard(tidal, 'Music', '2026-12-03')).toBeNull()
    }
    answer('Tidal will remove AI songs.', 'If you make AI music, it comes down.')
    io.facts.mockResolvedValueOnce({ version: 1, body_hash: 'x', passed: false, independent_checker: 'fixture', blocking: 1, claims: [{ on_file: { verdict: 'unsupported' } }] })
    expect(await writeCard(tidal, 'Music', '2026-12-03')).toBeNull()
  })
})
