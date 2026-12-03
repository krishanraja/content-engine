-- An AEO re-land appends; nothing is deleted (AI observatory plan, 2026-12-03).
--
-- Until now a second AEO-Engine run for the same subject and week deleted the first run's probes and the week's
-- queries before writing its own (apps/control-plane/api/aeo/ingest.ts). Each landing is a dated reading of what the
-- AI assistants said that week, so the earlier one is evidence, not an error to correct. The ingest now appends the
-- newer landing beside the earlier one, the digest points at the newest, and every reader keeps the rows of the run
-- the digest points at (apps/control-plane/api/_aeo.ts, currentLanding).
--
-- growth_aeo_queries was unique on (subject_id, week_start, query_id), so a second landing of the same question
-- cannot be written beside the first. Identity becomes (run_id, query_id): one row per question per landing.
--
-- The code is safe either side of this migration. Before it, a re-land is refused with aeo_reland_needs_migration
-- (503) and writes and deletes nothing; a first landing works as before. After it, a re-land appends. Guarded so a
-- clean replay without the growth tables (they are Control Center's, 20260909090000_aeo_engine.sql) skips it.

do $$
begin
  if to_regclass('public.growth_aeo_queries') is not null then
    alter table public.growth_aeo_queries drop constraint if exists growth_aeo_queries_subject_id_week_start_query_id_key;
    if not exists (select 1 from pg_constraint where conname = 'growth_aeo_queries_landing_identity') then
      alter table public.growth_aeo_queries add constraint growth_aeo_queries_landing_identity unique (run_id, query_id);
    end if;
    create index if not exists growth_aeo_queries_landing_idx
      on public.growth_aeo_queries (subject_id, week_start, created_at desc);
  end if;
end $$;
