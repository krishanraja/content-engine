import { afterEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { withApprovals } from './_approvals'
import { readFileSync } from 'node:fs'
import { buildView, type ViewInputs } from '../../apps/control-plane/api/board/_view'
import { modelProblems } from '../../apps/control-plane/api/board/_weekModel'
import { NOTE_ON, checkNoteBind, notePaths, noteView, parseNote, readNotes } from '../../apps/control-plane/api/board/_note'
import { sha256 } from '../../apps/control-plane/api/board/_edition'
import { hisOnlyRefusal, validBody } from '../../apps/control-plane/api/board/_contracts'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'
import { SCHEMA_PATH, validate } from '../../scripts/check-view-contract'

// The daily Note on its day and Krish's one press on it (config/daily-note.json, scripts/post-pack/daily_note.py). The
// Note here is made by the script itself from an invented source; its words exist only for the test.
type Body = Record<string, any>
const WEEK = '2026-12-28', TUE = '2026-12-29'
const SCHEMA = JSON.parse(readFileSync(SCHEMA_PATH, 'utf8')) as Body

/** The two files daily_note.py makes with the switch on. */
function made(second = 'passed', extra = ''): { note: Buffer; manifest: Buffer } {
  const code = [
    'import sys, json, base64',
    'sys.path.insert(0, "tests")',
    'import daily_note_test as t, daily_note as dn',
    'record, data = t.made(second=sys.argv[1], words=t.WORDS + sys.argv[2])',
    'print(json.dumps({"note": base64.b64encode(dn.encode(record)).decode(), "manifest": base64.b64encode(data).decode()}))',
  ].join('\n')
  const out = JSON.parse(String(execFileSync('python3', ['-c', code, second, extra])))
  return { note: Buffer.from(out.note, 'base64'), manifest: Buffer.from(out.manifest, 'base64') }
}
const files = made()
const n = parseNote(files.note, files.manifest, 'tue', TUE)!
const AT = new Date(Date.now() + 60_000).toISOString()
const body = { kind: 'approve_note', day: 'tue', note_date: TUE, piece_id: `note:${TUE}`, approved: true, manifest_sha256: sha256(files.manifest), note_sha256: sha256(files.note), at: AT }
const press = (b: Body = body, by = 'Krish') => ({ doc_id: 'tue-note', updated_by: by, revision: 2, body: b })

function store(f: { note: Buffer; manifest: Buffer } | null) {
  const asked: string[] = []
  const at = notePaths('tue', TUE)
  const bytes: Record<string, Buffer> = f ? { [at.note]: f.note, [at.manifest]: f.manifest } : {}
  const from = (table: string) => {
    let path = ''
    const q: Body = {}
    for (const k of ['select', 'in', 'order', 'gte', 'lte', 'limit', 'not', 'is', 'like']) q[k] = () => q
    q.eq = (k: string, v: unknown) => { if (k === 'path') { path = String(v); asked.push(path) } return q }
    q.maybeSingle = async () => ({ error: null, data: null })
    q.then = (resolve: (v: unknown) => void) => resolve({ error: null, data: table === 'content_library_files' && bytes[path]
      ? [{ path, object_key: path, sha256: sha256(bytes[path]), ready_at: '2026-12-29T09:00:00Z' }] : [] })
    return q
  }
  return { asked, from, storage: { from: () => ({ download: async (key: string) => ({ error: null, data: new Blob([bytes[key]! as never]) }) }) },
    rpc: async () => ({ error: null, data: { ok: true, revision: 3 } }) }
}

describe('the filed Note as the board reads it', () => {
  it('reads the two files daily_note.py makes: the words, the link in its own field and the source', () => {
    expect(n).toMatchObject({ piece_id: `note:${TUE}`, qa: 'passed', manifest_sha256: sha256(files.manifest), note_sha256: sha256(files.note),
      link: { field: 'linkAttachment' }, source: { kind: 'published_piece', label: 'a published piece', title: 'An invented piece' } })
    expect(n.words).not.toMatch(/https?:/)
  })

  it('reads nothing from a pair that is not one checked Note', () => {
    const r = JSON.parse(String(files.note))
    const pair = (x: Body) => parseNote(Buffer.from(JSON.stringify({ ...r, ...x })), files.manifest, 'tue', TUE)
    expect(pair({})).not.toBeNull()
    for (const bad of [{ words: 'Other words.' }, { voice: null }, { voice: { ...r.voice, words_sha256: 'a'.repeat(64) } }, { rehearsal: true },
      { manifest_sha256: 'b'.repeat(64) }, { link: { field: 'text', url: r.link.url } }, { source: { ...r.source, kind: 'a_hunch' } }]) expect(pair(bad)).toBeNull()
    expect(parseNote(files.note, files.manifest, 'wed', '2026-12-30')).toBeNull()
    expect(parseNote(files.note, made('passed', ' One more line.').manifest, 'tue', TUE)).toBeNull()
  })
})

describe('while the switch is off, nothing changes', () => {
  it('is off, reads no Note and refuses the press', async () => {
    expect(NOTE_ON).toBe(false)
    const db = store(files)
    expect(await readNotes(db as never, WEEK)).toEqual({})
    expect(db.asked).toEqual([])
    await expect(checkNoteBind(db as never, WEEK, body)).rejects.toMatchObject({ status: 409, message: 'note_off' })
  })

  const previous = process.env.ACCESS_CODE
  afterEach(() => { if (previous === undefined) delete process.env.ACCESS_CODE; else process.env.ACCESS_CODE = previous })
  it('PUT picks/tue-note answers 409 note_off', async () => {
    process.env.ACCESS_CODE = 'synthetic-board-test'
    vi.useFakeTimers({ now: Date.parse(AT) + 60_000, toFake: ['Date'] })
    let status = 0, out: unknown = null
    const res = { setHeader() {}, status(c: number) { status = c; return this }, json(v: unknown) { out = v }, send() {}, end() {} } as unknown as VercelResponse
    await createBoardHandler(async () => store(files) as never)({ method: 'PUT', query: { week: WEEK, collection: 'picks', id: 'tue-note' }, body: { body, revision: 0 },
      headers: { origin: 'https://controlcenter.krishraja.com', cookie: `cc_access=${createHash('sha256').update('synthetic-board-test').digest('hex')}` } } as unknown as VercelRequest, res)
    vi.useRealTimers()
    expect([status, out]).toEqual([409, { ok: false, error: 'note_off' }])
  })
})

describe('with the switch on, one press binds exactly this Note', () => {
  it('reads the week\'s Notes from the library', async () => {
    expect(Object.keys(await readNotes(store(files) as never, WEEK, true))).toEqual(['tue'])
    expect(await readNotes(store(null) as never, WEEK, true)).toEqual({})
  })

  it('waits, stands approved, and asks again when the words or the link changed', () => {
    const waiting = noteView(n, [])
    expect([waiting.state, waiting.press]).toMatchObject(['waiting', { kind: 'press', label: 'Approve this Note', id: 'tue-note', revision: 0 }])
    expect(validBody('picks', 'tue-note', { ...(waiting.press as Body).body, at: AT })).toBe(true)
    expect(noteView(n, [press()])).toMatchObject({ state: 'approved', press: null })
    expect(noteView(n, [press({ ...body, note_sha256: 'c'.repeat(64) })])).toMatchObject({ state: 'changed', press: { label: 'Approve the new Note', revision: 2 } })
    expect(noteView(n, [press(body, 'engine_operator')]).state).toBe('waiting')
    expect(noteView({ ...n, qa: 'held' }, []).press).toBeNull()
  })

  it('refuses a press on another Note, on none, or before its check passed; taking it back is always allowed', async () => {
    const on = (b: Body, f: typeof files | null = files) => checkNoteBind(store(f) as never, WEEK, b, true)
    await expect(on(body)).resolves.toBeUndefined()
    await expect(on({ ...body, manifest_sha256: 'd'.repeat(64) })).rejects.toMatchObject({ status: 409, message: 'note_changed' })
    await expect(on({ ...body, note_sha256: 'd'.repeat(64) })).rejects.toMatchObject({ status: 409, message: 'note_changed' })
    await expect(on(body, null)).rejects.toMatchObject({ status: 409, message: 'note_not_found' })
    await expect(on({ ...body, note_date: '2027-01-05' })).rejects.toMatchObject({ status: 409, message: 'note_not_found' })
    await expect(on(body, made('held'))).rejects.toMatchObject({ status: 409, message: 'note_not_checked' })
    await expect(on({ ...body, approved: false }, null)).resolves.toBeUndefined()
  })

  it('takes only his press, in its closed shape', () => {
    expect(validBody('picks', 'tue-note', body)).toBe(true)
    for (const bad of [{ day: 'wed' }, { note_date: '2026-12-30' }, { piece_id: 'note:2026-12-30' }, { manifest_sha256: 'x' }, { note_sha256: undefined }, { post: true }])
      expect(validBody('picks', 'tue-note', { ...body, ...bad })).toBe(false)
    expect(validBody('picks', 'sat-note', { ...body, day: 'sat' })).toBe(false)
    expect(validBody('picks', 'tue-publish', body)).toBe(false)
    expect(hisOnlyRefusal('picks', body, 'engine_operator')).toBe('decision_is_his')
    expect(hisOnlyRefusal('picks', body, 'Krish')).toBeNull()
  })

  it('draws one item on its day, inside the same view contract, and none without a Note', () => {
    const inputs = (notes?: ViewInputs['notes'], picks: ViewInputs['picks'] = []): ViewInputs => withApprovals({ week: WEEK, now: new Date('2026-12-29T10:00:00Z'),
      pieces: [], picks, queue: [], history: [], runs: {}, north_star: null, ideas: null, locks: {}, notes })
    const items = (v: ReturnType<typeof buildView>) => v.model!.days.flatMap(d => d.items.filter(i => i.kind === 'note').map(i => ({ day: d.day, ...i })))
    const v = buildView(inputs({ tue: n }))
    expect(items(v)).toMatchObject([{ day: 'tue', key: `note:${TUE}`, decision: true, next: { id: 'tue-note' }, read: { text: n.words }, links: [{ href: n.link.url }] }])
    expect(modelProblems(v.model!, v.days)).toEqual([])
    expect(validate(SCHEMA, JSON.parse(JSON.stringify({ ok: true, ...v })))).toEqual([])
    const done = buildView(inputs({ tue: n }, [press()]))
    expect(items(done)).toMatchObject([{ stage: { key: 'approved' }, next: null, decision: false }])
    expect(modelProblems(done.model!, done.days)).toEqual([])
    const none = buildView(inputs())
    expect([items(none), none.model!.kinds.some(k => k.key === 'note')]).toEqual([[], false])
  })
})
