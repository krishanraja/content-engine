import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { KEYWORD_CHANNELS, SCHEDULE_CONFIG, linkFieldWords, placementFor, type ScheduleConfig } from '../../apps/control-plane/api/board/_growthPlacement'
import { publishHead, releasedChannels } from '../../apps/control-plane/api/board/_weekModel'
import type { Draft } from '../../apps/control-plane/api/board/_manifest'

// The Publish prompt, as the Buffer plan Krish approved on 8 Dec 2026 fixes it (play B1, B2 and what to stop; ManyChat
// play M1). The hand-pasted prompt scheduled every channel itself and said "no links", which skipped Growth's subscribe
// gate: 0 of the last 100 sends carried a counted link. Now a channel the week's schedule card carries the post on is
// Growth's release's, and the session never calls Buffer for it; any other channel is the fallback, run only from a
// growth-makeyourmindup checkout; captions carry no link and Growth adds the one counted link in its field; and when
// Growth marks the post cta: keyword, its Instagram or Facebook caption ends on Growth's armed line, word for word.
// Synthetic pieces and files only.

const WEEK = '2026-12-14'
const MON = '8287846b-6618-4a19-9fb8-23ad4eca2718'
const ON = { ...SCHEDULE_CONFIG, enabled: true } as ScheduleConfig
const SHA = 'd'.repeat(64)
const asset = (name: string, order: number) => ({ name, drive_id: name[0].repeat(25), sha256: String(order).repeat(64), order, url: `https://drive.google.com/file/d/${name[0].repeat(25)}/view` })
const draft: Draft = {
  piece_id: MON, sha256: SHA, qa: 'passed', assets: [asset('short_video', 1), asset('vertical_cover', 2)], channels: ['instagram', 'youtube', 'tiktok'],
  posts: Object.fromEntries(['instagram', 'youtube', 'tiktok'].map(c => [c, { words_sha256: 'e'.repeat(64), title_sha256: null, assets: ['short_video'], cover: null }])),
}
const day = (state = 'approved', sha = SHA) => ({ day: 'mon' as const, date: WEEK, piece_id: MON, manifest: { sha256: sha, state } as never })
const model = (cfg: ScheduleConfig) => ({ week: WEEK, drafts: { [MON]: draft }, pieces: [], scheduleConfig: cfg })

describe('which channels are Growth\'s release\'s', () => {
  it('none while the week\'s schedule card is off (its default, until Krish rules)', () => {
    expect(SCHEDULE_CONFIG.enabled).toBe(false)
    expect(releasedChannels(model(SCHEDULE_CONFIG), day(), MON)).toEqual([])
  })

  it('switched on: exactly the kept channels the card lists for this post, never a channel it does not carry', () => {
    // TikTok is in the manifest and not a kept channel; Substack Notes is kept and not in this manifest.
    expect(releasedChannels(model(ON), day(), MON)).toEqual(['instagram', 'youtube'])
  })

  it('none for a manifest his Approve for publish does not bind, or for a post that is not the day\'s piece', () => {
    expect(releasedChannels(model(ON), day('draft'), MON)).toEqual([])
    expect(releasedChannels(model(ON), day('approved', 'f'.repeat(64)), MON)).toEqual([])
    expect(releasedChannels(model(ON), day(), '36886e0b-4b32-473b-be72-b0aef31fccef')).toEqual([])
    expect(releasedChannels(model(ON), day(), null)).toEqual([])
  })
})

describe('the Publish prompt', () => {
  const fallback = publishHead('voiceover', 'Mon 14 Dec')

  it('starts the fallback from a growth-makeyourmindup checkout, never a content-engine or claude.ai session', () => {
    expect(fallback).toContain('0. Work from a growth-makeyourmindup checkout: attach krishanraja/growth-makeyourmindup and run from its root')
    expect(fallback).toContain('Never schedule it from a content-engine or claude.ai session.')
    expect(fallback).toContain('schedule this one approved, finished post in Buffer')
  })

  it('says no link in the caption, and where Growth adds the one counted link, never "no links"', () => {
    expect(fallback).not.toMatch(/no links/)
    expect(fallback).toContain('no link in the caption: Growth adds the one counted link in its link field (the profile bio on Instagram, the description\'s last line on YouTube and the profile bio on TikTok)')
    expect(fallback).toContain('never in the words')
    expect(linkFieldWords(['facebook', 'substack-notes', 'youtube', 'instagram']))
      .toBe('the first comment on Facebook, the link card on Substack Notes, the description\'s last line on YouTube and the profile bio on Instagram')
  })

  it('ends an Instagram or Facebook caption on Growth\'s armed line, word for word, when Growth marks it cta: keyword', () => {
    expect(KEYWORD_CHANNELS).toEqual(['instagram', 'facebook'])
    expect(fallback).toContain('When Growth marks this post cta: keyword (its row in specs/keywords.json), the Instagram caption ends on Growth\'s armed line, word for word, with nothing after it')
    expect(fallback).toContain('a keyword mark with no armed line holds that channel')
  })

  it('leaves the channels the card carries to Growth\'s release: the session never calls Buffer for them', () => {
    const p = publishHead('voiceover', 'Mon 14 Dec', ['instagram', 'youtube'])
    expect(p).toContain('Growth\'s release schedules it on Instagram and YouTube')
    expect(p).toContain('Do not call Buffer for Instagram and YouTube from this session.')
    expect(p).toContain('while the card is held or not signed, the post waits there')
    // The rest is the fallback: TikTok and X only, from a growth checkout, with no keyword channel left.
    expect(p).toContain('1. Channels: TikTok and X (TikTok: ')
    expect(p).not.toContain('Channels: Instagram')
    expect(p).toContain('0. Work from a growth-makeyourmindup checkout')
    expect(p).not.toContain('cta: keyword')
  })

  it('with every channel on the card, schedules nothing: it reports that the post waits on the card and stops', () => {
    const all = placementFor('voiceover')!.channels.map(c => c.channel)
    const p = publishHead('voiceover', 'Mon 14 Dec', all)
    expect(p).toContain('Do not call Buffer for Instagram, YouTube, TikTok and X from this session.')
    expect(p).toContain('Nothing else here is yours to schedule')
    expect(p).not.toContain('1. Channels:')
    expect(p).not.toContain('Schedule through the Buffer connector')
  })

  it('the board\'s own week (switch off) carries the fixed prompt, and no Publish prompt anywhere says "no links"', () => {
    const fixture = readFileSync('apps/control-plane/api/board/fixtures/week-2026-11-09.view.json', 'utf8')
    expect(fixture).toContain('0. Work from a growth-makeyourmindup checkout')
    expect(fixture).not.toMatch(/no emojis, no links/)
  })
})
