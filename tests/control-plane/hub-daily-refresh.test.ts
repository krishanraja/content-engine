import { describe, expect, it, vi } from 'vitest'

// Krish, 4 Dec 2026: "not a daily refresh of the news, and half the industry chips dont work due to such a sparse amount
// of news feeding in, and non english language news feeding in". And the 06:00 edition that day was lost to one
// invalid_snapshot. These hold the four fixes.
vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
})

import live from '../fixtures/hub/snapshot-2026-12-03.json' with { type: 'json' }
import { readSnapshot, salvage } from '../../apps/control-plane/lib/hub/snapshot'
import { carryForward, CARRY_DAYS, PER_INDUSTRY } from '../../apps/control-plane/lib/hub/carry'
import { inEnglish } from '../../apps/control-plane/lib/hub/feeds'
import type { Story } from '../../apps/control-plane/lib/hub/types'

const story = (id: string, subsector: string, date: string, curation = 7): Story => ({ id, subsector, date, source: 'Example', url: 'https://example.org/' + id,
  headline: 'A headline ' + id, dek: 'What happened.', why: 'Why it matters.', curation, companies: [], tickers: [], coverage: 1, image: { kind: null, url: null } })
const voice = (text: string) => ({ text, author: 'viewer', platform: 'youtube' as const, url: 'https://www.youtube.com/watch?v=abcdefghijk&lc=x' })

describe('one broken extra never sinks the edition', () => {
  it('the live edition reads as it is', () => {
    expect(readSnapshot(live)).not.toBeNull()
  })
  it('drops only the bad comment, question, card and fact, and keeps the stories', () => {
    const bad: any = structuredClone(live)
    bad.items[0].voices = [voice('A fine quote that stays.'), { ...voice('x'), url: 'http://insecure.example' }]
    bad.items[1].question = 'q'.repeat(300) + '?'
    bad.items[1].voices = [voice('One good quote here.'), voice('A second good quote here.')]
    bad.week_cards = [{ subsector: 'music', story_id: 'a', date: '2026-12-03', headline: 'H', change: 'C', you: 'Not starting right', source: 'S', url: 'https://example.org', money: 1, written_on: '2026-12-03' }]
    bad.piece_voices = { 'https://home.makeyourmindup.ai/p/a': [voice('Only one quote.')], 'https://home.makeyourmindup.ai/p/b': [voice('First of two.'), voice('Second of two.')] }
    bad.trends[0].items[0].facts = [{ claim: '', quote: 'q' }]
    expect(readSnapshot(bad)).toBeNull()
    const fixed = readSnapshot(salvage(bad))!
    expect(fixed).not.toBeNull()
    expect(fixed.items).toHaveLength(live.items.length)
    expect(fixed.items[0].voices).toBeUndefined()
    expect(fixed.items[1].question).toBeUndefined()
    expect(fixed.items[1].voices).toHaveLength(2)
    expect(fixed.week_cards).toEqual([])
    expect(Object.keys(fixed.piece_voices!)).toEqual(['https://home.makeyourmindup.ai/p/b'])
    expect(fixed.trends![0].items[0].facts).toBeUndefined()
  })
  it('never drops a story to make a broken edition pass', () => {
    const bad: any = structuredClone(live)
    bad.items[0].url = 'not a url'
    expect(readSnapshot(salvage(bad))).toBeNull()
  })
})

describe('the week carries forward', () => {
  const date = '2026-12-05'
  it('tops a thin day up with the week\'s stories and fills industries that had nothing new', () => {
    const fresh = [story('f1', 'music', date), story('f2', 'music', date)]
    const previous = [story('m1', 'music', '2026-12-04'), story('s1', 'sport', '2026-12-03'), story('p1', 'publishing_media', '2026-12-02'), story('g1', 'gaming', '2026-12-01')]
    const carried = carryForward(previous, fresh.map(s => s), date, 10)
    expect(carried.map(s => s.id)).toEqual(['s1', 'p1', 'g1'])
  })
  it(`keeps at most ${PER_INDUSTRY} an industry and drops a story ${CARRY_DAYS} days old or more`, () => {
    const previous = [story('a', 'sport', '2026-12-04'), story('b', 'sport', '2026-12-03'), story('c', 'sport', '2026-12-02'), story('old', 'film_tv', '2026-11-28')]
    expect(carryForward(previous, [], date, 10).map(s => s.id)).toEqual(['a', 'b'])
    expect(carryForward([story('edge', 'film_tv', '2026-11-29')], [], date, 10).map(s => s.id)).toEqual(['edge'])
  })
  it('never repeats a story printed fresh today, and never passes the room left', () => {
    const fresh = [story('same', 'music', date)]
    const previous = [{ ...story('same', 'music', '2026-12-04') }, story('x', 'sport', '2026-12-04'), story('y', 'gaming', '2026-12-04')]
    expect(carryForward(previous, fresh, date, 1).map(s => s.id)).toEqual(['x'])
  })
  it('never carries a story whose source or words are not English', () => {
    const korean = { ...story('k', 'music', '2026-12-03'), source: '재경일보' }
    expect(carryForward([korean, story('e', 'music', '2026-12-03')], [], date, 5).map(s => s.id)).toEqual(['e'])
  })
  it('keeps a carried story\'s own date and its quotes', () => {
    const quoted = { ...story('q', 'art_design', '2026-12-03'), voices: [voice('One quote kept.'), voice('Another quote kept.')] }
    const [kept] = carryForward([quoted], [], date, 5)
    expect(kept.date).toBe('2026-12-03')
    expect(kept.voices).toHaveLength(2)
  })
})

describe('English only', () => {
  it('drops a non-Latin outlet name or headline and another language in Latin script; keeps English from anywhere', () => {
    expect(inEnglish({ title: 'AI-assisted track tops South Korea\'s Inkigayo chart', summary: 'An AI song won a live music show.', outlet: '재경일보' })).toBe(false)
    expect(inEnglish({ title: 'AI 음악이 차트 1위', summary: '', outlet: 'Example' })).toBe(false)
    expect(inEnglish({ title: 'La inteligencia artificial llega a la música de los artistas', summary: 'El sector de la música y las discográficas para el año', outlet: 'El País' })).toBe(false)
    expect(inEnglish({ title: 'Google brings AI game-making tool Playground to India', summary: 'Anyone can build games with the new tool.', outlet: 'The Financial Express' })).toBe(true)
    expect(inEnglish({ title: 'Deezer says a third of uploads are AI', summary: 'The French streaming service gave the figure.', outlet: 'Le Monde in English' })).toBe(true)
  })
})
