-- The repeat gate's two tables (scripts/repeat_gate.py; config/repeat-checks.json; docs/ve/ENGINE.md and the makers'
-- skills say where it runs).
--
-- taste_repeat_checks: one row per correction Krish gave twice or more in a week, per venture. taste-engine computes and
-- writes it; this repository only reads it (GET /api/repeat-gate). linked_by says how the slug reached a standard:
-- 'evidence' when a standard was traced to his own words, 'layer' when only by its layer, 'none' when no standard links.
-- how_to_check joins the linked approved or reworded standards' how_to_check, never a draft's.
--
-- repeat_gate_runs: one row per asset and correction the gate checked (POST /api/repeat-gate), so a stop or a flag can
-- be read back by the piece, the format and the asset's sha256.
--
-- Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction
-- traced to his own words; everything else is flagged, never stopped.
--
-- Additive and re-runnable: nothing is dropped, altered or deleted. Service role only.

create table if not exists public.taste_repeat_checks (
  id bigserial primary key,
  venture text not null,
  slug text not null,
  week_start date not null,
  evidence_count int not null check (evidence_count >= 2),
  standard_ids text[] not null default '{}',
  linked_by text not null check (linked_by in ('evidence','layer','none')),
  how_to_check text,            -- the linked approved or reworded standards' how_to_check, joined; never a draft's
  computed_at timestamptz not null default now(),
  unique (venture, slug, week_start)
);

create table if not exists public.repeat_gate_runs (
  id bigserial primary key,
  venture text not null,
  piece text,
  format text not null,
  asset_sha256 text not null,
  slug text not null,
  mode text not null check (mode in ('deterministic','judge','flag')),
  verdict text not null check (verdict in ('pass','fail','pending','flagged')),
  blocked boolean not null default false,
  detail text,
  ran_at timestamptz not null default now()
);

create index if not exists repeat_gate_runs_piece_idx on public.repeat_gate_runs (venture, piece, ran_at desc);
create index if not exists repeat_gate_runs_asset_idx on public.repeat_gate_runs (asset_sha256);

alter table public.taste_repeat_checks enable row level security;
alter table public.repeat_gate_runs enable row level security;
-- No policies: the browser roles reach neither table. Supabase's default privileges grant every role everything on a
-- new table, so take them back; the service role (the engine's routes, taste-engine's writer) keeps its own.
revoke all on public.taste_repeat_checks from anon, authenticated;
revoke all on public.repeat_gate_runs from anon, authenticated;
revoke all on sequence public.taste_repeat_checks_id_seq from anon, authenticated;
revoke all on sequence public.repeat_gate_runs_id_seq from anon, authenticated;
