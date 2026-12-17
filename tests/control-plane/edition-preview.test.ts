// The news route's preview is the twin of scripts/edition/edition.py hub_candidates and fill_of: both answer
// tests/fixtures/edition/preview-twin.json, so the week Krish steers in Control Centre's Brain Food drawer is the week the
// drafter is handed (Ruling, Krish, 2026-12-17: the control-center UI has a place to view and design Brain Food every
// week; Brain Food carries the big tech moves, steered by the same mix).
import { describe, expect, it } from 'vitest'
import twin from '../fixtures/edition/preview-twin.json' with { type: 'json' }
import hub from '../fixtures/edition/week-2026-11-09/hub-week.json' with { type: 'json' }
import { editionPreview, headsOf, newsWindow, steerSets } from '../../apps/control-plane/api/board/_editionPreview'
import { editionTakes, moveOf, radarLane, radarLaneItems } from '../../apps/control-plane/lib/radar'
import edition from '../../config/weekly-edition.json' with { type: 'json' }

describe('the Brain Food preview', () => {
  it('answers every twin case as the Python edition does', () => {
    for (const c of twin.cases) {
      const mix = (twin.mixes as Record<string, { version: number; shares: Record<string, number>; sectors: string[] }>)[c.mix]
      const steer = (twin.steers as Record<string, { keep: string[]; leave_out: string[] }>)[c.steer]
      const got = editionPreview(twin.week, { days: hub.days as never, radar: twin.moves as never, radar_read: true }, mix, steer)
      expect(got.candidates.map(x => [x.id, x.bucket, x.kept_by_krish === true]), `${c.mix} ${c.steer}`).toEqual(c.candidates)
      expect(got.left_out).toEqual(c.left_out)
      expect({ ids: got.fill.ids, want: got.fill.want, got: got.fill.got, short: got.fill.short, kept: got.fill.kept }).toEqual(c.fill)
    }
  })
  it('reads the window, the heads and the steer as the edition does', () => {
    expect(newsWindow('2026-11-09')).toEqual({ from: new Date('2026-11-06T17:00:00.000Z'), to: new Date('2026-11-13T17:00:00.000Z') })
    // Summer time: Friday 12:00 New York is 16:00 UTC.
    expect(newsWindow('2026-07-06').to.toISOString()).toBe('2026-07-10T16:00:00.000Z')
    expect(headsOf().map(h => h.key).slice(-1)).toEqual(['big_tech'])
    const s = steerSets({ keep: ['a', 'b'], leave_out: ['b'] })
    expect([[...s.keep], [...s.leave]]).toEqual([['a'], ['b']])
  })
  it('says the radar unread rather than empty, and names what he left out', () => {
    const mix = twin.mixes.defaults as never
    const got = editionPreview(twin.week, { days: hub.days as never, radar: [], radar_read: false }, mix, twin.steers.steered)
    expect(got.moves.read).toBe(false)
    expect(got.left_by_krish.map(x => x.id)).toEqual(['hub-2026-11-02'])
  })
})

describe('the radar reader', () => {
  const row = (over: Record<string, unknown> = {}) => ({ id: 7, title: 'New pricing for teams', url: 'https://www.openai.com/pricing', published_at: '2026-12-16T12:00:00Z',
    snippet: 'Seats now cost less.', category: 'pricing', score: 1, story_key: 'openai:1',
    raw: { company: 'openai', kind: 'pricing', tier: 1, why: 'Cheaper seats.', judged: true, official: true, source_kind: 'newsroom', corroborates: null }, ...over })
  it('reads a stored observation as a move, tagged by the one classifier', () => {
    const m = moveOf(row())!
    expect([m.id, m.host, m.tier, m.primary, m.bucket]).toEqual(['radar-7', 'openai.com', 1, true, 'investors'])
    expect(moveOf(row({ raw: { corroborates: 'radar-1' } }))).toBeNull()
    expect(moveOf(row({ url: 'http://x.example' }))).toBeNull()
    expect(moveOf(row({ score: 4 }))).toBeNull()
    // Trade press is a lead, never a primary source; a regulator is one.
    expect(moveOf(row({ raw: { source_kind: 'trade_press', official: false, judged: true } }))!.primary).toBe(false)
    expect(moveOf(row({ raw: { source_kind: 'policy', official: false, judged: true } }))!.primary).toBe(true)
  })
  it('Brain Food takes a move only in English, from no status page, confirmed by the radar\'s judge', () => {
    // Read live on 17 Dec 2026: a French Oracle page and ChatGPT status notices reached the fill.
    const rule = edition.news.radar
    expect(editionTakes(moveOf(row())!, rule)).toBe(true)
    expect(editionTakes(moveOf(row({ title: 'Oracle présente ses Cloud Universal Credits pour aider les clients à accélérer leur adoption de l\'IA',
      snippet: 'Les clients peuvent désormais utiliser leurs crédits pour les services de la plateforme dans le cloud.' }))!, rule)).toBe(false)
    // The live case: an English page whose feed gave it a French title and no summary.
    expect(editionTakes(moveOf(row({ title: 'Oracle présente ses Cloud Universal Credits pour aider les clients à accélérer leur adoption de l\u2019IA', snippet: null }))!, rule)).toBe(false)
    expect(editionTakes(moveOf(row({ title: 'Oracle introduces Cloud Universal Credits to help customers accelerate AI adoption', snippet: null }))!, rule)).toBe(true)
    expect(editionTakes(moveOf(row({ raw: { source_kind: 'status', official: true, judged: true } }))!, rule)).toBe(false)
    expect(editionTakes(moveOf(row({ raw: { source_kind: 'newsroom', official: true, judged: false } }))!, rule)).toBe(false)
    // Only a top move is lifted inside its bucket.
    expect(rule.tier_boost).toEqual({ 1: 3 })
  })
  it('prints only primary, judged moves on the public lane, best tier first, in the source\'s own words', () => {
    const moves = [moveOf(row({ id: 1, score: 2 }))!, moveOf(row({ id: 2, url: 'https://cnbc.com/x', raw: { source_kind: 'trade_press', official: false, judged: true } }))!,
      moveOf(row({ id: 3, published_at: '2026-12-15T12:00:00Z' }))!, moveOf(row({ id: 4, raw: { source_kind: 'newsroom', official: true, judged: false } }))!]
    const items = radarLaneItems(moves, '2026-12-17')
    expect(items.map(i => i.id)).toEqual(['radar-3', 'radar-1'])
    expect(items[0]).toMatchObject({ trend: 'big_tech', headline: 'New pricing for teams', dek: 'Seats now cost less.', source: 'openai.com' })
    expect(items[0].why).not.toContain('Cheaper seats')
    expect(radarLane([], '2026-12-17')).toBeNull()
  })
})
