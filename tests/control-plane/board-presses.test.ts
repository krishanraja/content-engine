import { readFileSync } from 'node:fs'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { hisOnlyRefusal, validBody } from '../../apps/control-plane/api/board/_contracts.js'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { TONE_FLOOR_REFERENCE } from '../../apps/control-plane/api/board/_presses.js'
import { signPress } from '../../apps/control-plane/api/board/_weekModel.js'
import { scriptHash, spokenText, type SendApprovedInput, type SendResult } from '../../apps/control-plane/api/_teleprompter.js'
vi.mock('../../packages/core/src/media-rollout.js', () => ({ mediaQualityEnforced: () => true, mediaQualityRollout: () => ({ status: 'active' }) }))

// Krish's presses on the publish board (Krish, 2026-10-28: "pick an idea for a specific day AND add any optional
// comments easily, which can be saved, or I can: mark an idea as being useful in a future wider piece OR mark it as
// being an idea that should be stored for a future trend OR queue it for next week OR reject it"), the off days, and
// his decisions on a day's tab: what each document may carry, that only he writes them, and what the server does next.

const PIECE = '11111111-2222-4333-8444-555555555555'
const IDEA = '22222222-3333-4444-8555-666666666666'
const LONG = '# The hook\n\nForty percent of firms pay for **AI pictures**.\n\nHere is what I would do.'
const SHORT = 'Forty percent of firms pay.\n\nWatch this.'
const previous = { ...process.env }
afterEach(() => { for (const key of ['ACCESS_CODE', 'ENGINE_OPERATOR_TOKEN']) { if (previous[key] === undefined) delete process.env[key]; else process.env[key] = previous[key] } })

const approval = (extra: Record<string, unknown> = {}) => ({
  kind: 'approve_scripts', day: 'mon', piece_id: PIECE, approved: true, at: '2026-11-01T12:30:00Z',
  texts: { long: LONG, short: SHORT },
  titles: { long: 'Mon 9 Nov - 5-minute - Who pays for AI pictures', short: 'Mon 9 Nov - 90-second - Who pays for AI pictures' },
  folder_title: 'Mon 9 Nov follow.the.money - Who pays for AI pictures', ...extra,
})
const press = (use: string | null, extra: Record<string, unknown> = {}) => ({
  pick: 'mon-2', use, queued: use === 'next_week', idea_id: IDEA, so_what: 'Firms now pay for AI pictures.', story: 'The story.',
  series: 'follow_the_money', week: '2026-11-09', day: 'mon', at: '2026-11-08T09:00:00Z', ...extra,
})
const offday = (extra: Record<string, unknown> = {}) => ({
  pick: 'off-tue-meme-1', use: 'offday', day: 'tue', approved: true, copy_sha256: 'c'.repeat(64), format: 'meme', source: 'A cue', option_id: 'meme-1', ...extra,
})
// The piece's making record once the scripts' check passed on these words and two fresh readers read them back.
const FLOOR = { long: 'c8ded6f8268569a5c07ad2073f635ec07d3e556c269b28e2ca07ce6494bc2466', short: 'a6459ee2a98b8a059472c57a6d76129daf3fcf20d95bbd494e43f3ab9aa34a03' } as Record<string, string>
const toned = (sha: string, cut: string, extra: Record<string, unknown> = {}) => ({ script_sha256: sha, reference_sha256: FLOOR[cut] ?? FLOOR.long, reader: 'a fresh reader', verdict: 'pass', why: 'at or above', at: '2026-11-01T10:06:00.000Z', ...extra })
const checked = (texts: Record<string, string> = { long: LONG, short: SHORT }, read: Record<string, unknown> = { found: 'nothing lost' }, tone: Record<string, unknown> | null = {}) => {
  const hashes = Object.fromEntries(Object.entries(texts).map(([cut, text]) => [cut, scriptHash(text)]))
  return { started_at: '2026-11-01T09:00:00.000Z', updated_at: '2026-11-01T10:00:00.000Z', by: 'Claude Code', script_check: {
    passed: true, checked_at: '2026-11-01T10:00:00.000Z', problems: [], cuts: Object.keys(texts), hashes,
    read_back: Object.fromEntries(Object.entries(hashes).map(([cut, sha]) => [cut, { script_sha256: sha, at: '2026-11-01T10:05:00.000Z', by: 'Claude Code', readers: ['one', 'two'], ...read }])),
    ...(tone ? { tone_floor: Object.fromEntries(Object.entries(hashes).map(([cut, sha]) => [cut, toned(sha, cut, tone)])) } : {}) } }
}
const reject = (extra: Record<string, unknown> = {}) => ({
  kind: 'reject_asset', day: 'mon', piece_id: PIECE, asset: 'video-short', label: '90-second video', reason: 'The captions drift off his words at the start.',
  drive_id: 'a'.repeat(33), formats: ['short_video'], at: '2026-11-09T07:40:00Z', ...extra,
})

it('holds the tone floor constants to config/script-floor.json', () => {
  const floor = JSON.parse(readFileSync(new URL('../../config/script-floor.json', import.meta.url), 'utf8'))
  expect(FLOOR).toEqual({ long: floor.reference.long.sha256, short: floor.reference.short.sha256 })
  expect(TONE_FLOOR_REFERENCE).toEqual(FLOOR)
})

describe('what each press may carry', () => {
  it('takes a pick with his optional saved note, and nothing that pretends to be a decision', () => {
    const pick = { pick: 'mon-2', idea_id: IDEA, series: 'follow_the_money', story: 'The story.', day: 'mon', at: '2026-11-08T09:00:00Z' }
    expect(validBody('picks', 'mon', pick)).toBe(true)
    expect(validBody('picks', 'mon', { ...pick, note: 'Lead with the Getty deal.' })).toBe(true)
    expect(validBody('picks', 'mon', { ...pick, note: 'x'.repeat(2001) })).toBe(false)
    expect(validBody('picks', 'mon', { ...pick, kind: 'titles' })).toBe(false)
  })
  it('takes the four presses on an idea, each with its own words, a Reject only with his reason, and Next week only for a Monday', () => {
    for (const use of ['wider_piece_context', 'track_over_time', null]) expect(validBody('queue', 'mon-2', press(use))).toBe(true)
    expect(validBody('queue', 'mon-2', press('wider_piece_context', { note: 'Part of the pricing series', theme: 'AI pricing' }))).toBe(true)
    expect(validBody('queue', 'mon-2', press('not_for_us', { reason: 'Done to death this month.' }))).toBe(true)
    expect(validBody('queue', 'mon-2', press('not_for_us'))).toBe(false)
    expect(validBody('queue', 'mon-2', press('not_for_us', { reason: '   ' }))).toBe(false)
    // A No from Control Center's one list carries no words, and none are written for him.
    expect(validBody('queue', 'mon-2', press('not_for_us', { via: 'list' }))).toBe(true)
    expect(validBody('queue', 'mon-2', press('not_for_us', { via: 'somewhere' }))).toBe(false)
    expect(validBody('queue', 'mon-2', press(null, { reason: null }))).toBe(true)
    expect(validBody('queue', 'mon-2', press('next_week', { target_week: '2026-11-16' }))).toBe(true)
    expect(validBody('queue', 'mon-2', press('next_week'))).toBe(false)
    expect(validBody('queue', 'mon-2', press('next_week', { target_week: '2026-11-17' }))).toBe(false)
    expect(validBody('queue', 'mon-2', press('track_over_time', { target_week: '2026-11-16' }))).toBe(false)
    expect(validBody('queue', 'mon-2', press('maybe'))).toBe(false)
    expect(validBody('queue', 'mon-3', press('not_for_us', { reason: 'Done.' }))).toBe(false)
    expect(validBody('queue', 'mon-2', press('not_for_us', { reason: 'x'.repeat(2001) }))).toBe(false)
  })
  it('takes an off-day approval or skip bound to the copy he saw', () => {
    expect(validBody('queue', 'off-tue-meme-1', offday())).toBe(true)
    expect(validBody('queue', 'off-tue-meme-1', offday({ approved: false }))).toBe(true)
    expect(validBody('queue', 'off-tue-meme-1', offday({ day: 'thu' }))).toBe(false)
    // Growth's mix runs every day (Krish, 2026-10-29: "Mix wins: every day"), so a Monday option is pressed too.
    expect(validBody('queue', 'off-mon-meme-1', offday({ pick: 'off-mon-meme-1', day: 'mon' }))).toBe(true)
    expect(validBody('queue', 'off-xyz-meme-1', offday({ pick: 'off-xyz-meme-1', day: 'xyz' }))).toBe(false)
    expect(validBody('queue', 'off-tue-meme-1', offday({ copy_sha256: 'short' }))).toBe(false)
    expect(validBody('queue', 'off-tue-meme-1', offday({ approved: 'yes' }))).toBe(false)
    expect(validBody('queue', 'off-tue-meme-1', { pick: 'off-tue-meme-1', queued: true })).toBe(false)
  })
  it('takes Approve scripts with the exact words, the Teleprompter names, and never a send it brings itself', () => {
    expect(validBody('picks', 'mon-scripts', approval())).toBe(true)
    expect(validBody('picks', 'mon-scripts', approval({ scripts: { long: scriptHash(LONG), short: scriptHash(SHORT) } }))).toBe(true)
    expect(validBody('picks', 'mon-scripts', { kind: 'approve_scripts', day: 'mon', piece_id: PIECE, approved: false })).toBe(true)
    expect(validBody('picks', 'mon-scripts', approval({ send: { status: 'sent' } }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ day: 'wed' }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ titles: { long: 'Only one title' } }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ texts: { long: LONG, short: SHORT, deep: 'x' } }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ folder_title: 'Two\nlines' }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ piece_id: 'not-a-piece' }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ folder_id: 'lowercase-not-an-id' }))).toBe(false)
    expect(validBody('picks', 'mon-scripts', approval({ kind: 'titles' }))).toBe(false)
  })
  it('takes his title picks, his publish approval and an asset reject only with its reason', () => {
    expect(validBody('picks', 'mon-titles', { kind: 'titles', day: 'mon', piece_id: PIECE, picks: { long_title: 'Who pays for AI pictures', short_thumbnail: 'WHO PAYS?' } })).toBe(true)
    expect(validBody('picks', 'mon-titles', { kind: 'titles', day: 'mon', picks: {} })).toBe(false)
    expect(validBody('picks', 'mon-titles', { kind: 'titles', day: 'mon', picks: { headline: 'x' } })).toBe(false)
    expect(validBody('picks', 'mon-publish', { kind: 'approve_publish', day: 'mon', piece_id: PIECE, approved: true, manifest_sha256: 'b'.repeat(64) })).toBe(true)
    expect(validBody('picks', 'mon-publish', { kind: 'approve_publish', day: 'mon', piece_id: PIECE, approved: true, manifest_sha256: 'nope' })).toBe(false)
    expect(validBody('picks', 'mon-reject-video-short', reject())).toBe(true)
    expect(validBody('picks', 'mon-reject-video-short', reject({ at_ms: 4200 }))).toBe(true)
    expect(validBody('picks', 'mon-reject-video-short', reject({ reason: '   ' }))).toBe(false)
    expect(validBody('picks', 'mon-reject-video-short', reject({ asset: 'video-long' }))).toBe(false)
    expect(validBody('picks', 'mon-reject-video-short', reject({ drive_id: 'short' }))).toBe(false)
    expect(validBody('picks', 'mon-reject-video-short', reject({ formats: ['Short Video'] }))).toBe(false)
  })
})

describe('only Krish presses', () => {
  it('refuses every new press from a session holding the operator key, a plain pick included, and leaves triage open', () => {
    const op = 'engine_operator'
    expect(hisOnlyRefusal('picks', { pick: 'mon-2', day: 'mon', story: 's', note: 'mine' }, op)).toBe('pick_note_is_his')
    expect(hisOnlyRefusal('queue', press('not_for_us'), op)).toBe('press_is_his')
    expect(hisOnlyRefusal('queue', press(null), op)).toBe('press_is_his')
    expect(hisOnlyRefusal('queue', offday(), op)).toBe('press_is_his')
    expect(hisOnlyRefusal('picks', approval(), op)).toBe('decision_is_his')
    expect(hisOnlyRefusal('picks', { kind: 'titles', day: 'mon', picks: { long_title: 'x' } }, op)).toBe('decision_is_his')
    expect(hisOnlyRefusal('picks', { kind: 'approve_publish', day: 'mon', piece_id: PIECE, approved: true }, op)).toBe('decision_is_his')
    expect(hisOnlyRefusal('picks', reject(), null)).toBe('decision_is_his')
    // A pick is his Approve (the ideas gate, Krish, 2026-11-11): a session proposes ideas and never picks one, relayed or not.
    expect(hisOnlyRefusal('picks', { pick: 'mon-2', day: 'mon', story: 's' }, op)).toBe('pick_is_his')
    expect(hisOnlyRefusal('queue', { pick: 'mon-1', queued: true }, op)).toBeNull()
    for (const body of [approval(), press('next_week', { target_week: '2026-11-16' }), offday(), reject()]) expect(hisOnlyRefusal('picks', body, 'Krish')).toBeNull()
  })
})

type Call = { name: string; args: Record<string, any> }
type DbOpts = { inboxError?: boolean; making?: unknown; stale?: number }
function fakeDb(opts: DbOpts = {}) {
  const calls: Call[] = [], inbox: Array<{ row: Record<string, any>; options: unknown }> = [], reads: Array<[string, unknown][]> = []
  const store = new Map<string, number>(), writers = new Map<string, string>(), pieces: Array<Record<string, any>> = []
  // The piece's row as the making route reads and writes it (content_ideas.meta.making, guarded on updated_at).
  let piece = { id: PIECE, meta: { making: opts.making === undefined ? checked() : opts.making }, updated_at: '2026-11-01T10:00:00.000Z' }
  let stale = opts.stale || 0
  const db = {
    rpc: async (name: string, args: Record<string, any>) => {
      calls.push({ name, args })
      const key = `${args.p_collection}/${args.p_id}`
      const current = store.get(key) || 0
      if (current !== args.p_revision) return { data: { ok: false, error: 'revision_conflict', revision: current }, error: null }
      store.set(key, current + 1); writers.set(key, args.p_actor)
      return { data: { ok: true, revision: current + 1, body: args.p_body }, error: null }
    },
    from: (table: string) => {
      const filters: [string, unknown][] = []
      const has = (k: string) => filters.find(f => f[0] === k)?.[1]
      let update: Record<string, any> | null = null
      const q: any = {
        upsert: async (row: Record<string, any>, options: unknown) => { expect(table).toBe('taste_rejection_inbox'); inbox.push({ row, options }); return { error: opts.inboxError ? { message: 'down' } : null } },
        update: (values: Record<string, any>) => { expect(table).toBe('content_ideas'); update = values; return q },
        select: () => {
          if (!update) return q
          // The guarded write: nothing lands when the row changed since it was read (another write, or a stale run).
          if (stale > 0) { stale--; piece = { ...piece, updated_at: `2026-11-01T11:0${stale}:00.000Z` }; return Promise.resolve({ data: [], error: null }) }
          if (has('updated_at') !== piece.updated_at) return Promise.resolve({ data: [], error: null })
          piece = { ...piece, meta: update.meta, updated_at: update.updated_at }; pieces.push(update)
          return Promise.resolve({ data: [{ id: PIECE }], error: null })
        },
        eq: (k: string, v: unknown) => { filters.push([k, v]); return q }, in: (k: string, v: unknown) => { filters.push([k, v]); return q }, order: () => q,
        maybeSingle: async () => {
          if (table === 'content_ideas') return { data: has('id') === PIECE && opts.making !== null ? piece : null, error: null }
          const by = writers.get(`${has('collection')}/${has('doc_id')}`)
          return { data: by ? { updated_by: by } : null, error: null }
        },
        range: async () => { reads.push(filters); return { data: [{ doc_id: 'mon-scripts', body: approval(), revision: 2, updated_at: '2026-11-01T12:30:01Z', updated_by: 'Krish' }], error: null } },
      }
      return q
    },
  }
  return { db, calls, inbox, reads, pieces }
}
function setup(send?: (input: SendApprovedInput) => Promise<SendResult>, opts: DbOpts = {}) {
  process.env.ACCESS_CODE = 'synthetic-board-test'
  process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'
  const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
  const fake = fakeDb(opts)
  const sent: SendApprovedInput[] = []
  // This board has no weekly ideas file. Keep the ownership check independent of GitHub.
  const ideas = vi.fn(async (_week: string) => null)
  const handler = createBoardHandler(async () => fake.db as never, {
    now: () => '2026-11-01T12:30:05.000Z',
    ideas,
    send: async input => { sent.push(input); return send ? send(input) : { status: 'no_key', error: 'TELEPROMPTER_API_KEY is not set' } },
  })
  const call = async (method: string, query: Record<string, string>, body?: unknown, who: 'krish' | 'operator' = 'krish') => {
    let status = 0; let out: any
    const res = { setHeader() {}, status(code: number) { status = code; return this }, json(value: unknown) { out = value } } as unknown as VercelResponse
    const headers = who === 'krish' ? { cookie, origin: 'https://content.krishraja.com' } : { authorization: 'Bearer synthetic-operator' }
    await handler({ method, headers, query: { week: '2026-11-09', ...query }, body } as unknown as VercelRequest, res)
    return { status, out }
  }
  const put = (collection: string, id: string, body: unknown, who: 'krish' | 'operator' = 'krish', revision = 0) => call('PUT', { collection, id }, { body, revision }, who)
  return { ...fake, sent, put, call, ideas }
}

const FOLDER = 'F'.repeat(8) + '-AAAA-4AAA-8AAA-' + 'A'.repeat(12)
const SCRIPT = 'B'.repeat(8) + '-BBBB-4BBB-8BBB-' + 'B'.repeat(12)
const sentOk = async (input: SendApprovedInput): Promise<SendResult> => ({ status: 'sent', folder_id: FOLDER,
  scripts: input.scripts.map(s => ({ cut: s.cut, script_id: SCRIPT, readback_ok: true })) })

describe('Approve scripts sends his exact words to Teleprompter from the server', () => {
  it('names the folder and scripts by the rule whatever the press carried (Ruling, Krish, 2026-11-17)', async () => {
    // The board's Approve sent the piece title alone ("Axiom rebuilt a ...", "<title>: long cut"); the server names them.
    const t = setup(sentOk)
    await t.put('picks', 'mon-scripts', approval({ folder_title: 'Who pays for AI pictures',
      titles: { long: 'Who pays for AI pictures: long cut', short: 'Who pays for AI pictures: short cut' } }))
    expect(t.sent).toHaveLength(1)
    expect(t.sent[0].folder_title).toBe('Mon 9 Nov follow.the.money - Who pays for AI pictures')
    expect(Object.fromEntries(t.sent[0].scripts.map(s => [s.cut, s.title]))).toEqual({
      long: 'Mon 9 Nov - 5-minute - Who pays for AI pictures', short: 'Mon 9 Nov - 90-second - Who pays for AI pictures' })
  })

  it('binds the hash of the words he saw, sends them with his document as the approval, and records the answer', async () => {
    const t = setup(sentOk)
    const { status, out } = await t.put('picks', 'mon-scripts', approval())
    expect(status).toBe(200)
    expect(t.calls).toHaveLength(2)
    const first = t.calls[0].args, second = t.calls[1].args
    expect(first.p_body.scripts).toEqual({ long: scriptHash(LONG), short: scriptHash(SHORT) })
    expect(first.p_actor).toBe('Krish')
    expect(t.sent).toHaveLength(1)
    const input = t.sent[0]
    expect(input.approval).toMatchObject({ id: 'mon-scripts', updated_by: 'Krish', body: { piece_id: PIECE, scripts: { long: scriptHash(LONG) } } })
    expect(input.folder_title).toBe('Mon 9 Nov follow.the.money - Who pays for AI pictures')
    const long = input.scripts.find(s => s.cut === 'long')!
    expect(long.text).toBe(spokenText(LONG)); expect(long.sha256).toBe(scriptHash(spokenText(LONG))); expect(long.source).toBe(LONG)
    expect(long.text).not.toContain('**')
    expect(second.p_revision).toBe(1)
    expect(second.p_body.send).toMatchObject({ status: 'sent', at: '2026-11-01T12:30:05.000Z', by: 'content-engine server', recorded: true })
    expect(second.p_body.scripts).toEqual(first.p_body.scripts)
    expect(out).toMatchObject({ ok: true, revision: 2, send: { status: 'sent', recorded: true } })
    expect(out.body.send.scripts).toHaveLength(2)
  })
  it('records a send that read back on the piece\'s making record, so no session sends it again', async () => {
    const t = setup(sentOk)
    await t.put('picks', 'mon-scripts', approval())
    expect(t.pieces).toHaveLength(1)
    const making = t.pieces[0].meta.making
    // What teleprompter_send.py pending reads: the folder, and each cut's script bound to the words the check passed.
    expect(making.teleprompter).toEqual({ folder_id: FOLDER, folder_name: 'Mon 9 Nov follow.the.money - Who pays for AI pictures', cuts: {
      long: { script_id: SCRIPT, title: 'Mon 9 Nov - 5-minute - Who pays for AI pictures', script_sha256: scriptHash(LONG), sent_at: '2026-11-01T12:30:05.000Z', by: 'content-engine server' },
      short: { script_id: SCRIPT, title: 'Mon 9 Nov - 90-second - Who pays for AI pictures', script_sha256: scriptHash(SHORT), sent_at: '2026-11-01T12:30:05.000Z', by: 'content-engine server' } } })
    expect(making.script_check.hashes).toEqual({ long: scriptHash(LONG), short: scriptHash(SHORT) })
    expect(making.started_at).toBe('2026-11-01T09:00:00.000Z')
    // Another write between the read and the write: read again once, and recorded on the fresh row.
    const once = setup(sentOk, { stale: 1 })
    expect((await once.put('picks', 'mon-scripts', approval())).out.send).toMatchObject({ status: 'sent', recorded: true })
    expect(once.pieces).toHaveLength(1)
    // Twice: the send stands, and the answer says it is not on the record, for a session to record it by hand.
    const twice = setup(sentOk, { stale: 2 })
    const answer = (await twice.put('picks', 'mon-scripts', approval())).out.send
    expect(answer).toMatchObject({ status: 'sent', recorded: false, record_error: 'the piece changed twice while the send was being recorded', folder_id: FOLDER })
    expect(twice.pieces).toHaveLength(0)
  })
  // Ruling (Krish, 2026-11-17), F49: his own press sends, his edits included; the checks run after and report to him.
  // Tue 17 Nov 16:20, piece b019dbf8: he edited both scripts and pressed "Approve both scripts, with my edits", and the
  // server held the send ("these words have not passed the scripts' check"). A session carrying his typed words is still
  // held until the checks pass (tests/control-plane/board-typed-approval.test.ts).
  it('sends his own press at once, his edits included, and names the checks still to run after it', async () => {
    const cases: Array<[string, unknown, Record<string, unknown>, RegExp]> = [
      ['no making record', null, {}, /making record could not be read/],
      ['the check never ran', { by: 'Claude Code' }, {}, /have not passed the script check yet/],
      ['the check failed', { ...checked(), script_check: { ...checked().script_check, passed: false } }, {}, /have not passed the script check yet/],
      ['his edit since the check', checked(), { texts: { long: `${LONG}\n\nOne more line he typed.`, short: SHORT } }, /5-minute script is not the same as the words that were checked/],
      ['no read-back', { ...checked(), script_check: { ...checked().script_check, read_back: {} } }, {}, /5-minute script has not been read by two new readers yet/],
      ['a read-back of older words', checked({ long: 'Older words.', short: SHORT }), {}, /5-minute script is not the same as the words/],
      ['readers who lost the thread', checked(undefined, { found: 'lost at line 3' }), {}, /has not been read by two new readers yet/],
      ['his sign-off not in his words', checked(undefined, { found: 'approved by Krish', krish_words: 'fine' }), {}, /has not been read by two new readers yet/],
      ['no tone floor', checked(undefined, undefined, null), {}, /5-minute script has not been compared yet with the script that sets the standard/],
      ['a failed tone floor', checked(undefined, undefined, { verdict: 'fail' }), {}, /has not been compared yet with the script that sets the standard/],
      ['a tone floor against another reference', checked(undefined, undefined, { reference_sha256: 'e'.repeat(64) }), {}, /has not been compared yet with the script that sets the standard/],
      ['his sign-off with no readers, not skipped by his word (F45)', checked(undefined, { found: 'approved by Krish', krish_words: 'Krish: send it', readers: [] }), {}, /has not been read by two new readers yet/],
    ]
    for (const [what, making, extra, said] of cases) {
      const t = setup(sentOk, { making })
      const { status, out } = await t.put('picks', 'mon-scripts', approval(extra))
      expect(status, what).toBe(200)
      expect(t.sent, what).toHaveLength(1)
      expect(t.sent[0].scripts.map((x: { source: string }) => x.source), what).toEqual(Object.values(approval(extra).texts))
      expect(out.send.status, what).toBe('sent')
      expect(out.send.checks, what).toMatch(said)
      expect(out.send.checks, what).toMatch(/^sent on his own press; still to run after it/)
      expect(out.send.checks, what).not.toMatch(/nothing was sent/)
      // The words sent are recorded on the making record, so no session sends them again (review of F49).
      if (making) expect(out.send, what).toMatchObject({ recorded: true })
      expect(t.calls[0].args.p_body.approved, what).toBe(true)
    }
    // A second send updates the folder already in his Teleprompter, never a second one.
    const again = setup(sentOk, { making: { ...checked(), teleprompter: { folder_id: 'F0LDER-1', cuts: { long: { script_id: 'L-1' }, short: { script_id: 'S-1' } } } } })
    await again.put('picks', 'mon-scripts', approval({ texts: { long: `${LONG}\n\nAnother line.`, short: SHORT } }))
    expect(again.sent[0]).toMatchObject({ folder_id: 'F0LDER-1' })
    expect(again.sent[0].scripts.map((x: { script_id?: string }) => x.script_id)).toEqual(['L-1', 'S-1'])
    // His press answers in plain words what it did, which the board says back to him (F49).
    const edited = await setup(sentOk, { making: checked() }).put('picks', 'mon-scripts', approval({ texts: { long: `${LONG}\n\nOne more line he typed.`, short: SHORT } }))
    expect(edited.out.line).toMatch(/^Approved and sent to your Teleprompter at \d\d:\d\d UTC\. The checks on your words run next and tell you what they find/)
    expect((await setup(async () => ({ status: 'no_key', error: 'TELEPROMPTER_API_KEY is not set, so nothing was sent: a session sends' })).put('picks', 'mon-scripts', approval())).out.line)
      .toBe('Approved, and your words are saved, but they are not in your Teleprompter yet: the program is not connected to it. This page shows what happens next.')
    // Words that passed every check send with nothing left to run.
    expect((await setup(sentOk, { making: checked() }).put('picks', 'mon-scripts', approval())).out.send).not.toHaveProperty('checks')
    // The spoken words the check passed, and his own sign-off in his words, both count.
    const spoken = setup(sentOk, { making: checked({ long: spokenText(LONG), short: SHORT }) })
    expect((await spoken.put('picks', 'mon-scripts', approval())).out.send.status).toBe('sent')
    const his = setup(sentOk, { making: checked(undefined, { found: 'approved by Krish', krish_words: 'Krish: these are fine as they are' }) })
    expect((await his.put('picks', 'mon-scripts', approval())).out.send.status).toBe('sent')
    const skipped = setup(sentOk, { making: checked(undefined, { found: 'approved by Krish', krish_words: 'Krish: skip the readers, send it', readers: [], readers_skipped: true }) })
    expect((await skipped.put('picks', 'mon-scripts', approval())).out.send.status).toBe('sent')
  })
  it('sends nothing for copy he does not record, and says so (Ruling, Krish, 2026-11-17: "only scripts i record go to teleprompter")', async () => {
    const t = setup(sentOk, { making: checked() })
    const { status, out } = await t.put('picks', 'mon-scripts', approval({ teleprompter: false }))
    expect(status).toBe(200)
    expect(t.sent).toHaveLength(0)
    expect(out.line).toBe('Approved. Your Teleprompter is only for scripts you record, so nothing was sent there.')
    expect(out).not.toHaveProperty('send')
  })
  it('records no_key so a session can finish the send, and an error without losing his approval', async () => {
    const t = setup()
    const { out } = await t.put('picks', 'mon-scripts', approval())
    expect(out).toMatchObject({ ok: true, send: { status: 'no_key' } })
    expect(out.send).not.toHaveProperty('recorded')
    expect(t.calls[1].args.p_body.send.status).toBe('no_key')
    expect(t.pieces).toHaveLength(0)
    const broken = setup(async () => { throw new Error('socket hang up') })
    const answer = await broken.put('picks', 'mon-scripts', approval())
    expect(answer.out).toMatchObject({ ok: true, send: { status: 'error', error: 'socket hang up' } })
    expect(broken.calls[0].args.p_body.approved).toBe(true)
  })
  it('refuses hashes that are not of the words, a session pressing for him, and sends nothing on a withdrawal', async () => {
    const t = setup()
    const wrong = await t.put('picks', 'mon-scripts', approval({ scripts: { long: 'a'.repeat(64), short: scriptHash(SHORT) } }))
    expect(wrong).toMatchObject({ status: 400, out: { error: 'approval_hash_mismatch' } })
    const session = await t.put('picks', 'mon-scripts', approval(), 'operator')
    expect(session).toMatchObject({ status: 403, out: { error: 'decision_is_his' } })
    expect(t.calls).toHaveLength(0); expect(t.sent).toHaveLength(0)
    const withdrawn = await t.put('picks', 'mon-scripts', { kind: 'approve_scripts', day: 'mon', piece_id: PIECE, approved: false })
    expect(withdrawn.status).toBe(200); expect(t.sent).toHaveLength(0); expect(t.calls).toHaveLength(1)
  })
  it('lists his approvals and titles as read-only views of picks', async () => {
    const t = setup()
    const listed = await t.call('GET', { collection: 'approvals' })
    expect(listed.status).toBe(200)
    expect(listed.out.documents[0]).toMatchObject({ id: 'mon-scripts', updated_by: 'Krish' })
    // His take-backs ride the same view, so teleprompter_send.py reads one as a withdrawal (17 Nov).
    expect(t.reads[0]).toEqual([['week', '2026-11-09'], ['collection', 'picks'], ['body->>kind', ['approve_scripts', 'take_back']]])
    await t.call('GET', { collection: 'titles' })
    expect(t.reads[1]).toContainEqual(['body->>kind', 'titles'])
    expect(await t.put('approvals', 'mon-scripts', approval())).toMatchObject({ status: 400, out: { error: 'read_only_view' } })
  })
})

describe('a document he saved stays his', () => {
  it('refuses any other writer his pick or his press, whatever its new body carries', async () => {
    const t = setup()
    const pick = { pick: 'mon-2', idea_id: IDEA, series: 'follow_the_money', story: 'The story.', day: 'mon', note: 'Lead with the deal.' }
    expect((await t.put('picks', 'mon', pick)).status).toBe(200)
    // A body without the note hisOnlyRefusal reads would otherwise erase his note, and readers skip what he did not write.
    expect(await t.put('picks', 'mon', { pick: 'mon-3', day: 'mon', story: 'Another.' }, 'operator', 1)).toMatchObject({ status: 403, out: { error: 'pick_is_his' } })
    expect((await t.put('queue', 'mon-2', press('not_for_us', { reason: 'Done to death this month.' }))).status).toBe(200)
    expect(await t.put('queue', 'mon-2', { pick: 'mon-2', queued: false }, 'operator', 1)).toMatchObject({ status: 403, out: { error: 'his_document' } })
    expect(t.calls).toHaveLength(2)
    // A pick is his Approve (the ideas gate): the engine can never write one, relayed or not. A plain queue mark nobody
    // else wrote stays open to the engine.
    expect(await t.put('picks', 'wed', { pick: 'wed-1', day: 'wed', story: 'Relayed.' }, 'operator')).toMatchObject({ status: 403, out: { error: 'pick_is_his' } })
    expect((await t.put('queue', 'wed-1', { pick: 'wed-1', queued: true }, 'operator')).status).toBe(200)
    expect(t.ideas.mock.calls).toEqual([['2026-11-09']])
    expect((await t.put('picks', 'wed', { pick: 'wed-3', day: 'wed', story: 'His.' }, 'krish')).status).toBe(200)
    expect(t.ideas.mock.calls).toEqual([['2026-11-09'], ['2026-11-09']])
  })
})

describe('a rejected asset files his reason in the rejection inbox', () => {
  it('files a rejected asset with where and when he said it, its piece, formats and Drive id, never a master', async () => {
    const t = setup()
    const { status, out } = await t.put('picks', 'mon-reject-video-short', reject())
    expect(status).toBe(200); expect(out).toMatchObject({ ok: true, inbox: 'filed' })
    expect(t.inbox).toHaveLength(1)
    const { row, options } = t.inbox[0]
    expect(options).toEqual({ onConflict: 'emitter_id,client_report_id', ignoreDuplicates: true })
    expect(row).toMatchObject({
      kind: 'rejected', said: 'The captions drift off his words at the start.', said_where: 'publish board, 2026-11-09 mon',
      said_at: '2026-11-01T12:30:05.000Z', piece: PIECE, formats: ['short_video'], master_drive_id: 'a'.repeat(33), at_ms: null, whole_cut: true,
      repository: 'krishanraja/content-engine', surface: 'publish_board', emitter_id: 'content-engine/publish-board',
    })
    expect(row.client_report_id).toMatch(/^board-[a-f0-9]{40}$/)
    expect(row.note).toBe('Asset rejected on the Publish step: 90-second video')
    expect(row.meta).toMatchObject({ asset: 'video-short' }); expect(row.meta).not.toHaveProperty('rule_kind')
    expect(Object.keys(row)).not.toContain('screenshot')
    const moment = setup()
    await moment.put('picks', 'mon-reject-video-short', reject({ at_ms: 4200 }))
    expect(moment.inbox[0].row).toMatchObject({ at_ms: 4200, whole_cut: false })
    const words = setup()
    const { drive_id: _drive, ...cover } = reject({ asset: 'img-cover', label: 'Substack cover', formats: ['cover'] })
    await words.put('picks', 'mon-reject-img-cover', cover)
    expect(words.inbox[0].row).toMatchObject({ master_drive_id: null, at_ms: null, whole_cut: false, formats: ['cover'] })
    // The same words saved again file under the same id, so the inbox keeps one.
    await t.put('picks', 'mon-reject-video-short', reject({ at: '2026-11-09T07:41:00Z' }), 'krish', 1)
    expect(t.inbox[1].row.client_report_id).toBe(t.inbox[0].row.client_report_id)
  })
  it('files nothing for a rejected idea: a subject is never a craft rule, and the cue run reads it from the board', async () => {
    const t = setup()
    const { status, out } = await t.put('queue', 'mon-2', press('not_for_us', { reason: 'Done to death this month.' }))
    expect(status).toBe(200); expect(out).not.toHaveProperty('inbox')
    expect(t.calls[0].args.p_body).toMatchObject({ use: 'not_for_us', reason: 'Done to death this month.', idea_id: IDEA })
    await t.put('queue', 'mon-2', press('wider_piece_context', { note: 'pricing' }), 'krish', 1)
    expect(t.inbox).toHaveLength(0)
    // His reason is required on the press itself.
    expect(await t.put('queue', 'mon-3', { ...press('not_for_us'), pick: 'mon-3' })).toMatchObject({ status: 400, out: { error: 'invalid_document_write' } })
  })
  it('keeps his press when the inbox cannot take it, and says so', async () => {
    const t = setup(undefined, { inboxError: true })
    const { status, out } = await t.put('picks', 'mon-reject-video-short', reject())
    expect(status).toBe(200); expect(out).toMatchObject({ ok: true, revision: 1, inbox: 'failed' })
  })
})

describe('his "Signed." on a narrative lock, one press on the board, on any day the piece is placed', () => {
  // Tue 17 Nov: the data-centres piece he moved there with place_piece (13 Nov); a piece on an off day is still a piece.
  const TUE = 'b019dbf8-8051-4cab-9b5e-2ad77b3f5118'
  const filled = (day: string, over: Record<string, unknown> = {}) => {
    const p = signPress('2026-11-16', TUE, { day: day as never, path: `docs/plans/2026-11-16-week/narrative-lock-${day}.md`, sha256: 'a'.repeat(64), revision: 0 })
    // As the board fills it in: his words at words.path and the press time at each stamp.
    return { ...(p.body as Record<string, unknown>), words: 'Signed.', at: '2026-11-14T08:05:00.000Z', said_at: '2026-11-14T08:05:00.000Z', ...over }
  }
  it('saves his typed approval of the lock as his, on Tuesday as on Monday', async () => {
    for (const day of ['tue', 'mon']) {
      const t = setup()
      const { status, out } = await t.put('picks', `${day}-lock-words-${TUE.slice(0, 8)}`, filled(day))
      expect(status, `${day}: ${JSON.stringify(out)}`).toBe(200)
      expect(t.calls[0].args).toMatchObject({ p_collection: 'picks', p_id: `${day}-lock-words-${TUE.slice(0, 8)}`, p_actor: 'Krish', p_body: { kind: 'sign_lock', words: 'Signed.', piece_id: TUE } })
    }
  })
  it('refuses a lock filed under another day, a day with no pieces (Sunday), and a no', async () => {
    // The bare day-wide name is refused for a new approval (17 Nov: one piece's approval overwrote another's there).
    expect((await setup().put('picks', 'tue-lock-words', filled('tue'))).status).toBe(400)
    expect((await setup().put('picks', 'tue-lock-words', filled('tue', { lock_path: 'docs/plans/2026-11-16-week/narrative-lock-fri.md' }))).status).toBe(400)
    expect((await setup().put('picks', 'sun-lock-words', filled('sun'))).status).toBe(400)
    expect((await setup().put('picks', 'tue-lock-words', filled('tue', { approved: false }))).status).toBe(400)
  })
})

describe('the Teleprompter naming rule (config/teleprompter.json folder_name, script_title)', () => {
  it('names by date, series and subject, for series days, a series piece on an off day and an off-day post', async () => {
    const { teleprompterNames } = await import('../../apps/control-plane/api/_teleprompter.js')
    const cfg = JSON.parse((await import('node:fs')).readFileSync('config/teleprompter.json', 'utf8'))
    expect(teleprompterNames({ date: '2026-10-12', day: 'mon', subject: 'Who gets paid for AI songs', cuts: ['long', 'short'] }))
      .toEqual({ folder: cfg.folder_examples[0], titles: { long: cfg.title_examples[0], short: 'Mon 12 Oct - 90-second - Who gets paid for AI songs' } })
    expect(teleprompterNames({ date: '2026-11-17', day: 'tue', lane_slot: 'mind_the_gap', subject: 'Where does AI live', cuts: ['short'] })!.folder)
      .toBe('Tue 17 Nov mind.the.gap - Where does AI live')
    expect(teleprompterNames({ date: '2026-11-19', day: 'thu', lane_slot: null, subject: 'One boring job', cuts: ['short'] }))
      .toEqual({ folder: 'Thu 19 Nov off.day - One boring job', titles: { short: 'Thu 19 Nov - 90-second - One boring job' } })
    // A subject already named by the rule is never named twice.
    expect(teleprompterNames({ date: '2026-11-20', day: 'fri', subject: 'Fri 20 Nov mind.the.gap - The Auditor', cuts: ['long'] })!.folder)
      .toBe('Fri 20 Nov mind.the.gap - The Auditor')
    expect(teleprompterNames({ date: 'not a date', day: 'fri', subject: 'x', cuts: [] })).toBeNull()
  })
})

describe('the naming rule keeps a script title\'s subject', () => {
  it('strips a whole script title, cut name and all, to its subject', async () => {
    const { teleprompterNames } = await import('../../apps/control-plane/api/_teleprompter.js')
    expect(teleprompterNames({ date: '2026-11-05', day: 'thu', lane_slot: 'under_the_hood', subject: 'Thu 5 Nov - 90-second - One boring job', cuts: ['short'] }))
      .toEqual({ folder: 'Thu 5 Nov under.the.hood - One boring job', titles: { short: 'Thu 5 Nov - 90-second - One boring job' } })
  })
})
