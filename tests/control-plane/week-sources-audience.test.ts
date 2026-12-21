import { describe, expect, it, vi } from 'vitest'
import { readFileSync } from 'node:fs'

vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: {} }))
const { buildAudience, readAudience, AUDIENCE_DAYS } = await import('../../apps/control-plane/api/week/options')

// F2 (2026-11-29): the Sunday ideas run learnt only from his presses. `sources.audience` carries what his audience did
// with each piece published in the eight weeks before: GA4 sign-ups and visits on its posts' own utm_content
// (<piece id>-<cut>-<channel>), counts only, judged as growth-makeyourmindup judges a post (Ruling, Krish, 2026-11-12:
// posts are judged by subscribers). Unknown is never zero.

const A = 'aaaaaaaa-1111-4222-8333-444444444444', B = 'bbbbbbbb-1111-4222-8333-444444444444', C = 'cccccccc-1111-4222-8333-444444444444'
const row = (date: string, content: string, source: string, event: string, sessions: number) => ({ metric_date: date, dim_value: `${content}|${source}|${event}`, sessions })
const SPAN = { first: '2026-10-01', last: '2026-11-28' }

describe('the audience block, for the Sunday run', () => {
  it('counts each piece\'s sign-ups and visits on its own utm_content over its first seven days', () => {
    const r = buildAudience({ since: '2026-10-05', span: SPAN, pieces: [
      { id: A, idea: '  The  price  war ', lane_slot: 'follow.the.money', published_at: '2026-11-02T13:00:00Z' },
      { id: B, idea: 'Agents at work', lane_slot: 'under.the.hood', published_at: '2026-11-04T13:00:00Z' },
    ], rows: [
      // A's short on Instagram: the page_view and sign_up rows of one day and source are one set of sessions.
      row('2026-11-02', `${A}-short-instagram`, 'instagram', 'page_view', 10),
      row('2026-11-02', `${A}-short-instagram`, 'instagram', 'sign_up', 2),
      row('2026-11-03', `${A}-long-linkedin`, 'linkedin', 'page_view', 4),
      // Past A's seven days, and another piece's row: neither counts for A.
      row(`2026-11-${String(2 + AUDIENCE_DAYS).padStart(2, '0')}`, `${A}-short-instagram`, 'instagram', 'sign_up', 9),
      row('2026-11-04', `${B}-short-x`, 'x', 'page_view', 3),
      row('2026-11-02', 'edition-2026-11-07-forward', 'newsletter', 'sign_up', 5),
    ] })
    expect(r.pieces[0]).toEqual({ id: A, idea: 'The price war', series: 'follow.the.money', published_on: '2026-11-02', sessions: 14, sign_ups: 2, reason: null,
      posts: [{ post: 'short-instagram', sessions: 10, sign_ups: 2 }, { post: 'long-linkedin', sessions: 4, sign_ups: 0 }] })
    // Visits seen and no sign-up is a measured zero.
    expect(r.pieces[1]).toMatchObject({ id: B, sessions: 3, sign_ups: 0, reason: null })
    expect(r.counts).toEqual({ pieces: 2, measured: 2, unmeasured: 0 })
  })

  it('says why a piece is unknown, and never counts it as zero', () => {
    const r = buildAudience({ since: '2026-10-05', span: { first: '2026-10-01', last: '2026-11-20' }, rows: [], pieces: [
      { id: A, published_at: '2026-11-02T13:00:00Z' },
      { id: B, published_at: '2026-11-18T13:00:00Z' },
    ] })
    expect(r.pieces.find(p => p.id === A)).toMatchObject({ sessions: null, sign_ups: null, reason: expect.stringMatching(/no visit was recorded/) })
    expect(r.pieces.find(p => p.id === B)).toMatchObject({ sessions: null, sign_ups: null, reason: expect.stringMatching(/GA4 rows end on 2026-11-20/) })
    expect(buildAudience({ since: 'x', span: { first: '2026-11-10', last: '2026-11-28' }, rows: [], pieces: [{ id: C, published_at: '2026-11-02T00:00:00Z' }] }).pieces[0].reason)
      .toMatch(/start on 2026-11-10, after it went out/)
    expect(buildAudience({ since: 'x', span: null, rows: null, rowsError: 'boom', pieces: [{ id: C, published_at: '2026-11-02T00:00:00Z' }] }).pieces[0])
      .toMatchObject({ sign_ups: null, reason: 'the GA4 rows could not be read (boom)' })
    expect(r.counts).toEqual({ pieces: 2, measured: 0, unmeasured: 2 })
  })

  it('carries counts only: no name, address or message reaches the block', () => {
    const r = buildAudience({ since: 'x', span: SPAN, pieces: [{ id: A, published_at: '2026-11-02T00:00:00Z', email: 'someone@example.org' }],
      rows: [{ ...row('2026-11-02', `${A}-short-x`, 'x', 'sign_up', 1), user_name: 'someone' }] })
    expect(JSON.stringify(r)).not.toMatch(/someone/)
  })

  it('reads the published pieces and the GA4 rows, and never fails the gather', async () => {
    const tables: string[] = []
    const answers: Record<string, { data: unknown; error: { message: string } | null }> = {
      content_ideas: { data: [{ id: A, idea: 'x', lane_slot: 'mind.the.gap', published_at: '2026-11-20T12:00:00Z' }], error: null },
    }
    const per = [{ data: [{ metric_date: '2026-10-01' }], error: null }, { data: [{ metric_date: '2026-11-28' }], error: null },
      { data: [row('2026-11-21', `${A}-short-tiktok`, 'tiktok', 'sign_up', 3)], error: null }]
    const db = { from: (t: string) => {
      tables.push(t)
      const answer = t === 'web_analytics_daily' ? per.shift()! : answers[t]
      const self: any = { select: () => self, not: () => self, is: () => self, gte: () => self, lt: () => self, eq: () => self, or: () => self,
        order: () => self, limit: async () => answer }
      return self
    } }
    const r = await readAudience('2026-11-30', db as never)
    expect(r.empty).toBeNull()
    expect(r.block.since).toBe('2026-10-05')
    expect(r.block.pieces[0]).toMatchObject({ id: A, sign_ups: 3, sessions: 3 })
    expect(tables).toEqual(['content_ideas', 'web_analytics_daily', 'web_analytics_daily', 'web_analytics_daily', 'mym_site_counts', 'web_analytics_daily'])

    const failing = { from: () => { const self: any = { select: () => self, not: () => self, is: () => self, gte: () => self, lt: () => self, order: () => self,
      limit: async () => ({ data: null, error: { message: 'down' } }) }; return self } }
    expect(await readAudience('2026-11-30', failing as never)).toMatchObject({ empty: 'audience: the published pieces could not be read (down)', block: { pieces: [] } })
  })

  it('is part of the Sunday sources and of the gather', () => {
    expect(readFileSync('apps/control-plane/api/week/options.ts', 'utf8')).toMatch(/audience: audience\.block/)
    expect(readFileSync('scripts/post-pack/board_feed.py', 'utf8')).toMatch(/'audience': sources\.get\('audience'\)/)
  })
})
