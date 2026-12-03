-- The book's research shelf (Rulings, Krish, 2026-12-03: krishanraja/ghostwriter writes the book; the book is the one
-- ruled exception to Make Your Mind Up's no-name rule and lives in its own section).
--
-- The book is Make Your Mind Up's (venture 'publication'), and publication's research sits on its pieces and days, so
-- the venture shelves of 20261203090000 cannot hold it: board_scope_of refuses 'publication' as a shelf, and a book
-- has no piece. A research shelf is now its own registered thing, apart from any venture:
--
--   - research_shelves is the registry: one row per shelf (slug, label, the repository that owns it, the venture it
--     serves), active or not. Its first row is 'book', owned by krishanraja/ghostwriter, serving publication.
--   - A material may sit on a shelf: scope 'shelf:<slug>', its shelf column naming an active research_shelves slug,
--     with no piece, week, day or venture. An unknown or inactive slug is refused (unknown_shelf), never filed loose.
--   - Make Your Mind Up's search and shelf size leave every shelf out, as they leave every venture shelf out, so the
--     book's research never shows among the pieces' research. research_find_on_shelf and research_size_of_shelf read
--     one shelf alone (GET /api/research-library/find?shelf=<slug>).
--   - A shelf never reaches the Drive research library: the mirror keeps to Make Your Mind Up's pieces and days
--     (api/_researchLibrary.ts inLibrary and the Google source skip 'shelf:' scopes, as they skip 'venture:').
--   - Every other rule holds as it did: same bytes once, versions side by side, archived and never deleted.
-- Nothing already filed changes: the new column is null on every existing row.
--
-- Needs 20261203090000_research_venture_shelves.sql and 20261203100000_research_find_filters.sql applied first. Written
-- here and applied by Krish's say-so through the Supabase MCP apply_migration (supabase/migrations/ORIGIN.md); never
-- applied by the session that wrote it.

begin;

-- 1. The registry ------------------------------------------------------------------------------------------------------

create table if not exists public.research_shelves (
  slug text primary key check (slug ~ '^[a-z][a-z0-9_]{1,40}$'),
  label text not null check (btrim(label) <> '' and length(label) <= 120),
  owner_repository text not null check (owner_repository = lower(owner_repository)
    and owner_repository ~ '^[a-z0-9][a-z0-9._-]{0,99}/[a-z0-9][a-z0-9._-]{0,99}$'),
  venture text not null references public.venture_registry (slug) on update restrict on delete restrict,
  active boolean not null default true,
  why text not null,
  created_at timestamptz not null default now()
);

insert into public.research_shelves (slug, label, owner_repository, venture, why) values
  ('book', 'The book', 'krishanraja/ghostwriter', 'publication',
   'Ruling (Krish, 2026-12-03): ghostwriter writes the book, which is the one ruled exception to Make Your Mind Up''s no-name rule and lives in its own section; its research files on its own shelf, apart from the pieces.')
on conflict (slug) do nothing;

alter table public.research_shelves enable row level security;
revoke all on public.research_shelves from public, anon, authenticated;
grant select on public.research_shelves to service_role;
revoke insert, update, delete, truncate on public.research_shelves from service_role;

-- 2. A material on a shelf -----------------------------------------------------------------------------------------------

alter table public.piece_materials add column if not exists shelf text references public.research_shelves (slug)
  on update restrict on delete restrict;

alter table public.piece_materials drop constraint if exists piece_materials_scope_check;
alter table public.piece_materials add constraint piece_materials_scope_check check (scope ~ '^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|day:\d{4}-\d{2}-\d{2}/(mon|tue|wed|thu|fri|sat|sun|week)|venture:[a-z][a-z0-9_]{1,40}|shelf:[a-z][a-z0-9_]{1,40})$');
alter table public.piece_materials drop constraint if exists piece_materials_has_scope;
alter table public.piece_materials add constraint piece_materials_has_scope check (piece_id is not null or week is not null or venture is not null or shelf is not null);
alter table public.piece_materials drop constraint if exists piece_materials_on_shelf;
alter table public.piece_materials add constraint piece_materials_on_shelf check (
  (shelf is null) = (scope !~ '^shelf:')
  and (shelf is null or (scope = 'shelf:' || shelf and piece_id is null and week is null and day is null and venture is null)));
create index if not exists piece_materials_shelf on public.piece_materials (shelf, added_at desc) where shelf is not null;

-- The scope a write lands on: a piece, a day of a week, a venture's shelf, or (new) a registered research shelf. The
-- three- and four-argument forms stay for every caller that names no shelf.
create or replace function public.board_scope_of(p_piece uuid, p_week date, p_day text, p_venture text, p_shelf text,
  out scope text, out piece_id uuid, out week date, out day text, out venture text, out shelf text, out error text)
language plpgsql stable set search_path = public, pg_temp as $$
declare b record;
begin
  if p_shelf is not null then
    if p_piece is not null or p_week is not null or p_day is not null or p_venture is not null then error := 'shelf_and_piece'; return; end if;
    if not exists (select 1 from public.research_shelves s where s.slug = p_shelf and s.active) then error := 'unknown_shelf'; return; end if;
    scope := 'shelf:' || p_shelf; shelf := p_shelf;
    return;
  end if;
  select * into b from public.board_scope_of(p_piece, p_week, p_day, p_venture);
  scope := b.scope; piece_id := b.piece_id; week := b.week; day := b.day; venture := b.venture; error := b.error;
end $$;

-- One material added, now also onto a research shelf (p->>'shelf'); otherwise exactly as 20261203090000 left it.
create or replace function public.board_material_put(p jsonb) returns jsonb
language plpgsql security invoker set search_path = public, pg_temp as $$
declare
  s record; v_storage text := coalesce(p->>'storage', 'text'); v_content text := p->>'content'; v_url text := nullif(p->>'url', '');
  v_sha text; v_bytes bigint; v_key text; v_cur integer; v_row public.piece_materials; v_base integer;
begin
  select * into s from public.board_scope_of(nullif(p->>'piece_id','')::uuid, nullif(p->>'week','')::date, nullif(p->>'day',''),
    nullif(p->>'venture',''), nullif(p->>'shelf',''));
  if s.error is not null then return jsonb_build_object('ok', false, 'error', s.error); end if;
  if v_storage = 'text' then
    if v_content is null or btrim(v_content) = '' then return jsonb_build_object('ok', false, 'error', 'empty_material'); end if;
    v_sha := encode(sha256(convert_to(v_content, 'UTF8')), 'hex');
    v_bytes := octet_length(convert_to(v_content, 'UTF8'));
    if v_bytes > 2000000 then return jsonb_build_object('ok', false, 'error', 'material_too_large'); end if;
    insert into public.material_texts (sha256, content, bytes) values (v_sha, v_content, v_bytes) on conflict (sha256) do nothing;
  elsif v_storage = 'link' then
    if v_url is null or v_url !~ '^https?://' then return jsonb_build_object('ok', false, 'error', 'invalid_url'); end if;
    v_sha := encode(sha256(convert_to(v_url, 'UTF8')), 'hex'); v_bytes := octet_length(v_url);
  elsif v_storage = 'bucket' then
    v_sha := p->>'sha256'; v_bytes := (p->>'bytes')::bigint;
    if v_sha is null or v_sha !~ '^[a-f0-9]{64}$' or coalesce(p->>'object_key', '') !~ ('^files/' || v_sha || '\.[a-z0-9]{1,8}$') then
      return jsonb_build_object('ok', false, 'error', 'invalid_file');
    end if;
  else
    return jsonb_build_object('ok', false, 'error', 'invalid_storage');
  end if;
  if p ? 'sha256' and v_storage <> 'bucket' and p->>'sha256' is distinct from v_sha then return jsonb_build_object('ok', false, 'error', 'sha256_mismatch'); end if;
  v_key := coalesce(nullif(p->>'material_key', ''), 'sha:' || v_sha);
  -- One writer at a time per material key, so versions are numbered in order; other keys never wait.
  perform pg_advisory_xact_lock(hashtextextended('piece_materials/' || s.scope || '/' || v_key, 0));
  select * into v_row from public.piece_materials m where m.scope = s.scope and m.material_key = v_key and m.sha256 = v_sha;
  if found then return jsonb_build_object('ok', true, 'duplicate', true, 'material', to_jsonb(v_row)); end if;
  select max(m.version) into v_cur from public.piece_materials m where m.scope = s.scope and m.material_key = v_key;
  v_base := coalesce(nullif(p->>'base_version', '')::integer, 0);
  if p ? 'base_version' and v_base is distinct from coalesce(v_cur, 0) then
    select * into v_row from public.piece_materials m where m.scope = s.scope and m.material_key = v_key order by m.version desc limit 1;
    return jsonb_build_object('ok', false, 'error', 'version_conflict', 'current', to_jsonb(v_row));
  end if;
  insert into public.piece_materials (scope, piece_id, week, day, venture, shelf, material_key, version, kind, role, title, note, sha256, bytes,
    content_type, storage, text_sha256, object_key, url, source, source_ref, added_by, session_id, added_at)
  values (s.scope, s.piece_id, s.week, s.day, s.venture, s.shelf, v_key, coalesce(v_cur, 0) + 1, coalesce(nullif(p->>'kind', ''), 'other'),
    nullif(p->>'role', ''), left(coalesce(nullif(btrim(p->>'title'), ''), 'Untitled'), 300), nullif(left(p->>'note', 2000), ''),
    v_sha, v_bytes, nullif(p->>'content_type', ''), v_storage, case when v_storage = 'text' then v_sha end,
    case when v_storage = 'bucket' then p->>'object_key' end, v_url, coalesce(nullif(p->>'source', ''), 'session'),
    nullif(left(p->>'source_ref', 500), ''), left(coalesce(nullif(p->>'added_by', ''), 'unknown'), 80), nullif(p->>'session_id', ''),
    coalesce(nullif(p->>'added_at', '')::timestamptz, now()))
  returning * into v_row;
  return jsonb_build_object('ok', true, 'duplicate', false, 'material', to_jsonb(v_row));
end $$;

revoke all on function public.board_scope_of(uuid, date, text, text, text) from public, anon, authenticated;
grant execute on function public.board_scope_of(uuid, date, text, text, text) to service_role;

-- 3. Search: one body, three doors --------------------------------------------------------------------------------------
--
-- research_find_on holds the search once: a registered shelf (p_shelf), or else Make Your Mind Up's pieces and days
-- (p_venture null or 'publication', leaving every venture shelf and every research shelf out), or else one venture's
-- own shelf. The six-argument research_find keeps its signature and now calls it with no shelf; research_find_on_shelf
-- is the shelf's own door. The two-argument research_find, the route's fallback before 20261203100000, leaves shelves
-- out too.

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
language sql stable security definer set search_path = public, pg_temp as $$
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
    where l.archived_at is null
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
  matched as (
    select t.sha256
    from public.material_texts t, q
    where numnode(q.tsq) > 0 and to_tsvector('english', left(t.content, 200000)) @@ q.tsq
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
    select h.*, t.content,
      h.title_rank + ts_rank(to_tsvector('english', left(t.content, 200000)), (select tsq from q)) as rank
    from hits h
    join public.material_texts t on t.sha256 = h.text_sha256
    order by rank desc, h.added_at desc
    limit greatest(1, least(coalesce(p_limit, 10), 50))
  )
  select h.id, h.scope, h.piece_id, c.title, h.week, h.day, h.kind, h.role, h.title, h.version, h.sha256, h.bytes,
    h.added_at, h.rank::real,
    ts_headline('english', left(h.content, 200000), (select tsq from q), 'MaxFragments=2, MaxWords=30, MinWords=12, StartSel=«, StopSel=»'),
    case when h.scope ~ '^venture:' then substr(h.scope, 9) end, h.added_at >= now() - interval '90 days'
  from ranked h
  left join public.content_ideas c on c.id = h.piece_id
  order by h.rank desc, h.added_at desc;
$$;
revoke all on function public.research_find_on(text, integer, date, text[], boolean, text, text) from public, anon, authenticated;
grant execute on function public.research_find_on(text, integer, date, text[], boolean, text, text) to service_role;

create or replace function public.research_find(p_query text, p_limit integer, p_since date,
  p_kinds text[], p_fresh boolean, p_venture text)
returns table (
  material_id uuid, scope text, piece_id uuid, piece_title text, week date, day text, kind text, role text, title text,
  version integer, sha256 text, bytes bigint, added_at timestamptz, rank real, snippet text, venture text, fresh boolean
)
language sql stable security definer set search_path = public, pg_temp as $$
  select * from public.research_find_on(p_query, p_limit, p_since, p_kinds, p_fresh, p_venture, null);
$$;

create or replace function public.research_find_on_shelf(p_query text, p_limit integer, p_since date,
  p_kinds text[], p_fresh boolean, p_shelf text)
returns table (
  material_id uuid, scope text, piece_id uuid, piece_title text, week date, day text, kind text, role text, title text,
  version integer, sha256 text, bytes bigint, added_at timestamptz, rank real, snippet text, venture text, fresh boolean
)
language sql stable security definer set search_path = public, pg_temp as $$
  select * from public.research_find_on(p_query, p_limit, p_since, p_kinds, p_fresh, null, p_shelf)
  where p_shelf is not null;
$$;
revoke all on function public.research_find_on_shelf(text, integer, date, text[], boolean, text) from public, anon, authenticated;
grant execute on function public.research_find_on_shelf(text, integer, date, text[], boolean, text) to service_role;

-- The two-argument fallback: Make Your Mind Up only, no venture shelf and no research shelf.
create or replace function public.research_find(p_query text, p_limit integer default 10)
returns table (
  material_id uuid, scope text, piece_id uuid, piece_title text, week date, day text, kind text, role text, title text,
  version integer, sha256 text, bytes bigint, added_at timestamptz, rank real, snippet text
)
language sql stable security definer set search_path = public, pg_temp as $$
  select f.material_id, f.scope, f.piece_id, f.piece_title, f.week, f.day, f.kind, f.role, f.title, f.version, f.sha256,
    f.bytes, f.added_at, f.rank, f.snippet
  from public.research_find_on(p_query, p_limit, null, null, null, null, null) f;
$$;

-- Shelf sizes: Make Your Mind Up's leaves every shelf out; a research shelf's is null when no active shelf has that slug,
-- so the route can say "no such shelf" apart from "an empty shelf".
create or replace function public.research_shelf_size(p_venture text) returns bigint
language sql stable security definer set search_path = public, pg_temp as $$
  select count(*) from (
    select distinct on (m.scope, m.material_key) m.*
    from public.piece_materials m
    where m.storage = 'text'
      and (case when coalesce(p_venture, 'publication') = 'publication' then m.scope !~ '^(venture|shelf):' else m.scope = 'venture:' || p_venture end)
    order by m.scope, m.material_key, m.version desc
  ) l
  where l.archived_at is null
    and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'));
$$;

create or replace function public.research_size_of_shelf(p_shelf text) returns bigint
language sql stable security definer set search_path = public, pg_temp as $$
  select case when not exists (select 1 from public.research_shelves s where s.slug = p_shelf and s.active) then null else (
    select count(*) from (
      select distinct on (m.scope, m.material_key) m.*
      from public.piece_materials m
      where m.storage = 'text' and m.scope = 'shelf:' || p_shelf
      order by m.scope, m.material_key, m.version desc
    ) l
    where l.archived_at is null
      and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'))
  ) end;
$$;
revoke all on function public.research_size_of_shelf(text) from public, anon, authenticated;
grant execute on function public.research_size_of_shelf(text) to service_role;

comment on table public.research_shelves is
  'Research shelves apart from any venture: one per slug, owned by a repository, serving a venture (the first, book, is ghostwriter''s; Ruling, Krish, 2026-12-03).';
comment on function public.research_find_on_shelf(text, integer, date, text[], boolean, text) is
  'Read only: research on one registered research shelf matching a query, newest version of each, never archived (GET /api/research-library/find?shelf=<slug>).';

commit;
