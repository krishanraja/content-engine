-- The daily Edition publishes with three verified stories, not eight (Ruling, Krish, 2026-12-01: "Love it all", the
-- redesign that leads the site with "Today, in three"). Until now the check required eight to twelve items, the curation
-- and fact gates rarely cleared eight, and no edition was stored from 27 Nov 2026 (content_engine_runs, job
-- hub_edition, error insufficient_verified_stories every morning). The writer side (lib/hub/snapshot.ts) reads three
-- to twelve; this keeps the table's check the same.
alter table public.hub_snapshots drop constraint if exists hub_snapshots_check;
alter table public.hub_snapshots add constraint hub_snapshots_check check (
  (payload->>'edition_date')::date is not distinct from edition_date
  and (payload @> '{"ok":true,"version":1}')
  and jsonb_typeof(payload->'items') is not distinct from 'array'
  and jsonb_array_length(payload->'items') between 3 and 12
);
