import { afterEach, describe, expect, it } from 'vitest'
import { createHash } from 'node:crypto'
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { validBody } from '../../apps/control-plane/api/board/_contracts.js'
import { withApprovals } from './_approvals'
import { buildView, type ViewInputs } from '../../apps/control-plane/api/board/_view'
import { checkPublishBind, dayManifest, draftPath, parseDraft, readDrafts, sha256 } from '../../apps/control-plane/api/board/_manifest'
import { createBoardHandler } from '../../apps/control-plane/api/board/_handler.js'

// Approve for publish, bound to the piece's manifest (contract 1.8.0; docs/GROWTH-HANDOFF.md, "The piece manifest"):
// he approves exactly the files he can see, his press carries the draft's sha256, piece_manifest.py seal accepts it, and
// a draft that changes after his press needs his press again.

type Body = Record<string, any>
const WEEK = '2026-11-16'
const PIECE = '8287846b-6618-4a19-9fb8-23ad4eca2718'
const FOLDER = '2026-11-16 Mon follow.the.money - The fixture'
const spec = (words = 'Synthetic caption.') => ({ piece_id: PIECE, qa: { state: 'passed', checked_at: '2026-11-15T07:00:00Z' },
  assets: [{ name: 'short_video', drive_id: 'a'.repeat(25), sha256: '1'.repeat(64) }, { name: 'vertical_cover', drive_id: 'b'.repeat(25), sha256: '2'.repeat(64) }],
  // A posted video carries its designed cover (Ruling, Krish, 2026-11-15).
  channels: { tiktok: { words, alt_text: null, assets: ['short_video'], cover: { asset: 'vertical_cover', sha256: '2'.repeat(64), cover_offset_ms: null } }, linkedin: { words, alt_text: ['A synthetic cover.'], assets: ['vertical_cover'] } } })

/** A draft's exact bytes, as scripts/post-pack/piece_manifest.py draft writes them (its own draft() and encode()). */
function draftBytes(words?: string): Buffer {
  const code = 'import json,sys; sys.path.insert(0, "scripts/post-pack"); import piece_manifest as pm; sys.stdout.buffer.write(pm.encode(pm.draft(json.loads(sys.argv[1]))))'
  return execFileSync('python3', ['-c', code, JSON.stringify(spec(words))])
}
const piece = { id: PIECE, idea: 'The fixture. It says one thing.', scheduled_for: WEEK, lane_slot: 'follow_the_money', state: 'drafting', buried_at: null, body: '',
  updated_at: '2026-11-15T12:00:00Z', meta: { making: { pack: { folder: FOLDER } } } }
const inputs = (picks: ViewInputs['picks'], drafts: ViewInputs['drafts']): ViewInputs =>
  withApprovals({ week: WEEK, now: new Date('2026-11-16T09:00:00Z'), pieces: [piece], picks, queue: [], history: [], runs: {}, north_star: null, ideas: null, locks: {}, drafts })
const hisPress = (manifest: string, revision = 3) => ({ doc_id: 'mon-publish', updated_by: 'Krish', revision,
  body: { kind: 'approve_publish', day: 'mon', piece_id: PIECE, approved: true, manifest_sha256: manifest, at: '2026-11-16T08:40:00Z' } })

describe('the day carries its manifest and his Approve for publish, bound to its sha256', () => {
  const bytes = draftBytes()
  const draft = parseDraft(bytes, PIECE)!

  it('reads a draft in Growth\'s shape: its sha256 is the bytes\', its files in order with their Drive links', () => {
    expect(draft.sha256).toBe(createHash('sha256').update(bytes).digest('hex'))
    expect(draft.assets.map(a => [a.name, a.order, a.url])).toEqual([
      ['short_video', 1, `https://drive.google.com/file/d/${'a'.repeat(25)}/view`], ['vertical_cover', 2, `https://drive.google.com/file/d/${'b'.repeat(25)}/view`]])
    expect(draft.channels).toEqual(['tiktok', 'linkedin'])
    expect(parseDraft(bytes, 'b019dbf8-8051-4cab-9b5e-2ad77b3f5118')).toBeNull()
    expect(parseDraft(Buffer.from('{"schema":"content-engine-piece-manifest/1","approval_sha256":"x"}'), PIECE)).toBeNull()
    expect(draftPath(piece)).toBe(`3 Posts/${FOLDER}/0 Publish/manifest.draft.json`)
  })

  it('waits on his press: the press leads the day, bound to the draft', () => {
    const mon = buildView(inputs([], { [PIECE]: draft })).days.find(d => d.day === 'mon')!
    expect(mon.manifest).toMatchObject({ sha256: draft.sha256, state: 'waiting', approved_at: null, qa: 'passed' })
    expect(mon.manifest!.press).toMatchObject({ kind: 'press', label: 'Approve for publish', collection: 'picks', id: 'mon-publish',
      body: { kind: 'approve_publish', day: 'mon', piece_id: PIECE, approved: true, manifest_sha256: draft.sha256 }, stamp: ['at'] })
    expect(mon.actions[0]).toEqual(mon.manifest!.press)
  })

  it('stands approved when his press binds exactly this draft, and needs a fresh press when the draft changed', () => {
    const approved = dayManifest(draft, [hisPress(draft.sha256)], 'mon')!
    expect([approved.state, approved.press, approved.approved_at]).toEqual(['approved', null, '2026-11-16T08:40:00Z'])
    const changed = dayManifest(parseDraft(draftBytes('Changed words.'), PIECE)!, [hisPress(draft.sha256)], 'mon')!
    expect(changed.state).toBe('changed')
    expect(changed.press!.label).toBe('Approve the new files for publish')
    expect(changed.press!.revision).toBe(3)
    expect(changed.why).toMatch(/changed after you approved them/)
    const undo = { doc_id: 'yes-mon-board', updated_by: 'Krish',
      body: { kind: 'yes', day: 'mon', via: 'board', approved: false, at: '2026-11-16T09:00:00Z' } }
    expect(dayManifest(draft, [hisPress(draft.sha256), undo], 'mon')).toMatchObject({ state: 'waiting', approved_at: null })
    // A press that is not his (an operator's write) never counts as his approval.
    expect(dayManifest(draft, [{ ...hisPress(draft.sha256), updated_by: 'engine_operator' }], 'mon')!.state).toBe('waiting')
  })

  it('piece_manifest.py seal accepts his press as the live board saves it, and refuses it for a changed draft', () => {
    const press = dayManifest(draft, [], 'mon')!.press!
    // What the board saves: the engine's own body, the time at its stamp (Control Centre's pressRequest).
    const saved = { id: press.id, updated_by: 'Krish', body: { ...press.body, at: '2026-11-16T08:41:00Z' } }
    const dir = mkdtempSync(join(tmpdir(), 'manifest-'))
    writeFileSync(join(dir, 'draft.json'), bytes)
    writeFileSync(join(dir, 'approval.json'), JSON.stringify(saved))
    const seal = (d: string) => spawnSync('python3', ['scripts/post-pack/piece_manifest.py', 'seal', '--draft', d, '--approval', join(dir, 'approval.json'), '--out', join(dir, 'manifest.json')], { encoding: 'utf8' })
    const ok = seal(join(dir, 'draft.json'))
    expect(ok.status, ok.stderr).toBe(0)
    writeFileSync(join(dir, 'changed.json'), draftBytes('Changed words.'))
    const refused = seal(join(dir, 'changed.json'))
    expect(refused.status).toBe(1)
    expect(refused.stderr).toMatch(/bound to another manifest/)
  })
})

/** A store holding one piece and its draft in the library. */
function store(bytes: Buffer, opts: { libSha?: string; piece?: Body } = {}) {
  const query = (table: string) => {
    const q: Body = {}
    for (const k of ['select', 'eq', 'in', 'order', 'gte', 'lte', 'limit', 'not', 'is', 'like']) q[k] = () => q
    q.maybeSingle = async () => ({ error: null, data: table === 'content_ideas' ? (opts.piece ?? piece) : null })
    q.then = (resolve: (v: unknown) => void) => resolve(table === 'content_library_files'
      ? { error: null, data: [{ path: `3 Posts/${FOLDER}/0 Publish/manifest.draft.json`, object_key: 'files/x.json', sha256: opts.libSha ?? sha256(bytes), ready_at: '2026-11-15T10:00:00Z' }] }
      : { error: null, data: [] })
    return q
  }
  return { from: query, storage: { from: () => ({ download: async () => ({ error: null, data: new Blob([bytes]) }) }) }, rpc: async () => ({ error: null, data: { ok: true, revision: 4 } }) }
}

describe('the board refuses a press bound to anything but the draft as it stands', () => {
  const bytes = draftBytes()
  const sha = sha256(bytes)

  it('refuses a partial asset list instead of hiding a malformed entry', () => {
    const d = JSON.parse(bytes.toString())
    d.assets[1].sha256 = 'truncated'
    expect(parseDraft(Buffer.from(JSON.stringify(d)), PIECE)).toBeNull()
  })

  it('accepts and rejects the same channel, asset and QA shapes as the Python seal', () => {
    const cases: Array<(d: Body) => void> = [
      d => { d.assets[0].drive_id += '\n' }, d => { d.assets[0].order = 2 ** 54 },
      d => { d.qa.checked_at = '0000-01-01T12:00:00Z' }, d => { d.qa.checked_at = '2026-11-14T11:22:33+01:60' },
      d => { d.channels.tiktok.cover.cover_offset_ms = 2 ** 54 },
      d => { d.channels.linkedin.words = '\udcff' }, d => { d.channels.linkedin.words = '\u001c' },
      d => { d.channels.linkedin.words = '\ufeff' }, d => { d.channels.linkedin.words = '\u0085' },
      d => { d.channels = {} }, d => { d.channels.tiktok.words = ' ' }, d => { d.channels.tiktok.assets = ['missing'] },
      d => { d.channels.linkedin.alt_text = [] }, d => { d.channels.tiktok.cover.sha256 = '3'.repeat(64) },
      d => { d.channels.tiktok.assets.push('short_video') }, d => { d.extra = true }, d => { d.qa.checked_at = '2026-02-31T00:00:00Z' },
      // Growth rejects a present null cover, even on an image-only post. Omit it instead.
      d => { d.channels.linkedin.cover = null },
      d => { delete d.channels.tiktok.cover }, d => { d.channels.tiktok.cover.cover_offset_ms = -1 },
      d => { d.channels.unknown = d.channels.linkedin }, d => { d.assets[1].name = 'unsupported' },
      d => { d.assets[0].order = '1' }, d => { d.assets[1].order = 1 }, d => { d.assets.push(null) },
      d => { d.channels.linkedin.assets = [{}] }, d => { d.channels.tiktok.cover.asset = ['vertical_cover'] },
      d => { d.channels.linkedin.title = 'A title under the wrong version' }, d => { d.qa.state = 'unknown' },
    ]
    const examples = cases.map(breakIt => { const draft = JSON.parse(bytes.toString()); breakIt(draft); return draft })
    const valid = JSON.parse(bytes.toString())
    const titled = { ...valid, schema: 'content-engine-piece-manifest/1.1', channels: { linkedin: { ...valid.channels.linkedin, title: 'One title' } } }
    const all = [valid, titled, ...examples]
    const code = 'import sys,json; sys.path.insert(0, "scripts/post-pack"); import piece_manifest as pm; print(json.dumps([not pm.problems(d, draft=True) for d in json.load(sys.stdin.buffer)]))'
    // The bridge receives UTF-8 bytes even when Windows opens its text pipes in a legacy code page.
    const python = JSON.parse(execFileSync('python3', ['-c', code], {
      input: JSON.stringify(all), encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'cp1252' },
    }))
    expect(python).toEqual([true, true, ...examples.map(() => false)])
    expect(all.map(d => !!parseDraft(Buffer.from(JSON.stringify(d)), PIECE))).toEqual(python)
    expect(parseDraft(Buffer.from(JSON.stringify(valid) + ' '.repeat(262144)), PIECE)).toBeNull()
    expect(parseDraft(Buffer.from(JSON.stringify(valid).replace('"order":1', '"order":1.0')), PIECE)).toBeNull()
    expect(parseDraft(Buffer.from(JSON.stringify({ ...valid, piece_id: PIECE.toUpperCase() })), PIECE)).toBeNull()
    const d = { ...parseDraft(bytes, PIECE)!, checked_at: '2026-11-16T08:40:00.000123Z' }
    expect(dayManifest(d, [hisPress(sha)], 'mon')!.state).toBe('changed')
  })

  it('refuses a displaced, dropped or buried piece and malformed or missing pins while allowing undo and legacy pieces', async () => {
    const press = hisPress(sha).body
    const check = (row: Body, body: Body) => checkPublishBind(store(bytes, { piece: row }) as never, body, WEEK)
    for (const row of [{ ...piece, scheduled_for: '2026-11-18' }, { ...piece, state: 'dropped' }, { ...piece, buried_at: press.at }]) {
      await expect(check(row, press)).rejects.toMatchObject({ status: 409, message: 'not_this_day' })
      await expect(check(row, { ...press, approved: false })).resolves.toBeUndefined()
    }
    const { manifest_sha256, ...legacy } = press
    const array = { ...press, manifest_sha256: [manifest_sha256] }
    expect(validBody('picks', 'mon-publish', array)).toBe(false)
    await expect(check(piece, array)).rejects.toMatchObject({ status: 409 })
    await expect(check(piece, legacy)).rejects.toMatchObject({ status: 409 })
    await expect(check({ ...piece, meta: {} }, legacy)).resolves.toBeUndefined()
  })

  it('reads the newest library copy whose bytes match the hash the library recorded', async () => {
    expect((await readDrafts(store(bytes) as never, [piece])).get(PIECE)?.sha256).toBe(sha)
    expect((await readDrafts(store(bytes, { libSha: 'f'.repeat(64) }) as never, [piece])).size).toBe(0)
  })

  it('only a zoned press time from this draft onward can appear as approved or be saved', async () => {
    for (const at of [undefined, '2026-11-15T06:00:00Z', 'November 15 2026 08:00', '2100-01-01T00:00:00Z']) {
      const press = { ...hisPress(sha), body: { ...hisPress(sha).body, at } }
      expect(dayManifest(parseDraft(bytes, PIECE)!, [press], 'mon')?.state).toBe('changed')
      await expect(checkPublishBind(store(bytes) as never, press.body, WEEK)).rejects.toMatchObject({ message: 'manifest_press_time' })
    }
  })

  it('binds: the draft\'s hash passes, another is manifest_changed, no draft is manifest_not_found', async () => {
    const body = hisPress(sha).body
    await expect(checkPublishBind(store(bytes) as never, body)).resolves.toBeUndefined()
    await expect(checkPublishBind(store(bytes) as never, { ...body, manifest_sha256: 'e'.repeat(64) })).rejects.toMatchObject({ status: 409, message: 'manifest_changed' })
    await expect(checkPublishBind(store(bytes, { libSha: 'f'.repeat(64) }) as never, body)).rejects.toMatchObject({ status: 409, message: 'manifest_not_found' })
    // A take-back, or an older piece's press with no manifest, is not this check's.
    await expect(checkPublishBind(store(bytes) as never, { ...body, approved: false, manifest_sha256: 'e'.repeat(64) })).resolves.toBeUndefined()
  })

  const previous = { ...process.env }
  afterEach(() => { if (previous.ACCESS_CODE === undefined) delete process.env.ACCESS_CODE; else process.env.ACCESS_CODE = previous.ACCESS_CODE })
  it('PUT /api/board/<Monday>/picks/mon-publish answers 409 manifest_changed for a stale page', async () => {
    process.env.ACCESS_CODE = 'synthetic-board-test'
    const handler = createBoardHandler(async () => store(bytes) as never)
    const cookie = `cc_access=${createHash('sha256').update(process.env.ACCESS_CODE).digest('hex')}`
    let status = 0; let out: Body = {}
    const res = { setHeader() {}, status(code: number) { status = code; return this }, json(v: Body) { out = v } } as unknown as VercelResponse
    const body = { kind: 'approve_publish', day: 'mon', piece_id: PIECE, approved: true, manifest_sha256: 'e'.repeat(64), at: '2026-11-16T08:41:00Z' }
    await handler({ method: 'PUT', headers: { cookie, origin: 'https://controlcenter.krishraja.com' }, query: { week: WEEK, collection: 'picks', id: 'mon-publish' }, body: { body, revision: 0 } } as unknown as VercelRequest, res)
    expect([status, out]).toEqual([409, { ok: false, error: 'manifest_changed' }])
  })
})

describe('a corrected article and its delivery files (offline)', () => {
  it('holds stale files, requires fresh QA and approval, and replays one package', async () => {
    const { checkedParent } = await import('../../apps/control-plane/api/_checkedArticle.js')
    const { combine, gateStatus, quoteHolds, settle, sourcePartHashes, sourcesHash, summarise } =
      await import('../../apps/control-plane/api/_factGate.js')
    const source = 'https://example.test/register'
    const words = (n: number) => `The total was ${n}.`
    function check(n: number, at: string) {
      const body = words(n)
      const materials = [{ id: 'register', kind: 'paste', verbatim: true, url: source, content: body }]
      expect(quoteHolds(body, materials[0].content, body)).toBe(true)
      const fact_check = summarise([{ sentence: body, claim: body, kind: 'number',
        on_file: { verdict: 'supported', quote: body, primary: true, note: null },
        independent: { verdict: 'supported', evidence: body, url: 'https://example.test/audit', checker: 'fixture', correct_value: null },
        verdict: combine('supported', 'supported', true) }], [], body, 'fixture', at)
      const fact_ledger = settle(body, fact_check, undefined, sourcesHash({ materials }), sourcePartHashes({ materials }))
      const meta = { materials, fact_check, fact_ledger }
      const parent_sha256 = checkedParent(meta, body)
      expect(parent_sha256).toBeTruthy()
      return { ...piece, body, meta: { ...meta, making: { pack: { folder: FOLDER, parent_sha256, pack_sha256: sha256('pack ' + body), manifest_sha256: sha256(draftBytes(body)) } } } }
    }
    const old = check(42, '2026-11-15T06:00:00Z')
    const next = check(24, '2026-11-15T08:00:00Z')
    const bytes = draftBytes(old.body)
    const visible = async (p: Body, data = bytes) => (await readDrafts(store(data) as never, [p])).get(PIECE)
    const presses = [hisPress(sha256(bytes))]
    expect(dayManifest(await visible(old), presses, 'mon')?.state).toBe('approved')
    expect(gateStatus(old.meta, next.body).ok).toBe(false)
    expect(await visible({ ...old, body: next.body })).toBeUndefined()
    const cached = inputs(presses, { [PIECE]: parseDraft(bytes, PIECE)! })
    cached.pieces = [{ ...old, body: next.body }]
    const monday = buildView(cached).days.find(d => d.day === 'mon')!
    expect(monday.manifest).toBeNull()
    expect(monday.detail[0].h).toBe('Package on hold')
    expect(monday.actions.some(a => a.kind === 'press' && a.id === 'mon-publish')).toBe(false)
    expect(await visible({ ...old, meta: { ...old.meta, materials: next.meta.materials } })).toBeUndefined()
    expect(await visible({ ...next, meta: { ...next.meta, making: old.meta.making } })).toBeUndefined()
    expect(await visible(next)).toBeUndefined() // old QA, even after a fresh upload
    const updated = spec(next.body)
    updated.qa.checked_at = '2026-11-15T09:00:00Z'
    updated.assets[0].sha256 = sha256('fixture short ' + next.body)
    const corrected = Buffer.from(JSON.stringify({ ...JSON.parse(draftBytes(next.body).toString()), qa: updated.qa,
      assets: updated.assets.map((a, i) => ({ ...a, order: i + 1 })) }))
    expect(await visible(next, corrected)).toBeUndefined() // an uploaded draft outside the recorded pack
    next.meta.making.pack.manifest_sha256 = sha256(corrected)
    const draft = await visible(next, corrected)
    const oldCached = inputs(presses, { [PIECE]: parseDraft(bytes, PIECE)! })
    oldCached.pieces = [next]
    expect(buildView(oldCached).days.find(d => d.day === 'mon')!.manifest).toBeNull()
    expect(dayManifest(draft, presses, 'mon')?.state).toBe('changed')
    const renewed = hisPress(sha256(corrected), 4)
    expect(dayManifest(draft, [renewed], 'mon')?.state).toBe('approved')
    // Run real local pack and seal functions. No remote writer exists in this fixture.
    const receipt = JSON.parse(execFileSync('python3', ['-c', `
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, 'scripts/post-pack')
import build, making, piece_manifest as pm
before, after, body, data, initial, first_parent, new_parent = json.load(sys.stdin.buffer)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    post = root / 'post.json'
    def pack(text):
        (root / 'manifest.draft.json').write_text(data if text == body else initial, encoding='utf-8', newline=chr(10))
        post.write_text(json.dumps(dict(date='2026-11-16', subchannel='follow_the_money', subject='The weekly register',
            piece_id=after['body']['piece_id'], files=[dict(kind='fact-checked-text', text=text),
            dict(category='publish', file='manifest.draft.json', purpose='Review the exact assets and words.')])))
        checked = dict(parent_sha256=new_parent if text == body else first_parent, text_sha256=pm.sha256(text))
        return build.build(post, root, replace=True, today='2026-11-16', checked=checked)
    pack('The total was 42.')
    replaced = pack(body)
    assert 'previous' in replaced
    assert 'previous' not in pack(body)
    current = list(root.rglob('.pack.json'))
    assert len(current) == 1
    patch = making.pack_patch(current[0].parent)
    assert patch['pack']['checked_parent_sha256'] == new_parent
    assert patch['pack']['manifest_sha256'] == after['body']['manifest_sha256']
    def seal(press):
        return pm.encode(pm.seal(data.encode(), dict(id=press['doc_id'], updated_by=press['updated_by'], body=press['body'])))
    try:
        seal(before)
        raise AssertionError('old press accepted')
    except pm.ManifestError:
        pass
    sealed = seal(after)
    assert sealed == seal(after)
    print(json.dumps(dict(checked=patch['pack']['checked_text_sha256'], digest=pm.sha256(sealed), current=len(current))))
`], { input: JSON.stringify([presses[0], renewed, next.body, corrected.toString(), bytes.toString(),
      old.meta.making.pack.parent_sha256, next.meta.making.pack.parent_sha256]), encoding: 'utf8' }))
    expect(receipt).toEqual({ checked: sha256(next.body), digest: expect.stringMatching(/^[a-f0-9]{64}$/), current: 1 })
  })
})
