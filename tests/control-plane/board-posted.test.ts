import { optionSha } from '../../apps/control-plane/api/board/_gate.js'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { readFileSync } from 'node:fs'
import { OFF_DAY_CHANNELS, POSTED_CHANNELS, SERIES_DAY_CHANNELS, dayDate, postedInput, readPieces } from '../../apps/control-plane/api/board/_posted.js'
vi.mock('../../packages/core/src/media-rollout.js', () => ({ mediaQualityEnforced: () => false, mediaQualityRollout: () => ({ status: 'candidate_pending_calibration' }) }))

// Growth's write-back (Krish, 2026-10-29: "we need the growth repo to keep the publish board check boxes update with
// what it has done and when"): one post ticks the day's box and lands on the piece's making record, once per post.

const PIECE = '11111111-2222-4333-8444-555555555555'
const previous = { ...process.env }
afterEach(() => { for (const key of ['ACCESS_CODE', 'ENGINE_OPERATOR_TOKEN', 'GROWTH_WRITEBACK_TOKEN']) { if (previous[key] === undefined) delete process.env[key]; else process.env[key] = previous[key] } })

const post = (extra: Record<string, unknown> = {}) => ({
  day: 'mon', piece_id: PIECE, channel: 'linkedin', post_url: 'https://www.linkedin.com/feed/update/urn:li:activity:1',
  posted_at: '2026-11-09T14:00:00Z', buffer_post_id: 'buf_1', ...extra,
})

function fakeDb(opts: { scheduled?: string | null; staleMaking?: number; conflicts?: number; tickPiece?: string } = {}) {
  const ticks = new Map<string, { body: any; revision: number; by: string }>()
  if (opts.tickPiece) ticks.set('mon-linkedin', { body: { done: false, piece_id: opts.tickPiece }, revision: 1, by: 'Krish' })
  let piece: any = { id: PIECE, scheduled_for: opts.scheduled === undefined ? '2026-11-09' : opts.scheduled, meta: { making: { updated_at: '2026-11-01T00:00:00Z', by: 'Claude Code', channels: { substack: { posted_at: '2026-11-09T12:00:00Z' } } } }, updated_at: '2026-11-01T00:00:00Z' }
  let stale = opts.staleMaking || 0, conflicts = opts.conflicts || 0
  const writes = { ticks: 0, making: 0 }
  const db = {
    rpc: async (name: string, a: Record<string, any>) => {
      expect(name).toBe('board_save'); expect(a.p_actor).toBe('growth'); expect(a.p_collection).toBe('ticks')
      const held = ticks.get(a.p_id)
      if (conflicts > 0) { conflicts--; ticks.set(a.p_id, { body: held?.body || { done: false }, revision: (held?.revision || 0) + 1, by: 'Krish' }); return { data: { ok: false, error: 'revision_conflict' }, error: null } }
      if ((held?.revision || 0) !== a.p_revision) return { data: { ok: false, error: 'revision_conflict' }, error: null }
      ticks.set(a.p_id, { body: a.p_body, revision: a.p_revision + 1, by: a.p_actor }); writes.ticks++
      return { data: { ok: true, revision: a.p_revision + 1 }, error: null }
    },
    from: (table: string) => {
      const f: Record<string, unknown> = {}
      let update: any = null
      const q: any = {
        select: () => {
          if (!update) return q
          if (stale > 0) { stale--; piece = { ...piece, updated_at: `2026-11-02T00:00:0${stale}Z` }; return Promise.resolve({ data: [], error: null }) }
          if (f.updated_at !== piece.updated_at) return Promise.resolve({ data: [], error: null })
          piece = { ...piece, meta: update.meta, updated_at: update.updated_at }; writes.making++
          return Promise.resolve({ data: [{ id: PIECE }], error: null })
        },
        update: (v: any) => { expect(table).toBe('content_ideas'); update = v; return q },
        eq: (k: string, v: unknown) => { f[k] = v; return q },
        maybeSingle: async () => {
          if (table === 'content_ideas') return { data: f.id === PIECE ? piece : null, error: null }
          expect(table).toBe('board_ticks'); expect(f.week).toBe('2026-11-09')
          const t = ticks.get(String(f.tick_id))
          return { data: t ? { body: t.body, revision: t.revision } : null, error: null }
        },
      }
      return q
    },
  }
  return { db, ticks, writes, piece: () => piece }
}

function setup(opts: Parameters<typeof fakeDb>[0] = {}) {
  process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
  process.env.GROWTH_WRITEBACK_TOKEN = 'synthetic-growth'
  process.env.ACCESS_CODE = 'synthetic-board-test'
  const fake = fakeDb(opts)
  const handler = createBoardHandler(async () => fake.db as never, { now: () => '2026-11-09T14:05:00.000Z' })
  const call = async (body: unknown, auth = 'Bearer synthetic-growth', method = 'POST', week = '2026-11-09') => {
    let status = 0; let out: any
    const res = { setHeader() {}, status(code: number) { status = code; return this }, json(v: unknown) { out = v } } as unknown as VercelResponse
    await handler({ method, headers: auth ? { authorization: auth } : {}, query: { week, op: 'posted' }, body } as unknown as VercelRequest, res)
    return { status, out }
  }
  return { ...fake, call }
}

describe('what a post must carry', () => {
  it('refuses incomplete or impossible receipt times before marking a box', async () => {
    for (const posted_at of ['2026', '2026-11-31T12:00:00Z', '2026-11-09T12:00:00', '2026-11-09T24:00:00Z']) {
      const s = setup()
      expect((await s.call(post({ posted_at }))).out.error, posted_at).toBe('invalid_posted')
      expect(s.writes).toEqual({ ticks: 0, making: 0 })
    }
  })
  it('requires a string day and channel, and a usable HTTPS destination', () => {
    for (const extra of [{ day: ['mon'] }, { channel: ['linkedin'] },
      { post_url: 'https://?id=1' }, { post_url: 'https://example.test:bad/post' }]) {
      expect(postedInput(post(extra)).input, JSON.stringify(extra)).toBeUndefined()
    }
  })
  it('takes the six fields and nothing else', () => {
    expect(postedInput(post()).input?.channel).toBe('linkedin')
    expect(postedInput(post({ day: 'tue' })).input?.day).toBe('tue')
    expect(postedInput(post({ day: 'someday' })).problem).toMatch(/mon, tue, wed, thu, fri, sat, sun/)
    for (const channel of ['instagram', 'x', 'threads', 'facebook', 'substack-notes']) expect(postedInput(post({ channel })).input?.channel).toBe(channel)
    expect(postedInput(post({ channel: 'whatsapp' })).problem).toMatch(/channel/)
    expect(postedInput(post({ post_url: 'http://x' })).problem).toMatch(/https/)
    expect(postedInput(post({ posted_at: 'soon' })).problem).toMatch(/ISO/)
    expect(postedInput(post({ buffer_post_id: '' })).problem).toMatch(/Buffer/)
    expect(postedInput(post({ done: true })).problem).toMatch(/unknown fields: done/)
    expect(dayDate('2026-11-02', 'fri')).toBe('2026-11-06')
    expect(dayDate('2026-11-02', 'sun')).toBe('2026-11-08')
  })
})

describe('the boxes it ticks', () => {
  it('are every box Growth may fill, and a day lists only boxes the route takes', () => {
    const growth = ['shorts', 'youtube', 'tiktok', 'reels', 'instagram', 'linkedin', 'x', 'threads', 'facebook', 'substack-notes']
    for (const box of growth) expect(Object.keys(POSTED_CHANNELS)).toContain(box)
    for (const box of [...SERIES_DAY_CHANNELS, ...OFF_DAY_CHANNELS]) expect(Object.keys(POSTED_CHANNELS)).toContain(box)
    expect(OFF_DAY_CHANNELS).not.toContain('substack')
  })
})

describe('POST /api/board/<Monday>/posted', () => {
  it('opens only to Growth\'s key or the operator\'s, never a browser or no key', async () => {
    const s = setup()
    expect((await s.call(post(), '')).status).toBe(401)
    expect((await s.call(post(), 'Bearer wrong')).status).toBe(401)
    expect((await s.call(post(), 'Bearer synthetic-operator')).status).toBe(200)
    expect((await s.call(post(), 'Bearer synthetic-growth', 'PUT')).status).toBe(405)
    delete process.env.GROWTH_WRITEBACK_TOKEN
    expect((await s.call(post({ buffer_post_id: 'buf_2' }), 'Bearer ')).status).toBe(401)
  })
  it('ticks the box with what was posted and when, and records the channel on the piece', async () => {
    const s = setup()
    const r = await s.call(post())
    expect(r.status).toBe(200)
    expect(r.out).toMatchObject({ ok: true, duplicate: false, tick_id: 'mon-linkedin' })
    const tick = s.ticks.get('mon-linkedin')!
    expect(tick.by).toBe('growth')
    expect(tick.body).toMatchObject({ done: true, day: 'mon', piece_id: PIECE, step: 'linkedin', channel: 'linkedin', label: 'LinkedIn', at: '2026-11-09T14:00:00Z' })
    expect(tick.body.posts).toEqual([{ buffer_post_id: 'buf_1', url: post().post_url, posted_at: '2026-11-09T14:00:00Z', recorded_at: '2026-11-09T14:05:00.000Z' }])
    const making = s.piece().meta.making
    expect(making.channels.linkedin).toEqual({ posted_at: '2026-11-09T14:00:00Z', url: post().post_url, buffer_post_id: 'buf_1' })
    expect(making.channels.substack).toBeTruthy()
  })
  it('writes a post once: a replay answers duplicate and writes nothing', async () => {
    const s = setup()
    await s.call(post())
    const again = await s.call(post())
    expect(again.out).toMatchObject({ ok: true, duplicate: true })
    expect(s.writes).toEqual({ ticks: 1, making: 1 })
    const second = await s.call(post({ buffer_post_id: 'buf_2', posted_at: '2026-11-09T18:00:00Z' }))
    expect(second.out.duplicate).toBe(false)
    expect(s.ticks.get('mon-linkedin')!.body.posts.map((p: any) => p.buffer_post_id)).toEqual(['buf_1', 'buf_2'])
  })
  it('keeps the newest receipt when a late post arrives and replays', async () => {
    const s = setup()
    await s.call(post({ buffer_post_id: 'buf_2', posted_at: '2026-11-09T18:00:00Z' }))
    await s.call(post())
    expect((await s.call(post())).out.duplicate).toBe(true)
    await s.call(post({ posted_at: '2026-11-09T21:00:00Z' }))
    expect(s.piece().meta.making.channels.linkedin.buffer_post_id).toBe('buf_2')
    expect(s.writes).toEqual({ ticks: 2, making: 1 })
  })
  it('finishes the making record on a replay when the first write could not land it', async () => {
    const s = setup({ staleMaking: 2 })
    const first = await s.call(post())
    expect(first.out).toMatchObject({ ok: true, making_channel: null })
    expect(s.ticks.get('mon-linkedin')!.body.done).toBe(true)
    const replay = await s.call(post())
    expect(replay.out).toMatchObject({ ok: true, duplicate: true, making_channel: { buffer_post_id: 'buf_1' } })
    expect(s.writes).toEqual({ ticks: 1, making: 1 })
  })
  it('keeps the newest receipt when deliveries share a millisecond and arrive in reverse order', async () => {
    const s = setup()
    const newest = post({ buffer_post_id: 'buf_2', posted_at: '2026-11-09T09:00:00.000120-05:00' })
    await s.call(newest)
    await s.call(post({ posted_at: '2026-11-09T14:00:00.000119Z', post_url: 'https://example.test/older' }))
    const box = s.ticks.get('mon-linkedin')!.body
    expect(box.at).toBe(newest.posted_at)
    expect(box.posts).toMatchObject([{ buffer_post_id: 'buf_1' }, { buffer_post_id: 'buf_2' }])
    expect(s.piece().meta.making.channels.linkedin.buffer_post_id).toBe('buf_2')
    expect(s.writes).toEqual({ ticks: 2, making: 1 })
  })
  it('retains a newer making entry when only an earlier tick is available', async () => {
    const s = setup()
    const recent = { posted_at: '2026-11-09T14:00:00.811009Z', url: 'https://example.test/recent', buffer_post_id: 'buf_2' }
    s.piece().meta.making.channels.linkedin = recent
    const response = await s.call(post({ posted_at: '2026-11-09T14:00:00.811008Z' }))
    expect(response.out.making_channel).toEqual(recent)
    expect(s.writes).toEqual({ ticks: 1, making: 0 })
  })
  it('retains the 20 valid deliveries when a box also contains a broken receipt', async () => {
    const s = setup()
    const deliveries = Array.from({ length: 19 }, (_, i) => ({
      buffer_post_id: 'item_' + i, posted_at: '2026-11-09T14:00:00.000' + String(101 + i) + 'Z',
      url: 'https://example.test/post/' + i,
    }))
    const broken = { ...deliveries[0], posted_at: '2026-11-31T15:00:00Z', buffer_post_id: 'broken' }
    s.ticks.set('mon-linkedin', { body: { piece_id: PIECE, done: true, posts: [broken, ...deliveries.reverse()] }, revision: 5, by: 'growth' })
    const answer = await s.call(post({ posted_at: '2026-11-09T14:00:00.000100Z' }))
    expect(answer.out.making_channel.buffer_post_id).toBe('item_18')
    expect(answer.out.tick.posts).toHaveLength(20)
    expect(answer.out.tick.posts[0].buffer_post_id).toBe('buf_1')
    expect(answer.out.tick.posts.at(-1).buffer_post_id).toBe('item_18')
  })
  it('repairs from the latest valid stored post even when an old box is out of order', async () => {
    const s = setup()
    const latest = { buffer_post_id: 'buf_2', posted_at: '2026-11-09T13:00:00-05:00', url: 'https://example.test/latest' }
    const earlier = { buffer_post_id: 'buf_1', posted_at: '2026-11-09T17:00:00Z', url: 'https://example.test/earlier' }
    const posts = [latest, earlier, { ...earlier, buffer_post_id: 'buf_3', posted_at: 'unknown' },
      { ...earlier, buffer_post_id: 'buf_4', posted_at: '2026-11-31T12:00:00Z' },
      { ...earlier, buffer_post_id: 'buf_5', posted_at: '2026-11-09T20:00:00Z', url: 'https://?id=1' }]
    s.ticks.set('mon-linkedin', { body: { done: true, piece_id: PIECE, posts }, revision: 3, by: 'growth' })
    const replay = await s.call(post())
    expect(replay.out).toMatchObject({ duplicate: true, making_channel: latest })
    expect(s.piece().meta.making.channels.linkedin).toEqual(latest)
    expect(s.writes).toEqual({ ticks: 0, making: 1 })
    expect(s.ticks.get('mon-linkedin')!.body.posts).toEqual(posts)
  })
  it('refuses a piece that is not on that day of that week, and writes nothing', async () => {
    const s = setup({ scheduled: '2026-11-02' })
    const r = await s.call(post())
    expect(r.status).toBe(409); expect(r.out.error).toBe('not_this_day')
    expect(s.writes).toEqual({ ticks: 0, making: 0 })
    expect((await setup({ scheduled: null }).call(post())).out.error).toBe('not_this_day')
    expect((await s.call(post({ piece_id: '99999999-2222-4333-8444-555555555555' }))).status).toBe(404)
    expect((await s.call(post(), 'Bearer synthetic-growth', 'POST', '2026-11-10')).out.error).toBe('invalid_week')
  })
  it('never takes over a box that holds another piece', async () => {
    const s = setup({ tickPiece: '33333333-2222-4333-8444-555555555555' })
    expect((await s.call(post())).out.error).toBe('box_holds_another_piece')
  })
  it('reads the box again once when it changed under the write', async () => {
    expect((await setup({ conflicts: 1 }).call(post())).out.ok).toBe(true)
    expect((await setup({ conflicts: 2 }).call(post())).out.error).toBe('revision_conflict')
  })
})

describe('an off-day post and the channels Growth adds', () => {
  it('ticks an off-day box and records Substack Notes on the piece as notes', async () => {
    const s = setup({ scheduled: '2026-11-10' })
    const r = await s.call(post({ day: 'tue', channel: 'substack-notes', post_url: 'https://substack.com/@x/note/c-1' }))
    expect(r.status).toBe(200)
    expect(r.out.tick_id).toBe('tue-substack-notes')
    expect(s.ticks.get('tue-substack-notes')!.body).toMatchObject({ done: true, day: 'tue', step: 'substack-notes', label: 'Substack Notes' })
    expect(s.piece().meta.making.channels.notes).toMatchObject({ buffer_post_id: 'buf_1' })
    const again = await s.call(post({ day: 'tue', channel: 'substack-notes', post_url: 'https://substack.com/@x/note/c-1' }))
    expect(again.out).toMatchObject({ duplicate: true, making_channel: { buffer_post_id: 'buf_1' } })
  })
  it('records x, threads, facebook and instagram under their own names', async () => {
    const s = setup({ scheduled: '2026-11-15' })
    let n = 0
    for (const channel of ['x', 'threads', 'facebook', 'instagram']) {
      expect((await s.call(post({ day: 'sun', channel, buffer_post_id: `buf_${++n}` }))).status).toBe(200)
      expect(s.piece().meta.making.channels[channel]).toMatchObject({ buffer_post_id: `buf_${n}` })
    }
  })
})

describe('GET /api/board/<Monday>/pieces', () => {
  const A = '11111111-2222-4333-8444-555555555555', B = '22222222-2222-4333-8444-555555555555', C = '33333333-2222-4333-8444-555555555555'
  const rows = [
    { id: A, scheduled_for: '2026-11-02', lane_slot: 'mind_the_gap', state: 'drafting', meta: {}, updated_at: '2026-10-30T02:00:00Z' },
    { id: B, scheduled_for: '2026-11-02', lane_slot: 'follow_the_money', state: 'drafting', meta: {}, updated_at: '2026-10-29T00:00:00Z' },
    { id: C, scheduled_for: '2026-11-05', lane_slot: 'under_the_hood', state: 'drafting', meta: { offday: { date: '2026-11-05', slot: '17:30' } }, updated_at: '2026-10-29T00:00:00Z' },
    { id: '44444444-2222-4333-8444-555555555555', scheduled_for: '2026-11-04', lane_slot: 'under_the_hood', state: 'dropped', meta: {}, updated_at: '2026-10-29T00:00:00Z' },
    { id: '55555555-2222-4333-8444-555555555555', scheduled_for: '2026-11-07', lane_slot: 'mind_the_gap', state: 'drafting', buried_at: '2026-10-29T00:00:00Z', meta: {}, updated_at: '2026-10-29T00:00:00Z' },
    { id: '66666666-2222-4333-8444-555555555555', scheduled_for: '2026-11-08', lane_slot: 'mind_the_gap', state: 'drafting', meta: { offday: { date: '2026-11-08', slot: 'noonish' } }, updated_at: '2026-10-29T00:00:00Z' },
  ]
  const MIX = { kind: 'mix', approved: true, days: { tue: ['carousel'], sat: ['meme'] }, mix_sha256: 'a'.repeat(64), at: '2026-11-01T18:00:00Z' }
  // His approvals that stand (the ideas gate, board_approvals_now): every piece above that is on its day, and every
  // off-day option the tests below hand over. A test of the gate names its own.
  const approve = (idea: string, date: string, doc: string) => ({ idea_id: idea, day: 'x', date, via: 'pick', doc, option_ref: null, revision: 1,
    decided_at: '2026-11-01T18:00:00Z', option_sha256: null, words: null, source: 'publish_board' })
  const APPROVALS = [approve(B, '2026-11-02', 'picks/mon'), approve(C, '2026-11-05', 'queue/off-thu-c'), approve('66666666-2222-4333-8444-555555555555', '2026-11-08', 'queue/off-sun-x'),
    ...['off-tue-prices', 'off-tue-puppy', 'off-thu-plain', 'off-thu-half', 'off-sun-old'].map(d => approve(d, '2026-11-03', `queue/${d}`))]
  const db = (fail = false, mix: unknown = null, off: Array<{ doc_id: string; body: unknown; updated_by?: string }> = [], said: Array<{ doc_id: string; body: unknown; updated_by: string }> = [],
    approvals: unknown[] | null = APPROVALS, items: unknown[] | null = [], candidates = rows) => {
    const f: Record<string, unknown> = {}
    const q: any = {
      select: () => q,
      gte: (k: string, v: string) => { f.gte = [k, v]; return q },
      lte: (k: string, v: string) => { f.lte = [k, v]; return Promise.resolve(fail ? { data: null, error: { message: 'down' } } : { data: candidates.filter(r => r.scheduled_for >= String((f.gte as string[])[1]) && r.scheduled_for <= v), error: null }) },
    }
    const doc: any = { select: () => doc, eq: () => doc, maybeSingle: async () => ({ data: mix ? { body: mix } : null, error: null }),
      like: async (k: string, v: string) => { expect([k, v]).toEqual(['doc_id', 'off-%']); return { data: off.map(o => ({ updated_by: 'Krish', ...o })), error: null } },
      or: async (f: string) => { expect(f).toBe('doc_id.like.yes-%,doc_id.like.%-publish,doc_id.like.live-%'); return { data: said, error: null } } }
    // The one place an off-day item's day lives (offday_items, _offdayItems.ts): the week's items.
    const placed: any = { select: () => placed, or: (f: string) => { expect(f).toBe('week.eq.2026-11-02,origin_week.eq.2026-11-02'); return placed },
      limit: async () => (items ? { data: items, error: null } : { data: null, error: { message: 'down' } }) }
    return { from: (t: string) => { expect(['content_ideas', 'board_documents', 'offday_items']).toContain(t); return t === 'board_documents' ? doc : t === 'offday_items' ? placed : q },
      rpc: async (name: string, args: Record<string, unknown>) => {
        expect([name, args]).toEqual(['board_approvals_now', { p_week: '2026-11-02' }])
        return approvals ? { data: approvals, error: null } : { data: null, error: { message: 'down' } }
      } }
  }
  it('keeps the day and receipt history without handing a stale release answer to Growth', async () => {
    const stale = { ...rows[1], body: 'Changed text', meta: { fact_check: { version: 1 }, making: { pack: {
      parent_sha256: 'a'.repeat(64), pack_sha256: 'b'.repeat(64), manifest_sha256: 'c'.repeat(64) } } } }
    const press = { doc_id: 'mon-publish', updated_by: 'Krish', body: { kind: 'approve_publish', day: 'mon', approved: true,
      piece_id: B, at: '2026-11-01T18:00:00Z', manifest_sha256: 'c'.repeat(64) } }
    const read = (pieces: any[], answer = press) => readPieces(db(false, null, [], [answer], APPROVALS, [], pieces) as never, '2026-11-02')
    const out = await read([stale])
    expect(out.body.days[0].piece_id).toBe(B)
    expect(out.body.yes).toEqual({})
    expect((await read([{ ...stale, state: 'dropped' }])).body.yes).toEqual({})
    expect((await read([stale], { ...press, body: { ...press.body, approved: false } })).body.yes.mon.approved).toBe(false)
    expect(press.body.approved).toBe(true)
  })
  it('checks the approved option again before listing the piece for Growth', async () => {
    const option = { id: B, so_what: '42', story: 'The total was 42.' }
    const pinned = [{ ...APPROVALS[0], option_sha256: optionSha(option) }]
    const read = (load: () => Promise<any>) => readPieces(db(false, null, [], [], pinned) as never, '2026-11-02', load)
    expect((await read(async () => ({ days: { mon: [option] } }))).body.days).toHaveLength(1)
    expect((await read(async () => ({ days: { mon: [{ ...option, story: 'The total was 24.' }] } }))).body.days).toEqual([])
    expect((await read(async () => ({ days: { mon: [option, option] } }))).body.days).toEqual([])
    expect((await read(async () => { throw new Error('timeout') })).status).toBe(503)
    expect((await read(async () => null)).status).toBe(503)
  })
  it('hands Growth only what his approval holds (the ideas gate), and nothing when his approvals cannot be read', async () => {
    // Krish, 2026-11-11: "I shouldn't end up seeing random ideas in the publish board that I never wanted there and that
    // I didn't approve to move to the publish board". content-engine makes, and Growth posts, only what he approved.
    const without = APPROVALS.filter(a => a.idea_id !== C && a.idea_id !== 'off-thu-plain')
    const sha = 'b'.repeat(64)
    const plain = { doc_id: 'off-thu-plain', body: { use: 'offday', day: 'thu', option_id: 'plain', idea: { verdict: 'approve', words: null, sha256: sha, at: 'x', shown: { hook: 'Plain' } } } }
    const out = await readPieces(db(false, null, [plain], [], without) as never, '2026-11-02')
    expect(out.status).toBe(200)
    expect(out.body.days.map((d: any) => d.piece_id)).toEqual([B, '66666666-2222-4333-8444-555555555555'])
    expect(out.body.offdays).toEqual([])
    // A press that reads as his approval but was not saved by him is never handed over.
    const forged = await readPieces(db(false, null, [{ ...plain, updated_by: 'engine_operator' }]) as never, '2026-11-02')
    expect(forged.body.offdays).toEqual([])
    // His approvals unreadable: nothing is handed over, never everything.
    expect(await readPieces(db(false, null, [], [], null) as never, '2026-11-02')).toEqual({ status: 503, body: { ok: false, error: 'approvals_unavailable' } })
  })
  it('carries his yes for each day, from wherever he gave it (one yes anywhere, Ruling, Krish, 2026-11-02)', async () => {
    const said = [{ doc_id: 'yes-wed-words', updated_by: 'engine_operator', body: { kind: 'yes', day: 'wed', via: 'words', approved: true,
      at: '2026-11-02T21:30:00Z', words: 'can you just approve Weds, Fri and Sat for me here', said_at: '2026-11-02T21:25:00Z',
      said_where: 'a session', session_ref: 'https://claude.ai/code/s' } }]
    const out = await readPieces(db(false, null, [], said) as never, '2026-11-02')
    expect(out.body.yes.wed).toMatchObject({ approved: true, via: 'words', words: 'can you just approve Weds, Fri and Sat for me here' })
  })
  it('lists each day once: a series day its own series\' piece, an off day with its slot', async () => {
    const out = await readPieces(db() as never, '2026-11-02')
    expect(out.status).toBe(200)
    expect(out.body).toEqual({ days: [
      { day: 'mon', date: '2026-11-02', piece_id: B, channels: [...SERIES_DAY_CHANNELS] },
      { day: 'thu', date: '2026-11-05', piece_id: C, channels: [...OFF_DAY_CHANNELS], slot: '17:30' },
      { day: 'sun', date: '2026-11-08', piece_id: '66666666-2222-4333-8444-555555555555', channels: [...OFF_DAY_CHANNELS], slot: '12:30' },
    ], mix: null, offdays: [], yes: {}, live: [] })
    expect((await readPieces(db(true) as never, '2026-11-02')).status).toBe(503)
  })
  it('hands Growth every post Krish marked live on the board, for its learning (It\'s live, Krish, 2026-11-12)', async () => {
    const said = [{ doc_id: 'live-tue', updated_by: 'Krish', body: { kind: 'live', day: 'tue', at: '2026-11-03T13:05:00Z', posts: [
      { channels: ['instagram', 'linkedin'], url: 'https://www.instagram.com/p/abc/', at: '2026-11-03T13:05:00Z', by: 'Krish', option: 'off-tue-prices' }] } },
    // A live document a session wrote is never handed over as his.
    { doc_id: 'live-thu', updated_by: 'engine_operator', body: { kind: 'live', day: 'thu', at: '2026-11-05T13:05:00Z', posts: [
      { channels: ['x'], url: 'https://x.com/a/status/1', at: '2026-11-05T13:05:00Z', by: 'Krish', option: 'off-thu-plain' }] } }]
    const out = await readPieces(db(false, null, [], said) as never, '2026-11-02')
    expect(out.body.live).toEqual([{ day: 'tue', date: '2026-11-03', piece_id: null, option: 'off-tue-prices', channels: ['instagram', 'linkedin'],
      url: 'https://www.instagram.com/p/abc/', at: '2026-11-03T13:05:00Z', by: 'Krish' }])
  })
  it('carries his one press on the week\'s mix, so Growth fills only what he approved (Ruling, Krish, 2026-10-30)', async () => {
    const out = await readPieces(db(false, MIX) as never, '2026-11-02')
    expect(out.body.mix).toEqual({ approved: true, days: { tue: ['carousel'], sat: ['meme'] }, mix_sha256: 'a'.repeat(64), at: '2026-11-01T18:00:00Z' })
    expect((await readPieces(db(false, { ...MIX, approved: false }) as never, '2026-11-02')).body.mix.approved).toBe(false)
  })
  it('hands Growth each off-day option he approved, idea and direction as shown (Ruling, Krish, 2026-11-01)', async () => {
    const sha = 'b'.repeat(64)
    const side = (verdict: string, shown?: unknown, words: string | null = null) => ({ verdict, words, sha256: sha, at: '2026-11-01T18:00:00Z', ...(shown ? { shown } : {}) })
    const off = [
      { doc_id: 'off-tue-prices', body: { use: 'offday', day: 'tue', option_id: 'prices', format: 'Carousel', idea: side('approve', { hook: 'Three prices' }), direction: side('approve', { look: 'Dark ground' }) } },
      { doc_id: 'off-tue-puppy', body: { use: 'offday', day: 'tue', option_id: 'puppy', format: 'Short', idea: side('approve', { hook: 'Puppy' }), direction: side('improve', null, 'a real puppy') } },
      { doc_id: 'off-thu-plain', body: { use: 'offday', day: 'thu', option_id: 'plain', format: 'Meme', idea: side('approve', { hook: 'Plain' }), note: { words: 'WHEN YOUR AI MEETS\nTHEIR AI', at: 'x' } } },
      { doc_id: 'off-thu-half', body: { use: 'offday', day: 'thu', option_id: 'half', format: 'Meme', idea: side('approve', { hook: 'Half' }), direction: { verdict: null, words: null, sha256: sha, at: null } } },
      { doc_id: 'off-sat-no', body: { use: 'offday', day: 'sat', option_id: 'no', idea: side('reject', null, 'done to death') } },
      { doc_id: 'off-sun-old', body: { use: 'offday', day: 'sun', approved: true, copy_sha256: sha } },
    ]
    const out = await readPieces(db(false, null, off) as never, '2026-11-02')
    expect(out.body.offdays).toEqual([
      { id: 'off-thu-plain', day: 'thu', option_id: 'plain', format: 'Meme', idea: { hook: 'Plain' }, direction: null, mock: null, note: 'WHEN YOUR AI MEETS\nTHEIR AI', approved_at: '2026-11-01T18:00:00Z',
        item: null, version: null, date: '2026-11-05', moved_from: null },
      { id: 'off-tue-prices', day: 'tue', option_id: 'prices', format: 'Carousel', idea: { hook: 'Three prices' }, direction: { look: 'Dark ground' }, mock: null, note: null, approved_at: '2026-11-01T18:00:00Z',
        item: null, version: null, date: '2026-11-03', moved_from: null },
    ])
  })
  it('hands an option over on the day the one place says it is on, never on the day it left (Ruling, Krish, 2026-11-12)', async () => {
    const sha = 'b'.repeat(64)
    const idea = { verdict: 'approve', words: null, sha256: sha, at: '2026-11-12T09:00:00Z', shown: { hook: 'Plain' } }
    // He moved the week's own Tuesday option to Thursday: its row says Thursday, and Thursday's press carries where it came from.
    const off = [{ doc_id: 'off-thu-plain', body: { use: 'offday', day: 'thu', option_id: 'plain', format: 'Meme', idea, moved: { from_week: '2026-11-02', from_day: 'tue', at: 'x' } } },
      { doc_id: 'off-tue-prices', body: { use: 'offday', day: 'tue', option_id: 'prices', format: 'Carousel', idea } }]
    const row = (item: string, day: string | null, doc: string | null, state = 'approved') => ({ item, source: 'engine', origin_week: '2026-11-02', option_id: item.split(':')[2], option: {},
      state, week: day ? '2026-11-02' : null, day, date: day ? dayDate('2026-11-02', day as never) : null, doc, piece_id: null, drive_folder: null, scheduled: [], followed: {}, version: 3, placed_by: 'Krish', placed_at: 'x' })
    const items = [row('engine:2026-11-02:plain', 'thu', 'queue/off-thu-plain'), row('engine:2026-11-02:prices', null, null, 'later')]
    const out = await readPieces(db(false, null, off, [], APPROVALS, items) as never, '2026-11-02')
    // Prices went back to his Ideas for Later: even an approval that still reads as standing is not handed over.
    expect(out.body.offdays).toEqual([{ id: 'off-thu-plain', day: 'thu', option_id: 'plain', format: 'Meme', idea: { hook: 'Plain' }, direction: null, mock: null, note: null,
      approved_at: '2026-11-12T09:00:00Z', item: 'engine:2026-11-02:plain', version: 3, date: '2026-11-05', moved_from: { week: '2026-11-02', day: 'tue' } }])
    // The one place unreadable: nothing is handed over, never a day that may be stale.
    expect(await readPieces(db(false, null, off, [], APPROVALS, null) as never, '2026-11-02')).toEqual({ status: 503, body: { ok: false, error: 'items_unavailable' } })
  })
  it('opens only to Growth\'s key or the operator\'s, and only to GET', async () => {
    process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
    process.env.GROWTH_WRITEBACK_TOKEN = 'synthetic-growth'
    process.env.ACCESS_CODE = 'synthetic-board-test'
    const handler = createBoardHandler(async () => db() as never)
    const call = async (auth: string, method = 'GET', week = '2026-11-02') => {
      let status = 0; let out: any
      const res = { setHeader() {}, status(code: number) { status = code; return this }, json(v: unknown) { out = v } } as unknown as VercelResponse
      await handler({ method, headers: auth ? { authorization: auth } : {}, query: { week, op: 'pieces' } } as unknown as VercelRequest, res)
      return { status, out }
    }
    expect((await call('')).status).toBe(401)
    expect((await call('Bearer wrong')).status).toBe(401)
    expect((await call('Bearer synthetic-growth', 'POST')).status).toBe(405)
    expect((await call('Bearer synthetic-growth', 'GET', '2026-11-03')).out.error).toBe('invalid_week')
    const ok = await call('Bearer synthetic-growth')
    expect(ok.status).toBe(200)
    expect(ok.out.days.map((d: any) => d.day)).toEqual(['mon', 'thu', 'sun'])
    expect((await call('Bearer synthetic-operator')).status).toBe(200)
  })
  it('is routed at /api/board/<Monday>/pieces', () => {
    const v = JSON.parse(readFileSync(new URL('../../apps/control-plane/vercel.json', import.meta.url), 'utf8'))
    expect(JSON.stringify(v)).toContain('"source":"/api/board/:week/pieces","destination":"/api/board?week=:week&op=pieces"')
  })
})

describe('GET /api/board/<Monday>/build (Growth\'s ledger read, Krish 2026-11-01)', () => {
  const BUILD = 'b'.repeat(64)
  const manifest = { version: 1, week: '2026-11-09', html: { sha256: 'c'.repeat(64), bytes: 10, type: 'text/html', name: 'week-board.html', key: `boards/2026-11-09/${'c'.repeat(64)}` }, assets: {} }
  const db = (published = true) => ({
    from: (t: string) => {
      const q: any = { select: () => q, eq: () => q,
        maybeSingle: async () => t === 'board_weeks'
          ? { data: published ? { week: '2026-11-09', build_id: BUILD, revision: 7 } : null, error: null }
          : { data: { manifest }, error: null } }
      return q
    },
  })
  const call = async (auth: string, method = 'GET', published = true, week = '2026-11-09') => {
    process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
    process.env.GROWTH_WRITEBACK_TOKEN = 'synthetic-growth'
    process.env.ACCESS_CODE = 'synthetic-board-test'
    const handler = createBoardHandler(async () => db(published) as never)
    let status = 0; let out: any
    const res = { setHeader() {}, status(code: number) { status = code; return this }, json(v: unknown) { out = v } } as unknown as VercelResponse
    await handler({ method, headers: auth ? { authorization: auth } : {}, query: { week, op: 'build' } } as unknown as VercelRequest, res)
    return { status, out }
  }
  it('gives Growth\'s key the published build, read-only', async () => {
    const ok = await call('Bearer synthetic-growth')
    expect(ok.status).toBe(200)
    expect(ok.out).toEqual({ ok: true, week: '2026-11-09', build_id: BUILD, revision: 7, manifest })
    expect((await call('Bearer synthetic-operator')).status).toBe(200)
  })
  it('refuses anyone else, any write and an unpublished week', async () => {
    expect((await call('')).status).toBe(401)
    expect((await call('Bearer wrong')).status).toBe(401)
    expect((await call('Bearer synthetic-growth', 'PUT')).status).toBe(405)
    expect((await call('Bearer synthetic-growth', 'GET', true, '2026-11-10')).out.error).toBe('invalid_week')
    const none = await call('Bearer synthetic-growth', 'GET', false)
    expect([none.status, none.out.error]).toEqual([404, 'board_not_published'])
  })
  it('is routed at /api/board/<Monday>/build', () => {
    const v = JSON.parse(readFileSync('apps/control-plane/vercel.json', 'utf8'))
    expect(JSON.stringify(v)).toContain('"source":"/api/board/:week/build","destination":"/api/board?week=:week&op=build"')
  })
})
