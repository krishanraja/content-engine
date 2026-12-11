import { describe, expect, it, vi } from 'vitest'

vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
})

// Where the edition's stories come from (Ruling, Krish, 2026-12-11: "There's so much Chinese and Vietnamese and Korean
// news. Why? This should be usa 60% UK 25% AU 15%"). The cases are the edition makeyourmindup.ai showed on 10 Dec 2026.
import { admitted, byShares, namedPlaces, outletPlace, placeOf, storyPlace, SHARES, type Place } from '../../apps/control-plane/lib/hub/regions'
import { candidatePlace, feeds, onBeat, type Candidate } from '../../apps/control-plane/lib/hub/feeds'
import { carryForward } from '../../apps/control-plane/lib/hub/carry'
import { cardPlace, weekCards, type WeekCard } from '../../apps/control-plane/lib/hub/weekCards'
import { sectors, trendLanes, type Story } from '../../apps/control-plane/lib/hub/types'

const story = (id: string, headline: string, url: string, dek = 'A plain account.', date = '2026-12-09', subsector = 'film_tv'): Story => ({
  id, subsector, date, source: 'Outlet', url, headline, dek, why: 'It changes the work.', curation: 7,
  companies: [], tickers: [], coverage: 1, image: { kind: null, url: null } })
const row = (title: string, domain: string, over: Partial<Candidate> = {}): Candidate => ({ title, summary: '', url: 'https://' + domain + '/a',
  date: '2026-12-10T09:00:00Z', outlet: 'Outlet', domain, sector: 'film_tv', ...over })

describe('placing a story', () => {
  it('places the stories Krish saw on 10 Dec 2026 where they are from', () => {
    expect(storyPlace(story('vn', 'AI film studio launches image-rights deals', 'https://www.vietnam.vn/en/xuong-phim-ai',
      'A newly launched AI film studio in Vietnam is offering image-rights deals'))).toBe('elsewhere')
    expect(storyPlace(story('kr', 'MPAG develops AI-powered mymusic5 app', 'https://www.hellokpop.com/news/mpag'))).toBe('elsewhere')
    expect(storyPlace(story('cn', 'Chinese animated feature pairs hand-drawn storyboards with generative AI',
      'https://www.hollywoodreporter.com/movies/movie-news/born-of-the-tide'))).toBe('elsewhere')
    expect(storyPlace(story('it', 'Gigi D\'Alessio says his voice was cloned for a song he never sang', 'https://www.wantedinrome.com/news/gigi'))).toBe('elsewhere')
    expect(storyPlace(story('au', 'Copyright law could reach existing contracts', 'https://www.abc.net.au/news/2026-12-08/ai-copyright',
      'Australia\'s federal government is drafting copyright legislation'))).toBe('au')
    expect(storyPlace(story('uk', 'Canva launches AI assistant Cora', 'https://www.creativebloq.com/news/canva'))).toBe('uk')
    expect(storyPlace(story('us', 'Publishers start billing the bots instead of blocking them', 'https://www.niemanlab.org/2026/12/bots'))).toBe('us')
    expect(storyPlace(story('us2', 'Roblox lets US children as young as nine build games with AI', 'https://startupfortune.com/roblox'))).toBe('us')
  })

  it('reads US with its capitals, so the word us is no place', () => {
    expect(namedPlaces('Why AI is coming for us').us).toBe(0)
    expect(namedPlaces('A U.S. studio and a US label').us).toBe(2)
  })

  it('takes the longest place a text names: New South Wales is Australia, Latin America is elsewhere', () => {
    expect(namedPlaces('A New South Wales festival')).toMatchObject({ au: 1, uk: 0 })
    expect(namedPlaces('Latin American labels')).toMatchObject({ us: 0, elsewhere: 1 })
    expect(namedPlaces('A Northern Ireland studio')).toMatchObject({ uk: 1, elsewhere: 0 })
  })

  it('lets a market named at least as often as everywhere else win, and an outlet elsewhere settle it', () => {
    expect(placeOf({ text: 'US label signs deal with Korean studio', host: 'variety.com' })).toBe('us')
    expect(placeOf({ text: 'Korean and Japanese studios sign a US deal', host: 'variety.com' })).toBe('elsewhere')
    expect(placeOf({ text: 'US label signs AI deal', host: 'www.koreaherald.com' })).toBe('elsewhere')
  })

  it('falls back to the outlet, then to the market whose edition found it', () => {
    expect(outletPlace('pressgazette.co.uk')).toBe('uk')
    expect(outletPlace('www.mumbrella.com.au')).toBe('au')
    expect(outletPlace('deadline.com')).toBe('us')
    expect(outletPlace('news.example.de')).toBe('elsewhere')
    expect(outletPlace('openai.ai')).toBeNull()
    expect(placeOf({ text: 'A studio ships an AI tool', host: 'example.com', found: 'au' })).toBe('au')
    expect(placeOf({ text: 'A studio ships an AI tool', host: 'example.com' })).toBeNull()
  })

  it('prints only a market with a share, and never turns away a story it cannot place', () => {
    expect(admitted('elsewhere')).toBe(false)
    expect(admitted('us')).toBe(true)
    expect(admitted(null)).toBe(true)
  })
})

describe('the shares', () => {
  it('are 60% United States, 25% United Kingdom and 15% Australia', () => {
    expect(SHARES).toEqual({ us: 60, uk: 25, au: 15 })
  })

  it('order a plentiful list 12, 5 and 3 in every 20, best first within each market, and leave out elsewhere', () => {
    const rows = [...Array.from({ length: 30 }, (_, i) => ({ id: 'uk' + i, p: 'uk' as Place })), ...Array.from({ length: 30 }, (_, i) => ({ id: 'us' + i, p: 'us' as Place })),
      ...Array.from({ length: 30 }, (_, i) => ({ id: 'au' + i, p: 'au' as Place })), { id: 'x', p: 'elsewhere' as Place }]
    const out = byShares(rows, r => r.p).slice(0, 20)
    const count = (p: Place) => out.filter(r => r.p === p).length
    expect([count('us'), count('uk'), count('au')]).toEqual([12, 5, 3])
    expect(out.filter(r => r.p === 'us').map(r => r.id).slice(0, 3)).toEqual(['us0', 'us1', 'us2'])
    expect(byShares(rows, r => r.p).some(r => r.p === 'elsewhere')).toBe(false)
  })

  it('give a market\'s turns to the rest when it runs out, and keep unplaced rows last', () => {
    const rows = [{ id: 'au0', p: 'au' as Place }, { id: 'n', p: null }, { id: 'us0', p: 'us' as Place }, { id: 'us1', p: 'us' as Place }]
    expect(byShares(rows, r => r.p).map(r => r.id)).toEqual(['us0', 'au0', 'us1', 'n'])
  })
})

describe('every stage holds to it', () => {
  it('searches each industry and trend lane in each market\'s own Google News edition', () => {
    const google = feeds.filter(f => f.outlet === 'Google News')
    expect(google).toHaveLength((sectors.length + trendLanes.length) * 3)
    for (const [region, gl] of [['us', 'US'], ['uk', 'GB'], ['au', 'AU']]) {
      const ours = google.filter(f => f.region === region)
      expect(ours).toHaveLength(sectors.length + trendLanes.length)
      expect(ours.every(f => new URL(f.url).searchParams.get('gl') === gl)).toBe(true)
    }
    expect(feeds.filter(f => f.outlet !== 'Google News').every(f => ['us', 'uk', 'au'].includes(String(f.region)))).toBe(true)
  })

  it('turns away a candidate from elsewhere at the feed gate', () => {
    expect(onBeat(row('MPAG develops AI-powered mymusic5 app', 'hellokpop.com', { region: 'uk' }))).toBe(false)
    expect(onBeat(row('Vietnamese studio licenses actors\' faces for AI films', 'example.com', { region: 'us' }))).toBe(false)
    expect(onBeat(row('Studio licenses actors\' faces for AI films', 'variety.com', { region: 'us' }))).toBe(true)
    expect(candidatePlace(row('Studio licenses faces for AI films', 'example.com', { region: 'au' }))).toBe('au')
  })

  it('carries no story from elsewhere forward', () => {
    const previous = [story('cn', 'Chinese animated feature pairs storyboards with generative AI', 'https://www.hollywoodreporter.com/a'),
      story('us', 'Netflix sets AI rules for its films', 'https://variety.com/a')]
    expect(carryForward(previous, [], '2026-12-11', 5).map(s => s.id)).toEqual(['us'])
  })

  it('keeps no week card from elsewhere, and makes none from a story placed elsewhere', async () => {
    const vn: WeekCard = { subsector: 'film_tv', story_id: 'vn', date: '2026-12-09', headline: 'AI film studio launches',
      change: 'A newly launched AI film studio in Vietnam is offering image-rights deals.', you: 'If you act, you could license your face.',
      source: 'Vietnam.vn', url: 'https://www.vietnam.vn/en/xuong-phim-ai', money: 3, written_on: '2026-12-09' }
    expect(cardPlace(vn)).toBe('elsewhere')
    const write = async (s: Story): Promise<WeekCard> => ({ ...vn, story_id: s.id, headline: s.headline, url: s.url, change: 'A studio will pay actors.' })
    const items = [story('cn', 'Chinese studio will pay actors for AI likeness deals', 'https://variety.com/cn'),
      story('us', 'Hollywood studio will pay actors for AI likeness deals', 'https://variety.com/us')]
    const cards = await weekCards(items, [vn], '2026-12-11', write)
    expect(cards.map(c => c.story_id)).toEqual(['us'])
  })
})
