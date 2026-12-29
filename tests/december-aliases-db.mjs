import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
const { PGlite } = await import(pathToFileURL(process.argv[2]).href)
const db = new PGlite()
const repair = await readFile('supabase/migrations/20270101090800_recover_december_aliases.sql', 'utf8')
await db.exec(`
 create table trend_observations(id bigint primary key, observed_on date, title text, snippet text);
 create table trend_entities(slug text primary key, aliases text[]);
 create table trend_observation_entities(observation_id bigint, entity_slug text, extractor text,
   confidence numeric, matched_on text, unique(observation_id, entity_slug, extractor));
 insert into trend_observations values
 (1,'2026-12-14','agent',null),(2,'2026-12-15','agentic fragment gpt50 x-ai',null),
 (3,'2026-12-29','AGENT and multi-agent','x.ai'),(4,'2026-12-30','agent',null),
 (5,'2026-12-25',null,'(gpt-4) and C++'),(6,'2026-12-26','x.ai','agent');
 insert into trend_observation_entities values(6,'x','alias',1,'preserved'), (3,'x','other',1,'separate');`)
await assert.rejects(db.exec(repair), /No registry/)
await db.exec("insert into trend_entities values ('x',array['x.ai']),('a',array['agent','multi-agent']),('g',array['gpt','rag']),('c',array['c++'])")
for (let attempt = 0; attempt < 2; attempt++) {
  await db.exec(repair)
  const { rows } = await db.query('select observation_id::text as id, matched_on as word from trend_observation_entities order by 1,2')
  assert.deepEqual(rows.map(r => [r.id,r.word]), [['3','agent'],['3','separate'],['3','x.ai'],['5','c++'],['5','gpt'],['6','agent'],['6','preserved']])
}
await db.close()
console.log('December alias repair passed twice')
