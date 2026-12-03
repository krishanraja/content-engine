-- An AEO re-land appends; nothing is deleted (AI observatory plan, 2026-12-03).
--
-- Until now a second AEO-Engine run for the same subject and week deleted the first run's probes and the week's
-- queries before writing its own (apps/control-plane/api/aeo/ingest.ts). Each landing is a dated reading of what the
-- AI assistants said that week, so the earlier one is evidence, not an error to correct. From this change the ingest
-- appends the newer landing beside the earlier one, the digest points at the newest, and every reader takes the
-- newest landing per (subject, week) (apps/control-plane/api/_aeo.ts, newestLanding).
--
-- Two schema changes make that possible:
--   1. growth_aeo_queries was unique on (subject_id, week_start, query_id), so a second landing of the same question
--      could not be written beside the first. Identity becomes (run_id, query_id): one row per question per landing.
--   2. growth_geo_probes gains week_start, written by the ingest from 3 Dec 2026, so a probe says which week's
--      landing it belongs to. Older rows keep null: they were already one landing a week, because the earlier
--      landing was deleted.
--
-- Apply this before the ingest change is deployed: the new ingest writes week_start and appends queries a second
-- time for a re-landed week, and both fail against the old schema. Guarded so a clean replay without the growth
-- tables (they are Control Center's, 20260909090000_aeo_engine.sql) skips it.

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

  if to_regclass('public.growth_geo_probes') is not null then
    alter table public.growth_geo_probes add column if not exists week_start date;
    create index if not exists growth_geo_probes_landing_idx
      on public.growth_geo_probes (subject_id, week_start, run_at desc) where week_start is not null;
  end if;
end $$;
