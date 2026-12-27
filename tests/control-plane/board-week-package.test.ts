import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import vercel from '../../apps/control-plane/vercel.json'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { validBody } from '../../apps/control-plane/api/board/_contracts.js'
import { filesSide, filesYes, finalYesFrom } from '../../apps/control-plane/api/board/_offdayFinal.js'
import { parseDraft } from '../../apps/control-plane/api/board/_manifest.js'
import { growthItems } from '../../apps/control-plane/api/board/_offdayItems.js'
import { offdaySides } from '../../apps/control-plane/api/board/_offdaySides.js'
import { offdayPieceId } from '../../apps/control-plane/api/board/_offdayPiece.js'
import { offdayOptions, type ExtrasInputs } from '../../apps/control-plane/api/board/_viewExtras.js'
import { buildView, type ViewInputs } from '../../apps/control-plane/api/board/_view.js'
import { WEEK_PACKAGE_CONFIG, carouselId, carries, conceptId, packageOn } from '../../apps/control-plane/api/board/_weekPackage.js'

// GET /api/board/<Monday>/week-package (_weekPackage.ts; docs/GROWTH-HANDOFF.md, "The weekly package"), through the
// board's own route and an in-memory stand-in for its database. Every idea, id, address and hash here is made up.
// tests/fixtures/growth-week-package.json is this route's answer for the week below; tests/growth_week_package_test.py
// gives that same file to the growth repository's own checker and planner.

type Body = Record<string, any>
const WEEK = '2026-11-09'
const HIS_WORDS = 'Krish, 2026-11-01: made-up words for a test'
const ON = { ...WEEK_PACKAGE_CONFIG, enabled: true, ruling: HIS_WORDS, offday_final_yes: { enabled: true, ruling: HIS_WORDS } }
const OFF = { ...ON, enabled: false, ruling: null, offday_final_yes: { enabled: false, ruling: null } }
const sha = (v: unknown) => createHash('sha256').update(typeof v === 'string' ? v : Buffer.from(v as Buffer)).digest('hex')
const FIXTURE = join(process.cwd(), 'tests/fixtures/growth-week-package.json')

/** Rows held in memory, with the few filters the board's reads use. */
function memory(t: Record<string, Body[]>, files: Map<string, Buffer>, broken = new Set<string>()) {
  const col = (r: Body, c: string) => { const v = c.split(/->>?/).reduce<any>((x, k) => x?.[k], r); return c.includes('->>') && v != null ? String(v) : v }
  const like = (v: unknown, p: string) => new RegExp(`^${p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/%/g, '.*')}$`).test(String(v))
  const from = (name: string) => {
    let rows = [...(t[name] || [])]
    const q: Body = {}
    const keep = (f: (r: Body) => boolean) => { rows = rows.filter(f); return q }
    const answer = () => (broken.has(name) ? { data: null, error: { message: 'made-up outage' } } : { data: rows, error: null })
    Object.assign(q, { select: () => q, limit: () => q, is: () => q, not: () => q,
      order: (c: string, o?: Body) => { rows.sort((a, b) => String(col(a, c)).localeCompare(String(col(b, c))) * (o?.ascending === false ? -1 : 1)); return q },
      eq: (c: string, v: unknown) => keep(r => col(r, c) === undefined || col(r, c) === v), in: (c: string, v: unknown[]) => keep(r => v.includes(col(r, c))),
      gte: (c: string, v: string) => keep(r => r[c] != null && r[c] >= v), lte: (c: string, v: string) => keep(r => r[c] != null && r[c] <= v),
      gt: (c: string, v: string) => keep(r => r[c] != null && r[c] > v), lt: (c: string, v: string) => keep(r => r[c] != null && r[c] < v), neq: (c: string, v: unknown) => keep(r => r[c] !== v),
      like: (c: string, p: string) => keep(r => like(r[c], p)),
      or: (s: string) => keep(r => s.split(',').some(x => { const [c, op, v] = x.split('.'); return op === 'eq' ? r[c] === v : like(r[c], v) })),
      maybeSingle: async () => { const a = answer(); return { data: a.data ? a.data[0] ?? null : null, error: a.error } },
      then: (ok: any, no: any) => Promise.resolve(answer()).then(ok, no) })
    return q
  }
  return { from, storage: { from: () => ({ download: async (key: string) => (files.has(key) && !broken.has('storage') ? { data: new Blob([new Uint8Array(files.get(key)!)]), error: null } : { data: null, error: { message: 'missing' } }) }) },
    rpc: async (fn: string, p: Body) => {
      if (broken.has(fn)) return { data: null, error: { message: 'made-up outage' } }
      if (fn === 'board_approvals_now') return { data: t.approvals, error: null }
      t.saved.push(p)
      return { data: { ok: true, revision: 9 }, error: null }
    } }
}

interface Post { day?: string; option?: Body; claim?: string; assets?: Body[]; channels?: Body; yes?: Body | null; qa?: string; receipt?: Body | null; filed?: Body; choice?: unknown; done?: boolean; at?: string }

/** One approved off-day post in every record the board keeps of it. */
function add(w: ReturnType<typeof world>, id: string, p: Post = {}) {
  const day = p.day ?? 'tue', doc = `off-${day}-${id}`, url = `https://example.com/${id}`
  const option: Body = { id, kind: 'meme', format: 'Meme, 4:5', copy: `Made-up copy ${id}.`, hook: `Hook ${id}`, source: { label: `Made up, ${id}`, url }, ...p.option }
  const s = offdaySides(option), at = p.at ?? '2026-11-05T10:00:00Z'
  const piece = offdayPieceId(WEEK, doc, option), folder = `${WEEK} Tue off.day - ${id}`
  const press: Body = { pick: doc, use: 'offday', day, week: WEEK, option_id: id, copy_sha256: s.copy_sha256, idea: { verdict: 'approve', words: null, sha256: s.idea_sha256, at, shown: s.shown_idea } }
  ;(w.ideas.offdays[day] ??= []).push(structuredClone(option))
  w.t.board_documents.push({ week: WEEK, collection: 'queue', doc_id: doc, updated_by: 'Krish', revision: 2, body: press })
  w.t.approvals.push({ idea_id: doc, day, date: WEEK, via: 'offday', doc: `queue/${doc}`, option_ref: doc, revision: 2, decided_at: at, option_sha256: s.idea_sha256, words: null, source: 'publish_board' })
  w.t.offday_items.push({ item: `engine:${WEEK}:${id}`, source: 'engine', origin_week: WEEK, option_id: id, option: structuredClone(option), state: 'approved', week: WEEK, day, date: WEEK, doc: `queue/${doc}`,
    piece_id: null, drive_folder: null, posts: [], version: 1 })
  w.t.content_ideas.push({ id: piece, idea: id, body: '', state: 'seeded', buried_at: null, scheduled_for: null, meta: { offday_link: { week: WEEK, day, item: doc }, making: { post_folder: { folder } } } })
  const file = (name: string, value: unknown, ready = '2026-11-06T07:30:00Z') => {
    const bytes = Buffer.isBuffer(value) ? value : Buffer.from(JSON.stringify(value)), key = `files/${sha(bytes)}.json`
    w.files.set(key, bytes)
    w.t.content_library_files.push({ library: 'makeyourmindup', state: 'ready', path: `3 Posts/${folder}/0 Publish/${name}`, object_key: key, sha256: sha(bytes), ready_at: ready })
    return bytes
  }
  const post = { doc, piece, press, option, file, draft: null as ReturnType<typeof parseDraft>, item: w.t.offday_items.at(-1)! }
  if (p.done === false) return post
  const claim = p.claim ?? `The made-up claim of ${id}`
  const assets = p.assets ?? [{ name: 'meme', drive_id: `MadeUpDriveFile-${id.replace('.', '_')}`, sha256: sha(id), order: 1 }]
  const words = `${claim}. More words.`
  const channels = p.channels ?? { instagram: { words, alt_text: null, assets: ['meme'] }, x: { words, alt_text: null, assets: ['meme'] } }
  const titled = Object.values(channels as Body).some(e => 'title' in e)
  const draft = { schema: `content-engine-piece-manifest/${titled ? '1.1' : '1'}`, piece_id: piece, qa: { state: p.qa ?? 'passed', checked_at: '2026-11-06T07:00:00Z' }, assets, channels }
  const bytes = file('manifest.draft.json', draft)
  post.draft = parseDraft(bytes, piece)
  // The receipt as scripts/post-pack/piece_manifest.py offday leaves it: bound to the post, his approval and the draft.
  const offday = { week: WEEK, item: doc, option_id: id, idea_sha256: s.idea_sha256, recorded_at: '2026-11-06T07:20:00Z', draft_sha256: sha(bytes), ...p.filed }
  if (p.receipt !== null) file('captions.json', { piece_id: piece, claim, offday, channels: Object.fromEntries(Object.entries(channels as Body).map(([c, e]) => [c, { words_sha256: sha(e.words), ...(e.title ? { title_sha256: sha(e.title) } : {}) }])), ...p.receipt })
  if (p.choice !== undefined) file('choice.json', p.choice)
  if (p.yes !== null) press.mock = { ...filesSide(post.draft!), at: '2026-11-06T09:00:00Z', ...p.yes }
  return post
}
const world = () => ({ ideas: { offdays: {} as Record<string, Body[]> } as Body, files: new Map<string, Buffer>(), broken: new Set<string>(),
  t: { board_documents: [], board_history: [], approvals: [], offday_items: [], content_ideas: [], content_library_files: [], saved: [] } as Record<string, Body[]> })

const undo = (day: string, at: string) => ({ week: WEEK, collection: 'picks', doc_id: `yes-${day}-board`, updated_by: 'Krish', revision: 1, body: { kind: 'yes', day, via: 'board', approved: false, at } })

const KEYS = ['ACCESS_CODE', 'ENGINE_OPERATOR_TOKEN', 'GROWTH_WRITEBACK_TOKEN'] as const
const HIS = { cookie: `cc_access=${sha('synthetic-board-test')}`, origin: 'https://controlcenter.krishraja.com' }
const before = Object.fromEntries(KEYS.map(k => [k, process.env[k]]))
beforeEach(() => { process.env.GROWTH_WRITEBACK_TOKEN = 'synthetic-growth'; process.env.ENGINE_OPERATOR_TOKEN = 'synthetic-operator'; process.env.ACCESS_CODE = 'synthetic-board-test' })
afterEach(() => { vi.useRealTimers(); for (const k of KEYS) if (before[k] === undefined) delete process.env[k]; else process.env[k] = before[k] })

/** A day answer saved by his press: the document holds the newest, the history every one. */
function daily(w: ReturnType<typeof world>, row: Body) {
  w.t.board_documents = w.t.board_documents.filter(d => d.doc_id !== row.doc_id)
  w.t.board_documents.push(row)
  w.t.board_history.push(row)
}

async function call(w: ReturnType<typeof world>, o: { ideas?: boolean; auth?: string; as?: Body; method?: string; week?: string; config?: Body; query?: Body; body?: unknown } = {}) {
  let status = 0, out: any
  const headers: Body = {}
  const handler = createBoardHandler(async () => memory(w.t, w.files, w.broken) as never, { ...(o.ideas === false ? {} : { ideas: async () => w.ideas }), weekPackage: (o.config ?? ON) as never })
  const res = { setHeader(k: string, v: string) { headers[k] = v }, status(c: number) { status = c; return this }, json(v: unknown) { out = v; return this } } as unknown as VercelResponse
  await handler({ method: o.method ?? 'GET', headers: o.as ?? { authorization: o.auth ?? 'Bearer synthetic-growth' }, query: { week: o.week ?? WEEK, op: 'week-package', ...o.query }, body: o.body } as unknown as VercelRequest, res)
  return { status, out, headers, left: headers['X-Week-Package-Left-Out'] ? JSON.parse(headers['X-Week-Package-Left-Out']) : null }
}

const video = (id: string, offset: number | null, more: Body[] = []) => ({
  assets: [{ name: 'snackable_video', drive_id: `MadeUpDriveFile-${id}`, sha256: sha(id), order: 1 }, { name: 'vertical_cover', drive_id: `MadeUpCoverFile-${id}`, sha256: sha(`${id}cover`), order: 2 }, ...more],
  channels: { instagram: { words: `The made-up claim of ${id}. More.`, alt_text: null, assets: ['snackable_video'], cover: { asset: 'vertical_cover', sha256: sha(`${id}cover`), cover_offset_ms: offset } } } })
const news = (id: string, date: string | null = '2026-11-04'): Body => ({ kind: 'good_news', format: 'Good-news carousel', stories: [{ headline: 'h', date, source: { url: `https://example.com/${id}` } }, { headline: 'other', date: '2020-01-01', source: { url: 'https://example.com/other' } }] })
const CHOICE = { checked_against: 'The made-up bar.', alternatives: [{ what: 'One', why_not: 'Slower' }, { what: 'Two', why_not: 'Longer' }], why_this_one: 'It lands first.' }

/** The week in the fixture: a finished meme, a finished video, finished good news, and two ideas not finished yet. */
function fullWeek() {
  const w = world()
  add(w, 'lamp', { choice: CHOICE })
  add(w, 'kettle', { day: 'thu', ...video('kettle', 41500), option: { kind: 'voiceover', format: 'Voiceover short', subject: 'practical_move' }, at: '2026-11-05T11:00:00Z' })
  add(w, 'orchard', { day: 'sat', option: news('orchard'), claim: 'The orchard picked 15% more', at: '2026-11-05T12:00:00Z' })
  add(w, 'later-meme', { done: false, at: '2026-11-05T13:00:00Z' })
  add(w, 'later-news', { day: 'sat', option: news('later-news', '2026-11-08'), done: false, at: '2026-11-05T14:00:00Z' })
  return w
}

describe('GET /api/board/<Monday>/week-package', () => {
  it('has its address, and answers each refusal with its own status', async () => {
    expect(vercel.rewrites).toContainEqual({ source: '/api/board/:week/week-package', destination: '/api/board?week=:week&op=week-package' })
    const w = fullWeek()
    expect((await call(w, { auth: '' })).status).toBe(401)
    expect((await call(w, { auth: 'Bearer wrong' })).status).toBe(401)
    expect(await call(w, { method: 'POST' })).toMatchObject({ status: 405, out: { error: 'method_not_allowed' } })
    expect(await call(w, { week: '2026-11-10' })).toMatchObject({ status: 400, out: { error: 'invalid_week' } })
    expect(await call(world())).toMatchObject({ status: 404, out: { ok: false, error: 'week_package_not_found' } })
    const r = await call(w)
    expect(r.status).toBe(200)
    expect(r.headers['Cache-Control']).toBe('private, no-store')
  })

  it('is on by his own words, and off reads nothing', async () => {
    // Krish, 27 Dec 2026, asked in one question about both switches: "yes, turn on both".
    expect(WEEK_PACKAGE_CONFIG).toMatchObject({ enabled: true, ruling: 'Krish, 2026-12-27: yes, turn on both' })
    expect(packageOn(WEEK_PACKAGE_CONFIG)).toBe(true)
    const w = fullWeek()
    for (const t of Object.keys(w.t)) w.broken.add(t)
    for (const config of [OFF, { ...ON, ruling: null }, { ...ON, ruling: 'yes' }, { ...ON, ruling: 'Krish, 2026-11-01: ' }, { ...ON, ruling: 'Krish, 2026-13-01: yes' }]) {
      expect(packageOn(config)).toBe(false)
      expect(await call(w, { config })).toMatchObject({ status: 404, out: { ok: false, error: 'week_package_off' } })
    }
    // His exact word can be one short one.
    expect(packageOn({ ...ON, ruling: 'Krish, 2026-11-01: yes' })).toBe(true)
    expect(finalYesFrom({ offday_final_yes: { enabled: true, ruling: 'Krish, 2026-11-01: ok' } })).toBe('2026-11-01')
  })

  it('answers the whole week in growth\'s shape, and this is the file growth\'s own code is tested on', async () => {
    const r = await call(fullWeek())
    if (!existsSync(FIXTURE) || process.env.UPDATE_FIXTURE) writeFileSync(FIXTURE, `${JSON.stringify(r.out, null, 1)}\n`)
    expect(r.out).toEqual(JSON.parse(readFileSync(FIXTURE, 'utf8')))
    expect(r.out.ideas.map((i: Body) => [i.idea_id, i.lane, i.claim, i.source_date])).toEqual([['lamp', 'meme', null, undefined], ['kettle', 'level_up', null, undefined],
      ['orchard', 'positive_news', null, '2026-11-04'], ['later-meme', 'meme', null, undefined], ['later-news', 'positive_news', null, '2026-11-08']])
    expect(Object.keys(r.out.mocks)).toEqual(['meme-lamp', 'level-up-kettle', 'positive-news-orchard'])
    expect(r.out.mock_covers).toEqual({ [sha('kettle')]: 41500 })
    expect(r.out.mock_choices).toEqual({ 'meme-lamp': CHOICE })
    expect(r.left).toEqual({ not_finished: 2 })
    // The header is counts by reason only.
    expect(JSON.stringify(r.left)).not.toMatch(/MadeUp|lamp|example/)
  })

  it('names the same ideas on Sunday and on Monday: finishing, approving or taking back files moves only the mocks', async () => {
    const sunday = world(), monday = world()
    for (const [w, done] of [[sunday, false], [monday, true]] as const) { add(w, 'one', { done }); add(w, 'two', { done, at: '2026-11-05T09:00:00Z' }) }
    add(monday, 'three', { done: false, at: '2026-11-08T20:00:00Z' })
    const a = (await call(sunday)).out, b = (await call(monday)).out
    expect(a.mocks).toEqual({})
    expect(a).not.toHaveProperty('mock_files')
    expect(b.ideas.slice(0, 2)).toEqual(a.ideas)
    expect(b.ideas.map((i: Body) => i.idea_id)).toEqual(['two', 'one', 'three'])
    expect(Object.keys(b.mocks)).toEqual(['meme-two', 'meme-one'])
  })

  it('names each approved option on the pieces route as the package does, only while the package is on', async () => {
    const pieces = (w: ReturnType<typeof world>, config: Body = ON) => call(w, { config, query: { op: 'pieces' } })
    const w = fullWeek(), off = await pieces(w, OFF)
    expect(off.status).toBe(200)
    expect(JSON.stringify(off.out)).not.toMatch(/concept/)
    const on = await pieces(w)
    const names = Object.fromEntries(on.out.offdays.map((o: Body) => [o.option_id, o.concept_id]))
    expect(names).toEqual({ lamp: 'meme-lamp', kettle: 'level-up-kettle', orchard: 'positive-news-orchard', 'later-meme': 'meme-later-meme', 'later-news': 'positive-news-later-news' })
    // Every finished post in the package is one of those names, and the rest of the answer is the one given while off.
    for (const id of Object.keys((await call(w)).out.mocks)) expect(Object.values(names)).toContain(id)
    const { concepts_read, ...rest } = on.out
    expect(concepts_read).toBe(true)
    expect({ ...rest, offdays: rest.offdays.map(({ concept_id: _, files: _f, words: _w, ...o }: Body) => o) }).toEqual(off.out)
    // An option that changed after his approval has no name, and neither has any option when the names could not be read.
    w.ideas.offdays.tue[0].copy = 'Other words he never saw.'
    expect((await pieces(w)).out.offdays.find((o: Body) => o.option_id === 'lamp')).not.toHaveProperty('concept_id')
    const torn = fullWeek()
    torn.broken.add('content_library_files')
    const unread = (await pieces(torn)).out
    expect(unread.concepts_read).toBe(false)
    expect(JSON.stringify(unread.offdays)).not.toMatch(/concept_id/)
  })

  it('says on the pieces route which files and words his yes covers now, and stops saying it when the yes goes', async () => {
    const row = async (w: ReturnType<typeof world>, config: Body = ON) => (await call(w, { config, query: { op: 'pieces' } })).out.offdays.find((o: Body) => o.option_id === 'lamp')
    const w = fullWeek(), pack = (await call(w)).out, said = await row(w)
    expect(said.files).toEqual(pack.mocks['meme-lamp'].mock_sha256)
    expect(said.words).toEqual(Object.fromEntries(Object.entries(pack.mock_captions['meme-lamp']).map(([c, v]) => [c, { words_sha256: sha((v as Body).words) }])))
    const none = { concept_id: 'meme-lamp', files: null, words: null }
    // Never pressed, answered no, a newer draft, and the press switched off.
    const never = world(); add(never, 'lamp', { yes: null })
    expect(await row(never)).toMatchObject(none)
    const no = world(); add(no, 'lamp', { yes: { verdict: 'reject' } })
    expect(await row(no)).toMatchObject(none)
    const newer = world(), post = add(newer, 'lamp')
    post.file('manifest.draft.json', { ...JSON.parse(Buffer.from([...newer.files.values()][0]).toString()), note: 'made again' }, '2026-11-07T08:00:00Z')
    expect(await row(newer)).toMatchObject(none)
    expect(await row(fullWeek(), { ...ON, offday_final_yes: { enabled: false, ruling: null } })).toMatchObject(none)
    // An Undo of the day takes back the idea too, so the option itself is gone or has no files.
    const undone = fullWeek()
    daily(undone, undo('tue', '2026-11-07T10:00:00Z'))
    expect((await row(undone))?.files ?? null).toBeNull()
  })

  it('sends each caption and title without the blanks at its ends, and the fingerprint of that same text', async () => {
    const w = world(), clip = video('clip', 100)
    Object.assign(clip.channels, { youtube: { ...clip.channels.instagram, words: '\n The made-up claim of clip.\n\nSecond line. \u0085\n', title: ' A made-up title \n' } })
    add(w, 'clip', { ...clip, option: { kind: 'voiceover', format: 'Voiceover short', subject: 'practical_move' } })
    const r = await call(w), row = (await call(w, { query: { op: 'pieces' } })).out.offdays[0]
    const sent = r.out.mock_captions['level-up-clip'].youtube
    expect(sent).toEqual({ words: 'The made-up claim of clip.\n\nSecond line.', title: 'A made-up title' })
    expect(row.words.youtube).toEqual({ words_sha256: sha(sent.words), title_sha256: sha(sent.title) })
  })

  it('says the one day he approved each post for, and leaves out a day growth plans nothing on', async () => {
    const w = fullWeek()
    add(w, 'past', { day: 'thu', option: { kind: 'carousel', set: 'piece', repurposes: 'https://makeyourmindup.ai/p/a-made-up-piece' }, at: '2026-11-05T15:00:00Z' })
    add(w, 'rest', { day: 'sun', at: '2026-11-05T16:00:00Z' })
    const r = await call(w)
    expect(Object.fromEntries(r.out.ideas.map((i: Body) => [i.idea_id, i.day]))).toEqual({ lamp: 'tue', kettle: 'thu', orchard: 'sat', 'later-meme': 'tue', 'later-news': 'sat' })
    const [name, mock] = Object.entries(r.out.mocks as Record<string, Body>).find(([k]) => k.startsWith('carousel-'))!
    expect([name.length, mock.day]).toEqual([29, 'thu'])
    expect(r.out.mocks['meme-lamp']).not.toHaveProperty('day')
    expect(r.left.day_not_planned).toBe(1)
  })

  it('says 503 when any record cannot be read, never a package with something missing', async () => {
    for (const t of ['board_documents', 'offday_items', 'content_ideas', 'content_library_files', 'storage', 'board_approvals_now', 'board_history']) {
      const w = fullWeek()
      w.broken.add(t)
      const r = await call(w)
      expect([t, r.status, r.out.ok]).toEqual([t, 503, false])
    }
    const w = fullWeek()
    w.ideas = null as never
    expect(await call(w)).toMatchObject({ status: 503, out: { error: 'ideas_unavailable' } })
    // A filed draft that is not JSON is a broken record, never a post that is not finished.
    const torn = fullWeek()
    add(torn, 'torn', { done: false }).file('manifest.draft.json', Buffer.from('{"schema": '))
    expect(await call(torn)).toMatchObject({ status: 503, out: { ok: false } })
  })

  it('never reads main\'s older plan when the week\'s own branch is there and its file did not load', async () => {
    const SHA = 'a'.repeat(40), w = world()
    add(w, 'lamp', { done: false })
    const ask = async (token: string, branch: number, file: number | 'fails') => {
      vi.stubEnv('OFFDAY_REVISE_DISPATCH_TOKEN', token)
      vi.stubEnv('PLACE_TAKES_DISPATCH_TOKEN', '')
      vi.stubGlobal('fetch', async (url: unknown) => {
        const u = String(url)
        if (u.startsWith('https://api.github.com/')) return new Response(JSON.stringify({ object: { sha: u.endsWith('/main') ? 'b'.repeat(40) : SHA } }), { status: u.endsWith('/main') ? 200 : branch })
        if (u.includes(SHA) || u.includes('/offday-revise/')) { if (file === 'fails') throw new Error('made-up outage'); return new Response(JSON.stringify(w.ideas), { status: file }) }
        return new Response(JSON.stringify(w.ideas))
      })
      try { const r = await call(w, { ideas: false }); return [r.status, r.out.error ?? null] } finally { vi.unstubAllGlobals(); vi.unstubAllEnvs() }
    }
    const read = [200, null], unread = [503, 'ideas_unavailable']
    expect(await ask('made-up', 200, 200)).toEqual(read)
    for (const file of [404, 500, 'fails'] as const) expect(await ask('made-up', 200, file)).toEqual(unread)
    // GitHub says the week has no branch: main is the newest plan. It does not say: nobody knows.
    expect(await ask('made-up', 404, 500)).toEqual(read)
    expect(await ask('made-up', 500, 200)).toEqual(unread)
    // With no token the branch is asked for by its name.
    expect(await ask('', 500, 404)).toEqual(read)
    for (const file of [500, 'fails'] as const) expect(await ask('', 500, file)).toEqual(unread)
  })

  it('refuses a package over growth\'s 1 MB rather than cutting it', async () => {
    const w = world()
    for (let n = 0; n < 45; n++) {
      const claim = `Claim ${n}`, words = `${claim}. ${'word '.repeat(990)}`
      add(w, `p${n}`, { claim, channels: Object.fromEntries(['instagram', 'x', 'threads', 'facebook', 'tiktok'].map(c => [c, { words, alt_text: null, assets: ['meme'] }])) })
    }
    expect(await call(w)).toMatchObject({ status: 500, out: { error: 'week_package_too_large' } })
  })
})

describe('what Krish approved, and nothing else', () => {
  /** The reasons and the mocks after one change to a week of one finished post. */
  async function after(p: Post, change: (w: ReturnType<typeof world>, post: ReturnType<typeof add>) => void = () => {}) {
    const w = world(), post = add(w, 'lamp', p)
    change(w, post)
    const r = await call(w)
    return { status: r.status, left: r.left, mocks: Object.keys(r.out.mocks ?? {}).length, ideas: (r.out.ideas ?? []).length, choices: r.out.mock_choices }
  }
  const files = (code: string) => ({ status: 200, left: { [code]: 1 }, mocks: 0, ideas: 1 })
  const idea = (code: string) => ({ status: 404, left: { [code]: 1 }, mocks: 0, ideas: 0 })

  it('an approval he took back does not count, and one he gave again afterwards does', async () => {
    expect(await after({}, w => { w.t.board_documents.push(undo('tue', '2026-11-06T10:00:00Z')) })).toMatchObject(files('files_not_approved'))
    expect(await after({}, w => { w.t.board_documents.push(undo('tue', '2026-11-06T09:00:00Z')) })).toMatchObject(files('files_not_approved'))
    expect(await after({}, w => { w.t.board_documents.push(undo('tue', '2026-11-06T08:00:00Z')) })).toMatchObject({ mocks: 1 })
    expect(await after({ yes: { verdict: null } })).toMatchObject(files('files_not_approved'))
    // A later yes for the day writes over the Undo in the board's documents, and does not bring the files' approval back.
    for (const doc_id of ['yes-tue-board', 'tue-publish']) {
      const again = undo('tue', '2026-11-06T11:00:00Z')
      again.doc_id = doc_id
      again.body = { ...again.body, approved: true, ...(doc_id === 'tue-publish' ? { kind: 'approve_publish' } : {}) }
      const later = (w: ReturnType<typeof world>) => { daily(w, undo('tue', '2026-11-06T10:00:00Z')); daily(w, again) }
      expect(await after({}, later)).toMatchObject(files('files_not_approved'))
      expect(await after({ yes: { at: '2026-11-06T10:30:00Z' } }, later)).toMatchObject({ mocks: 1 })
    }
    // His approval of the idea itself taken back: nothing of the post goes.
    expect(await after({}, w => { w.t.approvals = [] })).toMatchObject({ status: 404, ideas: 0 })
  })

  it('an approval of the idea, or of an older sketch, never covers files made later', async () => {
    expect(await after({ yes: null })).toMatchObject(files('files_not_approved'))
    expect(await after({ yes: { shown: undefined } })).toMatchObject(files('files_not_approved'))
  })

  it('a mock whose recorded answer is not approve is left out', async () => {
    for (const verdict of ['improve', 'reject']) expect(await after({ yes: { verdict, words: 'Made-up words.' } })).toMatchObject(files('files_answer_not_approve'))
  })

  it('a newer draft than the one he approved is left out', async () => {
    expect(await after({}, (w, post) => {
      post.file('manifest.draft.json', { schema: 'content-engine-piece-manifest/1', piece_id: post.piece, qa: { state: 'passed', checked_at: '2026-11-07T07:00:00Z' },
        assets: [{ name: 'meme', drive_id: 'MadeUpDriveFile-new', sha256: sha('new'), order: 1 }], channels: { x: { words: 'The made-up claim of lamp.', alt_text: null, assets: ['meme'] } } }, '2026-11-07T07:30:00Z')
    })).toMatchObject(files('files_changed_since_approved'))
  })

  it('a press made before the last check, or files whose check has not passed, is left out', async () => {
    expect(await after({ yes: { at: '2026-11-06T06:00:00Z' } })).toMatchObject(files('files_changed_since_approved'))
    expect(await after({ qa: 'held' })).toMatchObject(files('checks_not_passed'))
  })

  it('its copy, hook, pitch, cards, kind, source and dates are the ones he approved, or the post is left out whole', async () => {
    const story = news('lamp')
    const changes: Array<(o: Body) => void> = [o => { o.copy = 'Another copy.' }, o => { o.hook = 'Another hook' }, o => { o.pitch = { see: 'Another picture', lands: 'Another landing' } },
      o => { o.cards = [{ words: 'a', picture: 'b' }] }, o => { o.kind = 'meme' }, o => { o.source.url = 'https://example.com/another' }, o => { o.source.label = 'Another' }, o => { o.stories[0].date = '2026-11-05' }]
    for (const change of changes) {
      expect(await after({ option: story }, w => change(w.ideas.offdays.tue[0]))).toMatchObject(idea('changed_since_approved'))
      expect(await after({ option: story }, (_, post) => change(post.item.option))).toMatchObject(idea('changed_since_approved'))
    }
    expect(await after({ option: story })).toMatchObject({ mocks: 1, ideas: 1 })
  })

  it('a video with no cover time is left out with its own reason', async () => {
    expect(await after(video('lamp', null))).toMatchObject(files('no_cover_time'))
    expect(await after(video('lamp', 0))).toMatchObject({ mocks: 1 })
  })

  it('a malformed choice drops that choice, never the post or the week', async () => {
    for (const choice of [{ ...CHOICE, extra: 1 }, { ...CHOICE, alternatives: CHOICE.alternatives.slice(1) }, 'words', { ...CHOICE, why_this_one: 'x'.repeat(601) }]) {
      expect(await after({ choice })).toEqual({ status: 200, left: { choice_not_in_shape: 1 }, mocks: 1, ideas: 1, choices: undefined })
    }
  })

  it('the claim is one the words carry, checked by the words step, with a source for a number', async () => {
    expect(await after({ receipt: null })).toMatchObject(files('not_filed_for_this_post'))
    expect(await after({ receipt: { claim: undefined } })).toMatchObject(files('no_claim'))
    expect(await after({ receipt: { channels: {} } })).toMatchObject(files('words_changed'))
    expect(await after({ receipt: { claim: 'Something else' } })).toMatchObject(files('claim_not_in_words'))
    expect(await after({ claim: 'It saved 40%', option: { source: 'a label only' } })).toMatchObject(files('number_without_source'))
    expect(carries('the lamp', 'See the  lamp\nnow')).toBe(true)
    expect(carries('the lamp', 'See the lamps')).toBe(false)
  })

  it('files that were not filed for this post, this approval and this draft are left out', async () => {
    for (const filed of [{ week: '2026-11-02' }, { item: 'off-thu-lamp' }, { idea_sha256: sha('an earlier approval') }, { draft_sha256: sha('another draft') }]) {
      expect(await after({ filed })).toMatchObject(files('not_filed_for_this_post'))
    }
    expect(await after({ receipt: { offday: undefined } })).toMatchObject(files('not_filed_for_this_post'))
  })

  it('a piece placed on its day goes in by his Approve for publish on that day, whatever the off-day switch says', async () => {
    const w = world(), post = add(w, 'lamp', { yes: null, receipt: { offday: undefined } })
    Object.assign(w.t.content_ideas[0], { scheduled_for: '2026-11-10' })
    w.t.content_ideas[0].meta.making = { pack: { folder: w.t.content_ideas[0].meta.making.post_folder.folder } }
    const config = { ...ON, offday_final_yes: OFF.offday_final_yes }
    expect((await call(w, { config })).out.mocks).toEqual({})
    w.t.board_documents.push({ week: WEEK, collection: 'picks', doc_id: 'tue-publish', updated_by: 'Krish', revision: 1,
      body: { kind: 'approve_publish', day: 'tue', approved: true, piece_id: post.piece, manifest_sha256: post.draft!.sha256, at: '2026-11-06T09:00:00Z' } })
    expect(Object.keys((await call(w, { config })).out.mocks)).toEqual(['meme-lamp'])
  })

  it('takes a voiceover\'s subject and a carousel\'s past piece from the filing, and only from one bound to the post', async () => {
    const voiceover = { kind: 'voiceover', format: 'Voiceover short' }, past = 'https://makeyourmindup.ai/p/made-up'
    const w = world()
    add(w, 'lamp', { option: voiceover, filed: { subject: 'practical_move' }, at: '2026-11-05T09:00:00Z' })
    add(w, 'kettle', { at: '2026-11-05T10:00:00Z' })
    add(w, 'orchard', { day: 'thu', option: { kind: 'explainer', format: 'Carousel' }, filed: { repurposes: past } })
    const { out } = await call(w)
    // Its lane is known from the filing on, so it goes after the idea that was already listed.
    expect(out.ideas.map((i: Body) => [i.idea_id, i.lane])).toEqual([['kettle', 'meme'], ['lamp', 'level_up']])
    expect(Object.keys(out.mocks).sort()).toEqual([carouselId(past), 'level-up-lamp', 'meme-kettle'].sort())
    expect(await after({ option: voiceover, filed: { subject: 'practical_move', item: 'off-thu-lamp' } })).toMatchObject(idea('lane_not_decided'))
    // An explainer takes only the practical move from the filing, and a how-to or a quiz not even that.
    const explains = async (subject: string, more: Body = {}) => { const x = world(); add(x, 'lamp', { option: { kind: 'explainer', format: 'Carousel', ...more }, filed: { subject } }); return (await call(x)).out.ideas?.[0]?.lane ?? null }
    expect(await explains('practical_move')).toBe('level_up')
    expect([await explains('good_news'), await explains('practical_move', { set: 'quiz' }), await explains('practical_move', { make: { set: 'how-to' } })]).toEqual([null, null, null])
    // What the option he approved says always wins, and a meme never takes a subject from the filing.
    const own = world()
    add(own, 'lamp', { option: { ...voiceover, subject: 'practical_move' }, filed: { subject: 'good_news' } })
    add(own, 'kettle', { filed: { subject: 'good_news', repurposes: past } })
    expect((await call(own)).out.ideas.map((i: Body) => i.lane).sort()).toEqual(['level_up', 'meme'])
  })

  it('a voiceover and a carousel of a past piece stay what they are while their files are being filed again', async () => {
    const w = world(), past = 'https://makeyourmindup.ai/p/made-up'
    const voiced = add(w, 'lamp', { option: { kind: 'voiceover', format: 'Voiceover short' }, filed: { subject: 'practical_move' } })
    const cards = add(w, 'orchard', { day: 'thu', option: { kind: 'explainer', format: 'Carousel' }, filed: { repurposes: past } })
    expect(Object.keys((await call(w)).out.mocks)).toHaveLength(2)
    // A newer draft is in the library and the receipt beside it is still the last one.
    for (const post of [voiced, cards]) {
      const draft = JSON.parse(String(w.files.get(w.t.content_library_files.find(f => f.path.includes(post.option.id) && f.path.endsWith('draft.json'))!.object_key)))
      post.file('manifest.draft.json', { ...draft, qa: { state: 'passed', checked_at: '2026-11-07T07:00:00Z' } }, '2026-11-07T07:30:00Z')
    }
    const r = await call(w)
    expect(r.out.ideas.map((i: Body) => [i.idea_id, i.lane])).toEqual([['lamp', 'level_up']])
    expect([r.out.mocks, r.left]).toEqual([{}, { files_changed_since_approved: 2 }])
    // The same when no draft can be read beside the receipt at all.
    w.t.content_library_files = w.t.content_library_files.filter(f => !f.path.endsWith('draft.json'))
    expect((await call(w)).left).toEqual({ not_finished: 2 })
  })

  it('good news needs its source and a recent recorded date', async () => {
    expect(await after({ option: { ...news('lamp'), source: { label: 'No address' } } })).toMatchObject(idea('source_missing'))
    expect(await after({ option: news('lamp', null) })).toMatchObject(idea('source_date_missing'))
    // Krish, 27 Dec 2026, asked to raise the limit from 7 days to 21: "Yes". The week's Monday is 9 November.
    expect(await after({ option: news('lamp', '2026-10-18') })).toMatchObject(idea('source_old'))
    const oldest = world(); add(oldest, 'lamp', { option: news('lamp', '2026-10-19'), done: false })
    expect((await call(oldest)).out.ideas.map((i: Body) => i.idea_id)).toEqual(['lamp'])
    expect(await after({ option: news('lamp', '2026-11-16') })).toMatchObject(idea('source_old'))
  })

  it('a lane follows the subject, a voiceover included, and an undecided subject is never guessed', async () => {
    const lane = async (option: Body) => { const w = world(); add(w, 'lamp', { option, done: false }); return (await call(w)).out.ideas?.[0].lane ?? null }
    expect(await lane({ kind: 'voiceover', subject: 'practical_move' })).toBe('level_up')
    expect(await lane({ ...news('lamp'), kind: 'voiceover', subject: 'good_news' })).toBe('positive_news')
    expect(await lane({ kind: 'explainer', make: { set: 'simple-advice' } })).toBe('level_up')
    for (const o of [{ kind: 'voiceover' }, { kind: 'explainer' }, { kind: 'explainer', set: 'quiz' }, { kind: 'explainer', set: 'how-to' }, { kind: 'explainer', subject: 'constructor' }]) expect(await lane(o)).toBeNull()
    // Krish, 27 Dec 2026: "Count explainers", when each gives the reader one thing to do. He was not asked about the other two.
    expect(await lane({ kind: 'explainer', subject: 'practical_move' })).toBe('level_up')
    for (const set of ['how-to', 'quiz']) expect(await lane({ kind: 'explainer', set, subject: 'practical_move' })).toBeNull()
    expect(await after({ option: { kind: 'explainer' } })).toMatchObject(idea('lane_not_decided'))
  })

  it('a carousel of a past piece goes in only finished and approved, under growth\'s own id, and is never an idea', async () => {
    const option = { kind: 'explainer', repurposes: 'https://WWW.makeyourmindup.ai/p/made-up' }, w = world()
    add(w, 'lamp', { option })
    const id = carouselId('https://makeyourmindup.ai/p/made-up')
    expect(id).toBe('carousel-' + sha('["https://makeyourmindup.ai/p/made-up"]').slice(0, 20))
    expect((await call(w)).out).toMatchObject({ ideas: [], mocks: { [id!]: { mock_sha256: [sha('lamp')] } } })
    expect(await after({ option, yes: null })).toMatchObject({ status: 404, left: { files_not_approved: 1 } })
    expect(carouselId('https://makeyourmindup.ai/p/x?utm_source=a')).toBeNull()
  })

  it('two posts with one short name keep the first he approved', async () => {
    const w = world()
    add(w, 'a.b')
    add(w, 'a-b', { day: 'thu', at: '2026-11-05T12:00:00Z' })
    const r = await call(w)
    expect(conceptId('meme', 'a.b')).toBe(conceptId('meme', 'a-b'))
    expect([r.out.ideas.length, r.left]).toEqual([1, { same_name: 1 }])
  })
})

describe('his final yes on an off-day post\'s files', () => {
  const inputs = (w: ReturnType<typeof world>, post: ReturnType<typeof add>): ExtrasInputs => ({ week: WEEK, pieces: w.t.content_ideas, picks: w.t.board_documents.filter(d => d.collection === 'picks') as never,
    queue: w.t.board_documents.filter(d => d.collection === 'queue') as never, ideas: w.ideas, approvals: w.t.approvals as never, final_yes: '2026-11-01', drafts: post.draft ? { [post.piece]: post.draft } : {} })
  const mine = (w: ReturnType<typeof world>, post: ReturnType<typeof add>) => offdayOptions(inputs(w, post), 'tue')[0].actions as Body[]

  it('is offered once the draft is filed, bound to it, and the press it makes is what the package takes', async () => {
    const w = world(), post = add(w, 'lamp', { yes: null })
    const [approve, improve, reject] = mine(w, post)
    expect([approve.label, improve.label, reject.label]).toEqual(['Approve for publish', 'Improve the files', 'Reject the files'])
    expect(approve).toMatchObject({ collection: 'queue', id: post.doc, stamp: ['at', 'mock.at'], body: { idea: { verdict: 'approve' }, mock: { verdict: 'approve', sha256: post.draft!.sha256, shown: { manifest_sha256: post.draft!.sha256, piece_id: post.piece, files: 1 } } } })
    const body = { ...approve.body, at: '2026-11-06T09:00:00Z', mock: { ...approve.body.mock, at: '2026-11-06T09:00:00Z' } }
    expect(validBody('queue', post.doc, body)).toBe(true)
    w.t.board_documents[0].body = body
    expect(Object.keys((await call(w)).out.mocks)).toEqual(['meme-lamp'])
    expect(mine(w, post).map(a => a.label)).toEqual(['Take back my approval of the files'])
    const back = mine(w, post)[0].body
    expect(validBody('queue', post.doc, back)).toBe(true)
    w.t.board_documents[0].body = back
    expect((await call(w)).out.mocks).toEqual({})
  })

  it('is asked again when a file or a word changes, and is not offered before files, the idea or on a placed piece', () => {
    const w = world(), post = add(w, 'lamp')
    const other = { ...post.draft!, sha256: sha('another draft') }
    expect(filesYes(post.press, other, [], 'tue', '2026-11-01').state).toBe('changed')
    expect(offdayOptions({ ...inputs(w, post), drafts: { [post.piece]: other } }, 'tue')[0].actions[0].label).toBe('Approve the new files for publish')
    expect(offdayOptions({ ...inputs(w, post), drafts: {} }, 'tue')[0].actions).toEqual([])
    expect(offdayOptions({ ...inputs(w, post), pieces: [{ id: post.piece, scheduled_for: '2026-11-10' }] }, 'tue')[0].actions).toEqual([])
    expect((offdayOptions({ ...inputs(w, post), approvals: [] }, 'tue')[0].actions as Body[]).every(a => !a.stamp?.includes('mock.at'))).toBe(true)
  })

  it('leads the post\'s card on the week\'s board until he gives it, then the Publish step does, with the way to take it back', () => {
    const w = world(), post = add(w, 'lamp', { yes: null })
    const card = (drafts: ViewInputs['drafts']) => buildView({ week: WEEK, now: new Date('2026-11-09T09:00:00Z'), pieces: w.t.content_ideas, picks: [], queue: w.t.board_documents, history: [], runs: {}, north_star: null, ideas: w.ideas, locks: {},
      approvals: w.t.approvals, items: w.t.offday_items, final_yes: '2026-11-01', drafts } as unknown as ViewInputs).model.days.find(d => d.day === 'tue')!.items.find(x => x.key === post.doc)! as unknown as Body
    const labels = (c: Body) => (c.others || []).map((a: Body) => a.label)
    const mine = { [post.piece]: post.draft! }
    expect(card(mine)).toMatchObject({ decision: true, next: { label: 'Approve for publish', collection: 'queue', id: post.doc } })
    expect(labels(card(mine))).toEqual(['Improve the files', 'Reject the files'])
    expect(card({}).next?.label).not.toBe('Approve for publish')
    post.press.mock = { ...filesSide(post.draft!), at: '2026-11-06T09:00:00Z' }
    expect(card(mine).next?.label).not.toBe('Approve for publish')
    expect(labels(card(mine))).toContain('Take back my approval of the files')
  })

  it('is refused by the route when it names another draft, another post or no idea he approved', async () => {
    const save = async (change: (b: Body, w: ReturnType<typeof world>) => void, as?: Body) => {
      const w = world(), post = add(w, 'lamp', { yes: null })
      const body: Body = { ...structuredClone(post.press), mock: { ...filesSide(post.draft!), at: '2026-11-06T09:00:00Z' } }
      change(body, w)
      const r = await call(w, { method: 'PUT', as: as ?? HIS, query: { op: undefined, collection: 'queue', id: post.doc }, body: { body, revision: 2 } })
      return [r.status, r.out.error ?? null, w.t.saved.length]
    }
    expect(await save(() => {})).toEqual([200, null, 1])
    // Only his own sign-in makes this press: not the engine's key, and not growth's.
    expect(await save(() => {}, { authorization: 'Bearer synthetic-operator' })).toEqual([403, 'press_is_his', 0])
    expect((await save(() => {}, { authorization: 'Bearer synthetic-growth' }))[2]).toBe(0)
    expect(await save(b => { b.mock.sha256 = b.mock.shown.manifest_sha256 = sha('x') })).toEqual([409, 'manifest_changed', 0])
    expect(await save(b => { b.mock.shown.piece_id = '701a2c55-7400-4dc8-99cb-d6001147ae16' })).toEqual([409, 'not_this_post', 0])
    expect(await save(b => { b.idea.verdict = null })).toEqual([409, 'idea_not_approved', 0])
    expect(await save(b => { b.mock.at = '2026-11-06T06:00:00Z' })).toEqual([409, 'manifest_press_time', 0])
    expect(await save((_, w) => { w.t.content_library_files = [] })).toEqual([409, 'manifest_not_found', 0])
    expect(await save((_, w) => { w.broken.add('content_library_files') })).toEqual([503, 'board_store_unavailable', 0])
  })
})

/** The board's own view of the week, through its route. The repository's files it reads from GitHub are answered here: the
 *  week's ideas, and nothing else. */
async function boardView(w: ReturnType<typeof world>, config: Body = ON): Promise<Body> {
  vi.stubGlobal('fetch', async (url: unknown) => (String(url).endsWith(`/docs/plans/${WEEK}-week/ideas.json`) ? new Response(JSON.stringify(w.ideas)) : new Response('', { status: 404 })))
  try {
    const r = await call(w, { config, as: HIS, query: { op: 'view' } })
    expect(r.status).toBe(200)
    return r.out
  } finally { vi.unstubAllGlobals() }
}

describe('the switch on that press', () => {
  const off = [OFF.offday_final_yes, { enabled: true, ruling: null }, { enabled: true, ruling: 'yes' }, { enabled: false, ruling: HIS_WORDS }]
  const at = (offday_final_yes: Body) => ({ ...ON, offday_final_yes })

  it('is on by his own words, from the day he said them, and is apart from the package\'s switch', () => {
    expect(WEEK_PACKAGE_CONFIG.offday_final_yes).toMatchObject({ enabled: true, ruling: 'Krish, 2026-12-27: yes, turn on both' })
    expect(finalYesFrom()).toBe('2026-12-27')
    for (const s of off) expect(finalYesFrom(at(s) as never)).toBeNull()
    expect(finalYesFrom(ON)).toBe('2026-11-01')
    expect(finalYesFrom({ ...OFF, enabled: true, ruling: HIS_WORDS } as never)).toBeNull()
    expect(packageOn({ ...OFF, offday_final_yes: ON.offday_final_yes } as never)).toBe(false)
  })

  it('off, the board\'s own route gives the view it gives when no off-day files are filed at all', async () => {
    vi.useFakeTimers({ now: new Date('2026-11-09T09:00:00Z'), toFake: ['Date'] })
    const view = async (config: Body, w: ReturnType<typeof world>) => JSON.stringify(await boardView(w, config))
    const w = fullWeek(), none = fullWeek()
    for (const x of [w, none]) for (const d of x.t.board_documents) delete d.body.mock
    none.t.content_library_files = []
    for (const s of off) expect(await view(at(s), w)).toBe(await view(at(s), none))
    expect(await view(at(off[0]), w)).not.toMatch(/mock\.at|Improve the files/)
    expect(await view(ON, w)).toMatch(/"mock\.at"/)
  })

  it('off, the package leaves the post\'s files out and says why, even when a press was saved by hand', async () => {
    for (const s of off) {
      const w = world()
      add(w, 'lamp')
      expect(await call(w, { config: at(s) })).toMatchObject({ status: 200, out: { mocks: {} }, left: { final_yes_off: 1 } })
    }
  })

  it('counts only a press made on or after the day of his words, in the package and on the card', async () => {
    vi.useFakeTimers({ now: new Date('2026-11-09T09:00:00Z'), toFake: ['Date'] })
    const on = (day: string) => at({ enabled: true, ruling: `Krish, ${day}: yes` })
    for (const [day, counts] of [['2026-11-06', true], ['2026-11-07', false]] as const) {
      const w = world()
      add(w, 'lamp')
      const r = await call(w, { config: on(day) }), view = JSON.stringify(await boardView(w, on(day)))
      expect([Object.keys(r.out.mocks).length, r.left]).toEqual(counts ? [1, {}] : [0, { files_not_approved: 1 }])
      expect(view.includes('Take back my approval of the files')).toBe(counts)
      expect(view.includes('Improve the files')).toBe(!counts)
    }
  })

  it('on, the card asks again after an Undo that a later yes for the day wrote over, and offers nothing when the Undos cannot be read', async () => {
    vi.useFakeTimers({ now: new Date('2026-11-09T09:00:00Z'), toFake: ['Date'] })
    const w = world()
    add(w, 'lamp')
    daily(w, undo('tue', '2026-11-06T10:00:00Z'))
    daily(w, { ...undo('tue', '2026-11-06T11:00:00Z'), body: { ...undo('tue', '2026-11-06T11:00:00Z').body, approved: true } })
    expect(JSON.stringify(await boardView(w))).toMatch(/Improve the files/)
    w.broken.add('board_history')
    expect(JSON.stringify(await boardView(w))).not.toMatch(/Improve the files|Take back my approval of the files/)
  })

  it('off, a press sent by hand is taken as any answer on the option always was, and covers nothing', async () => {
    const w = world(), post = add(w, 'lamp', { yes: null })
    const body = { ...structuredClone(post.press), mock: { ...filesSide(post.draft!), sha256: sha('x'), at: '2026-11-06T09:00:00Z' } }
    const put = (config: Body) => call(w, { config, method: 'PUT', as: HIS, query: { op: undefined, collection: 'queue', id: post.doc }, body: { body, revision: 2 } })
    expect((await put(at(off[0]))).status).toBe(200)
    expect(await put(ON)).toMatchObject({ status: 409, out: { error: 'manifest_changed' } })
  })
})

describe('the whole way, from his approval of an idea to growth taking its files', () => {
  // The tools a session runs, with only the voice check at Control Center stood in for.
  const TOOL = `
import json, sys
sys.path.insert(0, 'scripts/post-pack')
import channel_captions as cc, piece_manifest, voice_gate
voice_gate.run = lambda *a, **k: 0
if sys.argv[1] == 'words':
    facts, said, review, spec = json.load(sys.stdin)
    passes = lambda *a, **k: (200, json.dumps({'ok': True, 'checked': True, 'hard': []}))
    print(json.dumps(cc.record(facts, said, review, spec, passes, 'made-up')))
else:
    sys.exit(piece_manifest.main(sys.argv[1:]))
`
  const python = (args: string[], input = '') => execFileSync('python3', ['-c', TOOL, ...args], { input, encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'], env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } })

  it('an approved meme, a carousel of a past piece and an option the growth repository offered are filed, approved, answered and accepted; his approval taken back removes them', async () => {
    vi.useFakeTimers({ now: new Date('2026-11-09T09:00:00Z'), toFake: ['Date'] })
    const tmp = mkdtempSync(join(tmpdir(), 'offday-chain-'))
    try {
      const w = world(), past = 'https://makeyourmindup.ai/p/made-up'
      w.ideas.week_start = WEEK
      const posts = [add(w, 'lamp', { done: false }), add(w, 'maple', { done: false, at: '2026-11-05T11:00:00Z', option: { kind: 'explainer', format: 'Carousel, 5 slides' } })]
      // One option the growth repository offered, kept by the board only as an item and never in the week's plan.
      const offer = { schema: 'growth-offdays/1', week_of: WEEK, days: { '2026-11-10': [{ concept_id: 'birch', lane: 'level_up', formats: ['instagram:image'], source_url: 'https://example.com/birch', draft: 'Made-up copy birch.', hook: 'Hook birch', ready: true }] } }
      posts.push(add(w, 'birch', { done: false, at: '2026-11-05T12:00:00Z', option: { kind: undefined, ...growthItems(WEEK, offer, w.ideas).items![0].option } }))
      Object.assign(posts[2].item, { source: 'growth', item: `growth:${WEEK}:birch` })
      w.ideas.offdays.tue.pop()
      const save = (name: string, value: unknown) => { const path = join(tmp, name); writeFileSync(path, JSON.stringify(value)); return path }
      const queue = save('queue.json', { documents: w.t.board_documents.map(d => ({ id: d.doc_id, updated_by: d.updated_by, body: d.body })) }), ideas = save('ideas.json', w.ideas), growthFile = save('offer.json', offer)
      for (const post of posts) {
        // 1. The files are made, and the words step records their words.
        const id = post.option.id as string, home = join(tmp, id), folder = join(home, `2026-11-10 Tue off.day - ${id}`), slides = id === 'maple'
        mkdirSync(join(folder, '4 Social'), { recursive: true })
        const names = slides ? [1, 2, 3, 4, 5].map(n => `carousel_slide_${n}`) : ['meme']
        const assets = names.map(name => { writeFileSync(join(folder, '4 Social', `${name}.png`), `made-up ${id} ${name}`); return { name, drive_id: `MadeUpDriveFile-${id}-${name}`, sha256: sha(`made-up ${id} ${name}`), file: `4 Social/${name}.png` } })
        const carousel_receipt = { schema: 'carousel-receipt/1', passed: true, problems: [], made_by: 'carousel_make', set: 'piece', deck_sha256: sha('deck'), first_slide_sha256: assets[0].sha256, slides: assets.map(a => ({ sha256: a.sha256 })) }
        const claim = `The made-up ${id} turns itself off.`, each = (v: unknown) => ({ x: v, instagram: v })
        const [spec, receipt] = JSON.parse(python(['words'], JSON.stringify([{ piece_id: post.piece, item: post.doc, idea: id, claim, channels: each({ format: 'image', assets: names }) },
          each({ words: `${claim} Nobody has to get up.`, title: '' }), each({ would_send: true, receiver: 'a made-up reader', why: 'Useful.' }),
          { piece_id: post.piece, qa: { state: 'passed', checked_at: '2026-11-06T07:00:00Z' }, assets, repeat_gate: [{ schema: 'repeat-gate/1', passed: true, blocked: [], flags: [], slugs: [], assets: assets.map(a => ({ sha256: a.sha256 })) }], ...(slides ? { carousel_receipt } : {}) }])))
        writeFileSync(join(home, 'spec.json'), JSON.stringify(spec))
        writeFileSync(join(home, 'captions.json'), JSON.stringify(receipt))
        // 2. The command writes the two records beside the files.
        python(['offday', join(home, 'spec.json'), '--week', WEEK, '--item', post.doc, '--queue', queue, '--ideas', id === 'birch' ? growthFile : ideas, '--folder', folder, ...(slides ? ['--repurposes', past] : [])])
        // 3. The library holds them, in the folder the post's record is bound to.
        w.t.content_ideas.find(c => c.id === post.piece)!.meta.making = { post_folder: { folder: `2026-11-10 Tue off.day - ${id}` } }
        for (const name of ['captions.json', 'manifest.draft.json']) {
          const bytes = readFileSync(join(folder, '0 Publish', name)), key = `files/${sha(bytes)}.json`
          w.files.set(key, bytes)
          w.t.content_library_files.push({ library: 'makeyourmindup', state: 'ready', path: `3 Posts/2026-11-10 Tue off.day - ${id}/0 Publish/${name}`, object_key: key, sha256: sha(bytes), ready_at: '2026-11-06T07:30:00Z' })
        }
      }
      expect((await call(w)).out.mocks).toEqual({})
      // 4. His press, exactly as the board's own view offers it, saved through the board's own route.
      const offered = await boardView(w)
      const found: Body[] = []
      JSON.stringify(offered.model, (_, v) => { if (v && v.label === 'Approve for publish' && v.collection === 'queue') found.push(v); return v })
      const presses = posts.map(post => found.find(a => a.id === post.doc)!)
      for (const [n, post] of posts.entries()) {
        const at = '2026-11-06T09:00:00Z', body = { ...presses[n].body, at, mock: { ...presses[n].body.mock, at } }
        expect((await call(w, { method: 'PUT', as: HIS, query: { op: undefined, collection: 'queue', id: post.doc }, body: { body, revision: 2 } })).status).toBe(200)
        w.t.board_documents.find(d => d.doc_id === post.doc)!.body = body
      }
      // 5. The answer holds all three posts, and growth's own checker takes it.
      const r = await call(w)
      expect(r.status).toBe(200)
      expect(r.out.ideas.map((i: Body) => [i.idea_id, i.lane])).toEqual([['lamp', 'meme'], ['birch', 'level_up']])
      expect(Object.keys(r.out.mocks).sort()).toEqual([carouselId(past), 'meme-lamp', 'level-up-birch'].sort())
      expect(r.out.mocks['meme-lamp']).toEqual({ claim: 'The made-up lamp turns itself off.', mock_sha256: [sha('made-up lamp meme')] })
      if (process.env.GROWTH_CHECKOUT) {
        const said = execFileSync('python3', ['scripts/post-pack/growth_week_package.py', save('package.json', r.out), '--growth', process.env.GROWTH_CHECKOUT], { encoding: 'utf8' })
        expect(said).toMatch(/takes this package/)
      }
      // 6. His approval of the files taken back removes them; the idea's taken back removes the post.
      w.t.board_documents[0].body = { ...w.t.board_documents[0].body, mock: { ...w.t.board_documents[0].body.mock, verdict: null } }
      expect(Object.keys((await call(w)).out.mocks)).toEqual([carouselId(past), 'level-up-birch'])
      w.t.approvals = []
      expect(await call(w)).toMatchObject({ status: 404, out: { error: 'week_package_not_found' } })
    } finally { rmSync(tmp, { recursive: true, force: true }) }
  })
})
