// The repeat gate's tables, run against the real migration in a real database
// (supabase/migrations/20270101090400_repeat_checks.sql; scripts/repeat_gate.py; config/repeat-checks.json).
//
//   node tests/repeat-checks-db.mjs /abs/path/@electric-sql/pglite/dist/index.js
//
// The migration runs twice; neither browser role may read or write either table; the service role reads and writes
// both; a correction counted once is refused (evidence_count >= 2), as is an unknown linked_by, mode or verdict; one
// row per venture, slug and week.
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const [modulePath] = process.argv.slice(2)
if (!modulePath) {
  console.error('usage: node tests/repeat-checks-db.mjs <path to @electric-sql/pglite/dist/index.js>')
  process.exit(2)
}
const { PGlite } = await import(pathToFileURL(modulePath).href)
const db = new PGlite()
await db.exec(`
  do $$ begin
    if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon; end if;
    if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated; end if;
    if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role bypassrls; end if;
  end $$;
  grant usage on schema public to service_role, anon, authenticated;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
  alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;`)
const migration = await readFile(new URL('../supabase/migrations/20270101090400_repeat_checks.sql', import.meta.url), 'utf8')
assert.doesNotMatch(migration.replace(/--.*$/gm, ''), /\b(drop|delete|truncate)\b/i, 'the migration deletes nothing')
await db.exec(migration)
await db.exec(migration) // re-runnable

const row = `insert into public.taste_repeat_checks (venture, slug, week_start, evidence_count, standard_ids, linked_by, how_to_check)
             values ('publication', 'graphics.clarity', '2026-11-30', 7, '{std-1}', 'evidence', 'Read it at phone size.')`
const run = `insert into public.repeat_gate_runs (venture, piece, format, asset_sha256, slug, mode, verdict, blocked, detail)
             values ('publication', 'p1', 'carousel', repeat('a', 64), 'graphics.clarity', 'deterministic', 'fail', true, 'sharpness 12')`

// Neither browser role may read or write either table, whatever Supabase's default privileges granted.
for (const role of ['anon', 'authenticated']) {
  await db.exec(`set role ${role}`)
  for (const table of ['taste_repeat_checks', 'repeat_gate_runs']) {
    await assert.rejects(db.query(`select * from public.${table}`), /permission denied/, `${role} may not read ${table}`)
  }
  await assert.rejects(db.query(row), /permission denied/, `${role} may not write taste_repeat_checks`)
  await assert.rejects(db.query(run), /permission denied/, `${role} may not write repeat_gate_runs`)
  await db.exec('reset role')
}

// RLS is on for both, with no policy.
for (const table of ['taste_repeat_checks', 'repeat_gate_runs']) {
  const r = (await db.query(`select relrowsecurity from pg_class where oid = 'public.${table}'::regclass`)).rows[0]
  assert.equal(r.relrowsecurity, true, `${table} has row level security`)
  const n = (await db.query(`select count(*)::int as n from pg_policies where tablename = $1`, [table])).rows[0].n
  assert.equal(n, 0, `${table} has no policy`)
}

await db.exec('set role service_role')
await db.query(row)
await db.query(run)
const read = (await db.query(`select slug, evidence_count, standard_ids, linked_by from public.taste_repeat_checks`)).rows
assert.deepEqual(read, [{ slug: 'graphics.clarity', evidence_count: 7, standard_ids: ['std-1'], linked_by: 'evidence' }])
assert.equal((await db.query('select blocked from public.repeat_gate_runs')).rows[0].blocked, true)

// One row per venture, slug and week.
await assert.rejects(db.query(row), /duplicate key|unique/, 'one row per venture, slug and week')
// A correction he gave once is not a repeat.
await assert.rejects(db.query(`insert into public.taste_repeat_checks (venture, slug, week_start, evidence_count, linked_by)
  values ('publication', 'tone.no_hype', '2026-11-30', 1, 'none')`), /check/, 'evidence_count must be at least 2')
await assert.rejects(db.query(`insert into public.taste_repeat_checks (venture, slug, week_start, evidence_count, linked_by)
  values ('publication', 'tone.no_hype', '2026-11-30', 2, 'guess')`), /check/, 'linked_by is evidence, layer or none')
await assert.rejects(db.query(run.replace("'deterministic'", "'vibes'")), /check/, 'mode is deterministic, judge or flag')
await assert.rejects(db.query(run.replace("'fail', true", "'ok', true")), /check/, 'verdict is pass, fail, pending or flagged')
// standard_ids defaults to empty.
await db.query(`insert into public.taste_repeat_checks (venture, slug, week_start, evidence_count, linked_by)
  values ('publication', 'tone.no_hype', '2026-11-30', 2, 'none')`)
assert.deepEqual((await db.query(`select standard_ids from public.taste_repeat_checks where slug = 'tone.no_hype'`)).rows[0].standard_ids, [])
await db.exec('reset role')

console.log('repeat-checks-db: every assertion held')
