// The research library's machine records on their real migration (supabase/migrations/20270104100000_research_records.sql).
//   node tests/research-records-db.mjs /abs/path/@electric-sql/pglite/dist/index.js
// It ships off, and off hands out nothing. Only research that may be read is chosen, new before old and one at a time;
// Krish's own writing, a private text and a text with a record of its own never are. Until something was served, what an
// older prompt read is read again, and every read is paid for once in the two amounts. A record is served only when
// serving is on, and never a private text's. The server cannot turn the switch or delete a record. Every document here is
// invented.
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const { PGlite } = await import(pathToFileURL(process.argv[2]).href)
const db = new PGlite()
// The parts of the store the migration reads, as 20270104090000_research_knowledge_groups.sql leaves them.
await db.exec(`
  create role anon; create role authenticated; create role service_role bypassrls;
  grant usage on schema public to service_role, anon, authenticated;
  create table material_texts (sha256 text primary key, content text not null);
  create table piece_materials (id uuid primary key default gen_random_uuid(), scope text not null, material_key text not null, version int not null default 1,
    kind text, role text, title text, storage text default 'text', text_sha256 text, source_ref text, archived_at timestamptz, added_at timestamptz not null,
    sharing text not null default 'group', original_date date);
  create function research_private_texts() returns setof text language sql stable security definer as $$
    select distinct text_sha256 from piece_materials where sharing = 'private' and text_sha256 is not null $$;
  grant execute on function research_private_texts() to service_role;`)
const migration = await readFile(new URL('../supabase/migrations/20270104100000_research_records.sql', import.meta.url), 'utf8')
await db.exec(migration)
await db.exec(migration) // It can be run twice.

const rows = async (q, p = []) => (await db.query(q, p)).rows
const one = async (q, p = []) => (await rows(q, p))[0]
const WORDS = `Lampworks rents its machines (https://paper.example/lampworks). ${'The lamps are lit at dusk. '.repeat(60)}`
const ago = days => new Date(Date.now() - days * 86_400_000).toISOString()
/** One invented document; its hash is its name, and its words say the name so no two are the same. */
const add = async (sha, m = {}) => {
  await db.query('insert into material_texts values ($1, $2) on conflict do nothing', [sha, m.content ?? `${sha} ${WORDS}`])
  return (await one(`insert into piece_materials (scope, material_key, version, kind, role, title, text_sha256, source_ref, archived_at, added_at, sharing, original_date, storage)
    values ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13) returning id`, [m.scope ?? 'day:2026-12-01/mon', m.key ?? `k-${sha}`, m.version ?? 1, m.kind ?? 'research', m.role ?? null, `Notes ${sha}`, sha,
    m.ref ?? null, m.archived ?? null, m.at ?? ago(30), m.sharing ?? 'group', m.written ?? null, m.storage ?? 'text'])).id
}

const P1 = 'research-records/1', P2 = 'research-records/2'
const stateOf = async (prompt = P1) => (await one('select research_records_state($1) as s', [prompt])).s
const settings = async set => { await db.exec(`reset role; update research_record_settings set ${set}, updated_by = 'a person', why = 'asked'; set role service_role`) }

// Off and serving nothing, as shipped.
let state = await stateOf()
assert.deepEqual(state, { mode: 'off', serve: false, new_a_day: 15, backlog_a_day: 25, tries: 0, new_today: 0, backlog_today: 0, new_usd_month: 0, backlog_usd: 0, shared_usd_month: null })

await add('new-older', { at: ago(3) })
await add('new-newest', { at: ago(1), role: 'fact_check', written: '2026-12-30' })
await add('old-b', { at: ago(40), kind: 'corpus', role: 'corpus' })
await add('old-a', { at: ago(20), kind: 'paste' })
await add('shared-elsewhere', { at: ago(50), scope: 'shelf:general', sharing: 'shared' })
const first = await add('draft', { at: ago(60), key: 'grown', version: 1 })
await add('final', { at: ago(55), key: 'grown', version: 2 })
// The same words filed again lately are not a new document.
await add('old-a', { at: ago(2), key: 'again', scope: 'day:2026-12-02/tue' })

// Every one of these is left alone.
for (const role of ['krish_notes', 'notes', 'script', 'plan', 'production_plan', 'talk', 'brief', 'ideas']) await add(`own-${role}`, { role })
for (const kind of ['note', 'output', 'storyboard', 'other']) await add(`kind-${kind}`, { kind })
// His plan is his plan however it is filed: a second copy of the same words filed as research is not read either.
await add('own-twice', { kind: 'research', role: 'research' })
await add('own-twice', { kind: 'corpus', role: 'plan', scope: 'shelf:general', archived: ago(1) })
// So is a document that was his at first, though its words were changed and it was filed again as research.
await add('notes-v1', { key: 'notes', role: 'krish_notes', version: 1 })
await add('notes-v2', { key: 'notes', kind: 'research', role: 'research', version: 2 })
await add('other-venture', { scope: 'venture:heartside' })
await add('book', { scope: 'shelf:book' })
await add('private-one', { sharing: 'private' })
await add('private-shared', { scope: 'shelf:general', sharing: 'shared' })
await add('private-shared', { scope: 'venture:heartside', sharing: 'private', archived: ago(1) })
await add('binned', { archived: ago(1) })
await add('picture', { storage: 'bucket' })
await add('deck-by-ref', { ref: 'bi-deck:42' })
await add('deck-by-key', { key: 'bi-deck:43' })
await add('short', { content: 'Lampworks rents. https://paper.example/lampworks' })
await add('no-address', { content: 'The lamps are lit at dusk. '.repeat(90) })
await add('has-one', { content: `${WORDS}\n\`\`\`json research-record\n{}\n\`\`\`\n` })

await db.exec('set role service_role')
const next = async (lane, chars = 480_000, prompt = P1) => one('select * from research_records_next($1, $2, $3)', [lane, chars, prompt])
const put = (sha, lane, m = {}) => db.query(`insert into research_records (text_sha256, status, record, lane, attempts, cost_usd, backlog_usd, updated_at, prompt_version) values ($1,$2,$3,$4,$5,$6,$7,$8,$9)
  on conflict (text_sha256) do update set status = excluded.status, record = excluded.record, lane = excluded.lane, attempts = excluded.attempts, cost_usd = excluded.cost_usd, backlog_usd = excluded.backlog_usd,
    updated_at = excluded.updated_at, prompt_version = excluded.prompt_version`,
[sha, m.status ?? 'written', (m.status ?? 'written') === 'written' ? JSON.stringify(m.record ?? { schema: 'research-record/1' }) : null, lane, m.attempts ?? 1, m.cost ?? 0.005,
  m.older ?? (lane === 'backlog' ? m.cost ?? 0.005 : 0), m.at ?? new Date().toISOString(), m.prompt ?? P1])
/** Every document of a lane, in the order it would be read, each refused as it comes. */
const order = async lane => { const out = []; for (let d; (d = await next(lane));) { out.push(d.text_sha256); await put(d.text_sha256, lane, { status: 'refused' }) } return out }

// Off hands out no document, to a run that is under way either.
assert.deepEqual([await next('new'), await next('backlog')], [undefined, undefined])
await settings("mode = 'trial'")
assert.equal((await next('backlog')).text_sha256, 'old-a')
await settings("mode = 'off'")
assert.equal(await next('new'), undefined)
await settings("mode = 'on'")

const d = await next('new')
assert.equal(d.text_sha256, 'new-newest')
assert.equal(d.content, `new-newest ${WORDS}`)
assert.deepEqual([d.attempts, Number(d.cost_usd), Number(d.backlog_usd), d.recorded_at, d.title, d.earlier], [0, 0, 0, null, 'Notes new-newest', null])
assert.equal((await next('new', 50)).content.length, 50)
assert.equal(await next('neither'), undefined)
assert.deepEqual(await order('new'), ['new-newest', 'new-older'])
const older = await next('backlog')
assert.equal(older.text_sha256, 'old-a')
await put('old-a', 'backlog', { status: 'refused' })
await put('old-b', 'backlog', { status: 'refused' })
await put('shared-elsewhere', 'backlog', { status: 'refused' })
// A later version is the same document: its id is the first version's, and the first version itself is never read.
assert.deepEqual([(await next('backlog')).text_sha256, (await next('backlog')).record_id], ['final', first])
await put('final', 'backlog', { status: 'refused' })
assert.equal(await next('backlog'), undefined)

// A failure is tried again on a later day, three times in all; what was written or refused never is.
await put('old-b', 'backlog', { status: 'failed', attempts: 1 })
assert.equal(await next('backlog'), undefined, 'not twice in one day')
await put('old-b', 'backlog', { status: 'failed', attempts: 2, cost: 0.01, at: ago(1.1) })
assert.deepEqual([(await next('backlog')).text_sha256, (await next('backlog')).attempts, Number((await next('backlog')).cost_usd)], ['old-b', 2, 0.01])
await put('old-b', 'backlog', { status: 'failed', attempts: 3, at: ago(1.1) })
assert.equal(await next('backlog'), undefined)
await assert.rejects(put('old-b', 'backlog', { status: 'failed', attempts: 4 }), /check constraint/)

// A label changed to private between two documents holds for the next one.
await db.exec('reset role')
await db.exec("delete from research_records where text_sha256 = 'new-older'; update piece_materials set sharing = 'private' where text_sha256 = 'new-older'")
await db.exec('set role service_role')
assert.equal(await next('new'), undefined)

// The counts, the two amounts and the month every project shares.
await db.exec(`reset role; create table fleet_model_calls (usd numeric, created_at timestamptz); insert into fleet_model_calls values (1.25, now()), (0.5, now()), (9, now() - interval '40 days'); set role service_role`)
await put('new-newest', 'new', { cost: 0.02 })
state = await stateOf()
assert.deepEqual([state.new_today, state.backlog_today, state.new_usd_month, state.shared_usd_month], [1, 3, 0.02, 1.75])
assert.equal(state.backlog_usd, 0.02, 'every older document ever read counts towards the one amount')
assert.equal(state.tries, 7)
// What was paid for a new text stays in its month when the text is read again as an older one.
await put('new-newest', 'backlog', { cost: 0.05, older: 0.03 })
assert.deepEqual([(await stateOf()).new_usd_month, (await stateOf()).backlog_usd], [0.02, 0.05])
await assert.rejects(put('new-newest', 'backlog', { cost: 0.01, older: 0.03 }), /check constraint/)

// A later version is given the latest moment its document was ever recorded at.
await put('draft', 'backlog', { record: { id: first, researched_at: '2026-11-03T12:00:00Z' } })
await db.exec("reset role; delete from research_records where text_sha256 = 'final'; set role service_role")
assert.deepEqual([(await next('backlog')).text_sha256, (await next('backlog')).recorded_at.toISOString()], ['final', '2026-11-03T12:00:00.000Z'])
await put('final', 'backlog', { status: 'refused' })
assert.equal(await next('backlog'), undefined)

// A second prompt reads everything again while nothing was ever served, from its first try, and what was paid stays paid.
const before = await stateOf()
state = await stateOf(P2)
assert.deepEqual([before.tries > 0, state.tries, state.backlog_usd, state.new_usd_month], [true, 0, before.backlog_usd, before.new_usd_month])
// The row a text has comes with it. A new reading leaves its record there until it has an outcome, and one that never
// began puts the whole row back.
const rowOf = sha => one('select * from research_records where text_sha256 = $1', [sha])
await put('old-a', 'backlog', { record: { id: 'paid-for' }, at: ago(2) })
const stood = await rowOf('old-a'), { text_sha256: same, earlier } = await next('backlog', 50, P2)
assert.deepEqual([same, earlier.status, earlier.record, earlier.prompt_version, 'again' in earlier], ['old-a', 'written', { id: 'paid-for' }, P1, false])
await db.query("update research_records set status = 'failed', error = 'not_finished', prompt_version = $1, updated_at = now() where text_sha256 = 'old-a'", [P2])
assert.deepEqual([(await rowOf('old-a')).record, (await next('backlog', 50, P2)).text_sha256 === 'old-a'], [{ id: 'paid-for' }, false])
await db.exec('begin; reset role; update research_record_settings set serve = true; set role service_role')
assert.deepEqual(await rows("select * from research_records_for('{old-a}')"), [], 'a failed row serves nothing, whatever it holds')
await db.exec('rollback')
await db.query(`insert into research_records select * from jsonb_populate_record(null::research_records, $1)
  on conflict (text_sha256) do update set status = excluded.status, error = excluded.error, prompt_version = excluded.prompt_version, updated_at = excluded.updated_at`, [JSON.stringify(earlier)])
assert.deepEqual(await rowOf('old-a'), stood)
await put('old-b', 'backlog', { status: 'failed', attempts: 3, cost: 0.03, at: ago(1.1) })
const again = async () => { const out = []; for (let d; (d = await next('backlog', 50, P2));) { out.push([d.text_sha256, d.attempts, Number(d.backlog_usd)]); await put(d.text_sha256, 'backlog', { prompt: P2, status: 'refused', cost: 0.1, older: Number(d.backlog_usd) }) } return out }
assert.deepEqual(await again(), [['old-a', 0, 0.005], ['old-b', 0, 0.03], ['shared-elsewhere', 0, 0.005], ['final', 0, 0.005]])
assert.equal((await stateOf(P2)).tries, 4)
// From the first day of serving every row stays, and turning serving off again does not change that.
assert.equal((await one('select first_served_at as at from research_record_settings')).at, null)
await settings('serve = true')
const servedFrom = (await one('select first_served_at as at from research_record_settings')).at
assert.ok(servedFrom)
await settings('serve = false, first_served_at = null')
assert.deepEqual((await one('select first_served_at as at from research_record_settings')).at, servedFrom)
assert.equal(await next('backlog', 50, 'research-records/3'), undefined)

// Serving: nothing until it is on, then the written ones alone, as a block the reader finds, and never a private text's.
const record = { schema: 'research-record/1', id: first, title: 'A "quoted" title\nwith ``` in it' }
await put('final', 'backlog', { record })
await db.query("update research_records set quotes = $1 where text_sha256 = 'final'", [JSON.stringify({ c1: 'a quote that is never served' })])
const served = async () => rows('select * from research_records_for($1) order by 1', [['final', 'old-a', 'old-b', 'nothing']])
assert.deepEqual(await served(), [])
await assert.rejects(db.exec("update research_record_settings set mode = 'on'"), /permission denied/, 'the server reads the switch and cannot turn it')
await db.exec("reset role; update research_record_settings set serve = true, mode = 'trial', updated_by = 'a person', why = 'asked'; set role service_role")
assert.equal((await stateOf()).mode, 'trial')
const [block, ...rest] = await served()
assert.deepEqual([block.text_sha256, rest.length], ['final', 0])
const found = [...`${WORDS}${block.block}`.matchAll(/^[ \t]*```+[ \t]*json[ \t]+research-record[ \t]*\n([\s\S]*?)^[ \t]*```+[ \t]*$/gm)]
assert.equal(found.length, 1)
assert.deepEqual(JSON.parse(found[0][1]), record)
assert.ok(!JSON.stringify(block).includes('never served'))
await db.exec("reset role; update piece_materials set sharing = 'private' where text_sha256 = 'draft'; set role service_role")
assert.equal((await served()).length, 1, 'another version has other words')
await db.exec("reset role; update piece_materials set sharing = 'private' where text_sha256 = 'final'; set role service_role")
assert.deepEqual(await served(), [])

// A record is never deleted, a row without one says so, and nobody but the server reads any of it.
await assert.rejects(db.exec('delete from research_records'), /permission denied/)
await assert.rejects(db.query("insert into research_records (text_sha256, status, lane, prompt_version) values ('draft', 'written', 'new', 'p')"), /check constraint/)
await assert.rejects(db.exec("update research_records set status = 'refused' where text_sha256 = 'final'"), /check constraint/, 'a refused document has no record')
await assert.rejects(db.query("insert into research_records (text_sha256, status, lane, prompt_version) values ('unknown', 'failed', 'new', 'p')"), /foreign key/)
for (const role of ['anon', 'authenticated']) {
  await db.exec(`reset role; set role ${role}`)
  for (const q of ['select * from research_records', 'select * from research_record_settings', "select research_records_state('p')", "select * from research_records_next('new', 10, 'p')", "select * from research_records_for('{final}')"]) await assert.rejects(db.query(q), /permission denied/, `${role}: ${q}`)
}
await db.exec('reset role')
for (const t of ['research_records', 'research_record_settings']) assert.equal((await one('select relrowsecurity as on from pg_class where relname = $1', [t])).on, true)
console.log('research records: ok')
