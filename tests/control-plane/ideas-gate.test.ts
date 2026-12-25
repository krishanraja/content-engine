import { describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { buildView, viewProblems, type ViewInputs } from '../../apps/control-plane/api/board/_view'
import { fillPress, type PressAction } from '../../apps/control-plane/api/board/_viewExtras'
import { validBody, hisOnlyRefusal } from '../../apps/control-plane/api/board/_contracts'
import { HELD_CHANGED, HELD_TITLE, OUTCOMES, approvedWhen, asSentence, optionSha } from '../../apps/control-plane/api/board/_gate'
import { afterPress, ideaReport, placePick, preparePress, PressError } from '../../apps/control-plane/api/board/_presses'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler'
import { approvedOption, newWords, recordWords } from '../../apps/control-plane/api/board/_ideaRecord'
import { approval } from './_approvals'
import { ideaRow, ideasDb } from './_ideasDb'

// The ideas gate (docs/PUBLISH_BOARDS.md, "The ideas gate"). Krish, 2026-11-11: "Once I've completed it, ideas should
// either be: filed away for later, rejected and learnt from, saved as a trend for a wider piece, improved for a future
// piece cue. If they're approved, they should move into the publish board. ... I shouldn't end up seeing random ideas in
// the publish board that I never wanted there and that I didn't approve to move to the publish board."
//
// The database's half (every writer refused without his approval, an approval never reused for another idea or day, the
// ledger append only) is tests/ideas-gate-db.mjs, on the real migration. This file holds the view, the presses, the
// routes and the run that fills the board.

type Body = Record<string, any>
const WEEK = '2026-11-16'
const MON = '8287846b-6618-4a19-9fb8-23ad4eca2718', WED = 'db9f9f6a-1092-49be-8024-f335e060305a', OTHER = '941c3147-a010-4ac5-a7bf-0bdd67c2a323'
const piece = (id: string, date: string, slot: string, extra: Body = {}) =>
  ({ id, idea: `Piece ${id.slice(0, 4)}. It says one thing.`, scheduled_for: date, lane_slot: slot, state: 'drafting', buried_at: null, body: '', updated_at: '2026-11-09T12:00:00Z', meta: {}, ...extra })
const MON_OPTION = { id: MON, so_what: 'Oracle is raising $20 billion more to build for AI.', story: 'Headline: Oracle borrows to build. Hook: "$20 billion."' }
const inputs = (over: Partial<ViewInputs> = {}): ViewInputs => ({
  week: WEEK, now: new Date('2026-11-12T09:00:00Z'),
  pieces: [piece(MON, '2026-11-16', 'follow_the_money'), piece(WED, '2026-11-18', 'under_the_hood')],
  picks: [], queue: [], history: [], runs: {}, north_star: null, locks: {},
  ideas: { days: { mon: [MON_OPTION, { id: OTHER, so_what: 'IT buyers ask for lower prices.', story: 'Headline: You use AI now.' }] }, offdays: { tue: [], thu: [], sat: [] } },
  approvals: [approval(WEEK, 'mon', MON, { option_sha256: optionSha({ so_what: MON_OPTION.so_what, story: MON_OPTION.story }), decided_at: '2026-11-09T13:07:48Z' })],
  ...over,
})
const day = (v: ReturnType<typeof buildView>, d: string) => v.days.find(x => x.day === d)!

describe('the view draws only what his approval holds, and names every other piece as held', () => {
  it('draws an approved piece with "Approved by you" and when, and holds one with no approval, never hiding it', () => {
    const v = buildView(inputs())
    const mon = day(v, 'mon'), wed = day(v, 'wed')
    expect(mon.piece_id).toBe(MON)
    expect(mon.pieces).toEqual([expect.objectContaining({ id: MON, approval: { at: '2026-11-09T13:07:48Z', label: 'Approved by you, Mon 9 Nov, 08:07', via: 'pick' } })])
    expect(mon.detail[0]).toEqual({ h: 'Approved by you', p: 'Mon 9 Nov, 08:07' })
    expect(mon.held).toEqual([])
    // Wednesday's piece is on its day in the database, but nothing he pressed put it there.
    expect(wed.piece_id).toBeNull()
    expect(wed.pieces).toEqual([])
    expect(wed.held).toEqual([{ piece_id: WED, option: null, title: HELD_TITLE, text: 'Piece db9f. It says one thing. You have not approved it for this day on the Ideas board.' }])
    // The held piece is an idea, on the ideas board with the one press that approves exactly that piece for exactly that
    // day; the day itself never leads with it (Ruling, Krish, 2026-11-13: the publish board shows only what he approved).
    expect(wed.actions.some(a => a.kind === 'press' && a.collection === 'picks' && a.id === 'wed')).toBe(false)
    const idea = v.model!.ideas.find(x => x.piece_id === WED)!
    expect(idea).toMatchObject({ why: 'held_piece', day: 'wed' })
    const press = idea.actions[0] as PressAction
    expect(press).toMatchObject({ kind: 'press', collection: 'picks', id: 'wed', outcome: 'approved', label: 'Approve "Piece db9f. It says one thing." for Wednesday 18 Nov' })
    expect(press.body).toMatchObject({ day: 'wed', idea_id: WED, series: 'under_the_hood' })
    const { id, body } = fillPress(press, '', '2026-11-12T10:00:00Z')
    expect(validBody('picks', id, body)).toBe(true)
    expect(viewProblems(v)).toEqual([])
  })

  it('holds every piece when his approvals cannot be read: nothing is shown as approved on a guess', () => {
    const v = buildView(inputs({ approvals: null }))
    expect(v.days.flatMap(d => d.pieces)).toEqual([])
    expect(day(v, 'mon').held[0].text).toMatch(/could not be loaded/)
    expect(v.sources.approvals).toBe(false)
  })

  it('never reuses an approval for another idea, another day, or words changed since he approved them', () => {
    // An approval for Monday's idea does not hold another idea placed on Monday, or Monday's idea on Wednesday.
    const swapped = buildView(inputs({ pieces: [piece(OTHER, '2026-11-16', 'follow_the_money'), piece(MON, '2026-11-18', 'under_the_hood')] }))
    expect(swapped.days.flatMap(d => d.pieces)).toEqual([])
    expect(day(swapped, 'mon').held.map(h => h.piece_id)).toEqual([OTHER])
    expect(day(swapped, 'wed').held.map(h => h.piece_id)).toEqual([MON])
    // The option's words on the ideas board changed after his Approve: the approval binds the words he saw.
    const changed = buildView(inputs({ ideas: { days: { mon: [{ ...MON_OPTION, so_what: 'Oracle is raising money. A session rewrote this.' }] } } }))
    expect(day(changed, 'mon').pieces).toEqual([])
    expect(day(changed, 'mon').held).toEqual([expect.objectContaining({ piece_id: MON, title: HELD_CHANGED })])
    // An approval saved before 11 November bound no words: it holds, and nothing pretends it was checked.
    const older = buildView(inputs({ approvals: [approval(WEEK, 'mon', MON)], ideas: { days: { mon: [{ ...MON_OPTION, so_what: 'Rewritten.' }] } } }))
    expect(day(older, 'mon').pieces.map(p => p.id)).toEqual([MON])
  })

  it('returns changed wording to Ideas and binds the new decision to the current option', async () => {
    const changed = { ...MON_OPTION, story: 'The total was corrected.' }
    const ideas = { days: { mon: [changed] } }
    const old = inputs({ ideas })
    const v = buildView(old)
    const mon = day(v, 'mon')
    expect(mon.pieces).toEqual([])
    expect(mon.detail.some(d => d.h === 'Approved by you')).toBe(false)
    expect(mon.options[0]).toMatchObject({ status: 'held', outcome: null })
    expect(mon.held).toHaveLength(1)
    const idea = v.model!.ideas.find(i => i.piece_id === MON)!
    expect(idea.line).toMatch(/changed/)
    const press = idea.actions.find(a => a.outcome === 'approved')!
    const { id, body } = fillPress(press, '', '2026-11-12T10:00:00Z')
    expect(validBody('picks', id, body)).toBe(true)
    const saved = await preparePress('picks', id, body)
    expect(saved.option_sha256).toBe(optionSha(changed))
    expect(saved.option_sha256).not.toBe(old.approvals![0].option_sha256)
    const after = buildView(inputs({ ideas, approvals: [approval(WEEK, 'mon', MON, { option_sha256: optionSha(changed) })] }))
    expect(day(after, 'mon').piece_id).toBe(MON)
    expect(day(after, 'mon').held).toEqual([])
    expect(viewProblems(v)).toEqual([])
    expect(viewProblems(after)).toEqual([])
  })

  it('holds duplicate choices without offering either one for approval until the list is fixed', () => {
    const v = buildView(inputs({ ideas: { days: { mon: [MON_OPTION, { ...MON_OPTION, id: MON.toUpperCase(), story: 'Other.' }] } } }))
    const mon = day(v, 'mon')
    expect(mon.piece_id).toBeNull()
    expect(mon.held).toHaveLength(1)
    expect(mon.options.every(o => o.status === 'held' && !o.outcome && !o.actions.length)).toBe(true)
    expect(v.model!.ideas.find(o => o.piece_id === MON)?.line).toMatch(/twice/)
    expect(viewProblems(v)).toEqual([])
    expect(day(buildView(inputs()), 'mon').piece_id).toBe(MON)
  })

  it('waits for unreadable pinned ideas without offering a new decision based on the row alone', () => {
    for (const ideas of [null, { days: { mon: { error: 'incomplete' } } }]) {
      const v = buildView(inputs({ ideas }))
      expect(day(v, 'mon').piece_id).toBeNull()
      expect(day(v, 'mon').held[0].text).toMatch(/ideas for this day could not be loaded/)
      expect(v.model!.ideas.some(o => o.piece_id === MON)).toBe(false)
      expect(viewProblems(v)).toEqual([])
    }
    // A piece he moved or approved from a held row need not be one of the week's options.
    expect(day(buildView(inputs({ ideas: { days: { mon: [] } } })), 'mon').piece_id).toBe(MON)
  })

  it('gives every idea five outcomes, each a press saying where it goes, and an approved idea none other', () => {
    const v = buildView(inputs({ pieces: [], approvals: [] }))
    const opt = day(v, 'mon').options[0]
    expect(opt.status).toBe('open')
    expect(opt.outcome).toBeNull()
    expect(opt.actions.map(a => [a.outcome, a.label])).toEqual([
      ['approved', 'Approve for Monday 16 Nov'], ['filed', 'Save for later'], ['rejected', 'Reject'], ['trend', 'Save as a trend'], ['improved', 'Improve for a future piece']])
    expect(opt.actions.map(a => a.goes)).toEqual([
      "Plans it for Monday 16 November as that day's main piece.",
      "Saves it with today's date. It comes back on the Ideas board in a later week, or when you ask for it.",
      'Rejects it. Your reason is saved in your own words, with your other likes and dislikes. The program reads it the next time it looks for ideas.',
      'Saves it with the trend you name, to use in a bigger piece about that trend.',
      'Saves it with your note, to use in a future piece.'])
    // A reason is required to reject, a trend's name to save it as one, a note to improve it.
    expect(opt.actions.map(a => a.words?.required ?? null)).toEqual([false, false, true, true, true])
    for (const a of opt.actions) {
      const { id, body } = fillPress(a, a.words?.required ? 'His words.' : '', '2026-11-12T10:00:00Z')
      expect(validBody(a.collection!, id, body), a.label).toBe(true)
    }
    // Every press binds the words he saw.
    expect(opt.actions.every(a => a.body.option_sha256 === optionSha({ so_what: MON_OPTION.so_what, story: MON_OPTION.story }))).toBe(true)
    // Approved: the day's piece, the idea says so with when, and it carries no other press.
    const approved = day(buildView(inputs()), 'mon').options[0]
    expect(approved.status).toBe('approved')
    expect(approved.outcome).toEqual({ id: 'approved', label: 'Approved by you, Mon 9 Nov, 08:07', at: '2026-11-09T13:07:48Z', words: null })
    expect(approved.actions).toEqual([])
    // His earlier answers read as the outcome they became: Track it over time is a trend.
    const queued = day(buildView(inputs({ queue: [{ doc_id: 'mon-2', updated_by: 'Krish', body: { pick: 'mon-2', use: 'track_over_time', queued: true, at: '2026-11-09T13:06:22Z' } }] })), 'mon').options[1]
    expect(queued.outcome).toMatchObject({ id: 'trend', label: OUTCOMES.trend })
    expect(Object.values(OUTCOMES)).toEqual(['Approved', 'Saved for later', 'Rejected, and your reason was saved', 'Saved for a bigger piece about a trend', 'Saved to improve for a future piece'])
  })

  it('ends a held line\'s title with one full stop, never two', () => {
    expect(asSentence('Good things AI did this week.')).toBe('Good things AI did this week.')
    expect(asSentence('Which one started as an AI demo?')).toBe('Which one started as an AI demo?')
    expect(asSentence(' Oracle borrows to build ')).toBe('Oracle borrows to build.')
  })

  it('says his time of approval in his own time zone', () => {
    expect(approvedWhen('2026-11-09T13:07:48Z')).toBe('Mon 9 Nov, 08:07')
    expect(approvedWhen('2026-11-03T06:52:52Z')).toBe('Tue 3 Nov, 01:52')
  })
})

describe('only his press approves, and his Approve puts exactly that idea on its day', () => {
  it('refuses a pick or a press from anyone but Krish', () => {
    for (const who of ['engine_operator', null]) {
      expect(hisOnlyRefusal('picks', { day: 'mon', pick: 'mon-1', idea_id: MON, story: 's' }, who)).toBe('pick_is_his')
      expect(hisOnlyRefusal('queue', { pick: 'mon-1', use: 'improve', queued: true, note: 'x' }, who)).toBe('press_is_his')
      expect(hisOnlyRefusal('queue', { pick: 'off-tue-x', use: 'offday', day: 'tue', idea: { verdict: 'approve', sha256: 'a'.repeat(64) } }, who)).toBe('press_is_his')
    }
    expect(hisOnlyRefusal('picks', { day: 'mon', pick: 'mon-1', idea_id: MON, story: 's' }, 'Krish')).toBeNull()
  })

  it('binds the hash of the words he saw, and refuses a press that brings another hash', async () => {
    const body = { day: 'mon', pick: 'mon-1', idea_id: MON, series: 'follow_the_money', story: MON_OPTION.story, so_what: MON_OPTION.so_what }
    const sha = optionSha({ so_what: MON_OPTION.so_what, story: MON_OPTION.story })
    expect((await preparePress('picks', 'mon', body)).option_sha256).toBe(sha)
    expect((await preparePress('picks', 'mon', { ...body, option_sha256: sha })).option_sha256).toBe(sha)
    await expect(preparePress('picks', 'mon', { ...body, option_sha256: 'f'.repeat(64) })).rejects.toBeInstanceOf(PressError)
    await expect(preparePress('queue', 'mon-1', { pick: 'mon-1', use: 'not_for_us', queued: true, reason: 'x', ...body, option_sha256: 'f'.repeat(64) })).rejects.toBeInstanceOf(PressError)
  })

  it('places the idea it names on its day, and says so when the database finds no approval', async () => {
    const row = { id: MON, state: 'seeded', scheduled_for: null, lane_slot: null, buried_at: null, protected_at: null, updated_at: 'u1' }
    const db = (refuse = false, current: Body = row) => {
      const writes: Body[] = []
      const q: any = {
        select: () => q, eq: () => q,
        maybeSingle: async () => ({ data: current, error: null }),
        update: (u: Body) => { writes.push(u); const w: any = { eq: () => w, select: async () => (refuse ? { data: null, error: { message: 'not_approved_by_krish: x goes on the publish board ...' } } : { data: [{ id: MON }], error: null }) }; return w },
      }
      return { db: { from: () => q } as never, writes }
    }
    const ok = db()
    expect(await placePick(ok.db, { week: WEEK, day: 'mon', body: { idea_id: MON, series: 'follow_the_money' }, now: '2026-11-12T10:00:00Z' })).toEqual({ status: 'placed', date: '2026-11-16' })
    expect(ok.writes[0]).toMatchObject({ scheduled_for: '2026-11-16', state: 'drafting', lane_slot: 'follow_the_money', protected_at: '2026-11-12T10:00:00Z' })
    const refused = await placePick(db(true).db, { week: WEEK, day: 'mon', body: { idea_id: MON, series: 'follow_the_money' }, now: 'n' })
    expect(refused).toEqual({ status: 'refused', date: '2026-11-16', error: 'the database found no approval of yours for it on this day' })
    // A piece already on another day stays there: he decides, nothing moves it.
    const elsewhere = await placePick(db(false, { ...row, state: 'drafting', scheduled_for: '2026-11-11' }).db, { week: WEEK, day: 'mon', body: { idea_id: MON }, now: 'n' })
    expect(elsewhere.status).toBe('refused')
    expect(elsewhere.error).toMatch(/already on 2026-11-11/)
    expect(await placePick(db().db, { week: WEEK, day: 'mon', body: { idea_id: null }, now: 'n' })).toMatchObject({ status: 'refused' })
  })

  it('places only on his own press, through the board route', async () => {
    process.env.ACCESS_CODE = 'synthetic-board-test'
    process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
    const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
    const placed: Body[] = []
    const q: any = { select: () => q, eq: () => q, maybeSingle: async () => ({ data: { id: MON, state: 'seeded', scheduled_for: null, updated_at: 'u' }, error: null }),
      update: (u: Body) => { placed.push(u); const w: any = { eq: () => w, select: async () => ({ data: [{ id: MON }], error: null }) }; return w } }
    const fake = { from: () => q, rpc: async (_n: string, a: Body) => ({ data: { ok: true, revision: 1, body: a.p_body }, error: null }) }
    const handler = createBoardHandler(async () => fake as never, { now: () => '2026-11-12T10:00:00Z', ideas: async () => null })
    const put = async (who: 'krish' | 'operator') => {
      let status = 0; let out: any
      const res = { setHeader() {}, status(c: number) { status = c; return this }, json(v: unknown) { out = v } } as unknown as VercelResponse
      const headers = who === 'krish' ? { cookie, origin: 'https://controlcenter.krishraja.com' } : { authorization: 'Bearer synthetic-operator' }
      await handler({ method: 'PUT', headers, query: { week: WEEK, collection: 'picks', id: 'mon' }, body: { body: { day: 'mon', pick: 'mon-1', idea_id: MON, series: 'follow_the_money', story: 's', so_what: 'w' }, revision: 0 } } as unknown as VercelRequest, res)
      return { status, out }
    }
    expect(await put('operator')).toMatchObject({ status: 403, out: { error: 'pick_is_his' } })
    expect(placed).toEqual([])
    const his = await put('krish')
    expect(his.status).toBe(200)
    expect(his.out.placed).toEqual({ status: 'placed', date: '2026-11-16' })
    expect(placed).toHaveLength(1)
  })

  it('sends his reason on a Reject, and his note on an Improve, to his taste ledger in his own words', async () => {
    const body = { pick: 'mon-2', use: 'not_for_us', queued: true, reason: 'We did this last month.', idea_id: OTHER, so_what: 'IT buyers ask for lower prices.' }
    const r = ideaReport(WEEK, 'mon-2', body, '2026-11-12T10:00:00Z')!
    expect(r).toMatchObject({ kind: 'krish_words', body: 'We did this last month.', lane: 'strategy', polarity: 'dislikes', subject_ref: `idea:${OTHER}`,
      said_where: `publish board, ${WEEK} queue/mon-2 (an idea on the ideas board)`, meta: { outcome: 'rejected' } })
    expect(r.client_report_id).toMatch(/^[A-Za-z0-9][A-Za-z0-9._:-]{15,95}$/)
    expect(ideaReport(WEEK, 'mon-2', { ...body, use: 'improve', note: 'Find the person it happened to.' }, 'n')!.meta.outcome).toBe('improved')
    expect(ideaReport(WEEK, 'mon-2', { ...body, use: 'next_week' }, 'n')).toBeNull()
    const filed: Body[] = []
    const db = { from: () => ({ upsert: async (row: Body) => { filed.push(row); return { error: null } } }) }
    const out = await afterPress(db as never, { week: WEEK, collection: 'queue', id: 'mon-2', body, who: 'Krish', saved: { ok: true, revision: 1 } })
    expect(out).toMatchObject({ taste: 'filed' })
    expect(filed[0].body).toBe('We did this last month.')
    expect(await afterPress(db as never, { week: WEEK, collection: 'queue', id: 'mon-2', body, who: 'engine_operator', saved: { ok: true } })).toBeNull()
  })
})

describe('his Approve on an idea the engine holds no record of, or one that says something else', () => {
  // An idea may be proposed under a fresh UUID: nothing is written until he approves it, and then only by his own press.
  const FRESH = '5b0c9a4e-6d5e-4b7e-9c53-1f0a2f6f7a11'
  const OPTION = { id: FRESH, slug: 'rail-fares', so_what: 'Commuters pay for the delay.', story: 'A rail firm moved its fares and nobody noticed for a month.',
    why_now: 'It was filed on 9 November.', source: { label: 'The filing', url: 'https://example.com/filing' }, pitch: { question: 'Who pays when the train is late?', headline: 'The fare rise nobody saw' } }
  const PLAN = { days: { mon: [MON_OPTION, OPTION] } }
  const NOW = '2026-11-12T10:00:00Z'
  const ideas = async (week: string) => (week === WEEK ? PLAN : null)
  /** The press as the board gives it to him, filled and prepared as the route does. */
  const press = async (use: string | null = null) => {
    const o = day(buildView(inputs({ pieces: [], approvals: [], ideas: PLAN })), 'mon').options.find(x => x.id === FRESH)!
    const a = o.actions.find(x => (use ? x.kind === 'press' && x.body.use === use : x.kind === 'press' && x.outcome === 'approved')) as PressAction
    const { id, body } = fillPress(a, a.words?.required ? 'His words.' : '', NOW)
    return { collection: a.collection!, id, body: await preparePress(a.collection!, id, body) }
  }
  const after = async (f: ReturnType<typeof ideasDb>, over: Body = {}) =>
    afterPress(f.db, { week: WEEK, who: 'Krish', saved: { ok: true, revision: 1 }, ...(await press()), ...over } as never, { now: () => NOW, ideas })
  const place = (f: ReturnType<typeof ideasDb>, over: Body = {}) =>
    placePick(f.db, { week: WEEK, day: 'mon', body: { idea_id: FRESH, series: 'follow_the_money', so_what: OPTION.so_what, story: OPTION.story }, now: NOW, option: OPTION, ...over } as never)
  const AS_BEFORE = ['lane_slot', 'protected_at', 'scheduled_for', 'state', 'updated_at']

  it('shows the idea with its five presses, and none but his Approve writes a row', async () => {
    const o = day(buildView(inputs({ pieces: [], approvals: [], ideas: PLAN })), 'mon').options.find(x => x.id === FRESH)!
    expect(o.held).toBeUndefined()
    expect(o.actions.map(a => (a as PressAction).outcome)).toEqual(['approved', 'filed', 'rejected', 'trend', 'improved'])
    const f = ideasDb()
    for (const use of ['next_week', 'not_for_us', 'wider_piece_context', 'improve']) {
      const p = await press(use)
      expect(validBody(p.collection, p.id, p.body), use).toBe(true)
      await after(f, p)
    }
    expect([f.rows, f.inserts, f.updates]).toEqual([[], [], []])
  })

  it('makes the record once from the option\'s own words, on no day, then puts it on its day as any other', async () => {
    const f = ideasDb()
    const out = await after(f)
    expect(out!.placed).toEqual({ status: 'placed', date: '2026-11-16', record: 'made' })
    expect(f.inserts).toHaveLength(1)
    expect(f.inserts[0]).toMatchObject({ id: FRESH, idea: 'The fare rise nobody saw', thesis: OPTION.so_what, source_url: 'https://example.com/filing', source_snippet: OPTION.so_what,
      source_type: 'week_research', origin: 'agent', state: 'seeded', source_captured_at: NOW, confidence: 0, distribution: [], title_norm: expect.any(String), content_hash: expect.any(String),
      meta: { curation: expect.objectContaining({ classified_at: expect.any(String) }) } })
    // No day (the gate decides that, on the update), no address another idea may already hold, and nothing a model made.
    for (const k of ['scheduled_for', 'lane_slot', 'canonical_url', 'embedding']) expect(f.inserts[0]).not.toHaveProperty(k)
    // The write that places it is the one every idea gets: a row just made already says these words.
    expect(f.updates).toHaveLength(1)
    expect(Object.keys(f.updates[0]).sort()).toEqual(AS_BEFORE)
    expect(f.rows[0]).toMatchObject({ scheduled_for: '2026-11-16', state: 'drafting', lane_slot: 'follow_the_money', protected_at: NOW })
    // The same press again finds it there.
    expect((await after(f))!.placed).toEqual({ status: 'already', date: '2026-11-16' })
    expect([f.inserts.length, f.updates.length]).toEqual([1, 1])
  })

  it('uses the words his press carried when the board\'s file cannot be read or no longer has them', async () => {
    for (const read of [async () => null, async () => { throw new Error('down') }, async () => ({ days: { mon: [{ ...OPTION, story: 'Other words now.' }] } })]) {
      const f = ideasDb()
      const out = await afterPress(f.db, { week: WEEK, who: 'Krish', saved: { ok: true, revision: 1 }, ...(await press()) } as never, { now: () => NOW, ideas: read as never })
      expect(out!.placed).toMatchObject({ status: 'placed', record: 'made' })
      expect(f.inserts[0]).toMatchObject({ id: FRESH, idea: OPTION.so_what, thesis: OPTION.so_what })
      expect(f.inserts[0]).not.toHaveProperty('source_url')
    }
    // An older board's story leads with its headline.
    expect(recordWords(MON_OPTION)).toEqual({ idea: 'Oracle borrows to build.', thesis: MON_OPTION.so_what, source_url: null })
    expect(recordWords({ story: 'Only a story.' })).toEqual({ idea: 'Only a story.', thesis: null, source_url: null })
  })

  it('makes one row when he presses twice at once', async () => {
    const f = ideasDb()
    const both = await Promise.all([place(f), place(f)])
    expect(f.inserts).toHaveLength(1)
    expect(f.rows).toHaveLength(1)
    expect(both.map(b => b.status).sort()).toEqual(['already', 'placed'])
    expect(f.updates).toHaveLength(1)
  })

  it('makes nothing for a press that carries no words, and says why', async () => {
    const f = ideasDb()
    const got = await place(f, { option: null, body: { idea_id: FRESH, series: 'follow_the_money', so_what: ' ', story: '' } })
    expect(got).toEqual({ status: 'refused', date: '2026-11-16', error: 'the idea is not in the engine, and this Approve carries no words to record it with' })
    expect(await place(f, { body: { idea_id: 'mon-2', so_what: 'Words.', story: 'Words.' } })).toMatchObject({ status: 'refused', error: 'the idea has no id of its own, so it cannot go on a day' })
    expect(f.rows).toEqual([])
    expect(await place(ideasDb([], { insertFails: true }))).toMatchObject({ status: 'refused', error: 'the idea is not in the engine, and its record could not be made' })
  })

  it('makes nothing for anyone else, nor for a save the board refused', async () => {
    const f = ideasDb()
    for (const who of ['engine_operator', 'growth', 'Claude Code', '']) expect(await after(f, { who })).toBeNull()
    expect(await after(f, { saved: { ok: false } })).toBeNull()
    process.env.ACCESS_CODE = 'synthetic-board-test'
    process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
    const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
    const handler = createBoardHandler(async () => f.db, { now: () => NOW, ideas })
    const put = async (headers: Body) => {
      const p = await press()
      let status = 0, out: any
      const res = { setHeader() {}, status(c: number) { status = c; return this }, json(v: unknown) { out = v } } as unknown as VercelResponse
      await handler({ method: 'PUT', headers, query: { week: WEEK, collection: p.collection, id: p.id }, body: { body: p.body, revision: 0 } } as unknown as VercelRequest, res)
      return { status, out }
    }
    expect(await put({ authorization: 'Bearer synthetic-operator' })).toMatchObject({ status: 403, out: { error: 'pick_is_his' } })
    expect([f.rows, f.inserts, f.updates]).toEqual([[], [], []])
    expect((await put({ cookie, origin: 'https://controlcenter.krishraja.com' })).out.placed).toEqual({ status: 'placed', date: '2026-11-16', record: 'made' })
    expect(f.inserts).toHaveLength(1)
  })

  it('leaves the day to the gate: with no approval standing, the row waits on no day', async () => {
    const f = ideasDb([], { approved: false })
    expect(await place(f)).toEqual({ status: 'refused', date: '2026-11-16', error: 'the database found no approval of yours for it on this day' })
    expect(f.rows[0]).toMatchObject({ state: 'seeded', scheduled_for: null })
  })

  it('brings a record on no day up to the words he approved, in the same write, and keeps the old ones with their date', async () => {
    const was = { idea: 'The fare rise that never was', thesis: 'Nobody paid.', source_url: 'https://example.com/wrong', canonical_url: 'https://example.com/wrong', source_snippet: 'Nobody paid.' }
    const f = ideasDb([ideaRow(FRESH, { ...was, meta: { week_option: { rank: 2 }, curation: { bucket: 'x' }, words_were: [{ at: '2026-11-10T08:00:00Z', idea: 'The first try' }] } })])
    expect((await after(f))!.placed).toEqual({ status: 'placed', date: '2026-11-16', record: 'words' })
    expect(f.inserts).toEqual([])
    expect(f.updates).toHaveLength(1)
    expect(f.updates[0]).toMatchObject({ scheduled_for: '2026-11-16', state: 'drafting', idea: 'The fare rise nobody saw', thesis: OPTION.so_what, source_url: 'https://example.com/filing', canonical_url: null, source_snippet: OPTION.so_what })
    expect(f.rows[0].meta.week_option).toEqual({ rank: 2 })
    expect(f.rows[0].meta.words_were).toEqual([{ at: '2026-11-10T08:00:00Z', idea: 'The first try' }, { at: NOW, ...was, curation: { bucket: 'x' } }])
    // A thing the option does not give is left as it is.
    expect(newWords(ideaRow(FRESH, was), { story: 'Headline: A new line. Hook: x' }, NOW)).toMatchObject({ idea: 'A new line.', thesis: 'Nobody paid.' })
    expect(newWords(ideaRow(FRESH, was), { story: 'Headline: A new line. Hook: x' }, NOW)).not.toHaveProperty('source_url')
  })

  it('writes no words when the record already says them, or the option is not found: the same write as always', async () => {
    const same = { idea: 'The fare rise nobody saw', thesis: OPTION.so_what }
    for (const row of [{ ...same, source_url: 'https://www.example.com/filing/?utm_source=x' }, { idea: `${OPTION.so_what}\n\n${OPTION.story}`, thesis: 'A line a model wrote.' }]) {
      const f = ideasDb([ideaRow(FRESH, row)])
      expect(await place(f)).toEqual({ status: 'placed', date: '2026-11-16' })
      expect(f.updates.map(u => Object.keys(u).sort())).toEqual([AS_BEFORE])
      expect(f.rows[0]).toMatchObject(row)
    }
    // A long one, cut where the ideas run's own recording cuts it.
    const long = { ...OPTION, story: 'It ran on. '.repeat(80).trim() }
    expect(newWords(ideaRow(FRESH, { idea: `${long.so_what} ${long.story}`.slice(0, 500) }), long, NOW)).toBeNull()
    for (const option of [null, undefined]) {
      const f = ideasDb([ideaRow(FRESH, { idea: 'Something else' })])
      expect(await place(f, { option })).toEqual({ status: 'placed', date: '2026-11-16' })
      expect(f.updates.map(u => Object.keys(u).sort())).toEqual([AS_BEFORE])
      expect(f.rows[0].idea).toBe('Something else')
    }
  })

  it('never rewords a piece on a day, one being made, or one that is out, buried or dropped', async () => {
    const wrong = { idea: 'Something else' }
    const go = async (over: Body) => { const f = ideasDb([ideaRow(FRESH, { ...wrong, ...over })]); const got = await place(f); return { got, f } }
    for (const [name, over, status, keys] of [
      ['on that day', { state: 'drafting', scheduled_for: '2026-11-16' }, 'already', []],
      ['on another day', { scheduled_for: '2026-11-18' }, 'refused', []],
      ['a draft on no day', { state: 'drafting' }, 'placed', [AS_BEFORE]],
      ['its text begun', { body: 'The first line of the piece.' }, 'placed', [AS_BEFORE]],
      ['written, in review', { state: 'review', body: 'The piece.' }, 'placed', [['scheduled_for', 'updated_at']]],
      ['buried', { buried_at: NOW }, 'refused', []],
      ['dropped', { state: 'dropped' }, 'refused', []],
      ['published', { state: 'published', published_at: NOW }, 'refused', []],
    ] as Array<[string, Body, string, string[][]]>) {
      const { got, f } = await go(over)
      expect(got.status, name).toBe(status)
      expect(got, name).not.toHaveProperty('record')
      expect(f.updates.map(u => Object.keys(u).sort()), name).toEqual(keys)
      expect(f.rows[0].idea, name).toBe('Something else')
      expect(f.rows[0].meta, name).toEqual({})
    }
  })

  it('finds the option by its id and the words he approved, and never waits long for the file', async () => {
    const { body } = await press()
    expect(await approvedOption(ideas, WEEK, body)).toBe(OPTION)
    expect(await approvedOption(async () => ({ days: { fri: [{ ...OPTION, id: FRESH.toUpperCase() }] } }), WEEK, body)).toMatchObject({ slug: 'rail-fares' })
    expect(await approvedOption(async () => ({ days: { mon: [{ ...OPTION, so_what: 'Corrected since.' }], tue: 'junk' } }), WEEK, body)).toBeNull()
    expect(await approvedOption(async () => ({ days: { mon: [{ ...OPTION, id: OTHER }] } }), WEEK, body)).toBeNull()
    vi.useFakeTimers()
    try {
      const slow = approvedOption(() => new Promise(() => {}), WEEK, body)
      await vi.advanceTimersByTimeAsync(6000)
      expect(await slow).toBeNull()
    } finally { vi.useRealTimers() }
  })
})

describe('the next ideas run reads his answers as cues', () => {
  it('gives it the latest answer on each idea of the weeks before, grouped by outcome, his words as said', async () => {
    const { vi } = await import('vitest')
    vi.resetModules()
    vi.doMock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: {} }))
    const { readOutcomes } = await import('../../apps/control-plane/api/week/options')
    const rows = [
      { id: 9, week: '2026-11-09', day: 'fri', date: '2026-11-13', idea_id: 'a', option_ref: 'fri-4', doc: 'queue/fri-4', outcome: 'withdrawn', words: null, decided_at: '2026-11-03T07:00:00Z' },
      { id: 8, week: '2026-11-09', day: 'fri', date: '2026-11-13', idea_id: 'a', option_ref: 'fri-4', doc: 'queue/fri-4', outcome: 'improved', words: 'Find the person.', decided_at: '2026-11-03T06:59:00Z' },
      { id: 7, week: '2026-11-09', day: 'wed', date: '2026-11-11', idea_id: 'b', option_ref: 'wed-4', doc: 'queue/wed-4', outcome: 'rejected', words: 'We did this.', decided_at: '2026-11-03T06:50:23Z' },
      { id: 6, week: '2026-11-09', day: 'wed', date: '2026-11-11', idea_id: 'c', option_ref: 'wed-1', doc: 'queue/wed-1', outcome: 'trend', words: null, decided_at: '2026-11-03T06:49:40Z' },
      { id: 5, week: '2026-11-09', day: 'thu', date: '2026-11-12', idea_id: 'off-thu-x', option_ref: 'off-thu-x', doc: 'queue/off-thu-x', outcome: 'filed', words: null, decided_at: '2026-11-03T06:56:52Z' },
      { id: 4, week: '2026-11-09', day: 'wed', date: '2026-11-11', idea_id: 'd', option_ref: 'wed-2', doc: 'picks/wed', outcome: 'approved', words: null, decided_at: '2026-11-03T06:49:11Z' },
    ]
    const asked: unknown[] = []
    const q: any = { select: () => q, gte: (...a: unknown[]) => { asked.push(['gte', ...a]); return q }, lt: (...a: unknown[]) => { asked.push(['lt', ...a]); return q },
      order: () => q, limit: async () => ({ data: rows, error: null }) }
    const out = await readOutcomes('2026-11-16', { from: () => q } as never)
    expect(asked).toEqual([['gte', 'week', '2026-09-21'], ['lt', 'week', '2026-11-16']])
    expect(out.empty).toBeNull()
    // The improve was taken back, so it is not a cue; the approval is the publish board's, not a cue.
    expect(out.block.improved).toEqual([])
    // doc and shown: which press, and the off-day words he answered (null on a publishing day's idea), so the next run
    // tells a return and keys a refusal on what he saw (scripts/post-pack/idea_checks.py).
    expect(out.block.rejected).toEqual([{ week: '2026-11-09', day: 'wed', idea_id: 'b', option: 'wed-4', said: 'We did this.', at: '2026-11-03T06:50:23Z',
      doc: 'queue/wed-4', shown: null }])
    expect(out.block.trend.map(r => r.idea_id)).toEqual(['c'])
    expect(out.block.filed.map(r => r.idea_id)).toEqual(['off-thu-x'])
    const down: any = { select: () => down, gte: () => down, lt: () => down, order: () => down, limit: async () => ({ data: null, error: { message: 'relation does not exist' } }) }
    expect((await readOutcomes('2026-11-16', { from: () => down } as never)).empty).toMatch(/could not be read/)
    vi.doUnmock('../../apps/control-plane/api/_supabase.js')
  })
})

describe('every route that sets a date meets the gate', () => {
  it('the engine\'s schedule route refuses a date without his approval, and the database\'s refusal too', async () => {
    const holds: Body[] = []
    let approved = false, dbRefuses = false
    const updated: Body[] = []
    const fake = {
      rpc: async (name: string, args: Body) => { holds.push({ name, args }); return { data: approved, error: null } },
      from: () => ({ update: (u: Body) => { updated.push(u); const w: any = { eq: () => w, select: () => w, single: async () => (dbRefuses ? { data: null, error: { message: 'not_approved_by_krish: ...' } } : { data: { id: MON, scheduled_for: u.scheduled_for }, error: null }) }; return w } }),
    }
    const { vi } = await import('vitest')
    vi.resetModules()
    vi.doMock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: fake }))
    vi.doMock('../../apps/control-plane/api/_auth.js', () => ({ guardEngine: () => false }))
    const handler = (await import('../../apps/control-plane/api/content-ideas/[id]/schedule')).default
    const call = async (date: string | null) => {
      let status = 0; let out: any
      const res = { status(c: number) { status = c; return this }, json(v: unknown) { out = v; return this } } as unknown as VercelResponse
      await handler({ method: 'POST', query: { id: MON }, body: { date } } as unknown as VercelRequest, res)
      return { status, out }
    }
    expect(await call('2026-11-16')).toMatchObject({ status: 409, out: { error: 'not_approved_by_krish' } })
    expect(updated).toEqual([])
    expect(holds[0]).toEqual({ name: 'board_approval_holds', args: { p_idea: MON, p_date: '2026-11-16', p_offday_doc: null } })
    approved = true
    expect((await call('2026-11-16')).status).toBe(200)
    // The database refuses a write the route let through (an approval taken back in between): said, never a 500.
    dbRefuses = true
    expect(await call('2026-11-16')).toMatchObject({ status: 409, out: { error: 'not_approved_by_krish' } })
    // Taking a piece off its day is never refused.
    approved = false; dbRefuses = false
    expect((await call(null)).status).toBe(200)
    vi.doUnmock('../../apps/control-plane/api/_supabase.js')
    vi.doUnmock('../../apps/control-plane/api/_auth.js')
  })

  it('the migration gates every writer in the database, and records answers only from his saved presses', () => {
    const sql = readFileSync(new URL('../../supabase/migrations/20261126090000_ideas_gate.sql', import.meta.url), 'utf8')
    expect(sql).toMatch(/create trigger content_ideas_board_gate before insert or update on public\.content_ideas/)
    expect(sql).toMatch(/create trigger idea_outcomes_from_history after insert on public\.board_history/)
    expect(sql).toMatch(/h\.updated_by = 'Krish'/)
    expect(sql).toMatch(/create trigger idea_outcomes_no_change before update or delete on public\.idea_outcomes/)
  })

  it('the run that fills the ideas board can propose but has no route that places: the board\'s link is the live board\'s', () => {
    const wf = readFileSync(new URL('../../.github/workflows/sunday-ideas.yml', import.meta.url), 'utf8')
    expect(wf).toMatch(/Saturday good news/)
    expect(wf).toMatch(/never put one on the publish board/)
    // Its tools: the engine scripts and the plan folder; any date it sets meets the route above and the database.
    expect(wf).not.toMatch(/Bash\(curl/)
  })
})
