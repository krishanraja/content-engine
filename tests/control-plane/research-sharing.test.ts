import { afterEach, describe, expect, it, vi } from 'vitest'
import { createHash } from 'node:crypto'
import { withApprovals } from './_approvals'

// Who may read each research document (docs/DRIVE.md, "Who may read what"; Ruling, Krish, 2027-01-02: CTRL, mind/make and
// Make Your Mind Up "are all part of one venture and knowledge should be treated as such"). The rules are the database's
// (supabase/migrations/20270104090000_research_knowledge_groups.sql, held by tests/research-groups-db.mjs). This holds the
// routes to them: who is asking, what each reader is refused, and that a private document is copied, embedded and carried
// nowhere and named in no prompt. The database is a fixture, and every document is made up.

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
const { PRIVATE_TITLE, addText, carryResearch } = await import('../../apps/control-plane/api/_pieceStore.js')
const { inLibrary } = await import('../../apps/control-plane/api/_researchLibrary.js')
const { storeSource } = await import('../../apps/control-plane/api/_researchLibraryGoogle.js')
const { supabaseChunkStore } = await import('../../apps/control-plane/api/_researchChunks.js')
const { default: pieceMaterials } = await import('../../apps/control-plane/api/content-ideas/[id]/materials.js')
const { createBoardHandler } = await import('../../apps/control-plane/api/board/_handler.js')
const { buildView } = await import('../../apps/control-plane/api/board/_view.js')

type Body = Record<string, any>
const WEEK = '2026-12-28'
const PIECE = '8287846b-6618-4a19-9fb8-23ad4eca2718'
const sha = (s: string) => createHash('sha256').update(s).digest('hex')
const idOf = (n: number) => `${String(n).padStart(8, '0')}-1111-4111-8111-111111111111`

/** The groups as the migration registers them: the three ventures and their shelves in one, the book and Heartside each alone. */
const GROUPS: Record<string, string> = { publication: 'mindmake_group', mindmake: 'mindmake_group', mm_ctrl: 'mindmake_group', heartside: 'heartside', 'shelf:mindmake': 'mindmake_group', 'shelf:ctrl': 'mindmake_group', 'shelf:book': 'book' }

/** A row of the store. `place` is a piece, a day, venture:<slug> or shelf:<slug>. */
const row = (n: number, place: string, sharing: string, text = `Words ${n}.`, over: Body = {}): Body => ({
  id: idOf(n), scope: place, piece_id: place === PIECE ? PIECE : null, venture: place.startsWith('venture:') ? place.slice(8) : null, shelf: place.startsWith('shelf:') ? place.slice(6) : null,
  material_key: `k${n}`, version: 1, kind: 'research', role: 'research', title: `Document ${n}`, note: null, sha256: sha(text), text_sha256: sha(text), bytes: text.length, storage: 'text',
  added_by: 'Claude Code', added_at: `2026-12-22T18:00:${String(n).padStart(2, '0')}Z`, at: `2026-12-22T18:00:${String(n).padStart(2, '0')}Z`, archived_at: null, sharing, content: text, ...over,
})

/** The store: its rows through the client's own filters, and the few functions the routes call. */
function store(rows: Body[], ideas: Body[] = []) {
  const puts: Body[] = []
  const db: any = {
    puts, ideas,
    rpc: async (fn: string, a: Body) => {
      if (fn === 'research_group_of_asker') return { data: GROUPS[a.p_shelf ? `shelf:${a.p_shelf}` : a.p_venture] ?? null, error: null }
      if (fn === 'board_overlay') return { data: { sessions: [], fields: [], events: [], materials: rows.filter(r => a.p_pieces.includes(r.scope) || r.scope.startsWith(`day:${a.p_week}/`)) }, error: null }
      if (fn === 'board_material_put') { puts.push(a.p); return { data: { ok: true, duplicate: false, material: { id: idOf(900 + puts.length), sharing: a.p.sharing ?? 'group', title: a.p.title } }, error: null } }
      if (fn === 'board_capture_materials') return { data: 0, error: null }
      return { data: null, error: { message: 'not here' } }
    },
    from: (table: string) => {
      const where: Array<(r: Body) => boolean> = []
      let patch: Body | null = null, window: [number, number] = [0, Infinity]
      const all = (): Body[] => table === 'piece_materials' ? rows : table === 'content_ideas' ? ideas : table === 'material_texts' ? rows.map(r => ({ sha256: r.text_sha256, content: r.content })) : []
      const done = () => { const got = all().filter(r => where.every(w => w(r))); if (patch) for (const r of got) Object.assign(r, patch); return got.slice(window[0], window[1]) }
      const one = async () => ({ data: done()[0] ?? null, error: null })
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
async function call(handler: (req: never, res: never) => unknown, query: Body, headers: Body = KEY, body?: Body) {
  const res: any = { statusCode: 200, body: undefined as any, setHeader: () => res, end: () => res, redirect: (code: number, to: string) => { res.statusCode = code; res.body = { to }; return res } }
  res.status = (c: number) => { res.statusCode = c; return res }
  res.json = (b: unknown) => { res.body = b; return res }
  await handler({ method: body ? 'POST' : 'GET', query, headers, body } as never, res as never)
  return res as { statusCode: number; body: any }
}

describe('finding research as a project', () => {
  const HIT = { material_id: idOf(1), scope: 'shelf:mindmake', shelf: 'mindmake', venture: null, piece_id: null, title: 'A buyer study', kind: 'research', version: 1, bytes: '84', rank: '0.2', snippet: 'a «buyer»',
    sharing: 'group', knowledge_group: 'mindmake_group', relation: 'group', home: 'shelf', home_slug: 'mindmake', home_label: 'mind/make research', url: 'https://example.org/study', source_ref: 'drive:abc', drive_file_id: 'abc', original_date: '2026-03-01' }
  const REACH = { knowledge_group: 'mindmake_group', own: '12', in_group: '400', shared: '3' }
  type Answer = { data: unknown; error: { message: string } | null }
  const finder = (find: Answer, reach: Answer, calls: Array<{ fn: string; args: Body }> = []) =>
    createFindHandler(async () => ({ rpc: async (fn: string, args: Body) => { calls.push({ fn, args }); return fn === 'research_find_for' ? find : reach } }) as never) as never
  const ok = (data: unknown): Answer => ({ data, error: null })

  it('takes one asker, a venture or a shelf, and refuses both, a blank one, a bad one, and one beside a venture or a shelf', () => {
    expect(parseFindQuery({ q: 'buyers', asker: ' MM_CTRL ' })).toMatchObject({ asker: { venture: 'mm_ctrl', shelf: null } })
    expect(parseFindQuery({ q: 'buyers', asker_shelf: 'book' })).toMatchObject({ asker: { venture: null, shelf: 'book' } })
    expect(parseFindQuery({ q: 'buyers' })).not.toHaveProperty('asker')
    for (const bad of [{ asker: 'mindmake', asker_shelf: 'book' }, { asker: '' }, { asker_shelf: ' ' }, { asker: 'Mind Make' }, { asker: 'mindmake', venture: 'mindmake' }, { asker: 'mindmake', shelf: 'ctrl' }, { asker_shelf: 'book', venture: 'publication' }]) {
      expect(parseFindQuery({ q: 'buyers', ...bad })).toBeNull()
    }
  })

  it('asks once for everything the asker may be given, and says who asked, what was searched and whose each result is', async () => {
    const calls: Array<{ fn: string; args: Body }> = []
    const r = await call(finder(ok([HIT]), ok([REACH]), calls), { q: 'buyers', asker: 'mm_ctrl', limit: '5', kinds: 'research' })
    expect(r.statusCode).toBe(200)
    expect(calls).toEqual([
      { fn: 'research_find_for', args: { p_query: 'buyers', p_limit: 5, p_since: null, p_kinds: ['research'], p_fresh: null, p_asker_venture: 'mm_ctrl', p_asker_shelf: null } },
      { fn: 'research_reach_of', args: { p_asker_venture: 'mm_ctrl', p_asker_shelf: null } },
    ])
    expect(r.body.asker).toEqual({ venture: 'mm_ctrl', shelf: null, group: 'mindmake_group' })
    expect(r.body.searched).toMatchObject({ own: 12, group: 400, shared: 3, kinds: ['research'] })
    expect(r.body).toMatchObject({ ok: true, count: 1 })
    expect(r.body.hits[0]).toEqual({ ...HIT, bytes: 84, rank: 0.2 })
  })

  it('says an asker nobody knows is unknown, and a search that did not run is unavailable, never empty', async () => {
    expect(await call(finder(ok([]), ok([])), { q: 'buyers', asker: 'nobody_here' })).toMatchObject({ statusCode: 404, body: { error: 'unknown_asker', asker: { venture: 'nobody_here' } } })
    const down: Answer = { data: null, error: { message: 'function public.research_find_for does not exist' } }
    for (const [find, reach] of [[down, ok([REACH])], [ok([HIT]), down], [ok(null), ok([REACH])]] as Array<[Answer, Answer]>) {
      const calls: Array<{ fn: string; args: Body }> = []
      expect(await call(finder(find, reach, calls), { q: 'buyers', asker: 'mindmake' })).toMatchObject({ statusCode: 503, body: { ok: false, error: 'research_index_unavailable' } })
      // No narrower search takes its place.
      expect(calls.map(c => c.fn)).toEqual(['research_find_for', 'research_reach_of'])
    }
  })
})

describe('reading one document by its id', () => {
  const rows = [
    row(1, PIECE, 'group'), row(2, 'shelf:ctrl', 'group'), row(3, 'shelf:book', 'group'), row(4, 'venture:heartside', 'shared'), row(5, 'venture:heartside', 'group'),
    row(6, 'shelf:ctrl', 'private', 'Kept to himself.'),
    // The same words as the private document, filed on a piece with another label.
    row(7, PIECE, 'group', 'Kept to himself.'),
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

  it('never gives private words to a project or on the engine key, in whichever place they are filed', async () => {
    for (const who of [{}, { asker: 'mm_ctrl' }, { asker_shelf: 'ctrl' }]) expect([await read(6, who), await read(7, who)]).toEqual(['404 material_not_found', '404 material_not_found'])
    // The engine key that names nobody reads the rest as it always has.
    expect([await read(1), await read(3), await read(5)]).toEqual(['group', 'group', 'group'])
  })

  it('shows him everything on his own sign-in, unless he asks as a project', async () => {
    expect([await read(6, {}, HIS), await read(7, {}, HIS), await read(5, {}, HIS)]).toEqual(['private', 'group', 'group'])
    expect(await read(6, { asker: 'mm_ctrl' }, HIS)).toBe('404 material_not_found')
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
    expect((await post(db, { shelf: 'mindmake', content: TEXT })).body.material.sharing).toBe('group')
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
    await addText(db, { piece_id: PIECE, content: TEXT, sharing: 'shared' }, true, 'Claude Code')
    expect((idea.meta as Body).materials).toMatchObject([{ sharing: 'shared' }])
    expect(db.puts.map((p: Body) => p.sharing)).toEqual(['private', 'shared'])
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
    // Every other table answers nothing but his piece; the store answers as it does above.
    const rest = (data: unknown[]) => { const q: any = new Proxy({}, { get: (_t, k) => k === 'then' ? (ok: (r: unknown) => unknown) => Promise.resolve({ data, error: null }).then(ok) : k === 'maybeSingle' ? async () => ({ data: data[0] ?? null, error: null }) : () => q }); return q }
    const db = { ...files, from: (t: string) => { if (t === 'material_texts') opened.push(t); return t === 'piece_materials' || t === 'material_texts' ? files.from(t) : rest(t === 'content_ideas' ? [piece] : []) } }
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
