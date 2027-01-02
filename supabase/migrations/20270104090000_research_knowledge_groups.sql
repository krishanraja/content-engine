-- Knowledge groups and sharing labels for the research library (Ruling, Krish, 2027-01-02, quoted below).
--
-- CTRL, mind/make and Make Your Mind Up share one knowledge group, mindmake_group. Every other venture is a group of its
-- own, and so is the book's shelf. Each stored document carries one label in piece_materials.sharing:
--   shared   every venture may read it.
--   group    only its own group may read it. This is the default, and what a writer chooses when it is unsure.
--   private  no search, no read for another project, no mirror and no embedding returns it, wherever its words are filed.
-- Ruling (Krish, 2027-01-02): the three "are all part of one venture and knowledge should be treated as such. What each
-- one does with it is very different though." He also said yes to the labels being kept in this database.
--
-- A label is a filing rule between Krish's own projects. It is not a security wall: whoever holds the engine key says
-- which venture is asking.
--
-- Needs 20270103090000_research_passages.sql first. Written and tested by a session (tests/research-groups-db.mjs).
-- Merging this file applies nothing: it is applied by Krish's say-so (supabase/migrations/ORIGIN.md). It can be run twice.
--
-- ROLLBACK. Run the create or replace function statements again from the files that held them before this one:
--   20261125093000_board_sessions_and_piece_store.sql   board_overlay, board_capture_materials
--   20261230090000_research_book_shelf.sql              board_material_put, research_find_on, research_shelf_size,
--                                                       research_size_of_shelf
--   20270103090000_research_passages.sql                research_docs_on
-- then drop research_find_for, research_reach_of, research_docs_for, research_group_of_asker, research_group_of_home,
-- research_relabel, research_fill_once and research_private_texts. Keep the new columns, the trigger,
-- knowledge_group_members and the two new shelves: older code does not read them, and dropping the sharing column would
-- forget what is private. Before the functions go back, know that the older searches return private documents, so archive
-- those first (board_material_archive).

begin;

-- 1. Which ventures are one knowledge group. A venture with no row is a group of its own.
create table if not exists public.knowledge_group_members (
  venture text primary key references public.venture_registry (slug) on update restrict on delete restrict,
  knowledge_group text not null check (knowledge_group ~ '^[a-z][a-z0-9_]{1,40}$'),
  why text not null,
  created_at timestamptz not null default now()
);
alter table public.knowledge_group_members enable row level security;
revoke all on public.knowledge_group_members from public, anon, authenticated, service_role;
grant select on public.knowledge_group_members to service_role;
insert into public.knowledge_group_members (venture, knowledge_group, why) values
  ('mm_ctrl', 'mindmake_group', 'Ruling (Krish, 2027-01-02): CTRL, mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such".'),
  ('mindmake', 'mindmake_group', 'Ruling (Krish, 2027-01-02): CTRL, mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such".'),
  ('publication', 'mindmake_group', 'Ruling (Krish, 2027-01-02): CTRL, mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such".')
on conflict (venture) do nothing;

-- A shelf is in its venture's group unless it names its own. The book serves publication and is a group of its own.
alter table public.research_shelves add column if not exists knowledge_group text
  check (knowledge_group is null or knowledge_group ~ '^[a-z][a-z0-9_]{1,40}$');
update public.research_shelves set knowledge_group = 'book' where slug = 'book' and knowledge_group is distinct from 'book';

-- 2. Who may be given each document, where its file is in Drive, and the date it was written.
alter table public.piece_materials add column if not exists sharing text not null default 'group'
  check (sharing in ('shared', 'group', 'private'));
alter table public.piece_materials add column if not exists sharing_by text check (sharing_by is null or length(sharing_by) between 1 and 80);
alter table public.piece_materials add column if not exists sharing_at timestamptz;
alter table public.piece_materials add column if not exists sharing_why text check (sharing_why is null or length(sharing_why) <= 500);
alter table public.piece_materials add column if not exists drive_file_id text check (drive_file_id is null or drive_file_id ~ '^[A-Za-z0-9_-]{10,200}$');
alter table public.piece_materials add column if not exists original_date date;
create index if not exists piece_materials_drive_file on public.piece_materials (drive_file_id, added_at desc) where drive_file_id is not null;
create index if not exists piece_materials_shared on public.piece_materials (added_at desc) where sharing = 'shared';
create index if not exists piece_materials_private on public.piece_materials (sha256) where sharing = 'private';

-- Every version is still kept as filed: only the archive fields and, now, the sharing fields change. A Drive file id, the
-- date a document was written and its address may each be filled in once, on a row that has none.
create or replace function public.piece_materials_archive_only() returns trigger
language plpgsql set search_path = public, pg_temp as $$
declare open text[] := array['archived_at', 'archived_by', 'archive_reason', 'sharing', 'sharing_by', 'sharing_at', 'sharing_why'];
begin
  if old.drive_file_id is null then open := open || 'drive_file_id'::text; end if;
  if old.original_date is null then open := open || 'original_date'::text; end if;
  if old.url is null then open := open || 'url'::text; end if;
  if (to_jsonb(new) - open) is distinct from (to_jsonb(old) - open) then
    raise exception 'piece_materials keeps every version: only the archive fields and the sharing fields change, and an empty drive_file_id, original_date or url is filled once' using errcode = 'P0001';
  end if;
  return new;
end $$;

-- The rows already filed from Drive named their file only in source_ref: 'drive:<id>', or 'drive:<id>:text' for the words
-- taken out of it.
update public.piece_materials set drive_file_id = substring(source_ref from '^drive:([A-Za-z0-9_-]{10,200})(?::text)?$')
  where drive_file_id is null and source_ref ~ '^drive:[A-Za-z0-9_-]{10,200}(:text)?$';

-- Every text that any row labels private: of any kind, any version, any place, archived or not. Each read below leaves
-- these words out wherever else they are filed, so a second copy never gives a private text away. A private link (by its
-- address) and a private file (by its bytes) are in it too, for the board's own read.
create or replace function public.research_private_texts() returns setof text
language sql stable security definer set search_path = public, pg_temp as $$
  select distinct m.sha256 from public.piece_materials m where m.sharing = 'private';
$$;

-- A document's label, changed on every version of it at once, with who changed it, when and why. Confirming the label a
-- document already has is recorded too, so a later writer cannot change it. This is the only way out of private. The
-- server has no grant on these columns, so a label changes here and nowhere else.
create or replace function public.research_relabel(p_id uuid, p_sharing text, p_by text, p_why text) returns jsonb
language plpgsql security definer set search_path = public, pg_temp as $$
declare v public.piece_materials; n integer; v_by text := left(btrim(coalesce(p_by, '')), 80);
begin
  if coalesce(p_sharing, '') not in ('shared', 'group', 'private') then return jsonb_build_object('ok', false, 'error', 'invalid_sharing'); end if;
  if v_by = '' then return jsonb_build_object('ok', false, 'error', 'name_required'); end if;
  select * into v from public.piece_materials where id = p_id;
  if not found then return jsonb_build_object('ok', false, 'error', 'material_not_found'); end if;
  perform pg_advisory_xact_lock(hashtextextended('piece_materials/' || v.scope || '/' || v.material_key, 0));
  select count(*) into n from public.piece_materials where scope = v.scope and material_key = v.material_key and sharing <> p_sharing;
  update public.piece_materials set sharing = p_sharing, sharing_by = v_by, sharing_at = now(), sharing_why = nullif(left(p_why, 500), '')
    where scope = v.scope and material_key = v.material_key;
  select * into v from public.piece_materials where id = p_id;
  return jsonb_build_object('ok', true, 'versions_changed', n, 'material', to_jsonb(v));
end $$;

-- What a later filing of the same words adds to a row that has no Drive file, no date of writing or no address. The server
-- has no grant on these columns, so an empty one is filled here, and the trigger above keeps it as it was filled.
create or replace function public.research_fill_once(p_id uuid, p_drive_file_id text, p_original_date date, p_url text) returns void
language sql security definer set search_path = public, pg_temp as $$
  update public.piece_materials m set drive_file_id = coalesce(m.drive_file_id, p_drive_file_id),
      original_date = coalesce(m.original_date, p_original_date), url = coalesce(m.url, p_url)
    where m.id = p_id and ((m.drive_file_id is null and p_drive_file_id is not null)
      or (m.original_date is null and p_original_date is not null) or (m.url is null and p_url is not null));
$$;

-- One material added, as 20261230090000 left it, now also with p->>'sharing', p->>'drive_file_id' and p->>'original_date'.
-- No label is 'group'. A new version keeps the last version's label unless the caller names one. A label set through
-- research_relabel holds against a caller's. Private always lands, and once any version is private a new one is private
-- whatever the caller names. A label narrower than an older version's (group under shared, private under both) lands on
-- every version of the document, recorded with who filed it, so only research_relabel widens that document again.
-- Words already on file make no second row: they fill the Drive file id, the date and the address where the row has none,
-- and never take a wider label. 'not_taken' in the answer lists which of sharing, drive_file_id, original_date and url the
-- caller named and did not get. The title, the note and the kind stay as they were first filed. The label in the answer is
-- the one that holds: private when the same words are private anywhere, whatever this row's own label says.
create or replace function public.board_material_put(p jsonb) returns jsonb
language plpgsql security invoker set search_path = public, pg_temp as $$
declare
  s record; v_storage text := coalesce(p->>'storage', 'text'); v_content text := p->>'content'; v_url text := nullif(p->>'url', '');
  v_sha text; v_bytes bigint; v_key text; v_cur integer; v_row public.piece_materials; v_base integer; v_last public.piece_materials;
  v_sharing text := nullif(p->>'sharing', ''); v_drive text := nullif(p->>'drive_file_id', ''); v_written date; v_label text; v_again boolean;
  v_by text := left(coalesce(nullif(p->>'added_by', ''), 'unknown'), 80); v_wide text[] := array['private', 'group', 'shared'];
begin
  if v_sharing is not null and v_sharing not in ('shared', 'group', 'private') then return jsonb_build_object('ok', false, 'error', 'invalid_sharing'); end if;
  if v_drive is not null and v_drive !~ '^[A-Za-z0-9_-]{10,200}$' then return jsonb_build_object('ok', false, 'error', 'invalid_drive_file'); end if;
  begin v_written := nullif(p->>'original_date', '')::date; exception when others then return jsonb_build_object('ok', false, 'error', 'invalid_original_date'); end;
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
  perform pg_advisory_xact_lock(hashtextextended('piece_materials/' || s.scope || '/' || v_key, 0));
  select * into v_last from public.piece_materials m where m.scope = s.scope and m.material_key = v_key order by m.version desc limit 1;
  -- The label this filing gives the document: private first, then what research_relabel recorded, then what the caller names.
  v_label := case
    when v_sharing = 'private' or exists (select 1 from public.piece_materials m where m.scope = s.scope and m.material_key = v_key and m.sharing = 'private') then 'private'
    when v_last.sharing_by is not null then v_last.sharing
    else coalesce(v_sharing, v_last.sharing, 'group') end;
  select * into v_row from public.piece_materials m where m.scope = s.scope and m.material_key = v_key and m.sha256 = v_sha;
  v_again := found;
  if v_again then
    perform public.research_fill_once(v_row.id, v_drive, v_written, v_url);
  else
    v_cur := v_last.version;
    v_base := coalesce(nullif(p->>'base_version', '')::integer, 0);
    if p ? 'base_version' and v_base is distinct from coalesce(v_cur, 0) then
      if v_last.sha256 in (select public.research_private_texts()) then v_last.sharing := 'private'; end if;
      return jsonb_build_object('ok', false, 'error', 'version_conflict', 'current', case when v_cur is not null then to_jsonb(v_last) end);
    end if;
    insert into public.piece_materials (scope, piece_id, week, day, venture, shelf, material_key, version, kind, role, title, note, sha256, bytes,
      content_type, storage, text_sha256, object_key, url, source, source_ref, added_by, session_id, added_at,
      sharing, sharing_by, sharing_at, sharing_why, drive_file_id, original_date)
    values (s.scope, s.piece_id, s.week, s.day, s.venture, s.shelf, v_key, coalesce(v_cur, 0) + 1, coalesce(nullif(p->>'kind', ''), 'other'),
      nullif(p->>'role', ''), left(coalesce(nullif(btrim(p->>'title'), ''), 'Untitled'), 300), nullif(left(p->>'note', 2000), ''),
      v_sha, v_bytes, nullif(p->>'content_type', ''), v_storage, case when v_storage = 'text' then v_sha end,
      case when v_storage = 'bucket' then p->>'object_key' end, v_url, coalesce(nullif(p->>'source', ''), 'session'),
      nullif(left(p->>'source_ref', 500), ''), v_by, nullif(p->>'session_id', ''),
      coalesce(nullif(p->>'added_at', '')::timestamptz, now()),
      v_label, v_last.sharing_by, v_last.sharing_at, v_last.sharing_why, coalesce(v_drive, v_last.drive_file_id), coalesce(v_written, v_last.original_date))
    returning * into v_row;
  end if;
  if exists (select 1 from public.piece_materials m where m.scope = s.scope and m.material_key = v_key
      and array_position(v_wide, m.sharing) > array_position(v_wide, v_label)) then
    perform public.research_relabel(v_row.id, v_label, coalesce(nullif(btrim(v_by), ''), 'unknown'),
      case when v_again then 'filed again as ' else 'a new version was filed as ' end || v_label);
  end if;
  select * into v_row from public.piece_materials m where m.id = v_row.id;
  if v_row.sha256 in (select public.research_private_texts()) then v_row.sharing := 'private'; end if;
  return jsonb_build_object('ok', true, 'duplicate', v_again, 'material', to_jsonb(v_row), 'not_taken', to_jsonb(array_remove(array[
    case when v_sharing <> v_row.sharing then 'sharing' end, case when v_drive <> v_row.drive_file_id then 'drive_file_id' end,
    case when v_written <> v_row.original_date then 'original_date' end, case when v_url <> v_row.url then 'url' end], null)));
end $$;

-- A piece's working set into the store, as it is live, now with the label its entry names. An entry that names none, or
-- something that is not a label, is filed as one that names none always is: the label its document has, or 'group'.
create or replace function public.board_capture_materials(p_piece uuid, p_materials jsonb, p_source text default 'meta.materials') returns integer
language plpgsql security invoker set search_path = public, pg_temp as $$
declare m jsonb; v_url text; v_text text; v_n integer := 0; r jsonb; v_at timestamptz;
begin
  if p_materials is null or jsonb_typeof(p_materials) <> 'array' then return 0; end if;
  for m in select x from jsonb_array_elements(p_materials) x where jsonb_typeof(x) = 'object' loop
    v_url := nullif(m->>'url', ''); v_text := m->>'content';
    begin v_at := (m->>'at')::timestamptz; exception when others then v_at := null; end;
    r := public.board_material_put(jsonb_build_object(
      'piece_id', p_piece,
      'material_key', 'meta:' || coalesce(nullif(m->>'id', ''), md5(m::text)),
      'storage', case when coalesce(btrim(v_text), '') <> '' then 'text' else 'link' end,
      'content', case when coalesce(btrim(v_text), '') <> '' then v_text end,
      'url', case when v_url ~ '^https?://' then v_url end,
      'kind', case when m->>'store_kind' in ('screenshot','image','pdf','corpus','research','paste','link','file','output','storyboard','note','video','audio','other') then m->>'store_kind'
        when m->>'kind' in ('paste','link','file','research') then m->>'kind' else 'note' end,
      -- What a store route put on the working set beside the material (its role, note, session and door) is kept.
      'role', coalesce(case when m->>'role' ~ '^[a-z][a-z_]{0,40}$' then m->>'role' end, case when m->>'kind' = 'research' then 'research' end),
      'note', m->>'note',
      -- So is its label: a shared document carried from a day to its piece stays shared.
      'sharing', case when m->>'sharing' in ('shared', 'group', 'private') then m->>'sharing' end,
      'session_id', m->>'session_id',
      'title', coalesce(nullif(m->>'title', ''), left(v_text, 80), v_url, 'Untitled'),
      'source', case when m->>'source' in ('session','board','control_center','backfill','repo') then m->>'source' else p_source end,
      'source_ref', 'meta.materials:' || coalesce(m->>'id', ''),
      'added_by', coalesce(nullif(m->>'by', ''), 'Krish'),
      'added_at', v_at));
    if (r->>'ok')::boolean and not (r->>'duplicate')::boolean then v_n := v_n + 1; end if;
  end loop;
  return v_n;
end $$;

-- 3. The one rule: what an asker may be given, and where each thing lives.
-- The group a venture's or a research shelf's documents belong to. Switching either off changes nothing here: its documents
-- stay with the same readers, in a search and in a read by id alike.
create or replace function public.research_group_of_home(p_venture text, p_shelf text) returns text
language sql stable security definer set search_path = public, pg_temp as $$
  select case
    when p_shelf is not null then (select coalesce(s.knowledge_group, g.knowledge_group, s.venture) from public.research_shelves s
      left join public.knowledge_group_members g on g.venture = s.venture where s.slug = p_shelf)
    else (select coalesce(g.knowledge_group, v.slug) from public.venture_registry v
      left join public.knowledge_group_members g on g.venture = v.slug where v.slug = p_venture) end;
$$;

-- The asker is a venture, a research shelf asking for itself (the book), or 'none' for a caller that speaks for no
-- venture, whose group is empty: no document is in it, so it is given what is shared and nothing else. Null when there is
-- no such active asker: one that is switched off asks for nothing.
create or replace function public.research_group_of_asker(p_venture text, p_shelf text) returns text
language sql stable security definer set search_path = public, pg_temp as $$
  select case
    when p_shelf is not null then (select public.research_group_of_home(null, s.slug) from public.research_shelves s where s.slug = p_shelf and s.active)
    when p_venture = 'none' then ''
    else (select public.research_group_of_home(v.slug, null) from public.venture_registry v where v.slug = p_venture and v.active) end;
$$;

-- Every live research document the asker may be given: all of its own group's, and what is labelled shared elsewhere.
-- Never a private text. A text filed in two places is two rows.
create or replace function public.research_docs_for(p_venture text, p_shelf text)
returns table (material_id uuid, scope text, text_sha256 text, added_at timestamptz, sharing text, knowledge_group text,
  relation text, home text, home_slug text, home_label text)
language sql stable security definer set search_path = public, pg_temp as $$
  with asker as (select public.research_group_of_asker(p_venture, p_shelf) as grp),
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

-- The search across the asker's group and what is shared, each text once (the asker's own copy first), best match first.
-- p_only_shelf keeps what is on that one shelf, before the limit is counted. It opens nothing the asker could not see.
-- Sequential scans are off inside it: the planner otherwise cuts up every text (8.2 s on 2 January 2027, past the 8 s limit).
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
    select h.*, t.content, h.title_rank + ts_rank(to_tsvector('english', left(t.content, 200000)), (select tsq from q)) as score
    from hits h join public.material_texts t on t.sha256 = h.text_sha256
    order by score desc, h.added_at desc
    limit greatest(1, least(coalesce(p_limit, 10), 50))
  )
  select m.id, m.scope, m.piece_id, c.title, m.week, m.day, m.kind, m.role, m.title, m.version, m.sha256, m.bytes, m.added_at, r.score::real,
    ts_headline('english', left(r.content, 200000), (select tsq from q), 'MaxFragments=2, MaxWords=30, MinWords=12, StartSel=«, StopSel=»'),
    m.venture, m.added_at >= now() - interval '90 days',
    m.shelf, r.sharing, r.knowledge_group, r.relation, r.home, r.home_slug, r.home_label, m.url, m.source_ref, m.drive_file_id, m.original_date
  from ranked r
  join public.piece_materials m on m.id = r.material_id
  left join public.content_ideas c on c.id = m.piece_id
  order by r.score desc, m.added_at desc;
$$;

-- All that the asker may be given, counted: no row when there is no such asker, so an unknown asker never reads as
-- "nothing on file". An asker that speaks for no venture has no group.
create or replace function public.research_reach_of(p_asker_venture text, p_asker_shelf text)
returns table (knowledge_group text, own bigint, in_group bigint, shared bigint)
language sql stable security definer set search_path = public, pg_temp as $$
  select nullif(a.grp, ''), count(distinct d.text_sha256) filter (where d.relation = 'own'), count(distinct d.text_sha256) filter (where d.relation = 'group'),
    count(distinct d.text_sha256) filter (where d.relation = 'shared')
  from (select public.research_group_of_asker(p_asker_venture, p_asker_shelf) as grp) a
  left join public.research_docs_for(p_asker_venture, p_asker_shelf) d on true
  where a.grp is not null
  group by a.grp;
$$;

-- 4. The one-shelf reads keep their signatures, shapes and callers. They now leave every private text out, and
--    research_find_on uses the word index it already had (8.2 s without it on 2 January 2027). research_find,
--    research_find_on_shelf, research_passage_docs, research_passages_near and research_chunks_pending, the list of what
--    is still to embed, all read through these, so private leaves them too with no edit of their own.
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
  where l.archived_at is null and l.text_sha256 not in (select public.research_private_texts())
    and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'))
    -- One shelf at a time, as research_find_on: a research shelf, Make Your Mind Up's, or one venture's own.
    and (case
      when p_shelf is not null then l.scope = 'shelf:' || p_shelf
      when coalesce(p_venture, 'publication') = 'publication' then l.scope !~ '^(venture|shelf):'
      else l.scope = 'venture:' || p_venture end)
  order by l.text_sha256, l.added_at desc;
$$;

create or replace function public.research_shelf_size(p_venture text) returns bigint
language sql stable security definer set search_path = public, pg_temp as $$
  select count(*) from (
    select distinct on (m.scope, m.material_key) m.*
    from public.piece_materials m
    where m.storage = 'text'
      and (case when coalesce(p_venture, 'publication') = 'publication' then m.scope !~ '^(venture|shelf):' else m.scope = 'venture:' || p_venture end)
    order by m.scope, m.material_key, m.version desc
  ) l
  where l.archived_at is null and l.text_sha256 not in (select public.research_private_texts())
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
    where l.archived_at is null and l.text_sha256 not in (select public.research_private_texts())
      and (l.kind in ('research', 'corpus', 'note', 'paste') or l.role in ('research', 'sources', 'corpus', 'notes'))
  ) end;
$$;

-- The board's own read, as it is live, with each material's label. What is private anywhere, by its words, its address or
-- its bytes, is shown as private here too. The function cannot tell who is asking, so it still returns the title and the
-- note: the TypeScript hides them from the engine key (apps/control-plane/api/_pieceStore.ts).
create or replace function public.board_overlay(p_pieces uuid[], p_week date, p_all_versions boolean default false, p_archived boolean default false)
returns jsonb language sql stable security invoker set search_path = public, pg_temp as $$
  with scopes as (
    select unnest(coalesce(p_pieces, '{}'::uuid[]))::text as scope
    union select 'day:' || to_char(p_week, 'YYYY-MM-DD') || '/' || d from unnest(array['mon','tue','wed','thu','fri','sat','sun','week']) d where p_week is not null
  ), mats as (
    select m.*, (m.version = max(m.version) over (partition by m.scope, m.material_key)) as latest,
      count(*) over (partition by m.scope, m.material_key) as versions
    from public.piece_materials m where m.scope in (select scope from scopes)
  ), ev as (
    select e.*, row_number() over (partition by e.scope, e.session_id order by e.at desc, e.id desc) as rn,
      min(e.at) over (partition by e.scope, e.session_id) as first_at,
      count(*) over (partition by e.scope, e.session_id) as n,
      bool_or(e.kind in ('done','end')) over (partition by e.scope, e.session_id) as finished
    from public.board_session_events e where e.scope in (select scope from scopes)
  ), fl as (
    select distinct on (x.scope, x.name) x.* from public.board_piece_fields x where x.scope in (select scope from scopes) order by x.scope, x.name, x.revision desc
  )
  select jsonb_build_object(
    'as_of', now(),
    'materials', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'scope', m.scope, 'piece_id', m.piece_id, 'week', m.week, 'day', m.day,
        'key', m.material_key, 'version', m.version, 'versions', m.versions, 'latest', m.latest, 'kind', m.kind, 'role', m.role, 'title', m.title, 'note', m.note,
        'sha256', m.sha256, 'bytes', m.bytes, 'content_type', m.content_type, 'storage', m.storage, 'url', m.url, 'source', m.source,
        'added_by', m.added_by, 'session_id', m.session_id, 'at', m.added_at, 'archived_at', m.archived_at,
        'sharing', case when m.sha256 in (select public.research_private_texts()) then 'private' else m.sharing end) order by m.added_at desc, m.version desc)
      from mats m where (p_all_versions or m.latest) and (p_archived or m.archived_at is null)), '[]'::jsonb),
    'sessions', coalesce((select jsonb_agg(jsonb_build_object('session_id', e.session_id, 'scope', e.scope, 'piece_id', e.piece_id, 'day', e.day,
        'surface', e.surface, 'label', e.label, 'by', e.actor, 'step', e.step, 'doing', e.summary, 'last_kind', e.kind,
        'state', case when e.kind = 'done' then 'done' when e.kind = 'end' then 'ended' when e.kind = 'blocked' and e.lease_until > now() then 'blocked'
          when e.lease_until > now() then 'working' else 'quiet' end,
        'started_at', e.first_at, 'last_at', e.at, 'lease_until', e.lease_until, 'events', e.n) order by e.at desc)
      from ev e where e.rn = 1), '[]'::jsonb),
    'fields', coalesce((select jsonb_agg(jsonb_build_object('scope', x.scope, 'name', x.name, 'revision', x.revision, 'value', x.value, 'by', x.actor, 'session_id', x.session_id, 'at', x.at) order by x.name)
      from fl x), '[]'::jsonb),
    'events', coalesce((select jsonb_agg(z) from (select jsonb_build_object('id', e.id, 'scope', e.scope, 'session_id', e.session_id, 'kind', e.kind, 'step', e.step,
        'summary', e.summary, 'detail', e.detail, 'by', e.actor, 'at', e.at) z from ev e order by e.at desc, e.id desc limit 60) q), '[]'::jsonb)
  )
$$;

revoke all on function public.research_private_texts() from public, anon, authenticated;
revoke all on function public.research_relabel(uuid, text, text, text) from public, anon, authenticated;
revoke all on function public.research_fill_once(uuid, text, date, text) from public, anon, authenticated;
revoke all on function public.research_group_of_home(text, text) from public, anon, authenticated;
revoke all on function public.research_group_of_asker(text, text) from public, anon, authenticated;
revoke all on function public.research_docs_for(text, text) from public, anon, authenticated;
revoke all on function public.research_find_for(text, integer, date, text[], boolean, text, text, text) from public, anon, authenticated;
revoke all on function public.research_reach_of(text, text) from public, anon, authenticated;
grant execute on function public.research_private_texts() to service_role;
grant execute on function public.research_relabel(uuid, text, text, text) to service_role;
grant execute on function public.research_fill_once(uuid, text, date, text) to service_role;
grant execute on function public.research_group_of_home(text, text) to service_role;
grant execute on function public.research_group_of_asker(text, text) to service_role;
grant execute on function public.research_docs_for(text, text) to service_role;
grant execute on function public.research_find_for(text, integer, date, text[], boolean, text, text, text) to service_role;
grant execute on function public.research_reach_of(text, text) to service_role;

-- 5. Two more shelves. Both belong to the group of three, through the venture they name.
insert into public.research_shelves (slug, label, owner_repository, venture, why) values
  ('pitch_decks', 'Pitch decks and org charts', 'krishanraja/mindmake', 'mindmake',
   'Pitch decks and organisation charts kept as worked examples. Ruling (Krish, 2027-01-02): CTRL, mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such".'),
  ('general', 'General research', 'krishanraja/content-engine', 'publication',
   'Research that belongs to no one piece or day of Make Your Mind Up. Ruling (Krish, 2027-01-02): CTRL, mind/make and Make Your Mind Up "are all part of one venture and knowledge should be treated as such".')
on conflict (slug) do nothing;

commit;
