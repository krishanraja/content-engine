-- A short machine record of each research document, written by a model and checked by plain code (Ruling, Krish,
-- 2027-01-02: "Yes to all the models."). He was told about half a cent a document, about $1.50 a month for ten new
-- documents a day, and $6 to $7 once for the older ones. api/_researchRecordWriter.ts writes them.
--
-- The Observatory counts a research document into its evidence only when it ends in a research-record/1 block, and most
-- of the library has none. A record is kept here, beside the document: no filed text is ever changed.
--
--   research_records          one row per text, whatever came of it: written, refused by the checks, or failed. Beside
--                             a record stands the quote each of its lines rests on, for the person who reads the trial.
--   research_record_settings  the one switch: off, trial (at most ten reads in all) or on, and how many a day.
--   research_records_state    the settings and what has been read and spent so far, for the writer.
--   research_records_next     the next document to read, with its words, or none. None while the switch is off.
--   research_records_for      the written records of these texts, as the block that closes the document. It answers
--                             nothing until serve is true, and never a text that any row labels private.
--
-- It ships off: applying it reads nothing and spends nothing. Turn it on with one update, on Krish's word:
--   update public.research_record_settings set mode = 'trial', updated_by = 'Krish', why = '<his words>', updated_at = now();
-- Setting it back to 'off' holds from the next document.
--
-- Trying again. Until serve has been true once, a row written by another version of the prompt counts as unread, and a
-- trial counts only the reads of the version in use. So a prompt can be put right and tried again. What was paid for the
-- row stays on it, and both amounts count it. Its record stays too, on a row that says failed, until a new reading is
-- written or refused, and a reading that never began puts the row back as it was. From the first day of serving, every row
-- stays as it is.
--
-- Needs 20270104090000_research_knowledge_groups.sql first (the sharing label, original_date and
-- research_private_texts). Applied by Krish's say-so (supabase/migrations/ORIGIN.md), never by the session that wrote
-- it. It can be run twice. tests/research-records-db.mjs runs it.
--
-- ROLLBACK. Set mode to 'off' and serve to false: nothing is read and nothing is served. To remove it, drop the two
-- tables and the four functions. That loses the records, which were paid for.

begin;

create table if not exists public.research_records (
  text_sha256 text primary key references public.material_texts (sha256) on update restrict on delete restrict,
  status text not null check (status in ('written', 'refused', 'failed')),
  record jsonb,
  -- The quote each kept claim (c1), figure (n1), event (e1) and relationship (r1) rests on. It is never served.
  quotes jsonb not null default '{}'::jsonb,
  model text,
  prompt_version text not null,
  chars_read integer not null default 0 check (chars_read >= 0),
  parts integer not null default 0 check (parts >= 0),
  -- Everything ever paid for this text, whatever came of it, and the part that was paid while it was an older document.
  cost_usd numeric not null default 0 check (cost_usd >= 0),
  backlog_usd numeric not null default 0 check (backlog_usd between 0 and cost_usd),
  -- What the checks removed, as counts by reason, never the words themselves.
  dropped jsonb not null default '{}'::jsonb,
  error text check (error is null or length(error) <= 300),
  attempts integer not null default 0 check (attempts between 0 and 3),
  -- Whether it was last read as a new document or as one of the older ones: each has its own count for a day.
  lane text not null check (lane in ('new', 'backlog')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (status <> 'written' or record is not null),
  check (status <> 'refused' or record is null)
);
create index if not exists research_records_lately on public.research_records (updated_at desc);
alter table public.research_records enable row level security;
revoke all on public.research_records from public, anon, authenticated, service_role;
grant select, insert, update on public.research_records to service_role;

create table if not exists public.research_record_settings (
  only_row boolean primary key default true check (only_row),
  mode text not null default 'off' check (mode in ('off', 'trial', 'on')),
  new_a_day integer not null default 15 check (new_a_day between 0 and 50),
  backlog_a_day integer not null default 25 check (backlog_a_day between 0 and 50),
  serve boolean not null default false,
  first_served_at timestamptz,
  updated_by text not null,
  why text not null,
  updated_at timestamptz not null default now()
);
alter table public.research_record_settings enable row level security;
revoke all on public.research_record_settings from public, anon, authenticated, service_role;
-- The server reads the switch and cannot turn it: it is changed on his word, by hand.
grant select on public.research_record_settings to service_role;
insert into public.research_record_settings (updated_by, why) values ('20270104100000_research_records.sql', 'It ships off.')
on conflict (only_row) do nothing;

-- first_served_at is the moment serve was first true. It is set here and nowhere else, and it is never taken back.
create or replace function public.research_records_first_served() returns trigger
language plpgsql set search_path = public, pg_temp as $$
begin
  new.first_served_at := null;
  if tg_op = 'UPDATE' then new.first_served_at := old.first_served_at; end if;
  if new.serve and new.first_served_at is null then new.first_served_at := now(); end if;
  return new;
end $$;
revoke all on function public.research_records_first_served() from public, anon, authenticated;
drop trigger if exists research_records_first_served on public.research_record_settings;
create trigger research_records_first_served before insert or update on public.research_record_settings
  for each row execute function public.research_records_first_served();

-- The settings, and what has been read and spent. A day and a month are UTC, as Control Center counts them.
-- shared_usd_month is what every project together has spent this month on Control Center's model route, which has one
-- limit for all of them. It is null when that table cannot be found, and the writer then leaves the older documents.
-- tries counts the reads of this version of the prompt alone. The two amounts count every read there ever was.
create or replace function public.research_records_state(p_prompt text) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare
  s public.research_record_settings; v_shared numeric;
  v_day timestamptz := date_trunc('day', now() at time zone 'utc') at time zone 'utc';
  v_month timestamptz := date_trunc('month', now() at time zone 'utc') at time zone 'utc';
begin
  select * into s from public.research_record_settings;
  if to_regclass('public.fleet_model_calls') is not null then
    execute 'select coalesce(sum(usd), 0) from public.fleet_model_calls where created_at >= $1' into v_shared using v_month;
  end if;
  return (select jsonb_build_object(
    'mode', s.mode, 'serve', s.serve, 'new_a_day', s.new_a_day, 'backlog_a_day', s.backlog_a_day,
    'tries', coalesce(sum(r.attempts) filter (where r.prompt_version = p_prompt), 0),
    'new_today', count(*) filter (where r.lane = 'new' and r.updated_at >= v_day),
    'backlog_today', count(*) filter (where r.lane = 'backlog' and r.updated_at >= v_day),
    'new_usd_month', coalesce(sum(r.cost_usd - r.backlog_usd) filter (where r.updated_at >= v_month), 0),
    'backlog_usd', coalesce(sum(r.backlog_usd), 0),
    'shared_usd_month', v_shared) from public.research_records r);
end $$;

-- The next document to read: the newest in its lane with no record, and none unless the switch is at trial or on. 'new'
-- is a text first filed in the last seven days, 'backlog' an older one. A failed read is tried again on a later day, three
-- times in all. recorded_at is the latest moment any version of the document has been recorded at, and earlier is the row
-- the text already has.
create or replace function public.research_records_next(p_lane text, p_chars integer, p_prompt text)
returns table (text_sha256 text, record_id uuid, title text, added_at timestamptz, original_date date, content text,
  attempts integer, cost_usd numeric, backlog_usd numeric, recorded_at timestamptz, earlier jsonb)
language sql stable security definer set search_path = public, pg_temp as $$
  with latest as (
    -- The first version's id is the document's own id, so a later version is a new reading of the same document.
    select distinct on (m.scope, m.material_key) m.*,
      first_value(m.id) over (partition by m.scope, m.material_key order by m.version) as first_id
    from public.piece_materials m
    where m.storage = 'text'
    order by m.scope, m.material_key, m.version desc
  ),
  -- Words filed anywhere as something other than research. Krish's own writing (his notes, scripts, plans and talks) has
  -- kinds and roles of its own, and a standing rule keeps it on Anthropic's own service, so his plan filed a second time
  -- as research is still his plan. So is a document that had any version filed that way, whatever its words are now.
  not_research as (
    select o.scope, o.material_key, o.text_sha256 from public.piece_materials o
    where coalesce(o.kind, '') not in ('research', 'corpus', 'paste')
      or o.role not in ('research', 'sources', 'corpus', 'fact_check', 'investigation')
  ),
  texts as (
    select distinct on (l.text_sha256) l.text_sha256, l.first_id, l.title, l.added_at, l.original_date
    from latest l
    where l.archived_at is null and l.text_sha256 is not null
      -- Make Your Mind Up's own (a piece, a day, a week), or labelled shared wherever it is filed.
      and (l.scope !~ '^(venture|shelf):' or l.sharing = 'shared')
      and not exists (select 1 from not_research n where n.text_sha256 = l.text_sha256)
      and not exists (select 1 from not_research n where n.scope = l.scope and n.material_key = l.material_key)
      -- The pitch decks' records are written by plain code.
      and coalesce(l.source_ref, '') not like 'bi-deck:%' and l.material_key not like 'bi-deck:%'
    order by l.text_sha256, l.added_at, l.id
  ),
  -- What was read, and whether an older prompt read it before anything was served, which counts as unread.
  tried as (
    select r.*, r.prompt_version is distinct from p_prompt and s.first_served_at is null as again
    from public.research_records r cross join public.research_record_settings s
  )
  select t.text_sha256, t.first_id, t.title, t.added_at, t.original_date, left(x.content, p_chars),
    case when r.again then 0 else coalesce(r.attempts, 0) end, coalesce(r.cost_usd, 0), coalesce(r.backlog_usd, 0),
    (select max((o.record ->> 'researched_at')::timestamptz) from public.research_records o where o.record ->> 'id' = t.first_id::text),
    case when r.text_sha256 is not null then to_jsonb(r) - 'again' end
  from texts t
  join public.material_texts x on x.sha256 = t.text_sha256
  left join tried r on r.text_sha256 = t.text_sha256
  where (select s.mode from public.research_record_settings s) in ('trial', 'on')
    and (case p_lane when 'new' then t.added_at > now() - interval '7 days' when 'backlog' then t.added_at <= now() - interval '7 days' end)
    and (r.text_sha256 is null or r.again or (r.status = 'failed' and r.attempts < 3
      and r.updated_at < date_trunc('day', now() at time zone 'utc') at time zone 'utc'))
    -- Words that any row labels private, in any place, are read by no model.
    and not exists (select 1 from public.research_private_texts() p(sha) where p.sha = t.text_sha256)
    and length(x.content) >= 1500
    -- A text that has a record of its own, or a damaged one, cannot be given a second. One with no web address has no
    -- source a record could name, so it would be paid for and refused.
    and strpos(x.content, 'research-record') = 0 and x.content ~ 'https?://'
  order by t.added_at desc, t.text_sha256
  limit 1;
$$;

-- For the one that serves a document to the Observatory: what to add to the end of each of these texts.
create or replace function public.research_records_for(p_shas text[])
returns table (text_sha256 text, block text, written_at timestamptz)
language sql stable security definer set search_path = public, pg_temp as $$
  select r.text_sha256, E'\n\n```json research-record\n' || r.record::text || E'\n```\n', r.updated_at
  from public.research_records r
  where r.text_sha256 = any (p_shas) and r.status = 'written'
    and (select s.serve from public.research_record_settings s)
    and not exists (select 1 from public.research_private_texts() p(sha) where p.sha = r.text_sha256);
$$;

revoke all on function public.research_records_state(text) from public, anon, authenticated;
revoke all on function public.research_records_next(text, integer, text) from public, anon, authenticated;
revoke all on function public.research_records_for(text[]) from public, anon, authenticated;
grant execute on function public.research_records_state(text) to service_role;
grant execute on function public.research_records_next(text, integer, text) to service_role;
grant execute on function public.research_records_for(text[]) to service_role;

commit;
