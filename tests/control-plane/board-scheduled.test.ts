import { describe, expect, it } from 'vitest'
import { buildView, viewProblems, type ViewInputs, lockBodyHash } from '../../apps/control-plane/api/board/_view'
import { pieceScheduled, recordScheduled, scheduledOf } from '../../apps/control-plane/api/board/_posted'
import { reportPosts } from '../../apps/control-plane/api/board/_offdayItems'
import { approvedAll } from './_approvals'

// A piece's scheduled posts on the board (docs/PUBLISH_BOARDS.md, "Where everything is"). Ruling (Krish, 2026-11-12):
// the board shows exactly where everything is. Fri 13 Nov was scheduled while the board said "Ready to post: Growth
// posts it on the day": the write-back took only a post that went out, and the off-day one has no piece. Growth now
// reports a piece's scheduled posts through the same route (POST /offday-posts, a piece's entries), each kept on the
// day's box for its channel, and the day says when it goes out.

type Body = Record<string, any>
const WEEK = '2026-11-09'
const FRI = 'f3fcd5e1-573e-4692-a413-db7c5823a10e'
const AT = '2026-11-10T10:00:00Z'
const takes = ['long', 'short'].map(cut => ({ cut, path: `recordings/${cut}.mp4`, at: AT }))
const cuts = ['long', 'short'].map(cut => ({ cut, name: `${cut}.mp4`, path: `x/${cut}.mp4`, at: AT, thumbnail: { path: `x/${cut}.jpg` } }))
const piece = { id: FRI, idea: 'Meta staff were ranked by AI use. They gamed it.', scheduled_for: '2026-11-13', lane_slot: 'mind_the_gap', state: 'drafting', buried_at: null, body: '',
  updated_at: AT, meta: { making: { recordings: takes, video_assets: cuts }, look: { production: 'face-with-proof', at: AT } } }
const yes = { doc_id: 'yes-fri-words', updated_by: 'engine', body: { kind: 'yes', day: 'fri', via: 'words', approved: true, words: 'ready to go', at: AT, said_at: AT, said_where: 'session', session_ref: 'https://claude.ai/code/session_x' } }
const scripts = { doc_id: 'fri-scripts', updated_by: 'Krish', body: { approved: true, piece_id: FRI, at: AT } }
const notes = { tick_id: 'fri-substack-notes', updated_by: 'growth', body: { done: false, day: 'fri', piece_id: FRI, step: 'substack-notes', channel: 'substack-notes', label: 'Substack Notes', by: 'growth',
  scheduled: [{ due_at: '2026-11-13T17:40:00.000Z', buffer_post_id: '6af4e3a977f44b6536fa99f8', at: '2026-11-12T12:00:00Z' }] } }
const inputs = (over: Partial<ViewInputs> = {}): ViewInputs => ({ week: WEEK, now: new Date('2026-11-12T15:00:00Z'), pieces: [piece], picks: [yes, scripts], queue: [], history: [], runs: {}, north_star: null,
  ideas: null, locks: { fri: 'Signed by Krish: "yes", 2026-11-07, lock sha256 ' + lockBodyHash('') }, approvals: approvedAll(WEEK, [piece]), research_files: { fri: true }, ...over } as ViewInputs)

describe('a piece Growth has scheduled', () => {
  it('withholds the Growth prompt when a day yes outlives the checked package', () => {
    const stale = { ...piece, meta: { ...piece.meta, fact_check: { passed: false },
      making: { ...piece.meta.making, pack: { folder: 'Fixture' } } } }
    const view = buildView(inputs({ pieces: [stale] }))
    expect(viewProblems(view)).toEqual([])
    const friday = view.days.find(d => d.day === 'fri')!
    expect(friday.who).toBe('stuck')
    expect(friday.next).toMatch(/make the files again/)
    expect(friday.actions.some(a => a.kind === 'prompt' && a.label.includes('Growth'))).toBe(false)
    expect(friday.actions.some(a => a.kind === 'press' && ['yes-fri-board', 'fri-publish'].includes(a.id))).toBe(false)
  })

  it('keeps a missing checked pack on hold even when a day answer exists', () => {
    const missing = { ...piece, meta: { ...piece.meta, fact_check: { passed: false } } }
    const friday = buildView(inputs({ pieces: [missing] })).days.find(d => d.day === 'fri')!
    expect(friday.who).toBe('stuck')
    expect(friday.detail[0]).toMatchObject({ h: 'Package on hold', p: expect.stringContaining('facts') })
    expect(friday.actions.some(a => a.kind === 'prompt' && a.label.includes('Growth'))).toBe(false)
  })

  it('says when it goes out, from Growth\'s record, and the piece is Scheduled', () => {
    const before = buildView(inputs()).days.find(d => d.day === 'fri')!
    expect(before.next).toBe('You approved this in your own words. Ready to post. The posting program posts it on the day')
    const v = buildView(inputs({ ticks: [notes] }))
    const fri = v.days.find(d => d.day === 'fri')!
    expect(fri.next).toBe('You approved this in your own words. Scheduled: Substack Notes, from Fri 13 Nov, 12:40')
    expect(fri.pieces[0].stage).toEqual({ state: 'scheduled', label: 'Scheduled on Substack Notes for Fri 13 Nov, 12:40', at: '2026-11-13T17:40:00.000Z', links: [] })
    // The day's approved option is the day's piece: one stage, never two (Wed 11 read "Missed" on its option while the day
    // was published on every channel).
    const withOption = buildView(inputs({ ticks: [notes], ideas: { days: { fri: [{ id: FRI, so_what: 'Meta staff gamed it.', story: 'They gamed it.' }] } } })).days.find(d => d.day === 'fri')!
    const mine = withOption.options.filter(x => x.id === FRI)
    expect(mine).toHaveLength(1)
    expect(mine[0].stage).toEqual(withOption.pieces[0].stage)
    expect(fri.posted).toEqual([]) // scheduled is not out
    expect(viewProblems(v)).toEqual([])
  })

  it('reads only Growth\'s own boxes, not ones already out, and the soonest first', () => {
    const out = { ...notes, tick_id: 'fri-x', body: { ...notes.body, done: true, step: 'x', channel: 'x', label: 'X' } }
    const later = { ...notes, tick_id: 'fri-threads', body: { ...notes.body, step: 'threads', channel: 'threads', label: 'Threads', scheduled: [{ due_at: '2026-11-13T18:00:00.000Z' }] } }
    expect(scheduledOf([later, out, notes, { ...notes, updated_by: 'Krish' }], 'fri', FRI).map(s => s.label)).toEqual(['Substack Notes', 'Threads'])
  })

  it('keeps yesterday’s unconfirmed post open for one day, then marks it missed', () => {
    // At 01:00 UTC it was still Friday in New York. The old slot does not make it scheduled for Saturday.
    const past = { ...notes, body: { ...notes.body, scheduled: [{ due_at: '2026-11-14T01:00:00Z' }] } }
    const saturday = buildView(inputs({ ticks: [past], now: new Date('2026-11-14T15:00:00Z') }))
    expect(viewProblems(saturday)).toEqual([])
    const fri = saturday.days.find(d => d.day === 'fri')!
    expect(fri.next).toMatch(/^Late:/)
    expect(fri.next).toContain('there is no link to the post yet')
    expect(fri.actions.some(a => a.kind === 'prompt' && a.label.includes('Growth'))).toBe(false)
    expect(fri.pieces[0].stage?.state).toBe('made')
    expect(fri.posted).toEqual([])
    const sunday = buildView(inputs({ ticks: [past], now: new Date('2026-11-15T15:00:00Z') }))
    expect(sunday.days.find(d => d.day === 'fri')!.pieces[0].stage?.state).toBe('missed')
  })

  it('pairs the latest valid receipt with its own time and address on both the day and the piece', () => {
    const latest = { posted_at: '2026-11-13T14:00:00-05:00', url: 'https://example.test/latest', buffer_post_id: 'b' }
    const early = { posted_at: '2026-11-13T18:00:00Z', url: 'https://example.test/early', buffer_post_id: 'a' }
    const invalid = { posted_at: '2026-11-13T20:00:00Z', url: 'wrong', buffer_post_id: 'c' }
    for (const posts of [[early, latest], [invalid, latest, early]]) {
      const tick = { ...notes, body: { ...notes.body, done: true, at: early.posted_at, posts } }
      const view = buildView(inputs({ ticks: [tick] }))
      const friday = view.days.find(d => d.day === 'fri')!
      expect(friday.next).not.toContain('Ready to post')
      expect(friday.actions.some(a => a.kind === 'prompt' && a.label.includes('Growth'))).toBe(false)
      expect(friday.posted).toMatchObject([{ at: latest.posted_at, href: latest.url }])
      expect(friday.pieces[0].stage).toMatchObject({ state: 'live', at: latest.posted_at, links: [{ href: latest.url }] })
      expect(viewProblems(view)).toEqual([])
    }
  })
})

describe('Growth reports a piece\'s scheduled posts', () => {
  function fake(scheduledFor = '2026-11-13', ticks: Body[] = []) {
    const saved: Body[] = []
    const q = (table: string) => {
      const where: Array<(r: Body) => boolean> = []
      const self: any = {
        select: () => self, eq: (k: string, v: unknown) => { where.push(r => String(r[k] ?? '') === String(v)); return self }, in: () => self, or: () => self, limit: () => self,
        maybeSingle: () => Promise.resolve({ data: (table === 'content_ideas' ? [{ id: FRI, scheduled_for: scheduledFor }] : table === 'board_ticks' ? ticks : []).find(r => where.every(w => w(r))) ?? null, error: null }),
        then: (ok: (v: unknown) => unknown) => Promise.resolve({ data: [], error: null }).then(ok),
      }
      return self
    }
    return { saved, db: { from: q, rpc: async (fn: string, a: Body) => { saved.push({ fn, ...a }); return { data: { ok: true }, error: null } } } }
  }
  const entry = { piece_id: FRI, day: 'fri', state: 'scheduled', channel: 'substack-notes', due_at: '2026-11-13T17:40:00Z', buffer_post_id: '6af4e3a977f44b6536fa99f8' }

  it('keeps it on the day\'s box for that channel, never as out', async () => {
    const f = fake()
    const r = await reportPosts(f.db as never, WEEK, { posts: [entry] }, new Date('2026-11-12T12:00:00Z'))
    expect(r).toEqual({ status: 200, body: { ok: true, items: 0, unknown: 0, pieces: { kept: 1, left: 0 } } })
    expect(f.saved).toHaveLength(1)
    expect(f.saved[0]).toMatchObject({ fn: 'board_save', p_collection: 'ticks', p_id: 'fri-substack-notes', p_actor: 'growth',
      p_body: { done: false, day: 'fri', piece_id: FRI, label: 'Substack Notes', scheduled: [{ due_at: '2026-11-13T17:40:00.000Z', buffer_post_id: '6af4e3a977f44b6536fa99f8' }] } })
  })

  it('leaves a box already out, a piece on another day, and anything that is not a scheduled post', async () => {
    const out = fake('2026-11-13', [{ week: WEEK, tick_id: 'fri-substack-notes', body: { done: true, day: 'fri', piece_id: FRI }, revision: 1 }])
    expect((await recordScheduled(out.db as never, WEEK, [pieceScheduled(entry)!], 'now'))).toEqual({ kept: 0, left: 1, failed: false })
    const moved = fake('2026-11-20')
    expect((await recordScheduled(moved.db as never, WEEK, [pieceScheduled(entry)!], 'now'))).toEqual({ kept: 0, left: 1, failed: false })
    expect(pieceScheduled({ ...entry, state: 'live' })).toBeNull()
    expect(pieceScheduled({ ...entry, due_at: null })).toBeNull()
    expect(pieceScheduled({ ...entry, channel: 'myspace' })).toBeNull()
    expect(pieceScheduled({ ...entry, state: 'cancelled', due_at: null })).toMatchObject({ state: 'cancelled' })
  })
})

describe('what is not filed yet is said, never guessed', () => {
  it('names a missing lock and missing scripts, and never shows them as done', () => {
    const fresh = { ...piece, meta: { materials: [{ id: 'r', title: 'research.md', kind: 'paste', content: 'x', at: AT }] } }
    const story = buildView(inputs({ pieces: [fresh], picks: [], locks: {}, research_files: { fri: true } })).days.find(d => d.day === 'fri')!
    expect(story.next).toBe('The agreed story and the approved scripts are not saved here yet. If you agreed them in an AI session, ask that session to save them here. If not, agree the story in a short AI session, then sign it off')
    expect(story.detail.find(x => x.h === 'Scripts')?.p).toBe("Not filed yet: none on the piece's record and none sent to your Teleprompter")
    const look = buildView(inputs({ pieces: [fresh], picks: [] })).days.find(d => d.day === 'fri')!
    expect(look.next).toBe('Pick how the video will look: the recommended look, another one, or one that uses your saved inspiration. No approved scripts are saved here yet. If you approved them in an AI session, ask that session to save them here')
    expect(look.detail.find(x => x.h === 'Narrative lock')?.p).toBe('Approved in your words: "yes", Sat 7 Nov')
  })
})
