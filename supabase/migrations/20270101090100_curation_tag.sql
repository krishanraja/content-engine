-- The curation tag on an idea: one write that merges meta.curation into a content_ideas row and touches nothing else.
--
-- Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
-- of bucket shares, set by him and versioned, steers every stage. Every incoming idea is tagged once with one bucket
-- and its sectors (apps/control-plane/api/_curationMix.ts classify), kept in meta.curation = {bucket, sectors, rev, by,
-- classified_at}. The daily sweep (apps/control-plane/api/curation/sweep.ts) tags the ideas of the last 30 days whose
-- tag is missing or of an older rev.
--
--   content_ideas_tag_curation(p jsonb)   p is [{id, curation}], at most 500. For each, meta becomes
--                                         coalesce(meta, '{}') || {curation}: a jsonb merge, never a whole-meta write, so
--                                         a making record, a week option or anything else on the row is left as it is.
--                                         A row already carrying exactly that tag is not written. Returns how many rows
--                                         it changed.
--
-- Why it is safe beside the content_ideas triggers (read 2026-12-04):
--   content_ideas_keep_newer_making (before update of meta): the merge carries meta.making unchanged, so the incoming
--     record equals the stored one and the trigger returns the row as sent.
--   content_ideas_board_gate (before insert or update): scheduled_for and buried_at are not touched, so the update
--     returns early; nothing is placed on a day.
--   content_ideas_capture_materials (after update of meta): meta.materials is unchanged, so it captures nothing.
--   board_signal_pieces (after update): a scheduled piece's week is bumped, so the live board reads its tag at once.
-- updated_at is deliberately not touched: POST /api/week/options writes a row only while its updated_at is the one it
-- read, and a tag landing between its read and its write must not refuse the Sunday run's options.
--
-- Each tag is checked here as the engine shapes it: an object whose bucket is null or one of curation_mix_bucket_ids()
-- (migration 20270101090000), whose sectors are an array of strings and whose rev is a string. A malformed entry raises
-- and the whole call writes nothing.
--
-- Service role only. Not applied by this pull request: the main session applies it with apply_migration after
-- 20270101090000_curation_mix_versions.sql. Idempotent: safe to run twice.
-- Undo: drop function public.content_ideas_tag_curation(jsonb);

begin;

create or replace function public.content_ideas_tag_curation(p jsonb)
returns integer
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  item jsonb;
  tag jsonb;
  changed int := 0;
  k int;
begin
  if p is null or jsonb_typeof(p) <> 'array' then
    raise exception 'content_ideas_tag_curation: p must be an array of {id, curation}' using errcode = '22023';
  end if;
  if jsonb_array_length(p) > 500 then
    raise exception 'content_ideas_tag_curation: at most 500 rows a call' using errcode = '22023';
  end if;
  for item in select value from jsonb_array_elements(p) loop
    tag := item -> 'curation';
    if jsonb_typeof(item) <> 'object' or coalesce(item ->> 'id', '') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then
      raise exception 'content_ideas_tag_curation: every entry needs a uuid id' using errcode = '22023';
    end if;
    if tag is null or jsonb_typeof(tag) <> 'object' or not (tag ? 'bucket')
       or not (jsonb_typeof(tag -> 'bucket') = 'null' or (tag ->> 'bucket') = any (public.curation_mix_bucket_ids()))
       or jsonb_typeof(tag -> 'sectors') is distinct from 'array'
       or exists (select 1 from jsonb_array_elements(tag -> 'sectors') s where jsonb_typeof(s) <> 'string')
       or jsonb_array_length(tag -> 'sectors') > 20
       or jsonb_typeof(tag -> 'rev') is distinct from 'string' then
      raise exception 'content_ideas_tag_curation: % carries a malformed tag', item ->> 'id' using errcode = '22023';
    end if;
    update public.content_ideas
       set meta = coalesce(case when jsonb_typeof(meta) = 'object' then meta end, '{}'::jsonb) || jsonb_build_object('curation', tag)
     where id = (item ->> 'id')::uuid
       and (meta -> 'curation') is distinct from tag;
    get diagnostics k = row_count;
    changed := changed + k;
  end loop;
  return changed;
end
$$;

revoke all on function public.content_ideas_tag_curation(jsonb) from public, anon, authenticated;
grant execute on function public.content_ideas_tag_curation(jsonb) to service_role;

comment on function public.content_ideas_tag_curation(jsonb) is
  'Merges meta.curation into content_ideas rows, nothing else (Ruling, Krish, 2026-12-04: sliders replace the bans).';

commit;
