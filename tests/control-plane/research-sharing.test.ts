import { afterEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync } from 'node:fs'
import { approval, withApprovals } from './_approvals'

// Who may read each research document (docs/DRIVE.md, "Who may read what"; Ruling, Krish, 2027-01-02: CTRL, mind/make and
// Make Your Mind Up "are all part of one venture and knowledge should be treated as such"). The rules are the database's
// (supabase/migrations/20270104090000_research_knowledge_groups.sql, held by tests/research-groups-db.mjs). This holds the
// routes to them: who is asking, what each reader is refused, and that a private document is copied, embedded and carried
// nowhere, is on no working set and is named in no prompt. The database is a fixture, and every document is made up.

const ENGINE = 'eot_' + 'f'.repeat(40)
const CODE = 'research-sharing-test'
process.env.ENGINE_OPERATOR_TOKEN = ENGINE
process.env.ACCESS_CODE = CODE
process.env.SUPABASE_URL = 'https://store.example'
process.env.SUPABASE_SERVICE_ROLE_KEY = 'not-a-key'

// The one route that takes the client as it is, not as an argument, reads whatever store a test puts here.
const live = vi.hoisted(() => ({ db: null as any }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: { rpc: (...a: unknown[]) => live.db.rpc(...a), from: (t: string) => live.db.from(t) } }))

const { createFindHandler, parseFindQuery } = await import('../../apps/control-plane/api/research-library/find.js')
const { createStoreHandler } = await import('../../apps/control-plane/api/content-ideas/store.js')
const { createSessionsHandler } = await import('../../apps/control-plane/api/content-ideas/sessions.js')
const { PRIVATE_TITLE, WORKING_SET_MAX, addText, carryResearch } = await import('../../apps/control-plane/api/_pieceStore.js')
const { inLibrary } = await import('../../apps/control-plane/api/_researchLibrary.js')
const { storeSource } = await import('../../apps/control-plane/api/_researchLibraryGoogle.js')
const { supabaseChunkStore } = await import('../../apps/control-plane/api/_researchChunks.js')
const { default: pieceMaterials } = await import('../../apps/control-plane/api/content-ideas/[id]/materials.js')
const { default: pieces } = await import('../../apps/control-plane/api/content-ideas.js')
const { default: researchTopic } = await import('../../apps/control-plane/api/content-ideas/research-topic.js')
const { createBoardHandler } = await import('../../apps/control-plane/api/board/_handler.js')
const { buildView } = await import('../../apps/control-plane/api/board/_view.js')
const WRITERS = Object.fromEntries(await Promise.all(['chat', 'final-pass', 'channel-cut', 'video-script', 'package', 'revise'].map(async w => [w, (await import(`../../apps/control-plane/api/content-ideas/[id]/${w}.ts`)).default]))) as Record<string, never>

type Body = Record<string, any>
const WEEK = '2026-12-28'
const PIECE = '8287846b-6618-4a19-9fb8-23ad4eca2718'
const sha = (s: string) => createHash('sha256').update(s).digest('hex')
const idOf = (n: number) => `${String(n).padStart(8, '0')}-1111-4111-8111-111111111111`

/** The groups as the migration registers them: the three ventures and their shelves in one, the book and Heartside each alone. */
const GROUPS: Record<string, string> = { publication: 'mindmake_group', mindmake: 'mindmake_group', mm_ctrl: 'mindmake_group', heartside: 'heartside', 'shelf:mindmake': 'mindmake_group', 'shelf:ctrl': 'mindmake_group', 'shelf:book': 'book' }
/** A shelf of the three's that is switched off: it may not ask, and its documents keep their group. */
const HOMES: Record<string, string> = { ...GROUPS, 'shelf:switched_off': 'mindmake_group' }

/** A row of the store. `place` is a piece, a day, venture:<slug> or shelf:<slug>. */
const row = (n: number, place: string, sharing: string, text = `Words ${n}.`, over: Body = {}): Body => ({
  id: idOf(n), scope: place, piece_id: place === PIECE ? PIECE : null, venture: place.startsWith('venture:') ? place.slice(8) : null, shelf: place.startsWith('shelf:') ? place.slice(6) : null,
  material_key: `k${n}`, version: 1, kind: 'research', role: 'research', title: `Document ${n}`, note: null, sha256: sha(text), text_sha256: sha(text), bytes: text.length, storage: 'text',
  added_by: 'Claude Code', added_at: `2026-12-22T18:00:${String(n).padStart(2, '0')}Z`, at: `2026-12-22T18:00:${String(n).padStart(2, '0')}Z`, archived_at: null, sharing, content: text, ...over,
})

/** The store: its rows through the client's own filters, and the few functions the routes call. As in the database, the
 *  same words in the same place are one document, private always lands on it, and the label an answer carries is private
 *  when the words are private anywhere. */
function store(rows: Body[], ideas: Body[] = []) {
  const puts: Body[] = [], archived: string[] = []
  const held = (m: Body) => (rows.some(r => r.sha256 === m.sha256 && r.sharing === 'private') ? { ...m, sharing: 'private' } : m)
  const put = (p: Body) => {
    puts.push(p)
    const scope = p.piece_id ?? (p.shelf ? `shelf:${p.shelf}` : p.venture ? `venture:${p.venture}` : `day:${p.week}/${p.day}`), text = p.content ?? p.url, key = p.material_key ?? `sha:${sha(text)}`
    const last = rows.find(r => r.scope === scope && r.material_key === key)
    if (last && last.sha256 === sha(text)) {
      if (p.sharing === 'private') last.sharing = 'private'
      return { ok: true, duplicate: true, material: held(last), not_taken: ['drive_file_id', 'original_date', 'url'].filter(c => p[c] && last[c] !== p[c]) }
    }
    if (last && p.base_version !== last.version) return { ok: false, error: 'version_conflict', current: held(last) }
    const filed = row(900 + puts.length, scope, p.sharing ?? 'group', text, { material_key: key, storage: p.storage, kind: p.kind, role: p.role, title: p.title, note: p.note, url: p.url ?? null, drive_file_id: p.drive_file_id ?? null, original_date: p.original_date ?? null })
    rows.push(filed)
    return { ok: true, duplicate: false, material: held(filed), not_taken: [] }
  }
  const db: any = {
    puts, ideas, archived,
    rpc: async (fn: string, a: Body) => {
      if (fn === 'research_group_of_asker') return { data: a.p_venture === 'none' ? '' : GROUPS[a.p_shelf ? `shelf:${a.p_shelf}` : a.p_venture] ?? null, error: null }
      if (fn === 'research_group_of_home') return { data: HOMES[a.p_shelf ? `shelf:${a.p_shelf}` : a.p_venture] ?? null, error: null }
      if (fn === 'board_overlay') return { data: { sessions: [], fields: [], events: [], materials: rows.filter(r => a.p_pieces.includes(r.scope) || r.scope.startsWith(`day:${a.p_week}/`)).map(held) }, error: null }
      if (fn === 'board_material_put') return { data: put(a.p), error: null }
      if (fn === 'board_material_archive') { archived.push(a.p_id); return { data: { ok: true, material: rows.find(r => r.id === a.p_id) }, error: null } }
      if (fn === 'board_capture_materials') return { data: 0, error: null }
      return { data: null, error: { message: 'not here' } }
    },
    from: (table: string) => {
      const where: Array<(r: Body) => boolean> = []
      let patch: Body | null = null, window: [number, number] = [0, Infinity]
      const all = (): Body[] => table === 'piece_materials' ? rows : table === 'content_ideas' ? ideas : table === 'material_texts' ? rows.map(r => ({ sha256: r.text_sha256, content: r.content })) : []
      const done = () => { const got = all().filter(r => where.every(w => w(r))); if (patch) for (const r of got) Object.assign(r, patch); return got.slice(window[0], window[1]) }
      // A row read is a copy, as it is from the database: what lands on the piece afterwards is not in it.
      const one = async () => ({ data: structuredClone(done()[0] ?? null), error: null })
      const q: any = {
        select: () => q, order: () => q, or: () => q, single: one, maybeSingle: one,
        eq: (c: string, v: unknown) => { where.push(r => r[c] === v); return q },
        is: (c: string, v: unknown) => { where.push(r => (r[c] ?? null) === v); return q },
        in: (c: string, vs: unknown[]) => { where.push(r => vs.includes(r[c])); return q },
        not: (c: string, _op: string, like: string) => { where.push(r => !String(r[c]).startsWith(like.slice(0, -1))); return q },
        limit: (n: number) => { window = [0, n]; return q }, range: (a: number, b: number) => { window = [a, b + 1]; return q },
        update: (p: Body) => { patch = p; return q },
        then: (ok: (r: unknown) => unknown) => Promise.resolve({ data: done(), error: null }).then(ok),
      }
      return q
    },
  }
  return db
}

const KEY = { authorization: `Bearer ${ENGINE}` }, HIS = { cookie: `cc_access=${sha(CODE)}` }
async function call(handler: (req: never, res: never) => unknown, query: Body, headers: Body = KEY, body?: Body, method = body ? 'POST' : 'GET') {
  const res: any = { statusCode: 200, body: undefined as any, setHeader: () => res, writeHead: () => res, write: () => true, end: () => res, redirect: (code: number, to: string) => { res.statusCode = code; res.body = { to }; return res } }
  res.status = (c: number) => { res.statusCode = c; return res }
  res.json = (b: unknown) => { res.body = b; return res }
  await handler({ method, query, headers, body } as never, res as never)
  return res as { statusCode: number; body: any }
}

describe('finding research as a project', () => {
  const HIT = { material_id: idOf(1), scope: 'shelf:mindmake', shelf: 'mindmake', venture: null, piece_id: null, title: 'A buyer study', kind: 'research', version: 1, bytes: '84', rank: '0.2', snippet: 'a «buyer»',
    sharing: 'group', knowledge_group: 'mindmake_group', relation: 'group', home: 'shelf', home_slug: 'mindmake', home_label: 'mind/make research', url: 'https://example.org/study', source_ref: 'drive:abc', drive_file_id: 'abc', original_date: '2026-03-01' }
  const REACH = { knowledge_group: 'mindmake_group', own: '12', in_group: '400', shared: '3' }
  type Answer = { data: unknown; error: { message: string } | null }
  type Calls = Array<{ fn: string; args: Body }>
  const ok = (data: unknown): Answer => ({ data, error: null })
  const down: Answer = { data: null, error: { message: 'the function does not exist' } }
  /** A search over these answers, each by the name of its function; the rest answer as they do for one result. */
  const finder = (answers: Body = {}, calls: Calls = []) => createFindHandler(async () => ({ rpc: async (fn: string, args: Body) => {
    calls.push({ fn, args })
    return answers[fn] ?? ({ research_find_for: ok([HIT]), research_reach_of: ok([REACH]), research_size_of_shelf: ok(args.p_shelf === 'ctrl' ? 7 : null) } as Body)[fn] ?? store([]).rpc(fn, args)
  } }) as never) as never

  it('takes one asker, a venture or a shelf, and refuses both, a blank one, a bad one, and one beside a venture or a shelf', () => {
    expect(parseFindQuery({ q: 'buyers', asker: ' MM_CTRL ' })).toMatchObject({ asker: { venture: 'mm_ctrl', shelf: null } })
    expect(parseFindQuery({ q: 'buyers', asker_shelf: 'book' })).toMatchObject({ asker: { venture: null, shelf: 'book' } })
    expect(parseFindQuery({ q: 'buyers' })).not.toHaveProperty('asker')
    for (const bad of [{ asker: 'mindmake', asker_shelf: 'book' }, { asker: '' }, { asker_shelf: ' ' }, { asker: 'Mind Make' }, { asker: 'mindmake', venture: 'mindmake' }, { asker: 'mindmake', shelf: 'ctrl' }, { asker_shelf: 'book', venture: 'publication' }]) {
      expect(parseFindQuery({ q: 'buyers', ...bad })).toBeNull()
    }
  })

  it('asks once for everything the asker may be given, and says who asked, what was searched and whose each result is', async () => {
    const calls: Calls = []
    const r = await call(finder({}, calls), { q: 'buyers', asker: 'mm_ctrl', limit: '5', kinds: 'research' })
    expect(r.statusCode).toBe(200)
    expect(calls).toEqual([
      { fn: 'research_group_of_asker', args: { p_venture: 'mm_ctrl', p_shelf: null } },
      { fn: 'research_find_for', args: { p_query: 'buyers', p_limit: 5, p_since: null, p_kinds: ['research'], p_fresh: null, p_asker_venture: 'mm_ctrl', p_asker_shelf: null, p_only_shelf: null } },
      { fn: 'research_reach_of', args: { p_asker_venture: 'mm_ctrl', p_asker_shelf: null } },
    ])
    expect(r.body.asker).toEqual({ venture: 'mm_ctrl', shelf: null, group: 'mindmake_group' })
    expect(r.body.searched).toMatchObject({ own: 12, group: 400, shared: 3, kinds: ['research'] })
    expect(r.body).toMatchObject({ ok: true, count: 1 })
    expect(r.body).not.toHaveProperty('only_shelf')
    expect(r.body.hits[0]).toEqual({ ...HIT, bytes: 84, rank: 0.2 })
  })

  it('says an asker nobody knows is unknown, and a search that did not run is unavailable, never empty', async () => {
    expect(await call(finder({ research_find_for: ok([]), research_reach_of: ok([]) }), { q: 'buyers', asker: 'nobody_here' })).toMatchObject({ statusCode: 404, body: { error: 'unknown_asker', asker: { venture: 'nobody_here' } } })
    for (const answers of [{ research_group_of_asker: down }, { research_find_for: down }, { research_reach_of: down }, { research_find_for: ok(null) }]) {
      const calls: Calls = []
      expect(await call(finder(answers, calls), { q: 'buyers', asker: 'mindmake' })).toMatchObject({ statusCode: 503, body: { ok: false, error: 'research_index_unavailable' } })
      // No narrower search takes its place.
      expect(calls.map(c => c.fn)).toEqual(['research_group_of_asker', 'research_find_for', 'research_reach_of'])
    }
  })

  it('keeps a search to one shelf, says so, and refuses a shelf it does not know', async () => {
    const calls: Calls = []
    const r = await call(finder({}, calls), { q: 'buyers', asker: 'mm_ctrl', only_shelf: ' CTRL ' })
    expect(r).toMatchObject({ statusCode: 200, body: { ok: true, count: 1, only_shelf: 'ctrl', asker: { venture: 'mm_ctrl' } } })
    expect(calls.find(c => c.fn === 'research_find_for')!.args).toMatchObject({ p_asker_venture: 'mm_ctrl', p_only_shelf: 'ctrl' })
    expect(await call(finder(), { q: 'buyers', asker: 'mm_ctrl', only_shelf: 'nowhere' })).toMatchObject({ statusCode: 404, body: { ok: false, error: 'unknown_shelf' } })
    expect(await call(finder({ research_size_of_shelf: down }), { q: 'buyers', asker: 'mm_ctrl', only_shelf: 'ctrl' })).toMatchObject({ statusCode: 503, body: { error: 'research_index_unavailable' } })
    // Blank, badly spelled, or with nobody asking, it is refused and never searched without.
    for (const bad of [{ asker: 'mm_ctrl', only_shelf: '' }, { asker: 'mm_ctrl', only_shelf: 'a shelf' }, { only_shelf: 'ctrl' }, { shelf: 'ctrl', only_shelf: 'ctrl' }]) expect(parseFindQuery({ q: 'buyers', ...bad })).toBeNull()
  })

  it('takes a caller that speaks for no venture, and answers that nobody asked', async () => {
    const calls: Calls = []
    const r = await call(finder({ research_reach_of: ok([{ knowledge_group: '', own: '0', in_group: '0', shared: '3' }]) }, calls), { q: 'buyers', asker: 'none' })
    expect(r).toMatchObject({ statusCode: 200, body: { ok: true, asker: { venture: null, shelf: null, group: null }, searched: { own: 0, group: 0, shared: 3 } } })
    expect(calls.find(c => c.fn === 'research_find_for')!.args).toMatchObject({ p_asker_venture: 'none', p_asker_shelf: null })
  })

  it('lets a venture ask as another one of its own group, and as no other', async () => {
    const asked = async (asker: string, asked_from: string) => { const r = await call(finder(), { q: 'buyers', asker, asked_from }); return r.statusCode === 200 ? r.body.asker.venture : `${r.statusCode} ${r.body.error}` }
    for (const [asker, from] of [['mm_ctrl', 'mindmake'], ['mindmake', 'mm_ctrl'], ['publication', 'mm_ctrl'], ['heartside', 'heartside']]) expect(await asked(asker, from)).toBe(asker)
    expect([await asked('heartside', 'mm_ctrl'), await asked('mm_ctrl', 'heartside')]).toEqual(['403 other_group', '403 other_group'])
    // Anyone may ask as no venture, and a caller nobody knows may ask as nobody.
    expect([await asked('none', 'heartside'), await asked('mm_ctrl', 'nobody_here')]).toEqual([null, '404 unknown_asker'])
    for (const bad of [{ asked_from: 'mindmake' }, { asker: 'mm_ctrl', asked_from: '' }, { asker: 'mm_ctrl', asked_from: 'none' }]) expect(parseFindQuery({ q: 'buyers', ...bad })).toBeNull()
  })
})

describe('reading one document by its id', () => {
  const rows = [
    row(1, PIECE, 'group'), row(2, 'shelf:ctrl', 'group'), row(3, 'shelf:book', 'group'), row(4, 'venture:heartside', 'shared'), row(5, 'venture:heartside', 'group'),
    row(6, 'shelf:ctrl', 'private', 'Kept to himself.'),
    // The same words as the private document, filed on a piece with another label.
    row(7, PIECE, 'group', 'Kept to himself.'), row(8, 'shelf:switched_off', 'group'),
  ]
  const handler = createStoreHandler(async () => store(rows)) as never
  const read = async (n: number, who: Body = {}, headers: Body = KEY) => { const r = await call(handler, { op: 'read', id: idOf(n), ...who }, headers); return r.statusCode === 200 ? r.body.material.sharing : `${r.statusCode} ${r.body.error}` }

  it('gives a project what its group holds and what is shared, and nothing else', async () => {
    for (const asker of ['mindmake', 'mm_ctrl', 'publication']) {
      expect([await read(1, { asker }), await read(2, { asker }), await read(4, { asker })]).toEqual(['group', 'group', 'shared'])
      expect([await read(3, { asker }), await read(5, { asker })]).toEqual(['404 material_not_found', '404 material_not_found'])
    }
    // The book is a group of its own: it reads itself and what is shared.
    expect([await read(3, { asker_shelf: 'book' }), await read(4, { asker_shelf: 'book' }), await read(1, { asker_shelf: 'book' })]).toEqual(['group', 'shared', '404 material_not_found'])
    expect(await read(1, { asker: 'heartside' })).toBe('404 material_not_found')
  })

  it('reads what a search finds on a shelf that is switched off, which asks for nothing itself', async () => {
    expect([await read(8, { asker: 'mm_ctrl' }), await read(8, { asker: 'heartside' }), await read(8, { asker_shelf: 'switched_off' })]).toEqual(['group', '404 material_not_found', '404 unknown_asker'])
  })

  it('never gives private words to a project or on the engine key, in whichever place they are filed', async () => {
    for (const who of [{}, { asker: 'mm_ctrl' }, { asker_shelf: 'ctrl' }]) expect([await read(6, who), await read(7, who)]).toEqual(['404 material_not_found', '404 material_not_found'])
    // The engine key that names nobody reads the rest as it always has.
    expect([await read(1), await read(3), await read(5)]).toEqual(['group', 'group', 'group'])
  })

  it('shows him everything on his own sign-in, unless he asks as a project', async () => {
    expect([await read(6, {}, HIS), await read(7, {}, HIS), await read(5, {}, HIS)]).toEqual(['private', 'group', 'group'])
    expect(await read(6, { asker: 'mm_ctrl' }, HIS)).toBe('404 material_not_found')
  })

  it('repeats who asked, and says nothing of an asker when nobody named one', async () => {
    const asked = async (n: number, who: Body) => (await call(handler, { op: 'read', id: idOf(n), ...who })).body.asker
    expect(await asked(2, { asker: 'mindmake' })).toEqual({ venture: 'mindmake', shelf: null, group: 'mindmake_group' })
    expect(await asked(4, { asker_shelf: 'book' })).toEqual({ venture: null, shelf: 'book', group: 'book' })
    expect(await asked(4, { asker: 'none' })).toEqual({ venture: null, shelf: null, group: null })
    expect(await asked(2, {})).toBeUndefined()
  })

  it('gives a caller that speaks for no venture what is shared and nothing else, and refuses one that speaks for another group', async () => {
    expect([await read(4, { asker: 'none' }), await read(1, { asker: 'none' }), await read(6, { asker: 'none' })]).toEqual(['shared', '404 material_not_found', '404 material_not_found'])
    expect(await read(2, { asker: 'mm_ctrl', asked_from: 'mindmake' })).toBe('group')
    // The refusal says nothing of the document, not even for one that is shared.
    expect([await read(4, { asker: 'heartside', asked_from: 'mm_ctrl' }), await read(2, { asker: 'mm_ctrl', asked_from: 'heartside' })]).toEqual(['403 other_group', '403 other_group'])
    expect(await read(2, { asked_from: 'mm_ctrl' })).toBe('400 invalid_asker')
  })

  it('refuses an asker that is unknown, blank, or named twice', async () => {
    expect(await read(1, { asker: 'nobody_here' })).toBe('404 unknown_asker')
    expect(await read(1, { asker: '' })).toBe('400 invalid_asker')
    expect(await read(1, { asker: 'mindmake', asker_shelf: 'book' })).toBe('400 invalid_asker')
  })
})

describe('a listing on the engine key says a private document is there and nothing more', () => {
  const rows = [row(1, PIECE, 'group'), row(2, PIECE, 'private', 'Kept to himself.', { title: 'The secret title', note: 'The secret note', key: 'secret-key' })]
  const db = () => store(rows, [{ id: PIECE, idea: 'An idea', scheduled_for: WEEK, lane_slot: null, meta: {} }])
  for (const [name, handler] of [['store', createStoreHandler(async () => db())], ['sessions', createSessionsHandler(async () => db())]] as const) {
    it(`on the ${name} route`, async () => {
      const seen = await call(handler as never, { piece: PIECE })
      expect(seen.body.materials).toHaveLength(2)
      expect(seen.body.materials[1]).toMatchObject({ id: idOf(2), title: PRIVATE_TITLE, sharing: 'private', note: null })
      expect(JSON.stringify(seen.body)).not.toMatch(/secret/i)
      const his = await call(handler as never, { piece: PIECE }, HIS)
      expect(his.body.materials[1]).toMatchObject({ title: 'The secret title', note: 'The secret note', sharing: 'private' })
    })
  }
  it('and beside the piece\'s working set', async () => {
    live.db = db()
    const seen = await call(pieceMaterials as never, { id: PIECE })
    expect(seen.body.store).toHaveLength(2)
    expect(JSON.stringify(seen.body)).not.toMatch(/secret/i)
    expect((await call(pieceMaterials as never, { id: PIECE }, HIS)).body.store[1]).toMatchObject({ title: 'The secret title' })
  })
})

describe('filing a document with its label and where it came from', () => {
  const TEXT = '# A buyer study\n\nWhat three buyers said about price.'
  const FROM = { drive_file_id: '1FixtureDriveFileAAAAAAAA', original_date: '2026-03-01', url: 'https://example.org/study' }
  const post = (db: any, body: Body, copied: Array<string | null> = []) => call(createStoreHandler(async () => db, async id => { copied.push(id); return { state: 'copied' } }) as never, { op: 'text' }, KEY, body)

  it('keeps the label, the Drive file, the date and the address on a shelf, and answers with the id, the label and the duplicate flag', async () => {
    const db = store([])
    const r = await post(db, { shelf: 'mindmake', content: TEXT, sharing: 'shared', ...FROM })
    expect(r).toMatchObject({ statusCode: 201, body: { material: { id: idOf(901), sharing: 'shared' }, duplicate: false } })
    expect(db.puts[0]).toMatchObject({ shelf: 'mindmake', storage: 'text', sharing: 'shared', ...FROM })
    // With no label the database decides, and it says group.
    expect((await post(db, { shelf: 'mindmake', content: 'Other words.' })).body.material.sharing).toBe('group')
    expect(db.puts[1].sharing).toBeNull()
  })

  it('refuses a label, a file, a date or an address it cannot use, and still refuses what a shelf never holds', async () => {
    const db = store([])
    const bad = async (over: Body) => { const r = await post(db, { shelf: 'mindmake', content: TEXT, ...over }); return `${r.statusCode} ${r.body.error}` }
    expect([await bad({ sharing: 'public' }), await bad({ drive_file_id: 'a/b' }), await bad({ original_date: 'March' }), await bad({ url: 'example.org' })])
      .toEqual(['400 invalid_sharing', '400 invalid_drive_file', '400 invalid_original_date', '400 invalid_url'])
    expect([await bad({ content: `${TEXT}\nWrite to someone@example.com` }), await bad({ url: 'https://example.org/?to=someone@example.com' }), await bad({ content: `${TEXT}\nCall +1 212 555 0123` })])
      .toEqual(['422 holds_an_email_address', '422 holds_an_email_address', '422 holds_a_phone_number'])
    expect(db.puts).toEqual([])
  })

  it('never puts a private text on a working set, and never copies it to Drive', async () => {
    const idea = { id: PIECE, meta: {}, updated_at: 't0' }, db = store([], [idea]), copied: Array<string | null> = []
    const r = await post(db, { piece_id: PIECE, content: TEXT, sharing: 'private' }, copied)
    expect(r.body).toMatchObject({ working_set: 'store_only', material: { sharing: 'private' }, library: { state: 'private' } })
    expect(idea.meta).toEqual({})
    expect(copied).toEqual([])
    // A shared one joins the working set and takes its label with it, and the store files it with that label.
    await addText(db, { piece_id: PIECE, content: 'Other words.', sharing: 'shared' }, true, 'Claude Code')
    expect((idea.meta as Body).materials).toMatchObject([{ sharing: 'shared' }])
    expect(db.puts.map((p: Body) => p.sharing)).toEqual(['private', 'shared'])
  })

  it('reads the words of a link with the label the link has in the store, whatever the second filing says', async () => {
    const db = store([]), copied: Array<string | null> = [], texts = ['The words, as first read.', 'The words, edited since.'], LINK = 'https://docs.google.com/document/d/1FixtureDriveFileAAAAAAAA/edit'
    const handler = createStoreHandler(async () => db, async id => { copied.push(id); return { state: 'copied' } }, async () => async () => ({ title: 'A study', text: texts.shift()! }) as never) as never
    const link = (over: Body) => call(handler, { op: 'link' }, KEY, { week: WEEK, day: 'tue', url: LINK, kind: 'research', title: 'A study', ...over })
    expect((await link({ sharing: 'private' })).body).toMatchObject({ duplicate: false, material: { sharing: 'private' }, research_text: { material: { sharing: 'private' } } })
    expect((await link({})).body).toMatchObject({ duplicate: true, material: { sharing: 'private' }, research_text: { duplicate: false, material: { sharing: 'private' }, library: { state: 'private' } } })
    expect(db.puts.filter((p: Body) => p.storage === 'text').map((p: Body) => p.sharing)).toEqual(['private', 'private'])
    expect(copied).toEqual([])
  })

  it('passes on what a second filing did not take', async () => {
    const db = store([])
    await post(db, { shelf: 'mindmake', content: TEXT, ...FROM })
    expect((await post(db, { shelf: 'mindmake', content: TEXT, drive_file_id: '1FixtureDriveFileBBBBBBBB' })).body).toMatchObject({ duplicate: true, material: { drive_file_id: FROM.drive_file_id }, not_taken: ['drive_file_id'] })
  })
})

describe('what a write answers on the engine key says nothing of a private document', () => {
  const secret = () => row(1, 'shelf:ctrl', 'private', 'Kept to himself.', { title: 'The secret title', note: 'The secret note', url: 'https://example.org/secret', material_key: 'secret-key', version: 2 })
  const write = (db: any, op: string, headers: Body, body: Body) => call(createStoreHandler(async () => db) as never, { op }, headers, body)
  const HIDDEN = { id: idOf(1), sharing: 'private', title: PRIVATE_TITLE, note: null }

  it('not when its words are filed again, there or in another place', async () => {
    const db = store([secret()]), again = { shelf: 'ctrl', material_key: 'secret-key', content: 'Kept to himself.' }
    const same = await write(db, 'text', KEY, again)
    expect(same).toMatchObject({ statusCode: 201, body: { duplicate: true, material: HIDDEN } })
    expect(JSON.stringify(same.body)).not.toMatch(/secret/i)
    expect((await write(db, 'text', HIS, again)).body.material).toMatchObject({ title: 'The secret title', note: 'The secret note' })
    const other = await write(db, 'text', KEY, { shelf: 'mindmake', title: 'The secret title', content: 'Kept to himself.', sharing: 'group' })
    expect(other.body).toMatchObject({ duplicate: false, material: { sharing: 'private', title: PRIVATE_TITLE } })
  })

  it('not when a stale version is refused', async () => {
    const stale = { shelf: 'ctrl', material_key: 'secret-key', content: 'Other words.', base_version: 1 }
    const r = await write(store([secret()]), 'text', KEY, stale)
    expect(r).toMatchObject({ statusCode: 409, body: { error: 'version_conflict', current: HIDDEN } })
    expect(JSON.stringify(r.body)).not.toMatch(/secret/i)
    expect((await write(store([secret()]), 'text', HIS, stale)).body.current).toMatchObject({ title: 'The secret title' })
  })

  it('not when it is asked to archive one, which it may not do; on his own sign-in he may', async () => {
    const db = store([secret(), row(2, 'shelf:mindmake', 'group', 'Kept to himself.', { title: 'The secret copy' }), row(3, 'shelf:ctrl', 'group')])
    for (const n of [1, 2]) expect(await write(db, 'archive', KEY, { id: idOf(n) })).toMatchObject({ statusCode: 404, body: { ok: false, error: 'material_not_found' } })
    expect(db.archived).toEqual([])
    expect((await write(db, 'archive', KEY, { id: idOf(3) })).body.material).toMatchObject({ title: 'Document 3' })
    expect((await write(db, 'archive', HIS, { id: idOf(1) })).body.material).toMatchObject({ title: 'The secret title' })
    expect(db.archived).toEqual([idOf(3), idOf(1)])
  })
})

describe('a private document is on no working set, whatever the entry there says', () => {
  const entry = (n: number, title: string, content: string) => ({ id: `w${n}`, kind: 'paste', title, content, url: null, bytes: content.length, at: '2026-12-22T18:00:00Z', by: 'Krish', sharing: 'group' })
  const OPEN = entry(1, 'An open dossier', 'Open words.'), SECRET = entry(2, 'The secret dossier', 'The secret words.')
  const SPINE = 'A buyer asked three vendors what the same system would cost, and each of them named a different price for it. '.repeat(20)
  const idea = (): Body => ({ id: PIECE, idea: 'An idea', thesis: 'A thesis', body: SPINE, lane: 'pov', lane_slot: null, state: 'drafting', scheduled_for: WEEK, updated_at: 't0', meta: { materials: [OPEN, SECRET] } })
  const filed = row(1, PIECE, 'group', OPEN.content)
  // He relabelled the piece's own document, or the same words were filed as private somewhere else.
  const PRIVATE = { 'relabelled private where it is': [filed, row(2, PIECE, 'private', SECRET.content)], 'filed as private on a shelf': [filed, row(2, PIECE, 'group', SECRET.content), row(3, 'shelf:book', 'private', SECRET.content)] }
  /** The client the routes take as it is: the store, his piece, and nothing in any other table. */
  const open = (rows: Body[], ideas = [idea()], labels = true) => {
    const files = store(rows, ideas)
    const rest = (data: unknown, error: unknown = null) => { const q: any = new Proxy({}, { get: (_t, k) => k === 'then' ? (ok: (r: unknown) => unknown) => Promise.resolve({ data, error }).then(ok) : k === 'maybeSingle' || k === 'single' ? async () => ({ data: null, error }) : () => q }); return q }
    live.db = { ...files, from: (t: string) => (t === 'piece_materials' && !labels ? rest(null, { message: 'column sharing does not exist' }) : ['piece_materials', 'material_texts', 'content_ideas'].includes(t) ? files.from(t) : rest([])) }
    return files
  }

  for (const [how, rows] of Object.entries(PRIVATE)) {
    it(`once ${how}: not in the piece's materials, for a session or for him, nor in what a write there answers`, async () => {
      open(rows)
      for (const who of [KEY, HIS]) expect((await call(pieceMaterials as never, { id: PIECE }, who)).body.materials.map((m: Body) => m.title)).toEqual(['An open dossier'])
      const added = await call(pieceMaterials as never, { id: PIECE }, KEY, { title: 'A new note', content: 'New words.' })
      expect(added.body.materials.map((m: Body) => m.title)).toEqual(['A new note', 'An open dossier'])
    })
  }

  it('and its words never join one: a write with no label is filed in the store alone, and the piece\'s own route refuses them', async () => {
    const piece = { ...idea(), meta: {} }, db = open([row(3, 'shelf:book', 'private', SECRET.content)], [piece])
    const r = await call(createStoreHandler(async () => live.db) as never, { op: 'text' }, KEY, { piece_id: PIECE, content: SECRET.content, title: 'Filed again' })
    expect(r).toMatchObject({ statusCode: 201, body: { working_set: 'store_only', material: { sharing: 'private', title: PRIVATE_TITLE } } })
    expect(await call(pieceMaterials as never, { id: PIECE }, KEY, { content: SECRET.content })).toMatchObject({ statusCode: 409, body: { ok: false } })
    expect(piece.meta).toEqual({})
    expect(db.puts).toHaveLength(1)
  })

  const realFetch = globalThis.fetch
  afterEach(() => { globalThis.fetch = realFetch; vi.unstubAllEnvs() })
  const refuses = () => new Response(JSON.stringify({ error: { message: 'refused in a test' } }), { status: 400 })
  /** What a writer sent to the model, and what it answered. Nothing is really sent: every request is kept here and refused,
   *  or answered by `model`. */
  const write = async (writer: string, model = refuses) => {
    const sent: string[] = []
    vi.stubEnv('ANTHROPIC_API_KEY', 'not-a-key')
    globalThis.fetch = (async (_url: string, init?: { body?: unknown }) => { sent.push(String(init?.body ?? '')); return model() }) as never
    const answer = await call(WRITERS[writer], { id: PIECE }, KEY, { messages: [{ role: 'user', content: 'Go on.' }], source_text: SPINE, channel: 'linkedin', duration: '90s', mode: 'feedback', instruction: 'Tighten it.' })
    return { sent, answer }
  }
  for (const writer of Object.keys(WRITERS)) {
    it(`and the ${writer} writer is given the open words and never the private ones`, async () => {
      open(PRIVATE['filed as private on a shelf'])
      const sent = (await write(writer)).sent.join('\n')
      expect(sent).toContain('Open words.')
      expect(sent).not.toMatch(/the secret/i)
    })

    it(`and with the labels unread the ${writer} writer stops before the model and leaves the piece as it was`, async () => {
      const piece = idea(), before = structuredClone(piece)
      open([], [piece], false)
      const { sent, answer } = await write(writer)
      expect(answer.statusCode).toBeGreaterThanOrEqual(400)
      expect(sent).toEqual([])
      expect(piece).toEqual(before)
    })
  }

  /** The three that keep a record on the piece beside their answer, and the key each keeps it under. */
  const KEEPS = { chat: 'cleo_chat', 'final-pass': 'final_pass', revise: 'revisions' }
  for (const [writer, key] of Object.entries(KEEPS)) {
    it(`and the ${writer} writer says the store did not answer, or that there is no such piece`, async () => {
      open([], [idea()], false)
      expect((await write(writer)).answer).toMatchObject({ statusCode: 503, body: { ok: false, error: 'board_store_unavailable' } })
      open([], [])
      expect(await write(writer)).toMatchObject({ sent: [], answer: { statusCode: 404, body: { ok: false } } })
    })

    it(`and the ${writer} writer keeps its record beside whatever landed on the piece while the model ran`, async () => {
      const piece = idea(), text = writer === 'final-pass' ? '{"verdict":"ready","autofixes":[],"suggestions":[],"verify":[]}' : 'A plain answer.'
      piece.meta.whys = ['kept']
      open([filed], [piece])
      await write(writer, () => {
        Object.assign(piece, { updated_at: 't1', meta: { ...piece.meta, making: { recorded_at: '2026-12-22' } } })
        return writer === 'revise'
          ? new Response(`event: content_block_delta\ndata: ${JSON.stringify({ type: 'content_block_delta', delta: { type: 'text_delta', text } })}\n\n`)
          : new Response(JSON.stringify({ content: [{ type: 'text', text }] }))
      })
      expect(Object.keys(piece.meta).sort()).toEqual([key, 'making', 'materials', 'whys'].sort())
    })
  }

  // A cut copy is not the same words as its document, so the document's private label would not reach it.
  const LONG = 'The secret words. '.repeat(WORKING_SET_MAX / 18 + 1).slice(0, WORKING_SET_MAX + 1)
  it('and a text one character too long for a piece is refused, never cut, whether it is private yet or not', async () => {
    const kept = row(3, 'shelf:book', 'private', LONG)
    for (const rows of [[kept], []]) {
      const piece = { ...idea(), meta: {} }
      open(rows, [piece])
      expect(await call(pieceMaterials as never, { id: PIECE }, KEY, { content: LONG })).toMatchObject({ statusCode: 413, body: { error: 'material_too_large' } })
      expect(piece.meta).toEqual({})
      // Labelled private afterwards, it is still nowhere on the piece.
      open([kept], [piece])
      expect((await call(pieceMaterials as never, { id: PIECE })).body.materials).toEqual([])
    }
    // The longest text a piece takes joins it whole.
    const piece: Body = { ...idea(), meta: {} }
    open([], [piece])
    expect((await call(pieceMaterials as never, { id: PIECE }, KEY, { content: LONG.slice(1) })).statusCode).toBe(200)
    expect(piece.meta.materials[0].content).toHaveLength(WORKING_SET_MAX)
  })

  it('and a topic is not researched from one that long, whether it is private yet or not', async () => {
    const sent: string[] = []
    vi.stubEnv('ANTHROPIC_API_KEY', 'not-a-key')
    globalThis.fetch = (async (url: string) => { sent.push(url); return refuses() }) as never
    for (const rows of [[row(3, 'shelf:book', 'private', LONG)], []]) {
      open(rows, [])
      expect(await call(researchTopic as never, {}, KEY, { topic: 'What buyers said', web: false, materials: [{ title: 'A dossier', content: LONG }] })).toMatchObject({ statusCode: 413, body: { error: 'material_too_large' } })
    }
    expect(sent).toEqual([])
  })

  it('and not in what the piece answers after a change to it', async () => {
    const changed = async () => (await call(pieces as never, {}, KEY, { id: PIECE, rescue: true }, 'PATCH')).body
    open(PRIVATE['filed as private on a shelf'])
    const answer = await changed()
    expect(answer).toMatchObject({ ok: true, idea: { horizon: 'evergreen', meta: { materials: [{ title: 'An open dossier' }] } } })
    expect(JSON.stringify(answer)).not.toMatch(/the secret/i)
    open([], [idea()], false)
    expect(await changed()).toMatchObject({ ok: true, idea: { horizon: 'evergreen', meta: null } })
  })

  it('and when the labels cannot be read, the materials are unavailable and never shown on a guess', async () => {
    open([], [idea()], false)
    expect(await call(pieceMaterials as never, { id: PIECE })).toMatchObject({ statusCode: 503, body: { error: 'board_store_unavailable' } })
  })

  it('and every route that reads a piece and uses its working set takes it from the one reader', () => {
    const API = new URL('../../apps/control-plane/api/', import.meta.url)
    const uses = /\b(readMaterials|materialsContext|sourcesHash|gateStatus|curationBlock|checkedParent|currentParent|makingSteps|pieceVerdict)\(/
    const own = (readdirSync(API, { recursive: true }) as string[]).filter(f => f.endsWith('.ts')).filter(f => {
      const text = readFileSync(new URL(f.split('/').map(encodeURIComponent).join('/'), API), 'utf8')
      return uses.test(text) && /from\('content_ideas'\)/.test(text) && !/from '[./]+\/_workingSet\.js'/.test(text)
    })
    // Two of these only add to the working set, through patchMeta, which takes it from the one reader. The board's asks only
    // whether research was filed in the last ten minutes, and gives no words on.
    expect(own.sort()).toEqual(['_investigation.ts', 'board/_research.ts', 'content-ideas/[id]/deepen.ts'])
  })

  it('and none of them takes the pieces from it without the error that says they could not be read', () => {
    const API = new URL('../../apps/control-plane/api/', import.meta.url)
    const deaf = (readdirSync(API, { recursive: true }) as string[]).filter(f => f.endsWith('.ts'))
      .filter(f => [...readFileSync(new URL(f.split('/').map(encodeURIComponent).join('/'), API), 'utf8').matchAll(/\{([^{}]*)\} = await readWorkingSets\(/g)].some(m => !/\berror\b/.test(m[1])))
    expect(deaf).toEqual([])
  })
})

describe('a private document goes nowhere by itself', () => {
  const rows = [
    row(1, PIECE, 'group', 'Open words.'), row(2, PIECE, 'private', 'Kept to himself.'),
    row(3, `day:${WEEK}/tue`, 'group', 'Kept to himself.'), row(4, 'shelf:ctrl', 'shared', 'Shared words.'),
  ]

  it('is never copied to the Drive library, whether the sweep finds it or it is asked for by id, nor are the same words filed elsewhere', async () => {
    const source = storeSource(store(rows) as never, 'bucket')
    const taken = (ms: Body[]) => ms.filter(m => inLibrary(m as never)).map(m => m.id)
    expect(taken(await source.materials())).toEqual([idOf(1)])
    expect(taken(await source.materials([idOf(1), idOf(2), idOf(3)]))).toEqual([idOf(1)])
  })

  it('is never listed to be embedded, nor are the same words filed elsewhere', async () => {
    expect([...await supabaseChunkStore(store(rows) as never).researchShas(50)].sort()).toEqual([sha('Open words.'), sha('Shared words.')].sort())
  })

  it('stops both when the labels cannot be read', async () => {
    const down = { from: () => { const q: any = new Proxy({}, { get: (_t, k) => (k === 'then' ? (ok: (r: unknown) => unknown) => ok({ data: null, error: { message: 'column sharing does not exist' } }) : () => q) }); return q } }
    await expect(storeSource(down as never, 'bucket').materials()).rejects.toThrow('store_unreadable')
    await expect(supabaseChunkStore(down as never).researchShas(50)).rejects.toThrow()
  })

  it('stays on its day when he approves the idea it names, and the others go with their labels', async () => {
    const named = { note: 'idea: off-tue-macdesk' }
    const idea = { id: PIECE, meta: {} as Body, updated_at: 't0' }
    const db = store([row(1, `day:${WEEK}/tue`, 'group', 'One.', named), row(2, `day:${WEEK}/tue`, 'shared', 'Two.', named), row(3, `day:${WEEK}/tue`, 'private', 'Three.', named)], [idea])
    expect(await carryResearch(db, PIECE, { item: 'off-tue-macdesk', weeks: [WEEK] })).toMatchObject({ carried: 2, left: 0 })
    expect(idea.meta.materials.map((m: Body) => [m.content, m.sharing]).sort()).toEqual([['One.', 'group'], ['Two.', 'shared']])
  })
})

describe('his board', () => {
  const rows = [row(1, PIECE, 'group', 'Open words.', { title: 'An open dossier' }), row(2, PIECE, 'private', 'Kept to himself.', { title: 'The secret title' }),
    row(3, PIECE, 'private', '## 90-second short\n\nThe secret words.', { title: 'The secret script, 90-second short', role: 'script', kind: 'note' }), row(4, `day:${WEEK}/mon`, 'private', 'His own.', { title: 'The secret day note' }),
    row(5, PIECE, 'private', '{"note":"The secret plan"}', { title: 'The secret plan', role: 'production_plan', kind: 'note' })]
  const piece = { id: PIECE, idea: 'An idea', scheduled_for: WEEK, lane_slot: 'follow_the_money', state: 'drafting', buried_at: null, body: '', updated_at: '2026-12-22T12:00:00Z', meta: {} }
  const monday = (v: ReturnType<typeof buildView>) => v.days.find(d => d.day === 'mon')!

  it('lists a private document among his day\'s files and names it nowhere else: not on a card, not in a prompt', () => {
    const v = buildView(withApprovals({ week: WEEK, now: new Date('2026-12-23T09:00:00Z'), pieces: [piece], picks: [], queue: [], history: [], runs: {}, north_star: null, locks: {}, ideas: { days: { mon: [{ id: PIECE, story: 'The story' }] } },
      overlay: { sessions: [], materials: rows } } as never))
    expect(monday(v).materials.map(m => m.title)).toEqual(['An open dossier', 'The secret title', 'The secret script, 90-second short', 'The secret day note', 'The secret plan'])
    expect(JSON.stringify(v)).toContain('An open dossier')
    expect(JSON.stringify({ ...v, days: v.days.map(d => ({ ...d, materials: [] })) })).not.toMatch(/the secret/i)
  })

  const realFetch = globalThis.fetch
  afterEach(() => { globalThis.fetch = realFetch; vi.useRealTimers() })
  it('leaves private documents out of the board a session reads on the engine key, and opens the words of none', async () => {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-12-23T09:00:00Z') })
    const files = store(rows), opened: string[] = []
    // The piece's working set still holds an entry from before its words were private.
    const held = { ...piece, meta: { materials: [{ id: 'w1', kind: 'paste', title: 'The secret entry', content: 'Kept to himself.', url: null, at: '2026-12-22T18:00:00Z', by: 'Krish' }] } }
    // Every other table answers nothing but his piece; the store answers as it does above.
    const rest = (data: unknown[]) => { const q: any = new Proxy({}, { get: (_t, k) => k === 'then' ? (ok: (r: unknown) => unknown) => Promise.resolve({ data, error: null }).then(ok) : k === 'maybeSingle' ? async () => ({ data: data[0] ?? null, error: null }) : () => q }); return q }
    const rpc = async (fn: string, a: Body) => (fn === 'board_approvals_now' ? { data: [approval(WEEK, 'mon', PIECE)], error: null } : files.rpc(fn, a))
    const db = { ...files, rpc, from: (t: string) => { if (t === 'material_texts') opened.push(t); return t === 'piece_materials' || t === 'material_texts' ? files.from(t) : rest(t === 'content_ideas' ? [held] : []) } }
    globalThis.fetch = (async (url: string) => (String(url).includes(`${WEEK}-week/ideas.json`) ? { status: 200, ok: true, text: async () => JSON.stringify({ days: { mon: [{ id: PIECE, story: 'The story' }] } }) } : { status: 404, ok: false, text: async () => '', json: async () => ({}) })) as never
    const handler = createBoardHandler(async () => db as never, { drive: () => ({ posts: async () => null }) } as never) as never
    const theirs = await call(handler, { op: 'view', week: WEEK })
    expect(theirs.statusCode).toBe(200)
    expect(JSON.stringify(theirs.body)).toContain('An open dossier')
    expect(JSON.stringify(theirs.body)).not.toMatch(/the secret/i)
    const his = (await call(handler, { op: 'view', week: WEEK }, HIS)).body as ReturnType<typeof buildView>
    expect(monday(his).materials.map(m => m.title)).toContain('The secret day note')
    expect(JSON.stringify({ ...his, days: his.days.map(d => ({ ...d, materials: [] })) })).not.toMatch(/the secret/i)
    expect(opened).toEqual([])
  })
})
