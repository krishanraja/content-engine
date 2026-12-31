-- The research library searched passage by passage (2026-12-31; api/_researchPassages.ts, GET and POST
-- /api/research-library/ask). material_text_chunks (20261231090000_material_text_chunks.sql) has held passage vectors
-- since 3 December and nothing searched them. Five functions, all read only, and one index:
--
--   - research_docs_on: the documents research_find_on searches (the newest version of each research, corpus, note or
--     paste text, never an archived one, on one shelf at a time), each text once. The other two read it.
--   - research_later_words: a text's word stems past its first 200,000 characters, which is where the text index that
--     already exists stops. On 31 December 18 research documents ran past it, with 22% of the library's characters.
--     material_texts_search_later indexes them, for the texts that long only.
--   - research_passage_docs: the documents holding a question's rarest words anywhere in them, by those two indexes. A
--     document with no vector is found too. The planner reads every document for this search unless told not to (31
--     seconds against 0.07 on 31 December, past the 8 second limit), so sequential scans are off inside it.
--   - research_passages_near: the stored passages nearest a question's vector, made by the same model as theirs.
--   - research_chunks_pending: the texts with passages still to embed, newest first, for the sweep's backfill.
--
-- It changes no row. Building the index holds off writes to material_texts while it runs: reading and cutting up every
-- long text took 3.5 seconds on 31 December. Written here and applied by Krish's say-so through the Supabase MCP apply_migration
-- (supabase/migrations/ORIGIN.md); never applied by the session that wrote it. Until then the route answers
-- passage_index_unavailable.

begin;

create or replace function public.research_docs_on(p_venture text, p_shelf text)
returns table (material_id uuid, scope text, piece_id uuid, title text, sha256 text, added_at timestamptz)
language sql stable security definer set search_path = public, pg_temp as $$
  with latest as (
    select distinct on (m.scope, m.material_key) m.*
    from public.piece_materials m
    where m.storage = 'text'
    order by m.scope, m.material_key, m.version desc
  )
  select distinct on (l.text_sha256) l.id, l.scope, l.piece_id, l.title, l.text_sha256, l.added_at
  from latest l
  where l.archived_at is null and l.text_sha256 is not null
    and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'))
    -- One shelf at a time, as research_find_on: a research shelf, Make Your Mind Up's, or one venture's own.
    and (case
      when p_shelf is not null then l.scope = 'shelf:' || p_shelf
      when coalesce(p_venture, 'publication') = 'publication' then l.scope !~ '^(venture|shelf):'
      else l.scope = 'venture:' || p_venture end)
  order by l.text_sha256, l.added_at desc;
$$;

-- In stretches of 200,000 characters, so no text is too long for one tsvector, each starting 200 characters early so a
-- word on the line between two is whole in one of them.
-- Its cost is set high so the planner reads the index rather than cut up every long text on every question.
create or replace function public.research_later_words(p_content text)
returns text[]
language sql immutable parallel safe cost 100000 set search_path = pg_catalog, pg_temp as $$
  select coalesce(array_agg(distinct w), '{}'::text[])
  from generate_series(200001, length(p_content), 200000) at
  cross join lateral unnest(tsvector_to_array(to_tsvector('pg_catalog.english'::regconfig, substr(p_content, at - 200, 200200)))) w;
$$;

create index if not exists material_texts_search_later on public.material_texts
  using gin (public.research_later_words(content)) where length(content) > 200000;

create or replace function public.research_passage_docs(p_terms text[], p_limit integer, p_venture text, p_shelf text)
returns table (material_id uuid, scope text, piece_id uuid, piece_title text, title text, sha256 text, added_at timestamptz, score double precision)
language sql stable security definer set search_path = public, pg_temp set enable_seqscan = off as $$
  with docs as materialized (select * from public.research_docs_on(p_venture, p_shelf)),
  terms as materialized (
    select distinct plainto_tsquery('english', t) as q, tsvector_to_array(to_tsvector('english', t)) as stems from unnest(p_terms[1:12]) t
    where numnode(plainto_tsquery('english', t)) > 0
  ),
  -- offset 0 keeps each term its own index lookup, before the join to the shelf.
  held as materialized (
    select terms.q::text as term, x.sha256
    from terms cross join lateral (
      select mt.sha256 from public.material_texts mt
      where to_tsvector('english', left(mt.content, 200000)) @@ terms.q offset 0) x
    union
    select terms.q::text, x.sha256
    from terms cross join lateral (
      select mt.sha256 from public.material_texts mt
      where length(mt.content) > 200000 and public.research_later_words(mt.content) @> terms.stems offset 0) x
    union
    select terms.q::text, d.sha256 from terms join docs d on to_tsvector('english', d.title) @@ terms.q
  ),
  hits as materialized (select h.term, h.sha256 from held h join docs d on d.sha256 = h.sha256),
  weights as (
    select term, ln(1 + (select count(*) from docs)::double precision / count(*)) as weight from hits group by term
  ),
  ranked as (
    select h.sha256, sum(w.weight) as score from hits h join weights w on w.term = h.term
    group by h.sha256
  )
  select d.material_id, d.scope, d.piece_id, c.title, d.title, d.sha256, d.added_at, r.score
  from ranked r join docs d on d.sha256 = r.sha256
  left join public.content_ideas c on c.id = d.piece_id
  order by r.score desc, d.added_at desc, d.sha256
  limit greatest(1, least(coalesce(p_limit, 24), 50));
$$;

create or replace function public.research_passages_near(p_embedding vector(1024), p_model text, p_limit integer, p_venture text, p_shelf text)
returns table (material_id uuid, scope text, piece_id uuid, piece_title text, title text, sha256 text, added_at timestamptz,
  chunk_index integer, char_start integer, char_end integer, similarity double precision)
language sql stable security definer set search_path = public, pg_temp as $$
  -- Every passage on the shelf is compared, not the approximate index: a shelf is a filter, and the index would drop its
  -- passages behind other shelves' nearer ones. A few thousand passages take well under a second.
  with docs as materialized (select * from public.research_docs_on(p_venture, p_shelf)),
  near as materialized (
    select k.sha256, k.chunk_index, k.char_start, k.char_end, k.embedding <=> p_embedding as distance
    from public.material_text_chunks k join docs d on d.sha256 = k.sha256
    where k.model = p_model
  )
  select d.material_id, d.scope, d.piece_id, c.title, d.title, d.sha256, d.added_at,
    n.chunk_index, n.char_start, n.char_end, 1 - n.distance
  from near n join docs d on d.sha256 = n.sha256
  left join public.content_ideas c on c.id = d.piece_id
  order by n.distance, d.sha256, n.chunk_index
  limit greatest(1, least(coalesce(p_limit, 24), 100));
$$;

create or replace function public.research_chunks_pending(p_limit integer)
returns table (sha256 text)
language sql stable security definer set search_path = public, pg_temp as $$
  with docs as materialized (
    select d.sha256, max(d.added_at) as added_at from (
      select * from public.research_docs_on(null, null)
      union all
      select o.* from (select distinct m.venture, m.shelf from public.piece_materials m where m.venture is not null or m.shelf is not null) s
        cross join lateral public.research_docs_on(s.venture, s.shelf) o
    ) d group by d.sha256
  ),
  reached as (select k.sha256, max(k.char_end) as upto from public.material_text_chunks k group by k.sha256)
  select d.sha256 from docs d
  left join reached r on r.sha256 = d.sha256
  -- Passages are written in order, so a text is done once its last one reaches its last word.
  where r.upto is null
    or r.upto < (select length(rtrim(t.content, E' \n\r\t')) from public.material_texts t where t.sha256 = d.sha256)
  order by d.added_at desc, d.sha256
  limit greatest(1, least(coalesce(p_limit, 12), 100));
$$;

revoke all on function public.research_docs_on(text, text) from public, anon, authenticated;
revoke all on function public.research_later_words(text) from public, anon, authenticated;
revoke all on function public.research_passage_docs(text[], integer, text, text) from public, anon, authenticated;
revoke all on function public.research_passages_near(vector, text, integer, text, text) from public, anon, authenticated;
revoke all on function public.research_chunks_pending(integer) from public, anon, authenticated;
grant execute on function public.research_docs_on(text, text) to service_role;
-- The server adds texts, and the index calls this for each long one.
grant execute on function public.research_later_words(text) to service_role;
grant execute on function public.research_passage_docs(text[], integer, text, text) to service_role;
grant execute on function public.research_passages_near(vector, text, integer, text, text) to service_role;
grant execute on function public.research_chunks_pending(integer) to service_role;

commit;
