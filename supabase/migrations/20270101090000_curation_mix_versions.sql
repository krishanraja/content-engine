-- The curation mix: Krish's bucket shares for the ideas pipeline, one dated version per save.
--
-- Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
-- of bucket shares, set by him and versioned, steers every stage. His words: "I feel like I'm always going to want to
-- tweak this week over week and we need to find a better way of allowing that in a way that doesn't just undo last
-- weeks edits".
--
--   curation_mix_versions   one row per save he made in Control Centre, Content, Settings: the bucket shares (whole
--                           numbers summing to 100, every key a bucket of config/curation-mix.json), the sectors he
--                           emphasised, his note, who decided and when. Append-only: never updated or deleted, so
--                           every earlier mix stays readable and going back is a new save of an old version.
--   curation_mix_current    the latest version per venture, by decided_at. No row means the defaults in
--                           config/curation-mix.json (version 0).
--
-- The bucket ids are checked here as well as in the engine so a save that names a bucket the taxonomy does not have is
-- refused by the database, not only by the route. A new bucket arrives by pull request in config/curation-mix.json and
-- a migration that widens curation_mix_bucket_ids.
--
-- Service role only, like its neighbours: Control Centre reads and writes it through the engine's board route on his
-- session (POST /api/board/mix), never with an anon key. Idempotent: safe to run twice.

begin;

create or replace function public.curation_mix_bucket_ids()
returns text[]
language sql
immutable
set search_path = public
as $$
  select array['economics', 'investors', 'leaders', 'practical', 'capabilities', 'trends', 'creativity', 'policy']::text[];
$$;

create or replace function public.curation_mix_shares_ok(shares jsonb)
returns boolean
language plpgsql
immutable
set search_path = public
as $$
declare
  k text;
  v jsonb;
  total int := 0;
begin
  if shares is null or jsonb_typeof(shares) <> 'object' then
    return false;
  end if;
  for k, v in select * from jsonb_each(shares) loop
    if not (k = any (public.curation_mix_bucket_ids())) then
      return false;
    end if;
    if jsonb_typeof(v) <> 'number' or (v::text)::numeric <> trunc((v::text)::numeric)
       or (v::text)::int < 0 or (v::text)::int > 100 then
      return false;
    end if;
    total := total + (v::text)::int;
  end loop;
  return total = 100 and (select count(*) from jsonb_object_keys(shares)) = cardinality(public.curation_mix_bucket_ids());
end;
$$;

create table if not exists public.curation_mix_versions (
  id uuid primary key default gen_random_uuid(),
  venture text not null default 'publication' references public.venture_registry (slug) on update restrict on delete restrict,
  version int not null check (version >= 1),
  shares jsonb not null check (public.curation_mix_shares_ok(shares)),
  sectors jsonb not null default '[]'::jsonb check (jsonb_typeof(sectors) = 'array' and jsonb_array_length(sectors) <= 20),
  note text check (note is null or char_length(note) <= 2000),
  based_on int check (based_on is null or based_on >= 0),
  rev text not null check (char_length(btrim(rev)) between 3 and 60),
  decided_by text not null check (decided_by = 'Krish'),
  decided_at timestamptz not null default now(),
  source text not null default 'control-centre settings' check (char_length(btrim(source)) between 3 and 300),
  created_at timestamptz not null default now(),
  unique (venture, version),
  -- No long dash in anything he reads (AGENTS.md, Voice).
  constraint curation_mix_versions_no_long_dash check (
    note is null or (strpos(note, chr(8212)) = 0 and strpos(note, chr(8211)) = 0))
);

create index if not exists curation_mix_versions_venture_idx
  on public.curation_mix_versions (venture, decided_at desc);

create or replace function public.curation_mix_versions_hold()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  raise exception 'curation_mix_versions: a mix is never rewritten or removed; save a newer one';
end;
$$;

drop trigger if exists curation_mix_versions_hold on public.curation_mix_versions;
create trigger curation_mix_versions_hold
  before update or delete on public.curation_mix_versions
  for each row execute function public.curation_mix_versions_hold();

drop trigger if exists curation_mix_versions_no_truncate on public.curation_mix_versions;
create trigger curation_mix_versions_no_truncate
  before truncate on public.curation_mix_versions
  for each statement execute function public.curation_mix_versions_hold();

create or replace view public.curation_mix_current
with (security_invoker = true) as
select distinct on (venture)
  id, venture, version, shares, sectors, note, based_on, rev, decided_by, decided_at, source
from public.curation_mix_versions
order by venture, decided_at desc, version desc;

alter table public.curation_mix_versions enable row level security;
revoke all on public.curation_mix_versions from anon, authenticated;
revoke all on public.curation_mix_current from anon, authenticated;
grant select, insert on public.curation_mix_versions to service_role;
grant select on public.curation_mix_current to service_role;
revoke all on function public.curation_mix_shares_ok(jsonb) from anon, authenticated;
revoke all on function public.curation_mix_bucket_ids() from anon, authenticated;
revoke all on function public.curation_mix_versions_hold() from anon, authenticated;

comment on table public.curation_mix_versions is
  'Krish''s curation mix, one dated version per save (Ruling, Krish, 2026-12-04: sliders replace the bans). Append-only.';

commit;
