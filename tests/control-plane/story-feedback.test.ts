import { describe, expect, it } from 'vitest'
import { attachChannels, postKey, articlePath, attachLandings, storyFeedback } from '../../apps/control-plane/api/week/_storyFeedback'
import { landingVetoes, withoutTestableForecast } from '../../packages/contracts/src/whys'
import type { AudienceBlock, AudiencePiece } from '../../apps/control-plane/api/week/options'

const story = 'Staff were forced to hit a quota'
function piece(n: number, visits: number, idea = story): AudiencePiece {
  return { id: String(n), idea, series: 'gap', published_on: '2026-11-01', article_visits: visits,
    sessions: null, sign_ups: null, posts: [], reason: 'no tags' }
}
function block(pieces: AudiencePiece[]): AudienceBlock {
  return { pieces, since: '2026-10-01', basis: 'GA4', per_post_rows: null, counts: { pieces: pieces.length, measured: 0, unmeasured: pieces.length } }
}

describe('measured story selection', () => {
  it('only attributes exact first-week article sessions, once, separately from tracked subscriptions', () => {
    const page = { id: '1', published_url: 'https://home.makeyourmindup.ai/p/test' }
    const data = block([{ ...piece(1, 0), article_visits: undefined }])
    const days = Array.from({ length: 7 }, (_, i) => ({ metric_date: '2026-11-0' + (i + 1) }))
    const row = { ...days[0], dim_value: '/p/test', sessions: 7 }
    expect(articlePath('https://home.makeyourmindup.ai.example.org/p/test')).toBeNull()
    attachLandings(data, [page], [row], days.slice(1))
    attachLandings(data, [page, { ...page, id: '2' }], [row], days)
    expect(data.pieces[0]?.article_visits).toBeUndefined()
    attachLandings(data, [page], [row, row, { ...row, metric_date: '2026-11-08' }, { ...row, dim_value: '/p/test/comments' }], days)
    expect(data.pieces[0]).toMatchObject({ article_visits: 7, sign_ups: null, sessions: null })
  })
  it('uses same-series medians, updates in either direction and keeps a sparse read neutral', () => {
    const rows = [10, 12, 500, 3, 4, 5].map((v, i) => piece(i, v, i < 3 ? story : 'General news'))
    const read = () => storyFeedback({ idea: story }, 'gap', block(rows))
    expect(read().lift).toBe(2)
    expect(read().reason).toContain('In the first week, the median')
    rows[0]!.article_visits = rows[1]!.article_visits = 1
    expect(read().lift).toBe(-2)
    rows[5]!.series = 'other'
    expect(read().lift).toBe(0)
    // Control Centre checks the email for internal labels such as lowercase hyphenated slugs.
    expect(read().reason).toContain('visits in the first week.')
    expect(read().reason).not.toMatch(/first-week/i)
    expect(storyFeedback({ idea: 'A giant announced an acquisition' }, 'gap', block(rows)).eligible).toBe(false)
    expect(storyFeedback({ idea: 'A giant announced an acquisition', pitch: 'Why would a buyer need to own a cooling business?' }, 'gap', block(rows)).eligible).toBe(true)
  })
  it('prefers tracked sign-up rates over visits when comparable', () => {
    const rows = [1, 2, 3, 4, 5, 6].map((n, i) => ({ ...piece(n, i < 3 ? 5 : 20, i < 3 ? story : 'General news'), sessions: 100, sign_ups: i < 3 ? 9 : 1 }))
    expect(storyFeedback({ idea: story }, 'gap', block(rows))).toMatchObject({ basis: 'sign_up_rate', lift: 2 })
    rows[0]!.sessions = 12
    expect(storyFeedback({ idea: story }, 'gap', block(rows))).toMatchObject({ basis: 'article_visits', lift: -2 })
  })
})

it('allows one measurable forecast while retaining independent evidence, odds and date checks', () => {
  const shows = 'I predict UK vacancies will exceed 900000 by 31 December 2099. Check the ONS vacancies bulletin. I am wrong if vacancies reach 900000 or fewer.'
  const veto = (value: string) => landingVetoes({ shows: value, open_question: 'Where would you look first?' })
  expect(veto(shows)).toEqual([])
  expect(withoutTestableForecast(shows, '2100-01-01')).toBe(shows)
  for (const bad of [shows.replace('December', 'February'), shows.replace('the ONS vacancies bulletin', 'our internal data'),
    shows.replace('exceed 900000', 'rise'), shows.split(' I am wrong')[0]!, shows + ' I predict nothing.', shows + ' I am 90% confident.'])
    expect(veto(bad).length).toBeGreaterThan(0)
})

describe('distribution evidence', () => {
  const id = '12345678-1111-4222-8333-444444444444'
  const tag = 'piece-' + id + '-youtube'
  const edition = { id, channels:{youtube:{url:'https://youtube.com/watch?id=demo'},tiktok:{status:'planned'}}, scheduled_for: '2026-11-01' }
  const beats = Array.from({ length: 7 }, (_, i) => ({ day: '2026-11-0' + (i + 1), event:'beat', n:1 }))
  const click = { day:'2026-11-02', event:'go:subscribe', from_door:'yt', src:'sun-1101-12345678', n:5 }
  const read = { metric_date:'2026-11-03', dim_value:tag, users:12, sessions:8, captured_at:'2026-11-15T12:00:00Z' }
  it('keeps both schedule and legacy tags, never a bio or a different story', () => {
    expect(postKey(tag,id)).toBe('youtube')
    expect(postKey(id + '-short-x',id)).toBe('short-x')
    for(const key of ['bio',tag+'|x',tag.replace('1234','4444'),id+'-']) expect(postKey(key,id)).toBeNull()
  })
  it('joins exact schedule and channel counts separately from later sessions', () => {
    const audience = block([{...piece(1,2), id}])
    attachChannels(audience,[edition],[...beats,click,{...click,event:'signup',n:2},{...click,src:'bio'},
      {...click,day:'2026-11-08'},{...click,from_door:'ig'}],[read,{...read,metric_date:'2026-11-08'}])
    expect(audience.pieces[0]).toMatchObject({distributed_on:['youtube'],channels:[{channel:'youtube',clicks:5,accepted:2}],returns:[{post:'youtube',arrivals:12,visits:8}],sign_ups:null})
    const feedback=storyFeedback({idea:story},'gap',audience)
    expect(feedback.reason).toContain('5 clicks and 2 accepted sign-ups')
    expect(feedback.reason).toContain('8 return visits from 12 new readers')
    expect(feedback.lift).toBe(0)
  })
  it('holds incomplete and ambiguous evidence', () => {
    for(const [sources, counts] of [[[edition],[...beats.slice(1),click]],[[edition,{...edition,id:id.slice(0,-1)+'5'}],[...beats,click]],
      [[edition],[...beats,click,{...click,src:'overflow'}]]] as const) {
      const audience = block([{...piece(1,2),id}])
      attachChannels(audience,[...sources],[...counts],[{...read,captured_at:'2026-11-14'}])
      expect(audience.pieces[0]?.channels).toBeUndefined()
      expect(audience.pieces[0]?.returns).toBeUndefined()
    }
  })
  it('prefers comparable returns, then cover conversion, without adding overlapping GA conversions', () => {
    const rows = Array.from({length:6},(_,i) => ({...piece(i,10,i<3?story:'Other'),sessions:100,sign_ups:1,
      channels:[{channel:'youtube',clicks:100,accepted:i<3?2:12}],returns:[{post:'youtube',arrivals:100,visits:i<3?80:30}]}))
    const pick=()=>storyFeedback({idea:story},'gap',block(rows))
    expect(pick()).toMatchObject({basis:'return_visits',lift:2})
    rows[0]!.returns[0]!.arrivals=19
    expect(pick()).toMatchObject({basis:'cover_signups',lift:-2})
    expect(pick().reason.length).toBeLessThanOrEqual(230)
  })
})
