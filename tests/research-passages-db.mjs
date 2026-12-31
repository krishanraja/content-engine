// The passage search on its real migration (supabase/migrations/20270103090000_research_passages.sql), read only.
//   node tests/research-passages-db.mjs /abs/path/@electric-sql/pglite/dist/index.js
// One shelf never shows another's research, the text index finds a document with no vector and by its last words, the nearest passage comes
// first and only among vectors of the same model, and the backfill lists what is still to embed, newest first.
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const at = pathToFileURL(process.argv[2])
const { PGlite } = await import(at.href)
const { vector } = await import(new URL('./vector/index.js', at).href)
const db = new PGlite({ extensions: { vector } })
const sql = name => readFile(new URL(`../supabase/migrations/${name}`, import.meta.url), 'utf8')

await db.exec(`
  create role anon; create role authenticated; create role service_role bypassrls;
  create table content_ideas (id uuid primary key, title text);
  create table material_texts (sha256 text primary key, content text not null);
  create index material_texts_search on material_texts using gin (to_tsvector('english', left(content, 200000)));
  create table piece_materials (id uuid primary key default gen_random_uuid(), scope text, piece_id uuid, material_key text, version int,
    kind text, role text, title text, storage text default 'text', text_sha256 text, archived_at timestamptz, added_at timestamptz, venture text, shelf text);
  insert into content_ideas values ('11111111-1111-4111-8111-111111111111', 'The lease piece');`)
await db.exec(await sql('20261231090000_material_text_chunks.sql'))
await db.exec(await sql('20270103090000_research_passages.sql'))
await db.exec(await sql('20270103090000_research_passages.sql'))

const add = async (sha, content, m = {}) => {
  await db.query('insert into material_texts values ($1, $2) on conflict do nothing', [sha, content])
  await db.query(`insert into piece_materials (scope, piece_id, material_key, version, kind, title, text_sha256, archived_at, added_at, venture, shelf)
    values ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)`,
  [m.scope ?? 'day:2026-12-01/mon', m.piece ?? null, m.key ?? sha, m.version ?? 1, m.kind ?? 'research', m.title ?? sha, sha, m.archived ?? null, m.at ?? '2026-12-01', m.venture ?? null, m.shelf ?? null])
}
await add('lease', 'Northwind signed a lease for a data centre.', { piece: '11111111-1111-4111-8111-111111111111', at: '2026-12-05' })
await add('leases', 'Many leases were signed.', { at: '2026-12-04' })
await add('other', 'Nothing to see.', { at: '2026-12-03', title: 'Northwind background' })
await add('old', 'Northwind lease, first draft.', { key: 'k', version: 1 })
await add('new', 'A rewritten note.', { key: 'k', version: 2, at: '2026-12-02' })
await add('binned', 'Northwind lease.', { archived: '2026-12-02' })
await add('picture', 'Northwind lease.', { kind: 'cover' })
await add('book', 'Northwind lease for the book.', { scope: 'shelf:book', shelf: 'book', at: '2026-11-02' })
await add('mind', 'Northwind lease for Mindmake.', { scope: 'venture:mindmake', venture: 'mindmake', at: '2026-11-01' })

const vec = (x, y) => `[${[x, y, ...Array(1022).fill(0)].join(',')}]`
const chunk = (sha, i, start, end, v, model = 'titan') => db.query('insert into material_text_chunks (sha256, chunk_index, char_start, char_end, model, embedding) values ($1,$2,$3,$4,$5,$6)', [sha, i, start, end, model, v])
await chunk('lease', 0, 0, 43, vec(1, 0))
await chunk('leases', 0, 0, 10, vec(1, 1)) // stopped part way through its text
await chunk('other', 0, 0, 15, vec(1, 0), 'another-model')
await chunk('book', 0, 0, 29, vec(1, 0))

// Words only past the first 200,000 characters: far in, and one cut in two by the 200,000 mark itself.
const filler = 'Filler words go here. '.repeat(30_000)
await add('deep', `${filler}The Zephyr covenant expires in 2031.`, { at: '2026-11-03' })
await add('split', `${'x '.repeat(99_998)}Quokkas ${'y '.repeat(50)}`, { at: '2026-11-04' })
await chunk('deep', 0, 0, 700_000, vec(0, 1), 'done')
await chunk('split', 0, 0, 200_200, vec(0, 1), 'done')

await db.exec('set role service_role')
const shas = async (q, p) => (await db.query(q, p)).rows.map(r => r.sha256)
const docs = (terms, venture = null, shelf = null) => shas('select * from research_passage_docs($1, 10, $2, $3)', [terms, venture, shelf])
// Both words beat one, "leases" is read as "lease", a title counts, and versions, binned and other kinds stay out.
assert.deepEqual(await docs(['northwind', 'lease']), ['lease', 'leases', 'other'])
assert.deepEqual(await docs(['northwind'], null, 'book'), ['book'])
assert.deepEqual(await docs(['northwind'], 'mindmake'), ['mind'])
assert.deepEqual(await docs(['the']), [])
assert.deepEqual(await docs(['zephyr', 'covenants']), ['deep'])
assert.deepEqual(await docs(['quokka']), ['split'])
assert.deepEqual(await docs(['zephyr'], null, 'book'), [])
assert.equal((await db.query("select piece_title from research_passage_docs(array['centre'], 1, null, null)")).rows[0].piece_title, 'The lease piece')

const near = (model, shelf = null) => shas('select * from research_passages_near($1, $2, 10, null, $3)', [vec(1, 0), model, shelf])
assert.deepEqual(await near('titan'), ['lease', 'leases'])
assert.deepEqual(await near('titan', 'book'), ['book'])
assert.deepEqual(await near('another-model'), ['other'])

assert.deepEqual(await shas('select * from research_chunks_pending(10)', []), ['leases', 'new', 'mind'])
assert.deepEqual(await shas('select * from research_chunks_pending(1)', []), ['leases'])

// Only the server may read any of them.
await db.exec('reset role')
const { rows: open } = await db.query(`select p.proname, r.rolname from pg_proc p cross join pg_roles r
  where p.proname in ('research_docs_on', 'research_later_words', 'research_passage_docs', 'research_passages_near', 'research_chunks_pending')
    and r.rolname in ('anon', 'authenticated', 'service_role') and has_function_privilege(r.oid, p.oid, 'execute')`)
assert.deepEqual([open.length, new Set(open.map(o => o.rolname))], [5, new Set(['service_role'])])
// Without this the planner reads the whole library, which is past the database time limit there.
const settings = (await db.query("select proconfig from pg_proc where proname = 'research_passage_docs'")).rows[0].proconfig
assert.ok(settings.includes('enable_seqscan=off'))
// Both halves of the word search go through their own index: without the second, every long text is cut up on every question.
await db.exec("insert into material_texts select 'f' || i, repeat('plain words ' || i || ' ', 500) from generate_series(1, 1500) i; analyze material_texts")
const { prosrc } = (await db.query("select prosrc from pg_proc where proname = 'research_passage_docs'")).rows[0]
const body = prosrc.replaceAll('p_terms', "(array['zephyr', 'lease'])").replaceAll('p_limit', '10').replaceAll('p_venture', 'null::text').replaceAll('p_shelf', 'null::text')
await db.exec('set enable_seqscan = off')
const plan = (await db.query(`explain ${body}`)).rows.map(r => r['QUERY PLAN']).join('\n')
for (const index of ['material_texts_search', 'material_texts_search_later']) assert.match(plan, new RegExp(`Bitmap Index Scan on ${index}\\b`))
await db.close()
console.log('research passages: one shelf at a time, words and meaning, and the backfill list, all passed')
