import { describe, expect, it, vi } from 'vitest'

// What people are saying (Krish, 3 Dec 2026: "yes, get this 100% complete now"): public YouTube comments quoted word for
// word under a story. YouTube supplies every word; the judge only returns numbers, so it can never put words in a mouth.
vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
})

import { fitComment, keptVoices, pieceVoices, storyVoices, voicesFor, PIECES_PER_RUN, type Pick, type Query } from '../../apps/control-plane/lib/hub/voices'
import type { Story } from '../../apps/control-plane/lib/hub/types'

const comments = [
  'The KLF did it 27 years ago....\nAnd they were actually good.',
  'Isn’t he technically interpolating. Which has been done many times before when clearing a sample was too expensive.',
  'At least own the fact that it’s AI, that is all anyone is asking for here.',
  'Check out my channel for more https://spam.example',
  'too short',
]
type Calls = { search: number; videos: number; threads: number; archive: number; since: string[]; q: string[] }

function youtube(opts: { commentCount?: number; threads?: string[]; off?: boolean } = {}) {
  const calls: Calls = { search: 0, videos: 0, threads: 0, archive: 0, since: [], q: [] }
  const read = vi.fn(async (input: any) => {
    const u = new URL(String(input))
    const reply = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } })
    if (u.origin === 'https://home.makeyourmindup.ai') {
      calls.archive++
      return reply(Array.from({ length: 9 }, (_, i) => ({ canonical_url: `https://home.makeyourmindup.ai/p/piece-${i}?utm=x`, title: 'Piece ' + i,
        subtitle: 'What it says.', post_date: '2026-11-11T21:24:37.235Z' })))
    }
    expect(u.origin + u.pathname.replace(/[^/]+$/, '')).toBe('https://www.googleapis.com/youtube/v3/')
    expect(u.searchParams.get('key')).toBe('fixture-key')
    const path = u.pathname.split('/').at(-1)
    if (path === 'search') { calls.search++; calls.since.push(String(u.searchParams.get('publishedAfter'))); calls.q.push(String(u.searchParams.get('q'))); return reply({ items: [{ id: { videoId: 'Vh8JL7bRzfM' } }, { id: { videoId: 'aaaaaaaaaaa' } }] }) }
    if (path === 'videos') {
      calls.videos++
      return reply({ items: [
        { id: 'Vh8JL7bRzfM', snippet: { title: 'Reiki master wrote a UK hit', channelTitle: 'News', channelId: 'UCnews' }, statistics: { commentCount: String(opts.commentCount ?? 120) } },
        { id: 'aaaaaaaaaaa', snippet: { title: 'Quiet video', channelTitle: 'Other', channelId: 'UCother' }, statistics: { commentCount: '3' } }] })
    }
    if (path === 'commentThreads') {
      calls.threads++
      if (opts.off) return reply({ error: { errors: [{ reason: 'commentsDisabled' }] } }, 403)
      return reply({ items: (opts.threads ?? comments).map((text, i) => ({ id: 'thread' + i, snippet: { topLevelComment: { snippet: {
        textDisplay: text, authorDisplayName: '@viewer' + i, authorChannelId: { value: i === 2 ? 'UCviewer' : 'UC' + i }, likeCount: i === 0 ? 22 : 0 } } } })) })
    }
    throw Error('unexpected ' + u)
  })
  return { read: read as unknown as typeof fetch, calls }
}
const topic = { headline: 'A Reiki master wrote a UK number two', summary: 'Both AI and human.', date: '2026-12-02' }
const query: Query = async () => 'Movin to the Sun AI controversy'

describe('the gate', () => {
  it('keeps a plain comment as written, whitespace collapsed', () => {
    expect(fitComment('The KLF did it 27 years ago....\nAnd  they were actually good.', 'UC1', 'UCnews')).toBe('The KLF did it 27 years ago.... And they were actually good.')
  })
  it('drops links, mentions, short, long, shouting, abuse and the video’s own channel', () => {
    expect(fitComment('Find the whole thing at www.example.com please', 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('@someone you are wrong about all of this', 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('Nice one', 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('A fair point. '.repeat(40), 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('THIS IS THE WORST THING I HAVE EVER HEARD', 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('What a load of shit this whole story is', 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('Thanks for watching, more next week everyone', 'UCnews', 'UCnews')).toBeNull()
    expect(fitComment('\u{1F525}\u{1F525}\u{1F525}\u{1F525}\u{1F525}\u{1F525}\u{1F525}\u{1F525}\u{1F525}\u{1F525}', 'UC1', 'UCnews')).toBeNull()
  })
})

describe('the quotes', () => {
  it('are YouTube’s own words, author, likes and link, in the judge’s order', async () => {
    const { read, calls } = youtube()
    const pick: Pick = vi.fn(async (_topic, videos, candidates) => {
      expect(videos.map(v => v.id)).toEqual(['Vh8JL7bRzfM'])
      expect(candidates.map(c => c.text)).toHaveLength(3)
      return { video: 0, picks: [2, 0, 0, 1] }
    })
    expect(await voicesFor(topic, 'fixture-key', { read, pick, query })).toEqual([
      { text: comments[2], author: 'viewer2', platform: 'youtube', url: 'https://www.youtube.com/watch?v=Vh8JL7bRzfM&lc=thread2' },
      { text: 'The KLF did it 27 years ago.... And they were actually good.', author: 'viewer0', platform: 'youtube', likes: 22, url: 'https://www.youtube.com/watch?v=Vh8JL7bRzfM&lc=thread0' },
      { text: comments[1], author: 'viewer1', platform: 'youtube', url: 'https://www.youtube.com/watch?v=Vh8JL7bRzfM&lc=thread1' },
    ])
    // The model's short search, over videos from the six weeks before the story, so an old video on a like topic is not quoted.
    expect(calls.q).toEqual(['Movin to the Sun AI controversy'])
    expect(calls.since).toEqual(['2026-10-18T00:00:00Z'])
  })
  it('take no words from the judge: only its numbers are read', async () => {
    const { read } = youtube()
    const pick = (async () => ({ video: 0, picks: [0, 1], text: ['Words the model made up'] })) as unknown as Pick
    const out = await voicesFor(topic, 'fixture-key', { read, pick, query })
    expect(out?.map(v => v.text)).toEqual(['The KLF did it 27 years ago.... And they were actually good.', comments[1]])
  })
  it('are nothing when the judge finds no video about the story, picks fewer than two, or picks out of range', async () => {
    for (const reply of [{ video: null, picks: [0, 1] }, { video: 0, picks: [0] }, { video: 0, picks: [7, 9] }, { video: 3, picks: [0, 1] }]) {
      expect(await voicesFor(topic, 'fixture-key', { read: youtube().read, pick: async () => reply, query })).toBeNull()
    }
  })
  it('are nothing, with no judge call, when the videos have too few comments or comments are off', async () => {
    const pick = vi.fn()
    expect(await voicesFor(topic, 'fixture-key', { read: youtube({ commentCount: 4 }).read, pick, query })).toBeNull()
    expect(await voicesFor(topic, 'fixture-key', { read: youtube({ off: true }).read, pick, query })).toBeNull()
    expect(pick).not.toHaveBeenCalled()
  })
  it('search on the headline when the query writer fails or returns something that is not a plain search', async () => {
    for (const bad of [async () => { throw Error('budget') }, async () => '', async () => 'one', async () => 'word '.repeat(12)] as Query[]) {
      const { read, calls } = youtube()
      await voicesFor(topic, 'fixture-key', { read, pick: async () => ({ video: 0, picks: [0, 1] }), query: bad })
      expect(calls.q).toEqual([topic.headline])
    }
  })
})

const story = (id: string, voices?: Story['voices']): Story => ({ id, subsector: 'music', date: '2026-12-02', source: 'Example', url: 'https://example.org/' + id,
  headline: 'A Reiki master wrote a UK number two', dek: 'Both.', why: 'It matters.', companies: [], tickers: [], coverage: 1, image: { kind: null, url: null },
  ...(voices ? { voices } : {}) })
const two = [{ text: 'An earlier quote kept as it was.', author: 'a', platform: 'youtube' as const, url: 'https://www.youtube.com/watch?v=Vh8JL7bRzfM&lc=x' },
  { text: 'A second earlier quote kept too.', author: 'b', platform: 'youtube' as const, url: 'https://www.youtube.com/watch?v=Vh8JL7bRzfM&lc=y' }]

describe('the edition', () => {
  it('voices each story that has none and leaves the rest alone', async () => {
    const { read, calls } = youtube()
    const out = await storyVoices([story('a'), story('b', two)], { read, pick: async () => ({ video: 0, picks: [0, 1] }), query, key: 'fixture-key' })
    expect(out[0].voices).toHaveLength(2)
    expect(out[1].voices).toBe(two)
    expect(calls.search).toBe(1)
  })
  it('does nothing without a key', async () => {
    const { read, calls } = youtube()
    const items = [story('a')]
    expect(await storyVoices(items, { read, pick: vi.fn(), query, key: '' })).toBe(items)
    expect(calls.search + calls.archive).toBe(0)
  })
  it('carries a piece’s quotes forward and tries a limited number of the rest each run', async () => {
    const { read, calls } = youtube()
    const out = await pieceVoices({ 'https://home.makeyourmindup.ai/p/piece-0': two }, { read, pick: async () => ({ video: 0, picks: [1, 2] }), query, key: 'fixture-key' })
    expect(out['https://home.makeyourmindup.ai/p/piece-0']).toBe(two)
    expect(Object.keys(out)).toHaveLength(1 + PIECES_PER_RUN)
    expect(calls.search).toBe(PIECES_PER_RUN)
    expect(out['https://home.makeyourmindup.ai/p/piece-1'][0].author).toBe('viewer1')
  })
  it('keeps carried quotes with no key', async () => {
    const { read } = youtube()
    expect(await pieceVoices({ 'https://home.makeyourmindup.ai/p/piece-0': two }, { read, pick: vi.fn(), query, key: '' })).toEqual({ 'https://home.makeyourmindup.ai/p/piece-0': two })
  })
})

// The first live quotes (4 Dec 2026) were Korean, under an English edition (Krish, 2026-12-04: "non english language
// news feeding in"), and one piece showed the same person twice.
describe('English only, one quote a person', () => {
  const korean = { text: '노래는 듣는 사람이 판단한다. 좋으면 끝 AI는 거스럴수 없다', author: '꿈같은일장춘몽', platform: 'youtube' as const, url: 'https://www.youtube.com/watch?v=757oTJ4RiTo&lc=a' }
  const english = (author: string, text = 'Their censorship was horrible and drove users away.') => ({ text, author, platform: 'youtube' as const, url: 'https://www.youtube.com/watch?v=JVVr-5LQ5Js&lc=' + author })
  it('the gate drops a comment in another language', () => {
    expect(fitComment(korean.text, 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('La inteligencia artificial no es música de verdad para los artistas', 'UC1', 'UCnews')).toBeNull()
    expect(fitComment('A fair point about who gets paid for this song.', 'UC1', 'UCnews')).not.toBeNull()
  })
  it('quotes already live are cleared when they break the rule, and a story left with too few is tried again', async () => {
    expect(keptVoices([korean, { ...korean, author: 'dream725', text: '저의 경우 멜로디와 보컬보단 가사에 대한 공감이 큽니다.' }])).toBeUndefined()
    expect(keptVoices([english('anonymous1990s'), english('anonymous1990s', 'Disney is producing more of it these days.'), english('bajaninnovations')])?.map(v => v.author))
      .toEqual(['anonymous1990s', 'bajaninnovations'])
    const { read, calls } = youtube()
    const [item] = await storyVoices([story('k', [korean, korean])], { read, pick: async () => ({ video: 0, picks: [0, 1] }), query, key: 'fixture-key' })
    expect(calls.search).toBe(1)
    expect(item.voices?.every(v => !/\p{Script=Hangul}/u.test(v.text))).toBe(true)
    const [cleared] = await storyVoices([story('k', [korean, korean])], { read, pick: vi.fn(), query, key: '' })
    expect(cleared.voices).toBeUndefined()
  })
})
