// Who may be given each research document, on the real migrations in a real database
// (supabase/migrations/20270104090000_research_knowledge_groups.sql over every research migration before it).
//   node tests/research-groups-db.mjs /abs/path/@electric-sql/pglite/dist/index.js
// CTRL, mind/make and Make Your Mind Up find each other's research, every other venture finds only its own and what is
// shared, and the book is a group of its own. A private text comes back from no search, count or embedding list, however
// many times its words are filed, and only a named person's relabelling lifts it. Words filed again fill what the first
// filing left out and never widen who may read them. Every document here is made up.
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const at = pathToFileURL(process.argv[2])
const { PGlite } = await import(at.href)
const { vector } = await import(new URL('./vector/index.js', at).href)
const db = new PGlite({ extensions: { vector } })
const sql = name => readFile(new URL(`../supabase/migrations/${name}.sql`, import.meta.url), 'utf8')
const q = async (text, params = []) => (await db.query(text, params)).rows

// ── a library as it stands before the migration ──────────────────────────────────────────────────────────────────────
await db.exec(`
  create role anon; create role authenticated; create role service_role bypassrls; grant usage on schema public to service_role;
  create table public.content_ideas (id uuid primary key default gen_random_uuid(), idea text, title text, scheduled_for date, meta jsonb, updated_at timestamptz default now());
  grant select, insert, update on public.content_ideas to service_role;
  create table public.venture_registry (slug text primary key, display_name text, active boolean default true);
  grant select on public.venture_registry to service_role;
  insert into public.venture_registry values ('mm_ctrl','CTRL',true),('mindmake','Mindmake',true),('publication','Content',true),
    ('full_time','Full Time',true),('legibility','Legibility',true),('mindmaker','Old name',false);`)
for (const name of ['20261125093000_board_sessions_and_piece_store', '20261202090000_research_find', '20261203090000_research_venture_shelves',
  '20261203100000_research_find_filters', '20261230090000_research_book_shelf', '20261231090000_material_text_chunks',
  '20270101090600_research_shelves_ctrl_mindmake', '20270103090000_research_passages']) await db.exec(await sql(name))
const service = () => db.exec('set role service_role')
const owner = () => db.exec('reset role')
const put = async p => (await q('select public.board_material_put($1::jsonb) r', [JSON.stringify({ kind: 'research', ...p })]))[0].r
const filed = async p => { const r = await put(p); assert.equal(r.ok, true, JSON.stringify(r)); return r.material }

await service()
const DRIVE = ['1AbCdEfGhIjKlMn', '1OpQrStUvWxYz_-9']
await filed({ shelf: 'ctrl', content: 'Anchorterm before the migration.', title: 'Before, ctrl' })
await filed({ shelf: 'mindmake', content: 'Filed from Drive.', title: 'From Drive', source_ref: `drive:${DRIVE[0]}` })
await filed({ shelf: 'mindmake', content: 'The words of a Drive file.', title: 'Words from Drive', source_ref: `drive:${DRIVE[1]}:text` })
await filed({ shelf: 'mindmake', content: 'Filed from a session.', title: 'Not from Drive', source_ref: 'session:drive:1AbCdEfGhIjKlMn' })
const oneShelf = `select * from research_find_on('anchorterm', 10, null, null, null, null, 'ctrl')`
const before = await q(oneShelf)
assert.equal(before.length, 1)

await owner()
const migration = await sql('20270104090000_research_knowledge_groups')
await db.exec(migration); await db.exec(migration) // it can be run twice
// The search's two speed fixes stand on top of it, so every rule below is proved on the functions as they end up.
const faster = await sql('20270104093000_research_search_words')
const slow = await q(oneShelf)
await db.exec(faster); await db.exec(faster)
assert.deepEqual(await q(oneShelf), slow, 'the same results, ranks and order from the stored word lists')
assert.deepEqual(await q('select (select count(*)::int from material_texts) texts, (select count(*)::int from material_text_words) lists'), [{ texts: 4, lists: 4 }], 'every text already on file has its word list')
await service()

// ── what was there stays as it was, now labelled group, with its Drive file named ────────────────────────────────────
assert.deepEqual(await q(oneShelf), before, 'the one-shelf search answers as before')
assert.deepEqual(await q('select distinct sharing, sharing_by from piece_materials'), [{ sharing: 'group', sharing_by: null }])
assert.deepEqual((await q('select title, drive_file_id from piece_materials order by title')).map(r => [r.title, r.drive_file_id]),
  [['Before, ctrl', null], ['From Drive', DRIVE[0]], ['Not from Drive', null], ['Words from Drive', DRIVE[1]]])
assert.deepEqual((await q('select venture, knowledge_group from knowledge_group_members order by venture')).map(r => `${r.venture} ${r.knowledge_group}`),
  ['mindmake mindmake_group', 'mm_ctrl mindmake_group', 'publication mindmake_group'])
assert.deepEqual((await q('select slug, label, owner_repository, venture, knowledge_group from research_shelves order by slug')).map(r => Object.values(r).join(' | ')), [
  'book | The book | krishanraja/ghostwriter | publication | book',
  'ctrl | CTRL research | krishanraja/ctrl | mm_ctrl | ',
  'general | General research | krishanraja/content-engine | publication | ',
  'mindmake | Mindmake research | krishanraja/mindmake | mindmake | ',
  'pitch_decks | Pitch decks and org charts | krishanraja/mindmake | mindmake | '])

// ── who finds what ───────────────────────────────────────────────────────────────────────────────────────────────────
const piece = (await q(`insert into content_ideas (title, scheduled_for) values ('The piece', '2026-12-07') returning id`))[0].id
const askers = { ctrl: ['mm_ctrl', null], mindmake: ['mindmake', null], publication: ['publication', null], full_time: ['full_time', null], legibility: ['legibility', null], book: [null, 'book'] }
const find = (word, [venture, shelf]) => q('select * from research_find_for($1, 50, null, null, null, $2, $3)', [word, venture, shelf])
const found = async (word, asker) => (await find(word, askers[asker])).map(r => `${r.title} ${r.relation}`).sort()

await filed({ shelf: 'ctrl', content: 'Pricing for CTRL.', title: 'Ctrl doc' })
await filed({ shelf: 'mindmake', content: 'Pricing for mind/make.', title: 'Mind doc' })
await filed({ shelf: 'pitch_decks', content: 'Pricing in a deck.', title: 'Deck', sharing: 'shared', material_key: `drive:${DRIVE[0]}a`, drive_file_id: `${DRIVE[0]}a`,
  original_date: '2024-03-01', url: 'https://drive.google.com/file/d/example/view', source_ref: `drive:${DRIVE[0]}a` })
await filed({ shelf: 'general', content: 'Pricing in general.', title: 'General doc' })
await filed({ piece_id: piece, content: 'Pricing on a piece.', title: 'Piece doc' })
await filed({ week: '2026-12-07', day: 'tue', content: 'Pricing on a day.', title: 'Day doc' })
await filed({ shelf: 'book', content: 'Pricing in the book.', title: 'Book doc' })
await filed({ shelf: 'book', content: 'Pricing the book shares.', title: 'Book shared', sharing: 'shared' })
await filed({ venture: 'full_time', content: 'Pricing for Full Time.', title: 'Full Time doc' })
await filed({ venture: 'full_time', content: 'Pricing Full Time shares.', title: 'Full Time shared', sharing: 'shared' })
await filed({ shelf: 'mindmake', content: 'Pricing for a client.', title: 'Client', sharing: 'private' })

const three = own => ['Ctrl doc', 'Mind doc', 'Deck', 'General doc', 'Piece doc', 'Day doc'].map(t => `${t} ${own.includes(t) ? 'own' : 'group'}`)
const outside = ['Book shared shared', 'Full Time shared shared']
assert.deepEqual(await found('pricing', 'ctrl'), [...three(['Ctrl doc']), ...outside].sort())
assert.deepEqual(await found('pricing', 'mindmake'), [...three(['Mind doc', 'Deck']), ...outside].sort())
assert.deepEqual(await found('pricing', 'publication'), [...three(['General doc', 'Piece doc', 'Day doc']), ...outside].sort())
assert.deepEqual(await found('pricing', 'full_time'), ['Book shared shared', 'Deck shared', 'Full Time doc own', 'Full Time shared own'])
assert.deepEqual(await found('pricing', 'legibility'), ['Book shared shared', 'Deck shared', 'Full Time shared shared'])
assert.deepEqual(await found('pricing', 'book'), ['Book doc own', 'Book shared own', 'Deck shared', 'Full Time shared shared'])
assert.deepEqual((await q(`select * from research_reach_of('legibility', null)`)).map(r => [r.knowledge_group, r.own, r.in_group, r.shared].join(' ')), ['legibility 0 0 3'])
// An asker nobody knows, or one no longer active, gets nothing and is not told "nothing on file".
for (const asker of [['nobody', null], ['mindmaker', null], [null, null], [null, 'nope']]) {
  assert.deepEqual(await find('pricing', asker), [])
  assert.deepEqual(await q('select * from research_reach_of($1, $2)', asker), [])
}
// Each result says where it lives, in which Drive file, and the date its author gave it.
const deck = (await q(`select shelf, sharing, knowledge_group, home, home_slug, home_label, url, source_ref, drive_file_id, original_date::text from research_find_for('deck', 1, null, null, null, 'mm_ctrl', null)`))[0]
assert.deepEqual(deck, { shelf: 'pitch_decks', sharing: 'shared', knowledge_group: 'mindmake_group', home: 'shelf', home_slug: 'pitch_decks', home_label: 'Pitch decks and org charts',
  url: 'https://drive.google.com/file/d/example/view', source_ref: `drive:${DRIVE[0]}a`, drive_file_id: `${DRIVE[0]}a`, original_date: '2024-03-01' })
assert.equal((await q(`select home_label from research_find_for('pricing piece', 1, null, null, null, 'mm_ctrl', null)`))[0].home_label, 'Make Your Mind Up')
// One shelf of what the asker may be given, cut before the limit is counted: the best match lives somewhere else, and a
// limit of one still finds the shelf's own. It opens nothing: an outsider gets that shelf's shared items alone.
await filed({ shelf: 'ctrl', content: 'Shelfterm shelfterm shelfterm.', title: 'Shelfterm shelfterm' })
await filed({ shelf: 'mindmake', content: 'Shelfterm once among many other words that match nothing.', title: 'Mind shelf' })
await filed({ shelf: 'mindmake', content: 'Shelfterm for everyone.', title: 'Mind shelf, shared', sharing: 'shared' })
await filed({ shelf: 'mindmake', content: 'Shelfterm for a client.', title: 'Mind shelf, private', sharing: 'private' })
const onlyOn = async (limit, [venture, shelf], only) => (await q('select title from research_find_for($1, $2, null, null, null, $3, $4, $5)', ['shelfterm', limit, venture, shelf, only])).map(r => r.title).sort()
assert.deepEqual(await onlyOn(1, askers.publication, null), ['Shelfterm shelfterm'])
assert.equal((await onlyOn(1, askers.publication, 'mindmake')).length, 1)
assert.deepEqual(await onlyOn(50, askers.publication, 'mindmake'), ['Mind shelf', 'Mind shelf, shared'])
assert.deepEqual(await onlyOn(50, askers.legibility, 'mindmake'), ['Mind shelf, shared'])
assert.deepEqual([await onlyOn(50, askers.publication, 'general'), await onlyOn(50, askers.publication, 'nope')], [[], []])
// A caller that speaks for no venture is given what is shared, on any shelf, and has no group.
const nobody = ['none', null]
assert.deepEqual((await find('pricing', nobody)).map(r => `${r.title} ${r.relation}`).sort(), ['Book shared shared', 'Deck shared', 'Full Time shared shared'])
assert.deepEqual(await onlyOn(50, nobody, 'mindmake'), ['Mind shelf, shared'])
assert.deepEqual((await q(`select * from research_reach_of('none', null)`)).map(r => [r.knowledge_group, r.own, r.in_group, r.shared].join(' ')), [' 0 0 4'])
assert.deepEqual((await q(`select sharing, count(*)::int n from research_docs_for('none', null) group by sharing`)), [{ sharing: 'shared', n: 4 }])
// A short text record saying where a file is can be found, which a stored link cannot.
await filed({ shelf: 'ctrl', kind: 'note', title: 'A list of names', content: 'Whereterm. This list is in Drive. Its contents were not read.' })
await filed({ shelf: 'ctrl', storage: 'link', url: 'https://drive.google.com/file/d/other/view', title: 'Whereterm as a link' })
assert.deepEqual(await found('whereterm', 'mindmake'), ['A list of names group'])
// The same words filed twice come back once, from the asker's own place.
await filed({ shelf: 'ctrl', content: 'Twiceterm words.', title: 'Ctrl copy' })
await filed({ shelf: 'mindmake', content: 'Twiceterm words.', title: 'Mind copy' })
assert.deepEqual([await found('twiceterm', 'ctrl'), await found('twiceterm', 'mindmake')], [['Ctrl copy own'], ['Mind copy own']])

// ── a shelf or a venture that is switched off ────────────────────────────────────────────────────────────────────────
// It asks for nothing. What it holds stays with the same readers, and the group a search gives a document is the one a read
// by id works out from its home (research_group_of_home).
const switched = async active => {
  await owner()
  await q(`update research_shelves set active = $1 where slug = 'mindmake'`, [active]); await q(`update venture_registry set active = $1 where slug = 'full_time'`, [active])
  await service()
}
const readers = () => Promise.all(['ctrl', 'publication', 'legibility', 'book'].map(a => found('pricing', a)))
const homes = async () => (await Promise.all(Object.values(askers).map(a => q(`select distinct m.shelf, m.venture, d.knowledge_group as searched, research_group_of_home(coalesce(m.venture, 'publication'), m.shelf) as read
  from research_docs_for($1, $2) d join piece_materials m on m.id = d.material_id`, a)))).flat()
const whenOn = await readers()
assert.ok(whenOn[0].includes('Mind doc group') && whenOn[2].includes('Full Time shared shared'))
for (const active of [true, false]) {
  await switched(active)
  assert.deepEqual(await readers(), whenOn, `switched ${active ? 'on' : 'off'}`)
  for (const h of await homes()) assert.equal(h.searched, h.read, JSON.stringify(h))
}
for (const asker of [[null, 'mindmake'], askers.full_time]) assert.deepEqual([await find('pricing', asker), await q('select * from research_reach_of($1, $2)', asker)], [[], []])
await switched(true)

// ── a private text comes back from nowhere ───────────────────────────────────────────────────────────────────────────
const unit = `[${[1, ...Array(1023).fill(0)].join(',')}]`
const sizes = async () => Number((await q(`select research_size_of_shelf('ctrl') + research_shelf_size(null) n`))[0].n)
/** Files a group copy on the ctrl shelf and on a piece, then reads the word every way the library can be read. */
async function everywhere(word, text) {
  const size = await sizes()
  const copy = await filed({ shelf: 'ctrl', content: text, title: `${word} group copy` })
  await filed({ piece_id: piece, content: text, title: `${word} piece copy` })
  const reads = {
    grouped: (await Promise.all(Object.keys(askers).map(a => found(word, a)))).flat().length,
    shelf: (await q(`select * from research_find_on_shelf($1, 50, null, null, null, 'ctrl')`, [word])).length + (await q('select * from research_find($1, 50)', [word])).length,
    docs: (await q(`select * from research_docs_on(null, 'ctrl') union all select * from research_docs_on(null, null)`)).filter(r => r.sha256 === copy.sha256).length,
    passages: (await q(`select * from research_passage_docs(array[$1], 50, null, 'ctrl')`, [word])).length + (await q('select * from research_passage_docs(array[$1], 50, null, null)', [word])).length,
    pending: (await q('select * from research_chunks_pending(100)')).filter(r => r.sha256 === copy.sha256).length,
    counted: (await sizes()) - size,
  }
  await q(`insert into material_text_chunks (sha256, chunk_index, char_start, char_end, model, embedding) values ($1, 0, 0, 5, 'test', $2)`, [copy.sha256, unit])
  reads.near = (await q(`select * from research_passages_near($1, 'test', 100, null, 'ctrl')`, [unit])).filter(r => r.sha256 === copy.sha256).length
  return reads
}
const hidden = { grouped: 0, shelf: 0, docs: 0, passages: 0, pending: 0, counted: 0, near: 0 }
assert.deepEqual(await everywhere('openterm', 'Openterm words.'), { grouped: 3, shelf: 2, docs: 2, passages: 2, pending: 1, counted: 2, near: 1 }, 'the same reads do find a text that is not private')

await filed({ shelf: 'mindmake', content: 'Liveterm words.', title: 'Private', sharing: 'private' })
assert.deepEqual(await everywhere('liveterm', 'Liveterm words.'), hidden, 'a live private copy')
const binned = await filed({ shelf: 'mindmake', content: 'Binnedterm words.', title: 'Private, archived', sharing: 'private' })
await q(`select board_material_archive($1, 'test', 'filed in the wrong place')`, [binned.id])
assert.deepEqual(await everywhere('binnedterm', 'Binnedterm words.'), hidden, 'an archived private copy')
await filed({ shelf: 'mindmake', kind: 'file', content: 'Kindterm words.', title: 'Private, not research', sharing: 'private' })
assert.deepEqual(await everywhere('kindterm', 'Kindterm words.'), hidden, 'a private copy of another kind')
await filed({ shelf: 'mindmake', content: 'Olderterm words.', title: 'Private v1', material_key: 'older', sharing: 'private' })
await filed({ shelf: 'mindmake', content: 'Something else now.', title: 'Private v2', material_key: 'older' })
assert.deepEqual(await everywhere('olderterm', 'Olderterm words.'), hidden, 'an older private version')
// A private title is not a match either.
await filed({ shelf: 'ctrl', content: 'Plain words.', title: 'Titleterm', sharing: 'private' })
assert.deepEqual([await found('titleterm', 'ctrl'), (await q(`select * from research_passage_docs(array['titleterm'], 50, null, 'ctrl')`)).length], [[], 0])
// A day's private document carried on to its piece through the working set stays hidden, also once the day's is archived.
const day = await filed({ week: '2026-12-07', day: 'mon', content: 'Carriedterm words.', title: 'Day', sharing: 'private' })
await q('update content_ideas set meta = $1 where id = $2', [JSON.stringify({ materials: [{ id: day.id, kind: 'research', title: 'Carried', content: 'Carriedterm words.' }] }), piece])
await q(`select board_material_archive($1, 'test', 'carried')`, [day.id])
assert.equal((await q(`select count(*)::int n from piece_materials where title = 'Carried'`))[0].n, 1)
assert.deepEqual([await found('carriedterm', 'publication'), (await q(`select * from research_find('carriedterm', 10)`)).length], [[], 0])
// A label an entry on the working set names goes into the store with it; one that names none, or no such label, is the group's.
const entry = (id, sharing) => ({ id, kind: 'research', title: id, content: `Entryterm ${id}.`, ...(sharing ? { sharing } : {}) })
await q('update content_ideas set meta = $1 where id = $2', [JSON.stringify({ materials: [entry('carried shared', 'shared'), entry('carried plain'), entry('carried odd', 'public')] }), piece])
assert.deepEqual(await found('entryterm', 'publication'), ['carried odd own', 'carried plain own', 'carried shared own'])
assert.deepEqual(await found('entryterm', 'legibility'), ['carried shared shared'])

// ── the label belongs to the document ────────────────────────────────────────────────────────────────────────────────
const relabel = async (id, to, by = 'Krish', why = 'his words') => (await q('select research_relabel($1, $2, $3, $4) r', [id, to, by, why]))[0].r
const labels = async key => (await q('select version, sharing, sharing_by, sharing_why from piece_materials where material_key = $1 order by version', [key])).map(r => `${r.version} ${r.sharing} ${r.sharing_by ?? '-'} ${r.sharing_why ?? '-'}`)
const version = (key, n, extra = {}) => filed({ shelf: 'mindmake', content: `${key} version ${n}.`, title: key, material_key: key, ...extra })
// A writer's private holds against every later writer.
await version('sticky', 1, { sharing: 'private' })
assert.equal((await version('sticky', 2)).sharing, 'private')
assert.equal((await version('sticky', 3, { sharing: 'shared' })).sharing, 'private')
assert.equal((await version('sticky', 4, { sharing: 'group' })).sharing, 'private')
assert.deepEqual(await found('sticky', 'legibility'), [])
// Only a named person lifts it, and then on every version.
const sticky = (await q(`select id from piece_materials where material_key = 'sticky' and version = 2`))[0].id
for (const nobody of ['', '   ', null]) assert.deepEqual(await relabel(sticky, 'shared', nobody), { ok: false, error: 'name_required' })
assert.deepEqual(await found('sticky', 'legibility'), [])
const lifted = await relabel(sticky, 'shared')
assert.deepEqual([lifted.ok, lifted.versions_changed, lifted.material.sharing, lifted.material.sharing_by], [true, 4, 'shared', 'Krish'])
assert.ok(lifted.material.sharing_at)
assert.deepEqual(await labels('sticky'), [1, 2, 3, 4].map(n => `${n} shared Krish his words`))
assert.deepEqual(await found('sticky', 'legibility'), ['sticky shared'])
// A label a person confirms is recorded though it was already that, so the next writer cannot change it.
const kept = await version('kept', 1)
assert.deepEqual([(await relabel(kept.id, 'group')).versions_changed, await labels('kept')], [0, ['1 group Krish his words']])
assert.equal((await version('kept', 2, { sharing: 'shared' })).sharing, 'group')
// Without a person's word a new version keeps the last label, or takes the one its writer names.
await version('plain', 1, { sharing: 'shared', drive_file_id: DRIVE[0], original_date: '2025-05-01' })
const plain = await version('plain', 2)
assert.deepEqual([plain.sharing, plain.drive_file_id, plain.original_date], ['shared', DRIVE[0], '2025-05-01'])
assert.equal((await version('plain', 3, { sharing: 'group' })).sharing, 'group')
// The older versions take the narrower label with it, so no version stays open to a venture the newest is closed to, and
// only a person widens the document again.
assert.deepEqual(await labels('plain'), [1, 2, 3].map(n => `${n} group unknown a new version was filed as group`))
const wider = await put({ shelf: 'mindmake', content: 'plain version 4.', title: 'plain', material_key: 'plain', sharing: 'shared' })
assert.deepEqual([wider.duplicate, wider.material.sharing, wider.not_taken], [false, 'group', ['sharing']])
// A wider new version leaves the older ones as they were.
await version('widened', 1); await version('widened', 2, { sharing: 'shared' })
assert.deepEqual(await labels('widened'), ['1 group - -', '2 shared - -'])
// What a person said holds against a writer's narrower label, and never against private.
await relabel((await version('said', 1)).id, 'shared')
assert.equal((await version('said', 2, { sharing: 'group' })).sharing, 'shared')
assert.equal((await version('said', 3, { sharing: 'private' })).sharing, 'private')
assert.ok((await labels('said')).every(l => / private /.test(l)))

// ── the same words filed again ───────────────────────────────────────────────────────────────────────────────────────
const refile = (content, more) => put({ shelf: 'mindmake', content, title: 'Filed twice', ...more })
const columns = r => [r.duplicate, r.material.sharing, r.material.drive_file_id, r.material.original_date, r.material.url, r.not_taken]
const from = { drive_file_id: DRIVE[0], original_date: '2024-02-02', url: 'https://example.com/a' }
assert.deepEqual(columns(await refile('Refiled words.', {})), [false, 'group', null, null, null, []])
// What the first filing left out is filled, and a wider label is not taken. The answer says so.
assert.deepEqual(columns(await refile('Refiled words.', { ...from, sharing: 'shared' })), [true, 'group', from.drive_file_id, from.original_date, from.url, ['sharing']])
assert.deepEqual(columns(await refile('Refiled words.', from)), [true, 'group', from.drive_file_id, from.original_date, from.url, []])
// What is already there stays, each named in the answer.
assert.deepEqual(columns(await refile('Refiled words.', { drive_file_id: DRIVE[1], original_date: '2025-05-05', url: 'https://example.com/b' })),
  [true, 'group', from.drive_file_id, from.original_date, from.url, ['drive_file_id', 'original_date', 'url']])
assert.deepEqual(columns(await refile('Refiled words.', { sharing: 'private' })), [true, 'private', from.drive_file_id, from.original_date, from.url, []])
// A narrower label is taken on words already filed, on every version, unless a person set the wider one.
await version('narrowed', 1, { sharing: 'shared' }); await version('narrowed', 2)
const narrowed = await put({ shelf: 'mindmake', content: 'narrowed version 1.', title: 'narrowed', material_key: 'narrowed', sharing: 'group', added_by: 'sorter' })
assert.deepEqual([narrowed.duplicate, narrowed.material.sharing, narrowed.not_taken], [true, 'group', []])
assert.deepEqual(await labels('narrowed'), [1, 2].map(n => `${n} group sorter filed again as group`))
await relabel((await version('open', 1)).id, 'shared')
const stays = await put({ shelf: 'mindmake', content: 'open version 1.', title: 'open', material_key: 'open', sharing: 'group' })
assert.deepEqual([stays.material.sharing, stays.not_taken], ['shared', ['sharing']])
// The label in an answer is the one that holds: words private in one place are private in the answer to every other filing,
// and in the row a stale version is refused with.
await filed({ shelf: 'ctrl', content: 'Kept words.', title: 'Kept', sharing: 'private' })
const twin = await put({ shelf: 'mindmake', content: 'Kept words.', title: 'Twin', material_key: 'twin', sharing: 'group' })
assert.deepEqual([twin.duplicate, twin.material.sharing, twin.not_taken], [false, 'private', ['sharing']])
const stale = await put({ shelf: 'mindmake', content: 'Other words.', title: 'Twin', material_key: 'twin', base_version: 0 })
assert.deepEqual([stale.error, stale.current.sharing], ['version_conflict', 'private'])
// Private always lands, on every version, whether the words are new or were filed before.
assert.equal((await version('kept', 3, { sharing: 'private', added_by: 'sorter' })).sharing, 'private')
assert.deepEqual((await labels('kept')).map(l => l.split(' ').slice(0, 3).join(' ')), ['1 private sorter', '2 private sorter', '3 private sorter'])
const again = await put({ shelf: 'mindmake', content: 'plain version 1.', title: 'plain', material_key: 'plain', sharing: 'private' })
assert.deepEqual([again.duplicate, again.material.sharing, (await labels('plain')).every(l => / private /.test(l))], [true, 'private', true])
for (const [bad, error] of [[{ sharing: 'public' }, 'invalid_sharing'], [{ drive_file_id: 'x' }, 'invalid_drive_file'], [{ original_date: 'sometime' }, 'invalid_original_date']]) {
  assert.deepEqual(await put({ shelf: 'ctrl', content: 'Refused.', ...bad }), { ok: false, error })
}
assert.deepEqual([(await relabel(sticky, 'public')).error, (await relabel('00000000-0000-4000-8000-000000000000', 'group')).error], ['invalid_sharing', 'material_not_found'])

// ── the board's own read carries the label ───────────────────────────────────────────────────────────────────────────
await filed({ piece_id: piece, content: 'Kept to himself.', title: 'Private on the piece', sharing: 'private' })
const overlay = (await q('select board_overlay(array[$1]::uuid[], null) r', [piece]))[0].r.materials
const sharingOf = title => overlay.find(m => m.title === title)?.sharing
assert.deepEqual([sharingOf('Piece doc'), sharingOf('Private on the piece'), sharingOf('Carried')], ['group', 'private', 'private'])
// A link and a file kept private in one place are private on the board too, by address and by bytes.
const bytes = 'a'.repeat(64)
for (const twin of [{ storage: 'link', url: 'https://example.com/kept', title: 'Link twin' }, { storage: 'bucket', kind: 'pdf', sha256: bytes, bytes: 9, object_key: `files/${bytes}.pdf`, title: 'File twin' }]) {
  await filed({ piece_id: piece, ...twin })
  const label = async () => (await q('select board_overlay(array[$1]::uuid[], null) r', [piece]))[0].r.materials.find(m => m.title === twin.title).sharing
  assert.equal(await label(), 'group')
  await filed({ shelf: 'ctrl', ...twin, sharing: 'private' })
  assert.equal(await label(), 'private', twin.title)
}

// ── the walls ────────────────────────────────────────────────────────────────────────────────────────────────────────
// The server relabels through research_relabel alone, and names no Drive file on a row already filed.
for (const set of [`title = 'x'`, `sharing = 'shared'`, `drive_file_id = '${DRIVE[1]}'`]) await assert.rejects(q(`update piece_materials set ${set}`), /permission denied/, set)
await assert.rejects(q(`update knowledge_group_members set knowledge_group = 'other'`), /permission denied/)
await owner()
// For the owner too a Drive file id, a date and an address are filled once and never changed, and nothing else opens.
await q(`update piece_materials set drive_file_id = '${DRIVE[1]}', original_date = '2020-01-01', url = 'https://example.com/a' where title = 'Not from Drive'`)
for (const set of [`drive_file_id = '${DRIVE[0]}'`, 'drive_file_id = null', `original_date = '2021-01-01'`, 'original_date = null', `url = 'https://example.com/b'`, 'url = null', `title = 'x'`]) {
  await assert.rejects(q(`update piece_materials set ${set} where title = 'Not from Drive'`), /keeps every version/, set)
}
const open = await q(`select p.proname, r.rolname from pg_proc p cross join pg_roles r
  where p.pronamespace = 'public'::regnamespace and (p.proname like 'research_%' or p.proname in ('board_material_put', 'board_overlay', 'board_capture_materials'))
    and r.rolname in ('anon', 'authenticated') and has_function_privilege(r.oid, p.oid, 'execute')`)
assert.deepEqual(open, [], 'only the server runs any of them')
assert.deepEqual(await q(`select relname from pg_class where relname in ('knowledge_group_members', 'research_shelves', 'piece_materials', 'material_text_words') and not relrowsecurity`), [])
// Without this the planner reads every text, which is past the 8 second limit on the live library.
for (const f of ['research_find_for', 'research_find_on']) assert.ok((await q('select proconfig from pg_proc where proname = $1', [f]))[0].proconfig.includes('enable_seqscan=off'), f)
// A search ranks from the stored word lists, and a list that is missing costs time and never a result.
const lists = async () => (await q(`select count(*)::int n from material_texts t where not exists (select 1 from material_text_words w
  where w.sha256 = t.sha256 and w.words = to_tsvector('english', left(t.content, 200000)))`))[0].n
assert.equal(await lists(), 0, 'every text filed since has its word list, and the right one')
await service()
for (let i = 1; i < 5; i++) await filed({ shelf: 'ctrl', content: `Rankterm ${'rankterm and other words. '.repeat(i * i)}`, title: `Ranked ${i}` })
await owner()
const ask = `select title, rank, snippet from research_find_for('rankterm', 50, null, null, null, 'mm_ctrl', null)`
const ranked = await q(ask)
assert.equal(ranked.length, 4)
await db.exec(`create temp table kept as select * from material_text_words; update material_text_words set words = to_tsvector('english', 'nothing of the kind')`)
assert.ok((await q(ask)).every(r => r.rank === 0), 'the rank comes from the stored list')
await db.exec('delete from material_text_words')
assert.deepEqual(await q(ask), ranked, 'with no list at all the answer is the same')
await db.exec('insert into material_text_words select * from kept')
await service(); await assert.rejects(q('select * from material_text_words'), /permission denied/); await owner()
// Who is asking is worked out once a search, not once a document: that was half a second on 1,222 of them.
assert.match((await q(`select prosrc from pg_proc where proname = 'research_docs_for'`))[0].prosrc, /asker as materialized/)
await db.close()
console.log('research groups: who finds what, private from nowhere, words filed twice, labels that hold, and the walls, all passed')
