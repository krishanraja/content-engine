import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { dayManifest, readDrafts } from '../../apps/control-plane/api/board/_manifest.js'
import { settle, sourcePartHashes, sourcesHash, summarise } from '../../apps/control-plane/api/_factGate.js'
import { receipts } from '../../apps/control-plane/api/_receipts.js'
import { createHash } from 'node:crypto'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MediaFixture } from '../helpers/media-quality.js'
import { makingStamp, makingSteps, mergeMaking, parseMakingPatch, takeCounts, teleprompterNote, teleprompterStates } from '../../apps/control-plane/api/_making.js'
import { THUMB_CHECKS, setDigest } from '../../apps/control-plane/api/_thumbOptions.js'
const rollout = vi.hoisted(() => ({ active: true }))
vi.mock('../../packages/core/src/media-rollout.js', () => ({ mediaQualityEnforced: () => rollout.active, mediaQualityRollout: () => ({ status: rollout.active ? 'active' : 'candidate_pending_calibration' }) }))

// The making record on content_ideas.meta.making: where a piece is between
// the workroom and every channel, written by Claude Code sessions and by
// Krish, read by Control Center over its realtime subscription. Krish,
// 2026-10-10: "it's crucial that everything is fresh and synchronised in
// real time".

type Row = Record<string, any>
// beforeUpdate runs once, just before the next update is applied: a stand-in
// for another write landing between the route's read and its write.
const db = vi.hoisted(() => ({ tables: {} as Record<string, Row[]>, writes: [] as Array<[string, string, Row]>, beforeUpdate: null as null | (() => void), media: null as any }))

vi.mock('../../apps/control-plane/api/_supabase.js', () => {
  function query(table: string) {
    const rows = () => db.tables[table] || (db.tables[table] = [])
    const filters: Array<(r: Row) => boolean> = []
    let op: 'select' | 'update' = 'select'
    let payload: Row = {}
    const run = () => {
      if (op === 'update' && db.beforeUpdate) { const race = db.beforeUpdate; db.beforeUpdate = null; race() }
      const hit = rows().filter(r => filters.every(f => f(r)))
      if (op === 'update') { hit.forEach(r => Object.assign(r, payload)); if (hit.length) db.writes.push([table, 'update', payload]); return { data: hit, error: null } }
      return { data: hit, error: null }
    }
    const chain: Record<string, any> = {
      select() { return chain },
      limit() { return chain }, order() { return chain }, range() { return chain },
      update(patch: Row) { op = 'update'; payload = patch; return chain },
      eq(k: string, v: unknown) { filters.push(r => r[k] === v); return chain },
      async maybeSingle() { const r = run(); return { data: r.data[0] ?? null, error: null } },
      then(resolve: (v: unknown) => unknown, reject: (e: unknown) => unknown) { try { return Promise.resolve(run()).then(resolve, reject) } catch (e) { return reject(e) } },
    }
    return chain
  }
  return { supabase: { from: (t: string) => query(t), storage: { from: () => db.media.storage.from() } } }
})

const TOKEN = 'eot_' + 'w'.repeat(40)
const CODE = 'making-test-access-code'
const COOKIE = `cc_access=${createHash('sha256').update(CODE).digest('hex')}`
const ID = '904658db-4df2-4537-a0ed-ebe93e081db7'

async function call(method: 'GET' | 'POST', body: Row = {}, who: 'agent' | 'krish' | 'nobody' = 'agent', id = ID, qualifyFixtures = true) {
  // Existing making-state tests now use independently signed, byte-verified
  // synthetic media. Dedicated refusal cases pass qualifyFixtures=false.
  if (qualifyFixtures && Array.isArray(body.video_assets)) body = { ...body, video_assets: body.video_assets.map((a: Row) => {
    if (!a || !['short', 'long', 'feature'].includes(a.cut) || typeof a.path !== 'string') return a
    const v = db.media.video(id, a.cut, a.path.split('/').pop())
    return { ...a, path: v.request.artifact.path, sha256: v.request.artifact.sha256, quality_receipt: v.request.receipt }
  }) }
  const { default: handler } = await import('../../apps/control-plane/api/content-ideas/[id]/making.js')
  const headers: Record<string, string> = who === 'agent' ? { authorization: `Bearer ${TOKEN}` } : who === 'krish' ? { cookie: COOKIE } : {}
  const out = { status: 0, body: undefined as any }
  const res: Record<string, any> = {
    setHeader() { return res },
    status(code: number) { out.status = code; return res },
    json(b: unknown) { out.body = b; if (!out.status) out.status = 200; return res },
    end() { return res },
  }
  await handler({ method, headers, query: { id }, body } as never, res as never)
  return out
}

beforeEach(() => {
  rollout.active = true // Explicit synthetic activation; shipped configuration remains pending.
  process.env.ENGINE_OPERATOR_TOKEN = TOKEN
  process.env.ACCESS_CODE = CODE
  db.tables = { content_ideas: [{ id: ID, idea: 'Why are there suddenly so many AIs?', state: 'review', body: 'Fixture', meta: { fact_check: summarise([], [], 'Fixture', 'fixture', '2026-10-10T01:00:00Z') }, updated_at: '2026-10-10T00:00:00Z' }] }
  db.writes = []
  db.beforeUpdate = null
  db.media = new MediaFixture()
  db.tables.content_library_files = db.media.rows
  process.env.MEDIA_REVIEW_PUBLIC_KEYS = JSON.stringify(db.media.keys)
  vi.stubGlobal('fetch', db.media.fetch)
})
afterEach(() => { vi.unstubAllGlobals(); delete process.env.MEDIA_REVIEW_PUBLIC_KEYS })

const articleHash = (text: string) => createHash('sha256').update(text).digest('hex')
const SHA = (c: string) => c.repeat(64)

describe('the making record', () => {
  it('preserves existing video/thumbnail readiness while candidate rollout is pending, without qualification claims', async () => {
    rollout.active = false
    delete process.env.MEDIA_REVIEW_PUBLIC_KEYS
    const out = await call('POST', { video_assets: ['short', 'long'].map(cut => ({ cut, name: `Legacy ${cut}`, path: `3 Video/${cut}.mp4`, url: `https://example.com/${cut}`, thumbnail: { path: `3 Video/${cut}.jpg` } })) }, 'agent', ID, false)
    expect(out.status).toBe(200)
    expect(out.body.media_quality_rollout).toBe('candidate_pending_calibration')
    expect(out.body.steps.find((step: Row) => step.key === 'video').state).toBe('done')
    for (const asset of out.body.making.video_assets) {
      expect(asset).not.toHaveProperty('quality_review')
      expect(asset).not.toHaveProperty('quality_receipt')
      expect(asset.url).toBe(`https://example.com/${asset.cut}`)
    }
    const read = await call('GET')
    expect(read.body.media_quality_rollout).toBe('candidate_pending_calibration')
    expect(read.body.steps.find((step: Row) => step.key === 'video').state).toBe('done')
    expect(db.tables.content_library_files).toHaveLength(0)
  }, 15_000) // the first call in the file also loads the whole route

  it('refuses unqualified video writes and does not let the producer inject a pass', async () => {
    const out = await call('POST', { video_assets: [{ cut: 'short', name: 'test', path: '3 Video/x.mp4', quality_review: { status: 'pass' } }] }, 'agent', ID, false)
    expect(out.status).toBe(409)
    expect(out.body.error).toBe('media_unqualified')
    expect(db.writes).toHaveLength(0)
  })
  it('rechecks the proof key on GET rather than trusting a cached final verdict', async () => {
    await call('POST', { video_assets: [{ cut: 'long', name: 'long', path: 'long.mp4', thumbnail: { path: 'wide.png' } }, { cut: 'short', name: 'short', path: 'short.mp4', thumbnail: { path: 'tall.png' } }] })
    expect((await call('GET')).body.steps.find((s: Row) => s.key === 'video').state).toBe('done')
    process.env.MEDIA_REVIEW_PUBLIC_KEYS = JSON.stringify({ final: db.media.keys.final })
    expect((await call('GET')).body.steps.find((s: Row) => s.key === 'video').state).toBe('now')
  })
  it('refuses anyone without the cookie or the engine key', async () => {
    expect((await call('GET', {}, 'nobody')).status).toBe(401)
  })
  it('answers with his Yes or Not this on each rendered cut, oldest first, for the session making the next cut', async () => {
    expect((await call('GET')).body.cut_verdicts).toEqual([])
    const no = { media_id: 'a'.repeat(64), cut: 'long', verdict: 'not_this', words: 'The open drags.', sha256: 'a'.repeat(64), path: '3 Posts/mon/long.mp4', by: 'Krish', at: '2026-11-16T08:40:00Z' }
    db.tables.content_ideas[0].meta = { ...db.tables.content_ideas[0].meta, cut_verdicts: [no, { media_id: 'not-a-file', verdict: 'yes', at: '2026-11-16T09:00:00Z' }] }
    expect((await call('GET')).body.cut_verdicts).toEqual([no])
  })

  it('a fresh piece shows every step, with the workroom up next', async () => {
    const out = await call('GET')
    expect(out.status).toBe(200)
    expect(out.body.making).toBeNull()
    expect(out.body.steps.map((s: Row) => [s.key, s.state])).toEqual([
      ['workroom', 'now'], ['draft', 'done'], ['visual_gate', 'todo'], ['scripts', 'todo'], ['pack', 'todo'], ['record', 'todo'], ['video', 'todo'], ['publish', 'todo'],
    ])
  })

  it('a Claude Code session records the workroom, the gate and the pack; each lands on meta.making', async () => {
    const one = await call('POST', { workroom: 'https://claude.ai/artifact/MmaKvtHTHUYbSY9JEiCBAn', visual_gate: { passed: true, problems: [] } })
    expect(one.status).toBe(200)
    expect(one.body.making.workroom.url).toBe('https://claude.ai/artifact/MmaKvtHTHUYbSY9JEiCBAn')
    expect(one.body.making.by).toBe('Claude Code')
    expect(db.writes[0][2].meta.fact_check).toBeTruthy()
    expect(db.writes[0][2].meta.making.visual_gate.passed).toBe(true)
    const checked_parent_sha256 = (await call('GET')).body.checked_article.parent_sha256
    const two = await call('POST', { pack: { checked_parent_sha256, folder: '2026-10-09 Fri mind.the.gap - Why so many AIs', checked_text_sha256: articleHash('Fixture'), pack_sha256: SHA('a'), packed_at: '2026-10-10T01:30:00Z', files: 14 } })
    expect(two.body.making.workroom).toBeTruthy()
    expect(two.body.steps.find((s: Row) => s.key === 'pack')).toMatchObject({ state: 'now', label: 'Pack built' })
    const three = await call('POST', { pack: { checked_parent_sha256, folder: '2026-10-09 Fri mind.the.gap - Why so many AIs', checked_text_sha256: articleHash('Fixture'), pack_sha256: SHA('a'), packed_at: '2026-10-10T01:30:00Z', files: 14, sent_at: '2026-10-10T02:00:00Z' } })
    expect(three.body.steps.find((s: Row) => s.key === 'pack')).toMatchObject({ state: 'done', label: 'Pack in Drive' })
    expect(three.body.steps.find((s: Row) => s.key === 'scripts').state).toBe('now')
  })

  it('a send must name the recorded build and its draft, and later replays keep the filing time', async () => {
    const pack = { checked_parent_sha256: (await call('GET')).body.checked_article.parent_sha256, folder: '2026-10-09 Fri mind.the.gap - Why so many AIs', checked_text_sha256: articleHash('Fixture'),
      pack_sha256: SHA('a'), manifest_sha256: SHA('b'), files: 3, packed_at: '2026-10-10T01:30:00Z' }
    const sent_at = '2026-10-10T02:00:00Z'
    expect((await call('GET')).body.pack_current).toBe(false)
    expect((await call('POST', { pack: { ...pack, sent_at } })).status).toBe(409)
    expect((await call('POST', { pack: { ...pack, pack_sha256: [SHA('c')] } })).status).toBe(400)
    expect((await call('POST', { pack: { ...pack, packed_at: 'not a time' } })).status).toBe(400)
    expect((await call('POST', { pack: { ...pack, packed_at: '2100-01-01T00:00:00Z' } })).status).toBe(409)
    expect((await call('POST', { pack: { ...pack, checked_parent_sha256: SHA('0') } })).status).toBe(409)
    expect((await call('POST', { pack })).status).toBe(200)
    expect((await call('GET')).body.pack_current).toBe(true)
    expect((await call('POST', { pack: { ...pack, sent_at, manifest_sha256: SHA('c') } })).status).toBe(409)
    expect((await call('POST', { pack: { ...pack, sent_at, pack_sha256: SHA('c') } })).status).toBe(409)
    expect((await call('POST', { pack: { ...pack, sent_at } })).status).toBe(200)
    expect((await call('POST', { pack })).body.making.pack.sent_at).toBe(sent_at)
    expect((await call('POST', { pack: { ...pack, pack_sha256: SHA('c'), packed_at: '2026-10-10T01:04:00Z' } })).status).toBe(409)
    db.tables.content_ideas[0].body = 'Edited'
    expect((await call('GET')).body.pack_current).toBe(false)
  })

  it('rehearses a source correction between the making route and the real local pack, seal and recovery tools', async () => {
    const root = mkdtempSync(join(tmpdir(), 'checked-article-'))
    const python = (operation: string, options: Row = {}) => JSON.parse(execFileSync(
      process.platform === 'win32' ? 'python' : 'python3', ['tests/helpers/pack_bridge.py'],
      { encoding: 'utf8', input: JSON.stringify({ root, operation, piece: ID, ...options }) }))
    const row = db.tables.content_ideas[0]
    row.scheduled_for = '2026-12-21'
    const evidence = new Map([42, 24].map(total => [total, python('evidence', { total })]))
    const text = (n: number): string => evidence.get(n).article
    const day = (n: number) => `2026-12-${n}`
    function source(n: number) {
      const csv: string = evidence.get(n).csv
      const ids = csv.trim().split('\n').slice(1).map(line => line.split(',')[1])
      expect(ids).toHaveLength(42)
      const distinct = new Set(ids).size
      expect(distinct).toBe(n)
      const repeats = ids.filter((id, index) => ids.indexOf(id) !== index)
      const report = [`Export of ${ids.length} rows with ${distinct} distinct entries and ${repeats.length} repeats.`,
        `First row ID ${ids[0]}, row 25 ID ${ids[24]}.`]
      if (repeats.length) {
        expect(repeats).toEqual(ids.slice(0, repeats.length))
        report.push(`The first ID and the next ${repeats.length - 1} IDs all appear twice.`)
      }
      return { csv, summary: report.join(' ') }
    }
    function check(n: number, date: number) {
      const body = text(n)
      const { csv, summary } = source(n)
      const materials = [{ id: 'register', kind: 'paste', content: csv + '\n' + summary, verbatim: true, url: 'https://example.test/register' }]
      const lines = body.split('\n\n').filter(line => /\d/.test(line)).map(line => line.replace(/^#+ /, ''))
      const claims = lines.map(sentence => ({ kind: 'number', sentence, claim: sentence,
        on_file: { verdict: 'supported', quote: summary, note: null, primary: true },
        independent: { verdict: 'supported', evidence: summary, url: 'https://example.test/audit', checker: 'fixture', correct_value: null },
        verdict: 'verified' } as const))
      const fact_check = summarise(claims, [], body, 'fixture', day(date) + 'T01:00:00Z')
      const fact_ledger = settle(body, fact_check, undefined, sourcesHash({ materials }), sourcePartHashes({ materials }))
      row.body = body
      row.meta = { ...row.meta, materials, fact_check, fact_ledger }
    }
    const preflight = async () => python('preflight', { record: (await call('GET')).body })
    async function make(total: number, date: number) {
      const checked = (await call('GET')).body.checked_article
      const proof = { ok: true, gate: { ok: true }, piece_id: ID, checked_article: checked, fact_check: row.meta.fact_check,
        receipts: receipts(row.meta.fact_check, row.meta.materials) }
      const pack = python('make', { total, day: day(date + 1), checked, qa: day(date) + 'T02:00:00Z', evidence: proof })
      expect(pack.passages).toContain(source(total).summary)
      expect(pack.article).toBe(row.body)
      expect(pack.status).toBe(0)
      const hash = articleHash(pack.draft)
      expect(pack.patch.pack.manifest_sha256).toBe(hash)
      expect((await call('POST', pack.patch)).status).toBe(200)
      expect(await preflight()).toEqual({ ok: true, files: 5 })
      const stored = { path: `3 Posts/${pack.patch.pack.folder}/0 Publish/manifest.draft.json`,
        object_key: 'fixture', sha256: hash, ready_at: day(date + 1) + 'T01:00:00Z' }
      const query: Row = { then: (resolve: (result: Row) => void) => resolve({ error: null, data: [stored] }) }
      for (const key of ['select', 'eq', 'in', 'order']) query[key] = () => query
      const files = { from: () => query, storage: { from: () => ({ download: async () => ({ error: null, data: new Blob([pack.draft]) }) }) } }
      const draft = (await readDrafts(files as never, [row])).get(ID)
      expect(draft?.sha256).toBe(hash)
      const press = { id: 'mon-publish', doc_id: 'mon-publish', updated_by: 'Krish', body: {
        kind: 'approve_publish', day: 'mon', approved: true, piece_id: ID, manifest_sha256: hash, at: day(date + 1) + 'T02:00:00Z' } }
      expect(dayManifest(draft, [press], 'mon')?.state).toBe('approved')
      expect(python('seal', { press })).toEqual({ ok: true, piece: ID })
      return { draft, press, pack, files }
    }
    try {
      check(42, 19)
      const prior = await make(42, 19)
      row.body = text(24)
      expect((await readDrafts(prior.files as never, [row])).size).toBe(0)
      expect((await preflight()).ok).toBe(false)
      row.body = text(42)
      row.meta.materials[0].content = source(24).csv
      expect((await call('POST', prior.pack.patch)).status).toBe(409)
      expect((await preflight()).ok).toBe(false)
      check(24, 21)
      const corrected = await make(24, 21)
      expect(dayManifest(corrected.draft, [prior.press], 'mon')?.state).toBe('changed')
      expect(python('seal', { press: prior.press }).ok).toBe(false)
      const replay = await make(24, 21)
      expect(replay.pack.previous).toBeNull()
      expect(replay.pack.patch).toEqual(corrected.pack.patch)
      const old = python('restore', { version: corrected.pack.previous })
      expect(old.patch).toEqual(prior.pack.patch)
      expect((await preflight()).ok).toBe(false)
      expect((await call('POST', old.patch)).status).toBe(409)
      const current = python('restore', { version: old.previous })
      expect(current.patch).toEqual(corrected.pack.patch)
      expect((await preflight()).ok).toBe(true)
      expect(python('preflight', { timeout: true }).ok).toBe(false)
    } finally {
      rmSync(root, { recursive: true, force: true })
    }
  }, 60_000)

  it('holds a first checked build when the fact record disappears or the piece is retired', async () => {
    const row = db.tables.content_ideas[0]
    const pack = { checked_parent_sha256: (await call('GET')).body.checked_article.parent_sha256,
      checked_text_sha256: articleHash('Fixture'), pack_sha256: SHA('a'), files: 3,
      folder: '2026-10-09 Fri mind.the.gap - Why so many AIs', packed_at: '2026-10-10T02:00:00Z' }
    row.state = 'dropped'
    expect((await call('GET')).body).toMatchObject({ checked_article: null, pack_current: false })
    expect((await call('POST', { pack })).body.error).toBe('stale_pack')
    row.state = 'review'
    row.buried_at = pack.packed_at
    expect((await call('GET')).body).toMatchObject({ checked_article: null, pack_current: false })
    expect((await call('POST', { pack })).body.error).toBe('stale_pack')
    row.buried_at = null
    row.meta = {}
    expect((await call('POST', { pack })).body.error).toBe('stale_pack')
    expect(db.writes).toHaveLength(0)
  })

  it('binds a pack on the server and refuses to re-parent it through a send receipt', async () => {
    const row = db.tables.content_ideas[0]
    const pack = { checked_parent_sha256: (await call('GET')).body.checked_article.parent_sha256, pack_sha256: SHA('a'), manifest_sha256: SHA('b'), checked_text_sha256: articleHash('Fixture'), folder: '2026-10-09 Fri mind.the.gap - Why so many AIs', files: 3, packed_at: '2026-10-10T02:00:00Z' }
    const result = await call('POST', { pack: { ...pack, parent_sha256: 'forged' } })
    const parent = result.body.making.pack.parent_sha256
    expect(parent).toMatch(/^[a-f0-9]{64}$/)
    row.body = 'Corrected'
    expect((await call('POST', { pack })).status).toBe(409)
    row.meta.fact_check = summarise([], [], row.body, 'fixture', '2026-10-10T03:00:00Z')
    expect((await call('POST', { pack: { ...pack, sent_at: '2026-10-10T04:00:00Z' } })).status).toBe(409)
    expect((await call('POST', { pack: { ...pack, packed_at: '2026-10-10T04:00:00Z' } })).status).toBe(409)
    pack.checked_text_sha256 = articleHash(row.body)
    expect((await call('POST', { pack: { ...pack, packed_at: '2026-10-10T04:00:00Z' } })).status).toBe(409)
    pack.checked_parent_sha256 = (await call('GET')).body.checked_article.parent_sha256
    pack.pack_sha256 = SHA('c')
    pack.manifest_sha256 = SHA('d')
    expect((await call('POST', { pack: { ...pack, packed_at: '2026-10-10T04:00:00Z' } })).body.making.pack.parent_sha256).not.toBe(parent)
  })

  it('a failed gate is shown as failed with its first problem', async () => {
    const out = await call('POST', { visual_gate: { passed: false, problems: ['the cover shows none of the companies the piece names'] } })
    expect(out.body.steps.find((s: Row) => s.key === 'visual_gate')).toMatchObject({ state: 'failed', note: 'the cover shows none of the companies the piece names' })
  })

  it('recordings and video assets merge by path; the record step waits for both cuts', async () => {
    await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'] } })
    const one = await call('POST', { recordings: [{ cut: 'long', path: 'recordings/long.mp4', seconds: 412 }] })
    expect(one.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'now', note: 'short cut still to record' })
    const two = await call('POST', { recordings: [{ cut: 'short', path: 'recordings/short.mp4' }, { cut: 'long', path: 'recordings/long.mp4', seconds: 415 }] })
    expect(two.body.making.recordings).toHaveLength(2)
    expect(two.body.making.recordings.find((r: Row) => r.cut === 'long').seconds).toBe(415)
    expect(two.body.steps.find((s: Row) => s.key === 'record').state).toBe('done')
    const three = await call('POST', { video_assets: [{ cut: 'long', name: 'Substack video', path: '3 Video/long.mp4', url: 'https://drive.google.com/x', thumbnail: { path: '3 Video/long thumbnail.jpg' } }] })
    expect(three.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'now', note: 'short cut still to produce' })
    const four = await call('POST', { video_assets: [{ cut: 'short', name: 'Shorts video', path: '3 Video/short.mp4', thumbnail: { path: '3 Video/short thumbnail.jpg' } }] })
    expect(four.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'done', note: '2 files' })
  })

  it('a cut is made only with its thumbnail: both videos without one leave the step open (Krish, 2026-10-12)', async () => {
    await call('POST', { recordings: [{ cut: 'long', path: 'recordings/a.mp4' }, { cut: 'short', path: 'recordings/b.mp4' }] })
    const bare = await call('POST', { video_assets: [{ cut: 'long', name: 'Substack video', path: '3 Video/long.mp4' }, { cut: 'short', name: 'Shorts video', path: '3 Video/short.mp4' }] })
    expect(bare.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'now', note: 'long and short cut thumbnails still to make' })
    // Sent again with the same path, the asset is replaced, now with its thumbnail.
    const long = await call('POST', { video_assets: [{ cut: 'long', name: 'Substack video', path: '3 Video/long.mp4', thumbnail: { path: '3 Video/Who gets paid - wide 16x9 - thumbnail.jpg', url: 'https://drive.google.com/t' } }] })
    expect(long.body.making.video_assets).toHaveLength(2)
    expect(long.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'now', note: 'short cut thumbnail still to make' })
    const short = await call('POST', { video_assets: [{ cut: 'short', name: 'Shorts video', path: '3 Video/short.mp4', thumbnail: '3 Video/Who gets paid - tall 9x16 - thumbnail.jpg' }] })
    expect(short.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'done', note: '2 files' })
    expect(short.body.making.video_assets.find((a: Row) => a.cut === 'short').thumbnail).toEqual({ path: '3 Video/Who gets paid - tall 9x16 - thumbnail.jpg' })
  })

  it('one cut still to produce and the other without its thumbnail are both said', async () => {
    const out = await call('POST', { video_assets: [{ cut: 'long', name: 'Substack video', path: '3 Video/long.mp4' }] })
    expect(out.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'now', note: 'short cut still to produce; long cut thumbnail still to make' })
  })

  it('a video asset carries its thumbnail and its music; a bad one is refused by name and nothing is written', async () => {
    const ok = await call('POST', { by: 'Codex', video_assets: [{ cut: 'long', name: 'Substack video', path: '3 Video/long.mp4', thumbnail: { path: '3 Video/t.jpg', url: 'https://drive.google.com/t' }, music: 'track-one' }] })
    expect(ok.status).toBe(200)
    expect(ok.body.making.by).toBe('Codex')
    expect(ok.body.making.video_assets[0]).toMatchObject({ thumbnail: { path: '3 Video/t.jpg', url: 'https://drive.google.com/t' }, music: 'track-one' })
    db.writes = []
    const plainLink = await call('POST', { video_assets: [{ cut: 'short', name: 'Shorts video', path: '3 Video/short.mp4', thumbnail: { path: '3 Video/t.jpg', url: 'http://plain' } }] })
    expect(plainLink.status).toBe(400)
    expect(plainLink.body.problems).toEqual(["the short cut's thumbnail needs a path, and an https url if it has one"])
    const noPath = await call('POST', { video_assets: [{ cut: 'short', name: 'Shorts video', path: '3 Video/short.mp4', thumbnail: { url: 'https://drive.google.com/t' } }] })
    expect(noPath.body.problems).toEqual(["the short cut's thumbnail needs a path, and an https url if it has one"])
    const noTrack = await call('POST', { video_assets: [{ cut: 'short', name: 'Shorts video', path: '3 Video/short.mp4', music: '  ' }] })
    expect(noTrack.body.problems).toEqual(["the short cut's music is the track id from config/music-library.json"])
    expect(db.writes).toHaveLength(0)
  })

  it('every write says who wrote it: Codex when it says so, Claude Code on the engine key otherwise', async () => {
    const codex = await call('POST', { by: 'Codex', recordings: [{ cut: 'long', path: `recordings/${'a'.repeat(64)}.mp4`, seconds: 172 }] })
    expect(codex.body.making.by).toBe('Codex')
    const plain = await call('POST', { workroom: 'https://claude.ai/artifact/x' })
    expect(plain.body.making.by).toBe('Claude Code')
  })

  it('a script check that recorded one cut still needs both recordings (TWO_CUTS)', async () => {
    await call('POST', { script_check: { passed: true, problems: [], cuts: ['long'] } })
    const one = await call('POST', { recordings: [{ cut: 'long', path: 'recordings/long.mp4' }] })
    expect(one.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'now', note: 'short cut still to record' })
  })

  it('the scripts carry their hashes; a bad hash is refused by name and nothing is written', async () => {
    const ok = await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') }, checked_at: '2026-10-11T19:14:16Z' } })
    expect(ok.status).toBe(200)
    expect(ok.body.making.script_check).toEqual({ passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') }, checked_at: '2026-10-11T19:14:16Z' })
    db.writes = []
    for (const hashes of [{ long: 'ABC' }, { long: SHA('A') }, { wide: SHA('a') }, 'not an object', { short: 42 }]) {
      const bad = await call('POST', { script_check: { passed: true, problems: [], hashes } })
      expect(bad.status).toBe(400)
      expect(bad.body.problems).toEqual(["script_check.hashes is the sha256 of each cut's script: {long, short, feature}, each 64 lowercase hex characters"])
    }
    expect(db.writes).toHaveLength(0)
  })

  it('a take keeps the hash of the script it was taken from; a bad one is refused', async () => {
    const ok = await call('POST', { by: 'Recordings lane', recordings: [{ cut: 'long', path: `recordings/${SHA('c')}.mp4`, seconds: 203.4, script_sha256: SHA('a') }] })
    expect(ok.status).toBe(200)
    expect(ok.body.making.recordings[0]).toMatchObject({ cut: 'long', seconds: 203, script_sha256: SHA('a') })
    db.writes = []
    const bad = await call('POST', { recordings: [{ cut: 'short', path: `recordings/${SHA('d')}.mp4`, script_sha256: 'abc' }] })
    expect(bad.status).toBe(400)
    expect(bad.body.problems).toEqual(["the short recording's script_sha256 is the sha256 of the script it was taken from, 64 lowercase hex characters"])
    expect(db.writes).toHaveLength(0)
  })

  it('a take of an older script does not count: Record stays now and says so', async () => {
    await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') } } })
    const out = await call('POST', { recordings: [
      { cut: 'long', path: `recordings/${SHA('c')}.mp4`, script_sha256: SHA('e') },
      { cut: 'short', path: `recordings/${SHA('d')}.mp4`, script_sha256: SHA('b') },
    ] })
    expect(out.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ label: 'Recorded', state: 'now', note: 'long cut recorded from an older script' })
    // Re-recorded with the current hash (Krish said to use it): the step is done.
    const used = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('c')}.mp4`, script_sha256: SHA('a') }] })
    expect(used.body.making.recordings).toHaveLength(2)
    expect(used.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'done' })
  })

  it('an older take and a missing cut are both said; a take with no hash still counts', async () => {
    await call('POST', { script_check: { passed: true, problems: [], hashes: { long: SHA('a'), short: SHA('b') } } })
    const older = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('c')}.mp4`, script_sha256: SHA('f') }] })
    expect(older.body.steps.find((s: Row) => s.key === 'record').note).toBe('long cut recorded from an older script; short cut still to record')
    const legacy = await call('POST', { recordings: [{ cut: 'long', path: 'recordings/old-long.mp4' }, { cut: 'short', path: 'recordings/old-short.mp4' }] })
    expect(legacy.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'done' })
  })

  // House rule FEATURE (Krish, 2026-10-21: "From time to time I might do a special 15 min feature"): a third cut,
  // only on a piece he called one for; making.py records its hash only there.
  it('a feature piece holds a third cut: its hash, read-back and take are kept, and Record and Video wait for it', async () => {
    const out = await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short', 'feature'],
      hashes: { long: SHA('a'), short: SHA('b'), feature: SHA('c') }, changed_at: { feature: '2026-10-21T12:00:00Z' } } })
    expect(out.status).toBe(200)
    expect(out.body.making.script_check).toMatchObject({ cuts: ['long', 'short', 'feature'], hashes: { feature: SHA('c') }, changed_at: { feature: '2026-10-21T12:00:00Z' } })
    expect(out.body.steps.find((s: Row) => s.key === 'scripts')).toMatchObject({ state: 'done', note: 'long and short and feature; not in Teleprompter yet' })
    const two = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('d')}.mp4`, script_sha256: SHA('a') }, { cut: 'short', path: `recordings/${SHA('e')}.mp4`, script_sha256: SHA('b') }] })
    expect(two.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'now', note: 'feature cut still to record' })
    const older = await call('POST', { recordings: [{ cut: 'feature', path: `recordings/${SHA('f')}.mp4`, seconds: 905, script_sha256: SHA('9') }] })
    expect(older.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'now', note: 'feature cut recorded from an older script' })
    const three = await call('POST', { recordings: [{ cut: 'feature', path: `recordings/${SHA('f')}.mp4`, seconds: 905, script_sha256: SHA('c') }] })
    expect(three.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'done' })
    const assets = await call('POST', { video_assets: [
      { cut: 'long', name: 'Substack video', path: 'long.mp4', thumbnail: { path: 'wide.jpg' } },
      { cut: 'short', name: 'Shorts video', path: 'short.mp4', thumbnail: { path: 'tall.jpg' } },
    ] })
    expect(assets.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'now', note: 'feature cut still to produce' })
    const feature = await call('POST', { video_assets: [{ cut: 'feature', name: 'YouTube feature', path: 'feature.mp4', thumbnail: { path: 'feature-wide.jpg' } }] })
    expect(feature.body.steps.find((s: Row) => s.key === 'video')).toMatchObject({ state: 'done' })
  })

  it('a piece with no feature hash needs only its two cuts; an unknown cut is still refused', async () => {
    await call('POST', { script_check: { passed: true, problems: [], hashes: { long: SHA('a'), short: SHA('b') } } })
    const out = await call('POST', { recordings: [{ cut: 'long', path: 'recordings/l.mp4' }, { cut: 'short', path: 'recordings/s.mp4' }] })
    expect(out.body.steps.find((s: Row) => s.key === 'record')).toMatchObject({ state: 'done' })
    db.writes = []
    const bad = await call('POST', { recordings: [{ cut: 'deep', path: 'recordings/d.mp4' }] })
    expect(bad.status).toBe(400)
    expect(bad.body.problems).toEqual(['each recording needs cut (long, short or feature) and path'])
    expect(db.writes).toHaveLength(0)
  })

  it('the scripts keep when each cut\'s words last changed; a bad time is refused by name', async () => {
    const ok = await call('POST', { script_check: { passed: true, problems: [], hashes: { long: SHA('a'), short: SHA('b') },
      changed_at: { long: '2026-10-12T12:00:00Z', short: '2026-10-11T19:14:16Z' } } })
    expect(ok.status).toBe(200)
    expect(ok.body.making.script_check.changed_at).toEqual({ long: '2026-10-12T12:00:00Z', short: '2026-10-11T19:14:16Z' })
    db.writes = []
    for (const changed_at of [{ long: 'yesterday' }, { wide: '2026-10-12T12:00:00Z' }, 'not an object']) {
      const bad = await call('POST', { script_check: { passed: true, problems: [], changed_at } })
      expect(bad.status).toBe(400)
      expect(bad.body.problems).toEqual(["script_check.changed_at is when each cut's words last changed: {long, short, feature}, each a time"])
    }
    expect(db.writes).toHaveLength(0)
  })

  it('a take of older words Krish said to use carries his words; words that are not his are refused', async () => {
    const words = 'Krish, 2026-10-12: a test stand-in, not his words'
    const ok = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('c')}.mp4`, script_sha256: SHA('a'), use_words: words }] })
    expect(ok.status).toBe(200)
    expect(ok.body.making.recordings[0].use_words).toBe(words)
    db.writes = []
    const bad = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('d')}.mp4`, use_words: 'use it' }] })
    expect(bad.status).toBe(400)
    expect(bad.body.problems[0]).toMatch(/use_words are Krish's own words/)
    expect(db.writes).toHaveLength(0)
  })

  it('the record\'s start is fixed on its first write and never moves as steps run again', async () => {
    const first = await call('POST', { workroom: 'https://claude.ai/artifact/first' })
    const started = first.body.making.started_at
    expect(Number.isNaN(Date.parse(started))).toBe(false)
    const again = await call('POST', { workroom: 'https://claude.ai/artifact/again', session: { url: 'https://claude.ai/code/session_x', by: 'Codex' } })
    expect(again.body.making.started_at).toBe(started)
    // A record from before started_at was kept begins at its earliest step.
    db.tables.content_ideas[0].meta.making = { workroom: { url: 'https://x.ai', at: '2026-10-10T09:00:00Z' }, pack: { folder: 'f', files: 1, packed_at: '2026-10-11T19:14:09Z' }, updated_at: '2026-10-11T19:14:09Z', by: 'Claude Code' }
    const legacy = await call('POST', { pack: { checked_parent_sha256: (await call('GET')).body.checked_article.parent_sha256, folder: 'f', checked_text_sha256: articleHash('Fixture'), pack_sha256: SHA('a'), packed_at: '2026-10-12T01:00:00Z', files: 2 } })
    expect(legacy.body.making.started_at).toBe('2026-10-10T09:00:00Z')
  })

  it('a lost race on updated_at writes nothing and answers 409 stale_row; sent again, it merges onto the fresh record', async () => {
    await call('POST', { workroom: 'https://claude.ai/artifact/first' })
    db.writes = []
    // Another write lands between the route's read and its write.
    db.beforeUpdate = () => {
      const row = db.tables.content_ideas[0]
      row.meta = { ...row.meta, making: { ...row.meta.making, publish_manager: { url: 'https://claude.ai/artifact/other', at: '2026-10-12T08:00:00Z' } } }
      row.updated_at = '2026-10-12T08:00:00Z'
    }
    const lost = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('c')}.mp4` }] })
    expect(lost.status).toBe(409)
    expect(lost.body.error).toBe('stale_row')
    expect(db.writes).toHaveLength(0)
    expect(db.tables.content_ideas[0].meta.making.recordings).toBeUndefined()
    const again = await call('POST', { recordings: [{ cut: 'long', path: `recordings/${SHA('c')}.mp4` }] })
    expect(again.status).toBe(200)
    expect(again.body.making.publish_manager.url).toBe('https://claude.ai/artifact/other')
    expect(again.body.making.recordings).toHaveLength(1)
  })

  it('keeps thumbnail options by sha256, and refuses with 409 a pick or verdict whose bytes are not the set\'s, writing nothing', async () => {
    const f = (id: string, shape: string, hex: string) => ({ shape, file: `options/${id}/thumb-${shape === 'wide' ? 'wide-1280x720' : 'tall-1080x1920'}.jpg`, sha256: hex.repeat(64) })
    const options = [{ id: 'a', note: 'proof wide', files: [f('a', 'wide', '1'), f('a', 'tall', '2')] }, { id: 'b', note: 'proof narrow', files: [f('b', 'wide', '3'), f('b', 'tall', '4')] }]
    const verdict = { reviewer: 'thumbnail-critic', reviewed_at: '2026-11-15T12:00:00Z', best: 'b', blocking: false,
      options: options.map(o => ({ id: o.id, files: o.files.map(x => ({ file: x.file, sha256: x.sha256 })), checks: Object.fromEntries(THUMB_CHECKS.map(k => [k, 'pass'])), blocking: false, findings: [] })) }
    const kept = await call('POST', { thumbnail_options: { set_sha256: setDigest(options), drawn_at: '2026-11-15T11:00:00Z', skin: null, headline: 'GOOGLE PAID $2.7B FIRST',
      options, grid_mock: { sha256: '5'.repeat(64), past_read: 0, note: 'The options are shown alone.' }, verdict } })
    expect(kept.status).toBe(200)
    expect(kept.body.making.thumbnail_options.verdict.best).toBe('b')
    db.writes = []
    const other = await call('POST', { thumbnail_options: { set_sha256: setDigest(options), pick: { option: 'b', files: options[0].files, krish_words: 'Krish, 2026-11-15: B' } } })
    expect(other.status).toBe(409)
    expect(other.body.error).toBe('thumbnail_options_unbound')
    expect(db.writes).toHaveLength(0)
    const his = await call('POST', { thumbnail_options: { set_sha256: setDigest(options), pick: { option: 'b', files: options[1].files, krish_words: 'Krish, 2026-11-15: B' } } })
    expect(his.status).toBe(200)
    expect(his.body.making.thumbnail_options.pick).toMatchObject({ option: 'b', krish_words: 'Krish, 2026-11-15: B' })
  })

  it('Krish ticks channels off from his cookie; a null clears one; an unknown channel is refused', async () => {
    const one = await call('POST', { channels: { substack: { url: 'https://makeyourmindup.substack.com/p/why-so-many-ais' }, youtube: {} } }, 'krish')
    expect(one.status).toBe(200)
    expect(one.body.making.by).toBe('Krish')
    expect(one.body.steps.find((s: Row) => s.key === 'publish')).toMatchObject({ state: 'now', note: '2 of 5 channels' })
    const two = await call('POST', { channels: { youtube: null } }, 'krish')
    expect(Object.keys(two.body.making.channels)).toEqual(['substack'])
    const bad = await call('POST', { channels: { myspace: {} } })
    expect(bad.status).toBe(400)
    expect(bad.body.problems[0]).toMatch(/unknown channel "myspace"/)
  })

  it('a posted channel marks every Inspiration card use on the piece published; a cleared channel marks none (Wave 3)', async () => {
    db.tables.card_uses = [
      { id: 'u1', card_id: 'c1', piece_id: ID, published: false },
      { id: 'u2', card_id: 'c2', piece_id: 'another-piece', published: false },
    ]
    await call('POST', { channels: { youtube: null } }, 'krish')
    expect(db.tables.card_uses.map(u => u.published)).toEqual([false, false])
    const out = await call('POST', { channels: { substack: { url: 'https://makeyourmindup.substack.com/p/why-so-many-ais' } } }, 'krish')
    expect(out.status).toBe(200)
    expect(out.body.card_uses_problem).toBeUndefined()
    expect(db.tables.card_uses.map(u => [u.id, u.published])).toEqual([['u1', true], ['u2', false]])
  })

  it('the 15-minute feature\'s two board cards record as their own channels, and never count toward the five', async () => {
    const one = await call('POST', { channels: { substack: {}, feature_youtube: { url: 'https://youtu.be/feature' }, feature_spotify: {} } }, 'krish')
    expect(one.status).toBe(200)
    expect(Object.keys(one.body.making.channels).sort()).toEqual(['feature_spotify', 'feature_youtube', 'substack'])
    expect(one.body.making.channels.feature_youtube.url).toBe('https://youtu.be/feature')
    expect(one.body.steps.find((s: Row) => s.key === 'publish')).toMatchObject({ note: '1 of 5 channels' })
  })

  it('a bad link, an empty patch and a missing piece are refused with reasons', async () => {
    expect((await call('POST', { workroom: 'http://plain' })).body.problems).toEqual(['workroom needs an https url'])
    expect((await call('POST', { nothing: 1 })).body.error).toBe('empty_patch')
    expect((await call('GET', {}, 'agent', '00000000-0000-4000-8000-000000000000')).status).toBe(404)
    expect(db.writes).toHaveLength(0)
  })
})

describe('the pure helpers', () => {
  it('parseMakingPatch drops unknown keys and names what is wrong', () => {
    const { patch, problems } = parseMakingPatch({ session: { url: 'https://claude.ai/code/session_1', by: 'Claude Code' }, pack: { files: 3 }, extra: true }, '2026-10-10T00:00:00Z')
    expect(patch.session).toMatchObject({ url: 'https://claude.ai/code/session_1', by: 'Claude Code', started_at: '2026-10-10T00:00:00Z' })
    expect(problems).toEqual(['pack needs {folder, files}'])
    expect('extra' in patch).toBe(false)
  })

  it('makingStamp: a newer record always carries a later stamp, even when this clock runs behind the last writer\'s', () => {
    expect(makingStamp({ updated_at: '2026-10-12T11:00:00.000Z' }, '2026-10-12T11:00:05.000Z')).toBe('2026-10-12T11:00:05.000Z')
    expect(makingStamp({ updated_at: '2026-10-12T11:00:05.000Z' }, '2026-10-12T11:00:05.000Z')).toBe('2026-10-12T11:00:05.001Z')
    expect(makingStamp({ updated_at: '2026-10-12T11:00:05.000Z' }, '2026-10-12T11:00:04.990Z')).toBe('2026-10-12T11:00:05.001Z')
    expect(makingStamp(null, '2026-10-12T11:00:00.000Z')).toBe('2026-10-12T11:00:00.000Z')
    const next = mergeMaking({ updated_at: '2026-10-12T11:00:05.000Z', by: 'x' }, { workroom: { url: 'https://x.ai', at: '2026-10-12T11:00:04.990Z' } }, 'Codex', '2026-10-12T11:00:04.990Z')
    expect(next.updated_at > '2026-10-12T11:00:05.000Z').toBe(true)
  })

  it('mergeMaking keeps what the patch does not mention', () => {
    const prev = mergeMaking(null, { workroom: { url: 'https://a', at: '2026-10-10T00:00:00Z' } }, 'Claude Code', '2026-10-10T00:00:00Z')
    const next = mergeMaking(prev, { publish_manager: { url: 'https://b', at: '2026-10-10T00:01:00Z' } }, 'Claude Code', '2026-10-10T00:01:00Z')
    expect(next.workroom?.url).toBe('https://a')
    expect(next.publish_manager?.url).toBe('https://b')
    expect(next.updated_at).toBe('2026-10-10T00:01:00Z')
  })

  it('every step names its owner: Claude makes, Krish records and posts, Codex produces the video', () => {
    const steps = makingSteps({ state: 'drafting', meta: {} })
    expect(Object.fromEntries(steps.map(s => [s.key, s.owner]))).toEqual({
      workroom: 'Claude', draft: 'Claude', visual_gate: 'Claude', scripts: 'Claude', pack: 'Claude', record: 'Krish', video: 'Codex', publish: 'Krish',
    })
  })

  it('makingSteps: a fact check Krish signed through is done; one line unsigned keeps it failed', () => {
    const claims = [
      { sentence: 'A checked line.', verdict: 'verified_on_file' },
      { sentence: 'Our own sum: $980.', verdict: 'unverified' },
    ]
    const signed = [{ sentence: 'Our own sum: $980.', said: 'the example is our own maths', at: 'x' }]
    const step = (fc: any) => makingSteps({ state: 'drafting', meta: { fact_check: fc } }).find(s => s.key === 'draft')!.state
    expect(step({ passed: false, blocking: 1, ran_at: 'x', claims, signed_off: signed })).toBe('done')
    expect(step({ passed: false, blocking: 1, ran_at: 'x', claims })).toBe('failed')
    expect(step({ passed: false, blocking: 1, unchecked: 1, ran_at: 'x', claims, signed_off: signed })).toBe('failed')
  })

  it('takeCounts: no hash on the take, no hash on the check, or the same script', () => {
    const check = { passed: true, checked_at: 'x', problems: [], hashes: { long: SHA('a') } }
    expect(takeCounts({ cut: 'long' }, check)).toBe(true)
    expect(takeCounts({ cut: 'long', script_sha256: SHA('a') }, check)).toBe(true)
    expect(takeCounts({ cut: 'long', script_sha256: SHA('b') }, check)).toBe(false)
    expect(takeCounts({ cut: 'short', script_sha256: SHA('b') }, check)).toBe(true)
    expect(takeCounts({ cut: 'long', script_sha256: SHA('b') }, undefined)).toBe(true)
  })

  // Ruling (Krish, 2026-11-14): the long cut's word cap lifts for a piece when the story is worth it; the narrative
  // lock says so and why. The lift rides the script check (making.py scripts, from config/long-cuts.json), and the
  // Scripts step says it first, so the board shows the length and the reason and a cut is never lifted silently.
  it('a lifted long cut is kept on the script check and named first on the Scripts step, with its length and reason', () => {
    const reason = 'Two stories meet in one company; you asked for about 8 minutes.'
    const { patch, problems } = parseMakingPatch({ script_check: { passed: true, problems: [], cuts: ['long', 'short'], long_cut: { words: 1200, reason } } }, '2026-11-14T09:00:00Z')
    expect(problems).toEqual([])
    expect(patch.script_check?.long_cut).toEqual({ words: 1200, reason })
    const note = (check: any) => makingSteps({ state: 'drafting', meta: { making: { script_check: check } } }).find(s => s.key === 'scripts')!.note
    expect(note(patch.script_check)).toBe(`long cut lifted to about 8:00 (1200 words): ${reason}; long and short`)
    expect(note({ passed: false, problems: ['long cut: too long'], checked_at: 'x', long_cut: { words: 1100, reason } })).toBe(`long cut: too long; long cut lifted to about 7:20 (1100 words): ${reason}`)
    expect(note({ passed: true, problems: [], checked_at: 'x', cuts: ['long', 'short'] })).toBe('long and short')
    for (const bad of [{ words: 825, reason }, { words: 1500, reason }, { words: 1200, reason: '' }, { words: 1200, reason: 'one\ntwo' }, 'eight minutes']) {
      const out = parseMakingPatch({ script_check: { passed: true, problems: [], long_cut: bad } }, '2026-11-14T09:00:00Z')
      expect(out.problems.some(p => /script_check\.long_cut/.test(p)), JSON.stringify(bad)).toBe(true)
      expect(out.patch.script_check).toBeUndefined()
    }
  })

  // House rule INTRO_PATTERN (Ruling, Krish, 2026-11-17): the title question each intro speaks rides the script check, bound to the words.
  it('keeps the title line each intro speaks, bound to its script hash, and refuses a malformed one', () => {
    const sha = 'a'.repeat(64)
    const { patch, problems } = parseMakingPatch({ script_check: { passed: true, problems: [], title_line: { long: { title: 'Is it AI music or is it human music?', script_sha256: sha, extra: 1 } } } }, '2026-11-17T09:00:00Z')
    expect(problems).toEqual([])
    expect(patch.script_check?.title_line).toEqual({ long: { title: 'Is it AI music or is it human music?', script_sha256: sha } })
    for (const bad of [{ long: { title: 'x', script_sha256: 'nope' } }, { huge: { title: 'x', script_sha256: sha } }, { long: { title: 'a\nb', script_sha256: sha } }, 'title']) {
      const out = parseMakingPatch({ script_check: { passed: true, problems: [], title_line: bad } }, '2026-11-17T09:00:00Z')
      expect(out.problems.some(p => /script_check\.title_line/.test(p)), JSON.stringify(bad)).toBe(true)
    }
  })

  // Ruling (Krish, 2026-11-17): a 90-second short cut that sends viewers to the 5-minute video, for one piece
  // (config/short-cuts.json). The lift rides the script check as short_cut and the Scripts step says so.
  it('a lifted short cut is kept on the script check and named on the Scripts step, with its length, close and reason', () => {
    const reason = 'A 90-second cut that sends viewers to the 5-minute video, as he asked.'
    const close = 'The full five-minute video is on my channel.'
    const { patch, problems } = parseMakingPatch({ script_check: { passed: true, problems: [], cuts: ['long', 'short'], short_cut: { words: 260, close, reason } } }, '2026-11-17T09:00:00Z')
    expect(problems).toEqual([])
    expect(patch.script_check?.short_cut).toEqual({ words: 260, close, reason })
    const note = (check: any) => makingSteps({ state: 'drafting', meta: { making: { script_check: check } } }).find(s => s.key === 'scripts')!.note
    expect(note(patch.script_check)).toBe(`short cut lifted to about 1:44 (260 words), ending on "${close}": ${reason}; long and short`)
    for (const bad of [{ words: 75, close, reason }, { words: 400, close, reason }, { words: 260, close: '', reason }, { words: 260, close, reason: '' }, { words: 260, close, reason: 'one\ntwo' }, 'ninety seconds']) {
      const out = parseMakingPatch({ script_check: { passed: true, problems: [], short_cut: bad } }, '2026-11-17T09:00:00Z')
      expect(out.problems.some(p => /script_check\.short_cut/.test(p)), JSON.stringify(bad)).toBe(true)
      expect(out.patch.script_check).toBeUndefined()
    }
  })

  it('makingSteps: only takes of an older script, on both cuts, leave Record at now', () => {
    const steps = makingSteps({ state: 'review', meta: { making: { script_check: { passed: true, checked_at: 'x', problems: [], hashes: { long: SHA('a'), short: SHA('b') } }, recordings: [
      { cut: 'long', path: 'a', at: '2026-10-12T08:00:00Z', script_sha256: SHA('c') },
      { cut: 'short', path: 'b', at: '2026-10-12T08:10:00Z', script_sha256: SHA('d') },
    ], updated_at: 'x', by: 'Recordings lane' } } })
    expect(steps.find(s => s.key === 'record')).toMatchObject({ label: 'Recorded', state: 'now', note: 'long and short cut recorded from an older script', at: '2026-10-12T08:10:00Z' })
  })

  it('makingSteps: legacy thumbnails do not qualify unreviewed video assets', () => {
    const base = { recordings: [{ cut: 'long', path: 'a', at: 'x' }, { cut: 'short', path: 'b', at: 'x' }], updated_at: 'x', by: 'Codex' }
    const twoLong = makingSteps({ state: 'review', meta: { making: { ...base, video_assets: [
      { cut: 'long', name: 'first render', path: 'long-1.mp4', at: '2026-10-12T09:00:00Z' },
      { cut: 'long', name: 'second render', path: 'long-2.mp4', at: '2026-10-12T10:00:00Z', thumbnail: { path: 'wide.jpg' } },
      { cut: 'short', name: 'Shorts video', path: 'short.mp4', at: '2026-10-12T10:00:00Z', thumbnail: { path: 'tall.jpg' } },
    ] } } })
    expect(twoLong.find(s => s.key === 'video')).toMatchObject({ state: 'now', note: 'long and short cut still to produce', at: '2026-10-12T10:00:00Z' })
  })

  it('a published piece with every channel is done', () => {
    const channels = Object.fromEntries(['substack', 'youtube', 'shorts', 'tiktok', 'reels', 'linkedin'].map(c => [c, { posted_at: '2026-10-10T03:00:00Z' }]))
    const steps = makingSteps({ state: 'published', meta: { fact_check: { status: 'passed' }, making: { channels, updated_at: 'x', by: 'Krish' } } })
    expect(steps.find(s => s.key === 'publish')).toMatchObject({ state: 'done', note: '5 of 5 channels' })
  })

  it('the Substack post alone (state published) leaves the publish step open until the reposts are ticked', () => {
    const substack = { substack: { url: 'https://home.makeyourmindup.ai/p/x', posted_at: '2026-10-16T13:00:00Z' } }
    const one = makingSteps({ state: 'published', meta: { making: { channels: substack, updated_at: 'x', by: 'publish watcher' } } })
    expect(one.find(s => s.key === 'publish')).toMatchObject({ state: 'now', note: 'Substack is out; 1 of 5 channels' })
    const three = makingSteps({ state: 'published', meta: { making: { channels: { ...substack, youtube: { posted_at: 'x' }, shorts: { posted_at: 'x' } }, updated_at: 'x', by: 'Krish' } } })
    expect(three.find(s => s.key === 'publish')).toMatchObject({ state: 'now', note: 'Substack is out; 3 of 5 channels' })
    // Published by any route counts as Substack's tick, and only Substack's.
    const bare = makingSteps({ state: 'published', meta: { making: { channels: { youtube: { posted_at: 'x' }, shorts: { posted_at: 'x' }, tiktok: { posted_at: 'x' }, reels: { posted_at: 'x' } }, updated_at: 'x', by: 'Krish' } } })
    expect(bare.find(s => s.key === 'publish')).toMatchObject({ state: 'done', note: '5 of 5 channels' })
  })

  it('the standing five close the publish step; LinkedIn and WhatsApp never stand in for TikTok', () => {
    const five = Object.fromEntries(['substack', 'youtube', 'shorts', 'tiktok', 'reels'].map(c => [c, { posted_at: 'x' }]))
    expect(makingSteps({ state: 'approved', meta: { making: { channels: five, updated_at: 'x', by: 'Krish' } } }).find(s => s.key === 'publish')?.state).toBe('done')
    const { tiktok: _t, ...four } = five
    expect(makingSteps({ state: 'approved', meta: { making: { channels: { ...four, linkedin: { posted_at: 'x' }, whatsapp: { posted_at: 'x' } }, updated_at: 'x', by: 'Krish' } } }).find(s => s.key === 'publish')?.state).toBe('now')
  })
})

// Teleprompter: where each cut's script is in Krish's teleprompter.com
// account. Krish, 2026-10-12: "Also note that Descript is permanently gone,
// teleprompter.com is permanently in, connected via MCP here", and of the
// automatic send: "One script per cut, in a folder per piece (e.g. "Mon 12
// Oct follow.the.money"). When the words change, the same script is updated
// in place. Nothing is ever deleted." Written by
// scripts/post-pack/teleprompter_send.py record; it never holds a step back.
const FOLDER = '86B6F74B-2F8A-4477-AE44-8DA1119D1CD9'
const NAME = 'Mon 12 Oct follow.the.money - Who gets paid for AI songs'
const LONG = { id: '45F414D8-31E1-4B2D-BBE4-44EBA042B346', title: 'Mon 12 Oct - 3-minute - Who gets paid for AI songs' }
const SHORT = { id: 'ED3DE98A-7158-4448-A622-A2A5115FFA83', title: 'Mon 12 Oct - 90-second - Who gets paid for AI songs' }
function sentCut(ids: typeof LONG, sha: string, extra: Row = {}): Row {
  return { script_id: ids.id, title: ids.title, script_sha256: sha, sent_at: '2026-10-12T15:34:07Z', by: 'Claude Code', ...extra }
}
const scriptsNote = (out: { body: Row }) => out.body.steps.find((s: Row) => s.key === 'scripts')

describe('Teleprompter on the making record', () => {
  it('a cut sent is recorded in the piece\'s folder; the other cut merges beside it; the Scripts step says so and stays done', async () => {
    await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') } } })
    const one = await call('POST', { by: 'Claude Code', teleprompter: { folder_id: FOLDER, folder_name: NAME, cuts: { long: sentCut(LONG, SHA('a')) } } })
    expect(one.status).toBe(200)
    expect(one.body.making.teleprompter).toEqual({ folder_id: FOLDER, folder_name: NAME, cuts: { long: sentCut(LONG, SHA('a')) } })
    expect(scriptsNote(one)).toMatchObject({ state: 'done', note: 'long and short; not in Teleprompter yet for the short cut' })
    // The folder is kept when a later send does not name its name.
    const two = await call('POST', { teleprompter: { folder_id: FOLDER, cuts: { short: sentCut(SHORT, SHA('b')) } } })
    expect(two.body.making.teleprompter).toMatchObject({ folder_id: FOLDER, folder_name: NAME })
    expect(Object.keys(two.body.making.teleprompter.cuts)).toEqual(['long', 'short'])
    expect(scriptsNote(two)).toMatchObject({ state: 'done', note: 'long and short; in Teleprompter' })
    // The short words change: the step stays done and says Teleprompter has the older ones.
    const changed = await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('c') } } })
    expect(scriptsNote(changed)).toMatchObject({ state: 'done', note: 'long and short; Teleprompter has an older script for the short cut' })
    expect(changed.body.steps.filter((s: Row) => s.state === 'now').map((s: Row) => s.key)).toEqual(['workroom'])
  })

  it('a send that failed is recorded with what Teleprompter said, on its script or alone, and said on the step', async () => {
    await call('POST', { script_check: { passed: true, problems: [], hashes: { long: SHA('a'), short: SHA('b') } } })
    const alone = await call('POST', { teleprompter: { cuts: { short: { error: 'HTTP 503', by: 'Claude Code' } } } })
    expect(alone.status).toBe(200)
    expect(alone.body.making.teleprompter.cuts.short).toMatchObject({ error: 'HTTP 503', by: 'Claude Code' })
    expect(alone.body.making.teleprompter.folder_id).toBeUndefined()
    // create_folder worked, then create_script failed: the folder is kept, so no second one is made.
    const folder = await call('POST', { teleprompter: { folder_id: FOLDER, folder_name: NAME, cuts: { short: { error: 'HTTP 500 on create_script', by: 'Claude Code' } } } })
    expect(folder.body.making.teleprompter).toMatchObject({ folder_id: FOLDER, folder_name: NAME })
    const kept = await call('POST', { teleprompter: { folder_id: FOLDER, cuts: { long: sentCut(LONG, SHA('a'), { error: 'HTTP 503', failed_at: '2026-10-12T15:40:00Z' }) } } })
    expect(kept.body.making.teleprompter.cuts.long).toMatchObject({ script_id: LONG.id, error: 'HTTP 503', failed_at: '2026-10-12T15:40:00Z' })
    expect(scriptsNote(kept)).toMatchObject({ state: 'done', note: 'the Teleprompter send failed' })
    expect(teleprompterStates(kept.body.making)).toEqual({ long: 'failed', short: 'failed' })
  })

  it('bad ids and names are refused by name, and nothing is written', async () => {
    const bad: Array<[Row, string]> = [
      [{ folder_id: FOLDER.toLowerCase(), cuts: { long: sentCut(LONG, SHA('a')) } }, "teleprompter.folder_id is the folder's id, an uppercase UUID"],
      [{ folder_id: FOLDER, folder_name: 'x'.repeat(201), cuts: { long: sentCut(LONG, SHA('a')) } }, "teleprompter.folder_name is the folder's name, one line of at most 200 characters"],
      [{ folder_id: FOLDER, cuts: {} }, 'teleprompter.cuts needs the long or short cut'],
      [{ folder_id: FOLDER, cuts: { wide: sentCut(LONG, SHA('a')) } }, 'unknown cut "wide" in teleprompter.cuts (long, short, feature)'],
      [{ folder_id: FOLDER, cuts: { long: sentCut(LONG, SHA('a'), { script_id: LONG.id.toLowerCase() }) } }, "teleprompter.cuts.long.script_id is the script's id, an uppercase UUID"],
      [{ folder_id: FOLDER, cuts: { long: sentCut(LONG, SHA('a'), { title: 'one\ntwo' }) } }, "teleprompter.cuts.long.title is the script's title, one line of at most 200 characters"],
      [{ folder_id: FOLDER, cuts: { long: sentCut(LONG, 'abc') } }, 'teleprompter.cuts.long.script_sha256 is the sha256 of the words the script holds, 64 lowercase hex characters'],
      [{ folder_id: FOLDER, cuts: { long: { by: 'Claude Code' } } }, 'teleprompter.cuts.long needs script_id, title and script_sha256, or the error that stopped the send'],
      [{ cuts: { long: sentCut(LONG, SHA('a')) } }, 'teleprompter needs folder_id, the folder its scripts are in'],
    ]
    for (const [teleprompter, problem] of bad) {
      const out = await call('POST', { teleprompter })
      expect(out.status).toBe(400)
      expect(out.body.problems).toEqual([problem])
    }
    // One good cut beside a bad one: nothing is written.
    const half = await call('POST', { teleprompter: { folder_id: FOLDER, cuts: { long: sentCut(LONG, SHA('a')), short: sentCut(SHORT, 'x') } } })
    expect(half.status).toBe(400)
    expect(db.writes).toHaveLength(0)
  })

  it('cuts merge cut by cut and the folder stays; nothing on the record is ever dropped', () => {
    const now = '2026-10-12T15:40:00Z'
    const first = mergeMaking(null, { teleprompter: { folder_id: FOLDER, folder_name: NAME, cuts: { long: sentCut(LONG, SHA('a')) as any } } }, 'Claude Code', now)
    const same = mergeMaking(first, { teleprompter: { folder_id: FOLDER, cuts: { short: sentCut(SHORT, SHA('b')) as any } } }, 'Claude Code', now)
    expect(same.teleprompter).toEqual({ folder_id: FOLDER, folder_name: NAME, cuts: { long: sentCut(LONG, SHA('a')), short: sentCut(SHORT, SHA('b')) } })
    const failed = mergeMaking(same, { teleprompter: { cuts: { short: { error: 'HTTP 503', sent_at: now, by: 'Codex' } as any } } }, 'Codex', now)
    expect(failed.teleprompter).toMatchObject({ folder_id: FOLDER, folder_name: NAME })
    expect(Object.keys(failed.teleprompter!.cuts)).toEqual(['long', 'short'])
  })

  it('teleprompterStates and teleprompterNote: nothing before the scripts pass with hashes; every state named, the cut named when only one is so', () => {
    const check = { passed: true, checked_at: 'x', problems: [], hashes: { long: SHA('a'), short: SHA('b') } }
    const cuts = (long: Row | undefined, short: Row | undefined) => ({ folder_id: FOLDER, cuts: { ...(long ? { long } : {}), ...(short ? { short } : {}) } }) as any
    expect(teleprompterStates({ script_check: { ...check, passed: false } })).toEqual({})
    expect(teleprompterStates({ script_check: { passed: true, checked_at: 'x', problems: [] } })).toEqual({})
    expect(teleprompterNote({ script_check: { passed: true, checked_at: 'x', problems: [] }, teleprompter: cuts(sentCut(LONG, SHA('a')), undefined) })).toBe('')
    expect(teleprompterNote({ script_check: check })).toBe('not in Teleprompter yet')
    expect(teleprompterNote({ script_check: check, teleprompter: cuts(sentCut(LONG, SHA('c')), sentCut(SHORT, SHA('d'))) })).toBe('Teleprompter has an older script')
    expect(teleprompterStates({ script_check: check, teleprompter: cuts(sentCut(LONG, SHA('c')), { error: 'HTTP 503', sent_at: 'x', by: 'y' }) })).toEqual({ long: 'older', short: 'failed' })
    expect(teleprompterNote({ script_check: check, teleprompter: cuts(sentCut(LONG, SHA('c')), { error: 'HTTP 503', sent_at: 'x', by: 'y' }) }))
      .toBe('Teleprompter has an older script for the long cut; the Teleprompter send failed for the short cut')
    const steps = makingSteps({ state: 'review', meta: { making: { script_check: { ...check, cuts: ['long', 'short'] }, updated_at: 'x', by: 'Claude Code' } } })
    expect(steps.find(s => s.key === 'scripts')).toMatchObject({ state: 'done', note: 'long and short; not in Teleprompter yet' })
    // A check from before the hashes says nothing about Teleprompter.
    const old = makingSteps({ state: 'review', meta: { making: { script_check: { passed: true, checked_at: 'x', problems: [], cuts: ['long', 'short'] }, updated_at: 'x', by: 'Claude Code' } } })
    expect(old.find(s => s.key === 'scripts')!.note).toBe('long and short')
  })
})

// Descript was retired on 2026-10-12 (Krish: "Descript is permanently gone").
describe('the retired Descript field', () => {
  it('a record written before still parses and keeps its descript field, which nothing says anything about', async () => {
    const old = { drive_id: 'd8b77ba9-0c95-4b7b-8964-2f5b888c0b78', cuts: { long: { project_id: '16aa1f87-c054-4115-a11c-4342def815e5', script_sha256: SHA('a'), sent_at: 'x', by: 'Claude Code' } } }
    db.tables.content_ideas[0]!.meta = { ...db.tables.content_ideas[0]!.meta, making: { script_check: { passed: true, checked_at: 'x', problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') } }, descript: old, updated_at: '2026-10-12T15:00:00Z', by: 'Claude Code' } }
    const read = await call('GET')
    expect(read.status).toBe(200)
    expect(read.body.making.descript).toEqual(old)
    expect(scriptsNote(read).note).toBe('long and short; not in Teleprompter yet')
    expect(JSON.stringify(read.body.steps)).not.toMatch(/descript/i)
    const after = await call('POST', { teleprompter: { folder_id: FOLDER, cuts: { long: sentCut(LONG, SHA('a')) } } })
    expect(after.body.making.descript).toEqual(old)
  })

  it('a descript patch is refused, saying what replaced it', async () => {
    const out = await call('POST', { descript: { drive_id: 'd8b77ba9-0c95-4b7b-8964-2f5b888c0b78', cuts: {} } })
    expect(out.status).toBe(400)
    expect(out.body.problems[0]).toMatch(/^descript was retired on 2026-10-12 .*record the Teleprompter send in teleprompter$/)
  })
})

// The read-back (house rule R7, Krish, 2026-10-12: "Every single script
// should be understandable by a 12-year-old"), kept on the scripts' check.
describe('the read-back on the script check', () => {
  const readBack = (sha: string, extra: Row = {}) => ({ script_sha256: sha, at: '2026-10-12T15:55:00Z', by: 'Claude Code', readers: ['reader A, a fresh subagent', 'reader B, a fresh subagent'], found: 'nothing lost', ...extra })
  it('a pass is kept with who read it, when and "nothing lost"; the step is unchanged', async () => {
    const out = await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') }, read_back: { long: readBack(SHA('a')) } } })
    expect(out.status).toBe(200)
    expect(out.body.making.script_check.read_back).toEqual({ long: readBack(SHA('a')) })
    expect(scriptsNote(out)).toMatchObject({ state: 'done' })
  })
  it('one reader, something lost, or another cut is refused by name', async () => {
    for (const read_back of [{ long: readBack(SHA('a'), { readers: ['only one'] }) }, { long: readBack(SHA('a'), { found: 'two words' }) }, { wide: readBack(SHA('a')) }, { long: readBack('abc') }]) {
      const out = await call('POST', { script_check: { passed: true, problems: [], hashes: { long: SHA('a') }, read_back } })
      expect(out.status).toBe(400)
      expect(out.body.problems[0]).toMatch(/^script_check\.read_back is each cut's read-back/)
    }
  })
  // Krish's own sign-off (Krish, 2026-10-14: "Fix it in the engine"), kept as his, never as "nothing lost".
  const signOff = (sha: string, extra: Row = {}) => ({ script_sha256: sha, at: '2026-10-14T12:00:00Z', by: 'Claude Code', readers: [], found: 'approved by Krish', krish_words: 'Krish, 2026-10-14: all looks good', ...extra })
  it('Krish\'s sign-off is kept with his words, with or without readers', async () => {
    const out = await call('POST', { script_check: { passed: true, problems: [], cuts: ['long', 'short'], hashes: { long: SHA('a'), short: SHA('b') }, read_back: { long: signOff(SHA('a')), short: signOff(SHA('b'), { readers: ['reader A: nothing lost'] }) } } })
    expect(out.status).toBe(200)
    expect(out.body.making.script_check.read_back).toEqual({ long: signOff(SHA('a')), short: signOff(SHA('b'), { readers: ['reader A: nothing lost'] }) })
  })
  it('keeps readers_skipped on his sign-off, so making.py --skip-readers survives the engine (F45)', async () => {
    const out = await call('POST', { script_check: { passed: true, problems: [], cuts: ['long'], hashes: { long: SHA('a') }, read_back: { long: signOff(SHA('a'), { readers_skipped: true, krish_words: 'Krish, 2026-11-09: skip the readers' }) } } })
    expect(out.status).toBe(200)
    expect(out.body.making.script_check.read_back.long).toMatchObject({ found: 'approved by Krish', readers: [], readers_skipped: true })
  })
  it('a sign-off without his words, or words that are not his, is refused', async () => {
    for (const read_back of [{ long: signOff(SHA('a'), { krish_words: undefined }) }, { long: signOff(SHA('a'), { krish_words: 'all looks good' }) }]) {
      const out = await call('POST', { script_check: { passed: true, problems: [], hashes: { long: SHA('a') }, read_back } })
      expect(out.status).toBe(400)
      expect(out.body.problems[0]).toMatch(/^script_check\.read_back is each cut's read-back/)
    }
  })
})

describe('the GET carries the piece\'s series', () => {
  it('lane_slot, so making.py scripts can pass the series on to the story check (the series line itself is retired, SERIES_OPENER, 2026-10-21)', async () => {
    db.tables.content_ideas[0]!.lane_slot = 'mind_the_gap'
    expect((await call('GET')).body.lane_slot).toBe('mind_the_gap')
    delete db.tables.content_ideas[0]!.lane_slot
    expect((await call('GET')).body.lane_slot).toBeNull()
  })
})

// The choices under test (Rulings, Krish, 2026-10-29: "we need to test and
// learn"): each piece records which opening, lead picture and big-moment
// sound it used, so a retrospective can join them to engagement. A record,
// never a gate: the steps do not change.
describe('the choices under test on the making record', () => {
  it('are kept choice by choice, with when; recording the sound later keeps the others; the steps are unchanged', async () => {
    const before = (await call('GET')).body.steps
    const one = await call('POST', { production_choices: { opening: 'hook_is_intro', lead_picture: 'story_object' } })
    expect(one.status).toBe(200)
    expect(one.body.making.production_choices).toMatchObject({ opening: 'hook_is_intro', lead_picture: 'story_object' })
    expect(Date.parse(one.body.making.production_choices.at)).not.toBeNaN()
    expect(one.body.steps).toEqual(before)
    const two = await call('POST', { production_choices: { big_moment_sound: 'none', at: '2026-11-02T03:00:00Z' } })
    expect(two.body.making.production_choices).toEqual({ opening: 'hook_is_intro', lead_picture: 'story_object', big_moment_sound: 'none', at: '2026-11-02T03:00:00Z' })
    const three = await call('POST', { production_choices: { lead_picture: 'series_picture' } })
    expect(three.body.making.production_choices).toMatchObject({ opening: 'hook_is_intro', lead_picture: 'series_picture', big_moment_sound: 'none' })
    // The opening's default from 2026-11-05 (Krish: "I think it should go at the start of the longer wide videos
    // 100%,"): the sting on the wide cut, the hook on the tall cut, recorded in the same field; the others are kept.
    const four = await call('POST', { production_choices: { opening: 'sting_wide_hook_tall' } })
    expect(four.status).toBe(200)
    expect(four.body.making.production_choices).toMatchObject({ opening: 'sting_wide_hook_tall', lead_picture: 'series_picture', big_moment_sound: 'none' })
  })

  it('an unknown choice, a value that is not an option name, or no choice at all is refused by name, and nothing is written', async () => {
    for (const [production_choices, problem] of [
      [{ intro: 'hook_is_intro' }, /^unknown production choice "intro"/],
      [{ opening: 'The hook is the intro' }, /^production_choices\.opening is the option used/],
      [{ opening: 'hook_is_intro', lead_picture: 7 }, /^production_choices\.lead_picture is the option used/],
      [{}, /^production_choices needs at least one of opening, lead_picture, big_moment_sound$/],
      ['hook_is_intro', /^production_choices needs at least one of/],
    ] as const) {
      const out = await call('POST', { production_choices })
      expect(out.status).toBe(400)
      expect(out.body.problems[0]).toMatch(problem)
    }
    expect(db.writes).toHaveLength(0)
  })

  it('parseMakingPatch and mergeMaking: the option names only; a patch keeps what it does not mention', () => {
    const { patch, problems } = parseMakingPatch({ production_choices: { opening: 'story_card', at: '2026-11-02T03:00:00Z' } }, '2026-11-02T04:00:00Z')
    expect(problems).toEqual([])
    expect(patch.production_choices).toEqual({ opening: 'story_card', at: '2026-11-02T03:00:00Z' })
    const prev = mergeMaking(null, { production_choices: { lead_picture: 'story_object', at: '2026-11-01T20:00:00Z' } }, 'Claude Code', '2026-11-01T20:00:00Z')
    const next = mergeMaking(prev, patch, 'Claude Code', '2026-11-02T04:00:00Z')
    expect(next.production_choices).toEqual({ lead_picture: 'story_object', opening: 'story_card', at: '2026-11-02T03:00:00Z' })
  })
})

describe('the lines for the final review on the making record', () => {
  // Ruling (Krish, 2026-11-19): no approvals during production. What the session chose lands as one line each on the
  // final review (config/ve/asks.json), where he changes any of it in one press.
  it('keeps one line per choice, the newer replacing the older, and refuses a line that is not one line', () => {
    const first = parseMakingPatch({ for_final_review: [{ key: 'thumbnail', line: 'Thumbnail: option B, the critic\'s best' }, { key: 'title', line: 'YouTube title: Who pays for AI songs' }] }, '2026-11-19T10:00:00Z')
    expect(first.problems).toEqual([])
    const prev = mergeMaking(null, first.patch, 'Claude Code', '2026-11-19T10:00:00Z')
    const again = parseMakingPatch({ for_final_review: { key: 'thumbnail', line: 'Thumbnail: option A after the repair round' } }, '2026-11-19T11:00:00Z')
    const next = mergeMaking(prev, again.patch, 'Claude Code', '2026-11-19T11:00:00Z')
    expect(next.for_final_review?.map(l => [l.key, l.line])).toEqual([
      ['title', 'YouTube title: Who pays for AI songs'],
      ['thumbnail', 'Thumbnail: option A after the repair round'],
    ])
    expect(parseMakingPatch({ for_final_review: [{ key: 'Thumb nail', line: 'x' }] }, '2026-11-19T11:00:00Z').problems[0]).toMatch(/key/)
    const twoLines = parseMakingPatch({ for_final_review: [{ key: 'title', line: 'one\ntwo' }] }, '2026-11-19T11:00:00Z')
    expect(twoLines.problems[0]).toMatch(/one line/)
    expect(twoLines.patch.for_final_review).toBeUndefined()
  })

  it('the making route keeps the lines and the steps do not move', async () => {
    const before = (await call('GET')).body.steps
    const out = await call('POST', { for_final_review: [{ key: 'speed', line: 'Short cut at 1.05x, the recipe default' }] })
    expect(out.status).toBe(200)
    expect(out.body.making.for_final_review).toMatchObject([{ key: 'speed', line: 'Short cut at 1.05x, the recipe default' }])
    expect(out.body.steps).toEqual(before)
  })
})
