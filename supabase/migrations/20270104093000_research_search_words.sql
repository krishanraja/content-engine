-- Two causes of a slow research search, both measured on the live library on 2 January 2027, where one broad search took
-- 4.3 seconds against an 8 second limit and the library was about to double.
--
-- 1. 3.7 seconds: to rank what it found, a search cut up the whole of each of 305 matching texts into words again. Each
--    text's word list is now kept once, in material_text_words, and ranking 305 texts from stored lists took 17
--    milliseconds.
-- 2. Half a second: research_docs_for worked out who is asking again for every document. It now does so once.
-- The results, their order and who may be given them are the same.
--
-- material_text_words is a table beside material_texts and not a column on it, so no read of the library waits while it
-- fills. A trigger writes the list with each new text. A list that is missing is worked out on the spot, so a gap costs
-- time and never a result. No browser role and no server role reads the table: a list is a text's words, and who may be
-- given those is decided in research_docs_for.
--
-- Needs 20270104090000_research_knowledge_groups.sql first. Merging this file applies nothing (supabase/migrations/ORIGIN.md).
-- It can be run twice. tests/research-groups-db.mjs runs it on the real chain.
--
-- ROLLBACK. Run research_docs_for, research_find_for and research_find_on again from 20270104090000, then drop the trigger
-- material_texts_words, its function, research_words_of and the table. Nothing else reads them.

begin;

create table if not exists public.material_text_words (
  sha256 text primary key references public.material_texts (sha256) on update restrict on delete restrict,
  words tsvector not null
);
alter table public.material_text_words enable row level security;
revoke all on public.material_text_words from public, anon, authenticated, service_role;

-- The same words the index material_texts_search holds: the first 200,000 characters, in English.
create or replace function public.research_words_of(p_sha text) returns tsvector
language sql stable security definer set search_path = public, pg_temp as $$
  select to_tsvector('english', left(t.content, 200000)) from public.material_texts t where t.sha256 = p_sha;
$$;

create or replace function public.material_texts_words() returns trigger
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  insert into public.material_text_words (sha256, words) values (new.sha256, to_tsvector('english', left(new.content, 200000)))
    on conflict (sha256) do nothing;
  return null;
end $$;
drop trigger if exists material_texts_words on public.material_texts;
create trigger material_texts_words after insert on public.material_texts
  for each row execute function public.material_texts_words();

insert into public.material_text_words (sha256, words)
  select t.sha256, to_tsvector('english', left(t.content, 200000)) from public.material_texts t
  on conflict (sha256) do nothing;

-- What an asker may be given, as 20270104090000 left it, with the asker worked out once (materialized) and not once a row.
create or replace function public.research_docs_for(p_venture text, p_shelf text)
returns table (material_id uuid, scope text, text_sha256 text, added_at timestamptz, sharing text, knowledge_group text,
  relation text, home text, home_slug text, home_label text)
language sql stable security definer set search_path = public, pg_temp as $$
  with asker as materialized (select public.research_group_of_asker(p_venture, p_shelf) as grp),
  latest as (
    select distinct on (m.scope, m.material_key) m.*
    from public.piece_materials m
    where m.storage = 'text'
    order by m.scope, m.material_key, m.version desc
  ),
  placed as (
    select l.id, l.scope, l.text_sha256, l.added_at, l.sharing,
      case when l.shelf is not null then coalesce(s.knowledge_group, sg.knowledge_group, s.venture)
           else coalesce(g.knowledge_group, v.slug) end as grp,
      case when l.shelf is not null then 'shelf' when l.venture is not null then 'venture' when l.piece_id is not null then 'piece' else 'day' end as home,
      coalesce(l.shelf, v.slug) as home_slug,
      case when l.shelf is not null then s.label when l.venture is not null then v.display_name else 'Make Your Mind Up' end as home_label,
      -- The asker's own: its own pieces and days or venture shelf, or a research shelf that serves it and is in its group.
      case when p_shelf is not null then l.shelf is not distinct from p_shelf
           when l.shelf is not null then s.venture = p_venture
           else v.slug = p_venture end as own
    from latest l
    left join public.research_shelves s on s.slug = l.shelf
    left join public.knowledge_group_members sg on sg.venture = s.venture
    left join public.venture_registry v on l.shelf is null and v.slug = coalesce(l.venture, 'publication')
    left join public.knowledge_group_members g on g.venture = v.slug
    where l.archived_at is null and l.text_sha256 not in (select public.research_private_texts())
      and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'))
  )
  select p.id, p.scope, p.text_sha256, p.added_at, p.sharing, p.grp,
    case when p.grp = a.grp and p.own then 'own' when p.grp = a.grp then 'group' else 'shared' end,
    p.home, p.home_slug, p.home_label
  from placed p cross join asker a
  where a.grp is not null
    and (p.grp = a.grp or p.sharing = 'shared');
$$;

-- The two searches, as 20270104090000 left them, ranking from the stored list and opening a text only to quote it.
create or replace function public.research_find_for(p_query text, p_limit integer, p_since date, p_kinds text[], p_fresh boolean,
  p_asker_venture text, p_asker_shelf text, p_only_shelf text default null)
returns table (material_id uuid, scope text, piece_id uuid, piece_title text, week date, day text, kind text, role text, title text,
  version integer, sha256 text, bytes bigint, added_at timestamptz, rank real, snippet text, venture text, fresh boolean,
  shelf text, sharing text, knowledge_group text, relation text, home text, home_slug text, home_label text,
  url text, source_ref text, drive_file_id text, original_date date)
language sql stable security definer set search_path = public, pg_temp set enable_seqscan = off as $$
  with q as materialized (select websearch_to_tsquery('english', coalesce(p_query, '')) as tsq),
  docs as materialized (
    select d.*, m.title as doc_title
    from public.research_docs_for(p_asker_venture, p_asker_shelf) d
    join public.piece_materials m on m.id = d.material_id
    where (p_since is null or m.added_at >= p_since)
      and (p_kinds is null or m.kind = any (p_kinds))
      and (p_only_shelf is null or m.shelf = p_only_shelf)
      and (p_fresh is null or (m.added_at >= now() - interval '90 days') = p_fresh)
  ),
  matched as materialized (
    select x.sha256 from q cross join lateral (
      select t.sha256 from public.material_texts t
      where numnode(q.tsq) > 0 and to_tsvector('english', left(t.content, 200000)) @@ q.tsq offset 0) x
  ),
  hits as materialized (
    select distinct on (d.text_sha256) d.*, 2 * ts_rank(to_tsvector('english', d.doc_title), q.tsq) as title_rank
    from docs d cross join q
    where numnode(q.tsq) > 0
      and (d.text_sha256 in (select sha256 from matched) or to_tsvector('english', d.doc_title) @@ q.tsq)
    order by d.text_sha256, array_position(array['own', 'group', 'shared'], d.relation), d.added_at desc
  ),
  ranked as (
    select h.*, h.title_rank + ts_rank(coalesce(w.words, public.research_words_of(h.text_sha256)), (select tsq from q)) as score
    from hits h left join public.material_text_words w on w.sha256 = h.text_sha256
    order by score desc, h.added_at desc
    limit greatest(1, least(coalesce(p_limit, 10), 50))
  )
  select m.id, m.scope, m.piece_id, c.title, m.week, m.day, m.kind, m.role, m.title, m.version, m.sha256, m.bytes, m.added_at, r.score::real,
    ts_headline('english', left(t.content, 200000), (select tsq from q), 'MaxFragments=2, MaxWords=30, MinWords=12, StartSel=«, StopSel=»'),
    m.venture, m.added_at >= now() - interval '90 days',
    m.shelf, r.sharing, r.knowledge_group, r.relation, r.home, r.home_slug, r.home_label, m.url, m.source_ref, m.drive_file_id, m.original_date
  from ranked r
  join public.piece_materials m on m.id = r.material_id
  join public.material_texts t on t.sha256 = r.text_sha256
  left join public.content_ideas c on c.id = m.piece_id
  order by r.score desc, m.added_at desc;
$$;

create or replace function public.research_find_on(p_query text, p_limit integer, p_since date,
  p_kinds text[], p_fresh boolean, p_venture text, p_shelf text)
returns table (
  material_id uuid,
  scope text,
  piece_id uuid,
  piece_title text,
  week date,
  day text,
  kind text,
  role text,
  title text,
  version integer,
  sha256 text,
  bytes bigint,
  added_at timestamptz,
  rank real,
  snippet text,
  venture text,
  fresh boolean
)
language sql stable security definer set search_path = public, pg_temp set enable_seqscan = off as $$
  with q as (
    select websearch_to_tsquery('english', coalesce(p_query, '')) as tsq
  ),
  latest as (
    select distinct on (m.scope, m.material_key) m.*
    from public.piece_materials m
    where m.storage = 'text'
    order by m.scope, m.material_key, m.version desc
  ),
  research as (
    select l.*
    from latest l
    where l.archived_at is null and l.text_sha256 not in (select public.research_private_texts())
      and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'))
      -- One shelf at a time: a research shelf, Make Your Mind Up's pieces and days, or one venture's own shelf.
      and (case
        when p_shelf is not null then l.scope = 'shelf:' || p_shelf
        when coalesce(p_venture, 'publication') = 'publication' then l.scope !~ '^(venture|shelf):'
        else l.scope = 'venture:' || p_venture end)
      and (p_since is null or l.added_at >= p_since)
      and (p_kinds is null or l.kind = any (p_kinds))
      and (p_fresh is null or (l.added_at >= now() - interval '90 days') = p_fresh)
  ),
  matched as materialized (
    select x.sha256 from q cross join lateral (
      select t.sha256 from public.material_texts t
      where numnode(q.tsq) > 0 and to_tsvector('english', left(t.content, 200000)) @@ q.tsq offset 0) x
  ),
  hits as (
    select r.*,
      2 * ts_rank(to_tsvector('english', r.title), q.tsq) as title_rank
    from research r
    cross join q
    where numnode(q.tsq) > 0
      and (r.text_sha256 in (select sha256 from matched) or to_tsvector('english', r.title) @@ q.tsq)
  ),
  ranked as (
    select h.*,
      h.title_rank + ts_rank(coalesce(w.words, public.research_words_of(h.text_sha256)), (select tsq from q)) as rank
    from hits h
    left join public.material_text_words w on w.sha256 = h.text_sha256
    order by rank desc, h.added_at desc
    limit greatest(1, least(coalesce(p_limit, 10), 50))
  )
  select h.id, h.scope, h.piece_id, c.title, h.week, h.day, h.kind, h.role, h.title, h.version, h.sha256, h.bytes,
    h.added_at, h.rank::real,
    ts_headline('english', left(t.content, 200000), (select tsq from q), 'MaxFragments=2, MaxWords=30, MinWords=12, StartSel=«, StopSel=»'),
    case when h.scope ~ '^venture:' then substr(h.scope, 9) end, h.added_at >= now() - interval '90 days'
  from ranked h
  join public.material_texts t on t.sha256 = h.text_sha256
  left join public.content_ideas c on c.id = h.piece_id
  order by h.rank desc, h.added_at desc;
$$;

revoke all on function public.research_words_of(text) from public, anon, authenticated, service_role;
revoke all on function public.material_texts_words() from public, anon, authenticated, service_role;

commit;
