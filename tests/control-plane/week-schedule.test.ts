import { afterEach, describe, expect, it } from 'vitest'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { withApprovals } from './_approvals'
import { buildView, viewProblems, type ViewInputs } from '../../apps/control-plane/api/board/_view'
import { modelProblems } from '../../apps/control-plane/api/board/_weekModel'
import { parseDraft, type Draft } from '../../apps/control-plane/api/board/_manifest'
import { parseEdition } from '../../apps/control-plane/api/board/_edition'
import { SCHEDULE_CONFIG, linkField, scheduleChannels, srcOf, type ScheduleConfig } from '../../apps/control-plane/api/board/_growthPlacement'
import { checkScheduleBind, editionGate, localTime, noteLine, scheduleBody, schedulePayloadSha256, weekSchedule, type ScheduleInputs } from '../../apps/control-plane/api/board/_weekSchedule'
import { hisOnlyRefusal, validBody } from '../../apps/control-plane/api/board/_contracts'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { SCHEMA_PATH, validate } from '../../scripts/check-view-contract'

// The week's schedule (contract 1.40.0, _weekSchedule.ts; the Buffer plan Krish approved on 8 Dec 2026, plays B1 to B3):
// one card a week lists every made, approved post line for Growth's kept and trial channels and the Saturday Note, and
// one press, Schedule the week, binds the payload_sha256 of the set. It is off until he rules, so most tests here give
// the engine a switched-on copy of config/week-schedule.json. The files, captions and question are synthetic; the two
// piece ids are ones the board fixtures already use, never a person and nothing secret.

type Body = Record<string, any>
const WEEK = '2026-12-14'
const SAT_BEFORE = '2026-12-12'
const SAT = '2026-12-19'
const MON = '8287846b-6618-4a19-9fb8-23ad4eca2718'
const WED = '36886e0b-4b32-473b-be72-b0aef31fccef'
const ON = { ...SCHEDULE_CONFIG, enabled: true } as ScheduleConfig
const SCHEMA = JSON.parse(readFileSync(SCHEMA_PATH, 'utf8')) as Body

const spec = (pieceId: string, words: string, qa = 'passed') => ({ piece_id: pieceId, qa: { state: qa, checked_at: '2026-12-07T07:00:00Z' },
  // Checked before the repeat gate's start (8 Dec 2026), so the synthetic draft needs no gate receipt.
  assets: [{ name: 'short_video', drive_id: 'a'.repeat(25), sha256: '1'.repeat(64) }, { name: 'vertical_cover', drive_id: 'b'.repeat(25), sha256: '2'.repeat(64) }],
  channels: {
    instagram: { words, alt_text: null, assets: ['short_video'], cover: { asset: 'vertical_cover', sha256: '2'.repeat(64), cover_offset_ms: 4000 } },
    youtube: { words, title: 'A synthetic title', alt_text: null, assets: ['short_video'], cover: { asset: 'vertical_cover', sha256: '2'.repeat(64), cover_offset_ms: 4000 } },
    'substack-notes': { words, alt_text: ['A synthetic cover.'], assets: ['vertical_cover'] },
    tiktok: { words, alt_text: null, assets: ['short_video'], cover: { asset: 'vertical_cover', sha256: '2'.repeat(64), cover_offset_ms: 4000 } },
  } })
/** A draft's exact bytes, as scripts/post-pack/piece_manifest.py draft writes them. */
function draftOf(pieceId: string, words = 'Synthetic caption.', qa = 'passed'): Draft {
  const code = 'import json,sys; sys.path.insert(0, "scripts/post-pack"); import piece_manifest as pm; sys.stdout.buffer.write(pm.encode(pm.draft(json.loads(sys.argv[1]))))'
  return parseDraft(execFileSync('python3', ['-c', code, JSON.stringify(spec(pieceId, words, qa))]), pieceId)!
}
const SRC = 'piece-8287846b-6618-4a1-81854e21'
const EDITION = { edition_date: SAT, sha256: 'c'.repeat(64), question: 'Who gets paid when AI helps make the work?' }
const sent = (at: string | null = '2026-12-12T13:00:05Z') => ({ [SAT_BEFORE]: at })

function inputs(over: Partial<ScheduleInputs> = {}): ScheduleInputs {
  const mon = draftOf(MON), wed = draftOf(WED)
  return {
    week: WEEK, today: '2026-12-14',
    days: [
      { day: 'mon', date: '2026-12-14', piece_id: MON, manifest: { sha256: mon.sha256, state: 'approved' } },
      { day: 'wed', date: '2026-12-16', piece_id: WED, manifest: { sha256: wed.sha256, state: 'approved' } },
      { day: 'fri', date: '2026-12-18', piece_id: null, manifest: null },
    ],
    drafts: { [MON]: mon, [WED]: wed }, pieces: [], edition: EDITION, editionSent: sent(), lastSent: null, picks: [], ...over,
  }
}
const his = (body: Body, revision = 2) => ({ doc_id: 'week-schedule', updated_by: 'Krish', revision, body: { kind: 'schedule_week', week: WEEK, at: '2026-12-14T09:00:00Z', ...body } })

describe('the switch', () => {
  it('is off by default: no card, and the view leaves week_schedule out', () => {
    expect(SCHEDULE_CONFIG.enabled).toBe(false)
    expect(weekSchedule(inputs())).toBeNull()
  })
})

describe('the lines: every made, approved post on the kept channels, and the Saturday Note', () => {
  const s = weekSchedule(inputs(), ON)!

  it('lists each approved manifest\'s posts on the kept channels only, in time order, with the Note last', () => {
    expect(s.channels).toEqual(['instagram', 'youtube', 'substack-notes'])
    expect(s.lines.map(l => l.key)).toEqual([
      'mon-instagram-8287846b', 'mon-substack-notes-8287846b', 'mon-youtube-8287846b',
      'wed-instagram-36886e0b', 'wed-substack-notes-36886e0b', 'wed-youtube-36886e0b', 'note-1219'])
    // TikTok is in the manifest and never in the set: it is not a kept channel.
    expect(s.lines.some(l => l.channel === 'tiktok')).toBe(false)
  })

  it('carries the channel, the New York time with its offset, the caption sha, the files and the link field', () => {
    const ig = s.lines.find(l => l.key === 'mon-instagram-8287846b')!
    expect(ig).toMatchObject({ kind: 'post', channel: 'instagram', channel_name: 'Instagram', day: 'mon', date: '2026-12-14',
      due_at: '2026-12-14T12:30:00-05:00', item: `piece:${MON}`, piece_id: MON, caption_sha256: createHash('sha256').update('Synthetic caption.').digest('hex'),
      title_sha256: null, holds_until: null, cover: { asset: 'vertical_cover', sha256: '2'.repeat(64), cover_offset_ms: 4000 } })
    expect(ig.assets).toEqual([{ name: 'short_video', url: `https://drive.google.com/uc?export=download&id=${'a'.repeat(25)}`, sha256: '1'.repeat(64) }])
    // Instagram's caption cannot carry a clickable link: its field is the profile, with no url in the post.
    expect(ig.link).toEqual({ field: 'profile_or_keyword', url: null, src: SRC, utm_content: `piece-${MON}-instagram` })
    const yt = s.lines.find(l => l.key === 'mon-youtube-8287846b')!
    expect(yt.title_sha256).toBe(createHash('sha256').update('A synthetic title').digest('hex'))
    expect(yt.link).toEqual({ field: 'description', src: SRC, utm_content: `piece-${MON}-youtube`,
      url: `https://makeyourmindup.ai/go/subscribe?from=yt&src=${SRC}&utm_content=piece-${MON}-youtube` })
    expect(s.lines.find(l => l.key === 'mon-substack-notes-8287846b')!.link!.field).toBe('linkAttachment')
    // A caption never carries the link: no line carries its post's words at all.
    expect(s.lines.filter(l => l.kind === 'post').every(l => l.text === undefined)).toBe(true)
  })

  it('builds the Saturday Note from the format 2 question, at 09:30 New York, held until Brain Food has sent', () => {
    const note = s.lines.find(l => l.kind === 'note')!
    expect(note).toMatchObject({ key: 'note-1219', channel: 'substack-notes', day: 'sat', date: SAT, due_at: '2026-12-19T09:30:00-05:00',
      item: `edition:${SAT}`, source_sha256: EDITION.sha256, text: "This week's question: Who gets paid when AI helps make the work?", holds_until: 'edition_sent', assets: [] })
    expect(note.caption_sha256).toBe(createHash('sha256').update(note.text!).digest('hex'))
    expect(note.link).toEqual({ field: 'linkAttachment', src: 'note-1219', utm_content: 'note-1219-substack-notes', title: "This week's question",
      description: 'Three stories, one question. Brain Food, free every Saturday.',
      url: 'https://makeyourmindup.ai/go/subscribe?from=sn&src=note-1219&utm_content=note-1219-substack-notes' })
    expect(s.note_gate).toEqual({ edition_date: SAT, state: 'unknown', sent_at: null })
    expect(s.says).toContain('Saturday\'s Substack Note is waiting, because the Brain Food email has not been sent yet.')
    // No question (a format 1 draft, or none filed) means no Note; neither does a set without Notes.
    expect(noteLine({ edition: { ...EDITION, question: null } }, s.channels, ON)).toBeNull()
    expect(noteLine({ edition: EDITION }, ['instagram', 'youtube'], ON)).toBeNull()
  })

  it('reads the question from the format 2 package word for word', () => {
    const pkg = JSON.parse(readFileSync('tests/fixtures/edition/week-2026-11-09/edition.json', 'utf8'))
    const thread = pkg.sections.find((x: Body) => x.kind === 'thread')
    const draft = parseEdition(Buffer.from(JSON.stringify({ ...pkg, checks: { voice: 'pass', kill_list: 'pass', sources: 'pass', words: 900 } })), pkg.edition_date)
    expect(draft?.question).toBe(thread.question)
  })

  it('takes only the manifest his Approve for publish binds: a waiting or changed manifest has no lines', () => {
    const waiting = inputs()
    waiting.days[0] = { ...waiting.days[0], manifest: { ...waiting.days[0].manifest!, state: 'waiting' } }
    expect(weekSchedule(waiting, ON)!.lines.some(l => l.day === 'mon')).toBe(false)
    const other = inputs()
    other.days[1] = { ...other.days[1], manifest: { sha256: 'd'.repeat(64), state: 'approved' } }
    expect(weekSchedule(other, ON)!.lines.some(l => l.day === 'wed')).toBe(false)
  })

  it('takes no line from an approved manifest whose QA has not passed, and counts none in the supply', () => {
    // Growth holds every post until QA has passed, even after his Approve (_manifest.ts dayManifest).
    for (const qa of ['failed', 'held']) {
      const held = inputs()
      const d = draftOf(MON, 'Synthetic caption.', qa)
      expect(d.qa).toBe(qa)
      held.drafts[MON] = d
      held.days[0] = { ...held.days[0], manifest: { sha256: d.sha256, state: 'approved' } }
      held.days = held.days.filter(x => x.day !== 'wed')
      const s = weekSchedule(held, ON)!
      expect(s.lines.filter(l => l.kind === 'post')).toEqual([])
      expect(s.supply.map(x => [x.channel, x.count])).toEqual([['instagram', 0], ['youtube', 0], ['substack-notes', 0]])
    }
  })

  it('takes a piece\'s own slot, and the offset in force on the day (summer time too)', () => {
    const own = weekSchedule(inputs({ pieces: [{ id: MON, meta: { offday: { slot: '17:30' } } }] }), ON)!
    expect(own.lines.find(l => l.key === 'mon-youtube-8287846b')!.due_at).toBe('2026-12-14T17:30:00-05:00')
    expect(localTime('2027-06-14', '12:30', 'America/New_York')).toBe('2027-06-14T12:30:00-04:00')
    expect(localTime('2027-03-14', '09:30', 'America/New_York')).toBe('2027-03-14T09:30:00-04:00')
    expect(localTime('2026-11-01', '12:30', 'America/New_York')).toBe('2026-11-01T12:30:00-05:00')
  })

  it('carries a trial channel only for weeks that start on or before its last day', () => {
    const trial = { ...ON, trial_channels: { facebook: '2026-12-27' } } as ScheduleConfig
    expect(scheduleChannels(WEEK, trial)).toEqual(['instagram', 'youtube', 'substack-notes', 'facebook'])
    expect(scheduleChannels('2026-12-28', trial)).toEqual(['instagram', 'youtube', 'substack-notes'])
    expect(linkField('facebook', 'x-1', 'x-1-facebook', trial)).toEqual({ field: 'firstComment', url: 'https://makeyourmindup.ai/go/subscribe?from=fb&src=x-1&utm_content=x-1-facebook' })
    // A key over 32 characters, or a utm_content outside the pattern, gets no link rather than a broken one.
    expect(linkField('youtube', 'x'.repeat(33), 'ok', ON)).toBeNull()
    expect(linkField('youtube', 'ok', 'Bad Key!', ON)).toBeNull()
    expect(linkField('tiktok', 'ok', 'ok', ON)).toEqual({ field: 'profile', url: null })
    // Growth's file has no from for X, Threads or LinkedIn: no counted link.
    for (const c of ['x', 'threads', 'linkedin']) expect(linkField(c, 'ok', 'ok', ON)).toBeNull()
  })
})

describe('the post key', () => {
  it("is Growth's src_of, so both repositories count one post under one name", () => {
    // The values growth-makeyourmindup engine/route.py src_of returns for the same keys (read at 3e130619).
    expect(srcOf(`piece:${MON}`)).toBe(SRC)
    expect(srcOf('Engine:2026-11-09:Gitbroke')).toBe('engine-2026-11-09-gitbroke')
    expect(srcOf('note-1219')).toBe('note-1219')
    expect(srcOf('__X y__')).toBe('x-y')
  })
})

describe('the digest', () => {
  const base = weekSchedule(inputs(), ON)!

  it('is the sha256 of the whole set, the same every time it is built', () => {
    expect(base.payload_sha256).toMatch(/^[a-f0-9]{64}$/)
    expect(base.payload_sha256).toBe(schedulePayloadSha256(WEEK, base.lines))
    expect(weekSchedule(inputs(), ON)!.payload_sha256).toBe(base.payload_sha256)
  })

  it('changes when a caption, a time, a file or the question changes', () => {
    const edited = inputs()
    const d = draftOf(MON, 'An edited caption.')
    edited.drafts[MON] = d
    edited.days[0] = { ...edited.days[0], manifest: { sha256: d.sha256, state: 'approved' } }
    const moved = inputs({ pieces: [{ id: WED, meta: { offday: { slot: '20:30' } } }] })
    const asked = inputs({ edition: { ...EDITION, question: 'Who decides what the count pays for?' } })
    const shas = [edited, moved, asked].map(i => weekSchedule(i, ON)!.payload_sha256)
    for (const sha of shas) expect(sha).not.toBe(base.payload_sha256)
    expect(new Set(shas).size).toBe(3)
    // Changing one line's file alone changes it too.
    const lines = base.lines.map((l, n) => (n === 0 ? { ...l, assets: [{ ...l.assets[0], sha256: '9'.repeat(64) }] } : l))
    expect(schedulePayloadSha256(WEEK, lines)).not.toBe(base.payload_sha256)
  })

  it('does not change with the clock or his press: only the set does', () => {
    expect(weekSchedule(inputs({ today: '2026-12-17' }), ON)!.payload_sha256).toBe(base.payload_sha256)
    expect(weekSchedule(inputs({ picks: [his({ approved: true, payload_sha256: base.payload_sha256 })] }), ON)!.payload_sha256).toBe(base.payload_sha256)
  })
})

describe('the edition-sent gate', () => {
  it('holds the week, with no press, until Brain Food sent the Saturday before; unknown holds too', () => {
    for (const editionSent of [null, {}, sent(null)]) {
      const s = weekSchedule(inputs({ editionSent }), ON)!
      expect([s.state, s.press, s.others, s.line]).toEqual(['held', null, [], 'Waiting: this Saturday\'s Brain Food email has not been sent, so no post can promise it yet.'])
    }
    expect(editionGate(SAT_BEFORE, null).state).toBe('unknown')
    expect(editionGate(SAT_BEFORE, sent(null)).state).toBe('not_sent')
    expect(editionGate(SAT_BEFORE, sent()).state).toBe('sent')
    expect(weekSchedule(inputs(), ON)!.gate).toEqual({ edition_date: SAT_BEFORE, state: 'sent', sent_at: '2026-12-12T13:00:05Z' })
  })

  it('refuses a press while it holds, while the switch is off, and when the set changed under his page', () => {
    const open = weekSchedule(inputs(), ON)!
    const body = { kind: 'schedule_week', week: WEEK, approved: true, payload_sha256: open.payload_sha256 }
    expect(() => checkScheduleBind(body, open)).not.toThrow()
    expect(() => checkScheduleBind({ ...body, payload_sha256: 'e'.repeat(64) }, open)).toThrow(expect.objectContaining({ status: 409, message: 'schedule_changed' }))
    expect(() => checkScheduleBind(body, weekSchedule(inputs({ editionSent: null }), ON))).toThrow(expect.objectContaining({ status: 409, message: 'schedule_held' }))
    expect(() => checkScheduleBind(body, null)).toThrow(expect.objectContaining({ status: 409, message: 'schedule_off' }))
    expect(() => checkScheduleBind({ ...body, week: '2026-12-21' }, open)).toThrow(expect.objectContaining({ status: 409, message: 'schedule_not_found' }))
    // Not this week is not the bind's.
    expect(() => checkScheduleBind({ kind: 'schedule_week', week: WEEK, approved: false, reason: 'wrong_time' }, null)).not.toThrow()
  })
})

describe('the supply count and his one press', () => {
  it('counts the approved posts per kept channel and says plainly when one is short', () => {
    const one = inputs()
    one.days = one.days.filter(d => d.day !== 'wed')
    const s = weekSchedule(one, ON)!
    expect(s.supply).toEqual([
      { channel: 'instagram', channel_name: 'Instagram', count: 1, floor: 2, short: true },
      { channel: 'youtube', channel_name: 'YouTube', count: 1, floor: 2, short: true },
      { channel: 'substack-notes', channel_name: 'Substack Notes', count: 1, floor: 2, short: true }])
    expect(s.says.slice(0, 3)).toEqual(['Only 1 approved post for Instagram this week.', 'Only 1 approved post for YouTube this week.', 'Only 1 approved post for Substack Notes this week.'])
    // Nothing is invented to fill it: the lines are only what was approved (the Note is not a post and is not counted).
    expect(s.lines.filter(l => l.kind === 'post')).toHaveLength(3)
    expect(weekSchedule(inputs(), ON)!.supply.every(x => x.count === 2 && !x.short)).toBe(true)
  })

  it('offers Schedule the week bound to the payload, and Not this week with its reason chips', () => {
    const s = weekSchedule(inputs(), ON)!
    expect(s.state).toBe('waiting')
    expect(s.title).toBe('Schedule this week: 7 posts on Instagram, YouTube and Substack Notes, Mon 14 Dec to Sun 20 Dec.')
    expect(s.press).toMatchObject({ kind: 'press', label: 'Schedule the week', collection: 'picks', id: 'week-schedule', revision: 0, stamp: ['at'],
      body: { kind: 'schedule_week', week: WEEK, approved: true, payload_sha256: s.payload_sha256, lines: 7 } })
    expect(s.others[0]).toMatchObject({ label: 'Not this week', body: { kind: 'schedule_week', week: WEEK, approved: false },
      choose: { path: 'reason', multi: false, required: true, options: [{ value: 'wrong_post', label: 'wrong post' }, { value: 'wrong_time', label: 'wrong time' }, { value: 'hold_channel', label: 'leave one place out' }] } })
    // The press bodies are the ones the board route accepts.
    expect(validBody('picks', 'week-schedule', { ...s.press!.body, at: '2026-12-14T09:00:00Z' })).toBe(true)
    expect(validBody('picks', 'week-schedule', { ...s.others[0].body, reason: 'wrong_time', at: '2026-12-14T09:00:00Z' })).toBe(true)
    expect(validBody('picks', 'week-schedule', { ...s.others[0].body, reason: ['hold_channel'] })).toBe(true)
  })

  it('stands signed when his press binds exactly this set, and asks again when the set changed', () => {
    const s = weekSchedule(inputs(), ON)!
    const signed = weekSchedule(inputs({ picks: [his({ approved: true, payload_sha256: s.payload_sha256 })] }), ON)!
    expect([signed.state, signed.press, signed.approved_at, signed.approved_sha256]).toEqual(['signed', null, '2026-12-14T09:00:00Z', s.payload_sha256])
    const changed = weekSchedule(inputs({ picks: [his({ approved: true, payload_sha256: 'e'.repeat(64) })] }), ON)!
    expect([changed.state, changed.press!.label, changed.press!.revision, changed.approved_at]).toEqual(['changed', 'Schedule the week again', 2, null])
    // A press that is not his, or is for another week, never counts.
    expect(weekSchedule(inputs({ picks: [{ ...his({ approved: true, payload_sha256: s.payload_sha256 }), updated_by: 'engine_operator' }] }), ON)!.state).toBe('waiting')
    expect(weekSchedule(inputs({ picks: [his({ approved: true, payload_sha256: s.payload_sha256, week: '2026-12-07' })] }), ON)!.state).toBe('waiting')
    const declined = weekSchedule(inputs({ picks: [his({ approved: false, reason: 'wrong_time' })] }), ON)!
    expect([declined.state, declined.line]).toEqual(['declined', 'Not this week: wrong time. Nothing on this page will be posted.'])
  })

  it('says from Wednesday what the silence costs, and never sends on its own', () => {
    // This Saturday's edition has sent in these readings, so the Note's hold line is not among them.
    const both = { ...sent(), [SAT]: '2026-12-19T13:00:05Z' }
    expect(weekSchedule(inputs({ today: '2026-12-15', editionSent: both }), ON)!.says).toEqual([])
    const wed = weekSchedule(inputs({ today: '2026-12-16', editionSent: both, lastSent: { instagram: '2026-11-21', youtube: '2026-11-23' } }), ON)!
    expect(wed.says).toEqual(['7 posts are waiting. Nothing has posted on Instagram and YouTube for 23 days.'])
    expect(wed.press).not.toBeNull()
    expect(weekSchedule(inputs({ today: '2026-12-16', editionSent: both }), ON)!.says).toEqual(['7 posts are waiting.'])
  })

  it('says one post in the singular, never names a channel that posted today, and counts one day as a day', () => {
    // One approved manifest on one kept channel: one post, and no Note (this set carries no question).
    const one = inputs({ today: '2026-12-16', edition: null, editionSent: sent() })
    one.days = one.days.filter(d => d.day === 'mon')
    one.drafts[MON] = { ...one.drafts[MON], posts: { instagram: one.drafts[MON].posts!.instagram } }
    expect(weekSchedule(one, ON)!.lines).toHaveLength(1)
    expect(weekSchedule(one, ON)!.says.at(-1)).toBe('1 post is waiting.')
    expect(weekSchedule({ ...one, lastSent: { instagram: '2026-12-16' } }, ON)!.says.at(-1)).toBe('1 post is waiting.')
    expect(weekSchedule({ ...one, lastSent: { instagram: '2026-12-15' } }, ON)!.says.at(-1)).toBe('1 post is waiting. Nothing has posted on Instagram for 1 day.')
    // A channel that posted today is left out; the others are still named, with the shortest of their gaps.
    const both = { ...sent(), [SAT]: '2026-12-19T13:00:05Z' }
    const today = weekSchedule(inputs({ today: '2026-12-16', editionSent: both, lastSent: { instagram: '2026-12-16', youtube: '2026-12-10', 'substack-notes': '2026-12-12' } }), ON)!
    expect(today.says).toEqual(['7 posts are waiting. Nothing has posted on YouTube and Substack Notes for 4 days.'])
  })

  it('keeps the press his: the shape is checked, and no other writer may save it', () => {
    const ok = { kind: 'schedule_week', week: WEEK, approved: true, payload_sha256: 'a'.repeat(64) }
    expect(scheduleBody('week-schedule', ok)).toBe(true)
    expect(scheduleBody('week-schedule', { ...ok, week: '2026-12-15' })).toBe(false)
    expect(scheduleBody('week-schedule', { ...ok, payload_sha256: 'short' })).toBe(false)
    expect(scheduleBody('week-schedule', { ...ok, send: true })).toBe(false)
    expect(scheduleBody('week-schedule', { kind: 'schedule_week', week: WEEK, approved: false, reason: 'because' })).toBe(false)
    expect(scheduleBody('other-doc', ok)).toBe(false)
    expect(validBody('picks', 'other-doc', ok)).toBe(false)
    expect(hisOnlyRefusal('picks', ok, 'engine_operator')).toBe('decision_is_his')
    expect(hisOnlyRefusal('picks', ok, 'Krish')).toBeNull()
  })
})

describe('the view', () => {
  const view = (cfg: ScheduleConfig | undefined, over: Partial<ViewInputs> = {}) =>
    buildView(withApprovals({ week: WEEK, now: new Date('2026-12-14T09:00:00Z'), pieces: [], picks: [], queue: [], history: [], runs: {}, north_star: null, ideas: null, locks: {},
      schedule_config: cfg, edition_sent: sent(), ...over }))

  it('leaves week_schedule out while the switch is off, and carries it, within the contract, once on', () => {
    const off = view(undefined)
    expect(off.contract_version).toBe('1.41.0')
    expect(off.model!.week_schedule).toBeUndefined()
    const on = view(ON)
    expect(on.model!.week_schedule).toMatchObject({ version: 1, week: WEEK, state: 'empty', gate: { state: 'sent' }, lines: [] })
    const schema = JSON.parse(readFileSync(SCHEMA_PATH, 'utf8'))
    expect(schema['x-contract-version']).toBe('1.41.0')
    expect(schema.properties.model.properties.week_schedule['x-since']).toBe('1.40.0')
    expect(validate(SCHEMA, JSON.parse(JSON.stringify({ ok: true, ...on })), SCHEMA, '$', { open: true })).toEqual([])
    expect(viewProblems(on)).toEqual([])
    expect(modelProblems(on.model!, on.days)).toEqual([])
  })

  it('carries a full card within the contract', () => {
    // The pure card dropped into a view, so the schema sees every field of a waiting card with its lines and presses.
    const v = view(undefined)
    v.model!.week_schedule = weekSchedule(inputs(), ON)!
    expect(validate(SCHEMA, JSON.parse(JSON.stringify({ ok: true, ...v })), SCHEMA, '$', { open: true })).toEqual([])
    v.model!.week_schedule = weekSchedule(inputs({ picks: [his({ approved: true, payload_sha256: v.model!.week_schedule.payload_sha256 })] }), ON)!
    expect(validate(SCHEMA, JSON.parse(JSON.stringify({ ok: true, ...v })), SCHEMA, '$', { open: true })).toEqual([])
  })
})

describe('the press route', () => {
  const previous = { ...process.env }
  afterEach(() => { if (previous.ACCESS_CODE === undefined) delete process.env.ACCESS_CODE; else process.env.ACCESS_CODE = previous.ACCESS_CODE })

  async function put(body: Body) {
    process.env.ACCESS_CODE = 'synthetic-board-test'
    let saved = false
    const store = { from: () => { throw new Error('the view is not read while the switch is off') }, rpc: async () => { saved = true; return { error: null, data: { ok: true, revision: 1 } } } }
    const handler = createBoardHandler(async () => store as never)
    const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
    let status = 0; let out: Body = {}
    const res = { setHeader() {}, status(code: number) { status = code; return this }, json(v: Body) { out = v } } as unknown as VercelResponse
    await handler({ method: 'PUT', headers: { cookie, origin: 'https://controlcenter.krishraja.com' }, query: { week: WEEK, collection: 'picks', id: 'week-schedule' }, body: { body, revision: 0 } } as unknown as VercelRequest, res)
    return { status, out, saved }
  }

  it('PUT /api/board/<Monday>/picks/week-schedule answers 409 schedule_off while the switch is off, and saves nothing', async () => {
    const r = await put({ kind: 'schedule_week', week: WEEK, approved: true, payload_sha256: 'a'.repeat(64), at: '2026-12-14T09:00:00Z' })
    expect([r.status, r.out, r.saved]).toEqual([409, { ok: false, error: 'schedule_off' }, false])
  })

  it('takes no Not this week either while the switch is off: the card is not on the board', async () => {
    const r = await put({ kind: 'schedule_week', week: WEEK, approved: false, reason: 'wrong_time', at: '2026-12-14T09:00:00Z' })
    expect([r.status, r.out, r.saved]).toEqual([409, { ok: false, error: 'schedule_off' }, false])
  })

  it('refuses a malformed press before anything else', async () => {
    const r = await put({ kind: 'schedule_week', week: WEEK, approved: true, payload_sha256: 'nope' })
    expect([r.status, r.out.error, r.saved]).toEqual([400, 'invalid_document_write', false])
  })
})
