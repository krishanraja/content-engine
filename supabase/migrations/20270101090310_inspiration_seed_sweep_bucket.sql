-- The Inspiration Sweep's bucket hint reaches the idea: upsert_inspiration_seed keeps p.sweep_bucket as
-- meta.sweep_bucket on a new row.
--
-- Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
-- of bucket shares, set by him and versioned, steers every stage. The Mindmake Gmail newsletter sweep (n8n, Cleo |
-- Mindmaker OS | Inspiration Sweep) feeds the same idea pool as the Sunday board, so it now asks its model for every
-- substantive AI story for a business leader, tagged with one bucket of config/curation-mix.json, in place of a
-- Mindmake pillar. Its Parse + Filter Survivors node keeps a valid bucket as sweep_bucket and its Upsert Seed RPC node
-- sends it here (Control Center's mirror scripts/n8n/cleo-inspiration-sweep.workflow.json). The engine's classifier
-- still tags every row itself (meta.curation, apps/control-plane/api/_curation.ts and api/curation/sweep.ts); this is
-- only the model's hint beside it, so the two can be compared.
--
-- The body below is the live definition read on 2026-12-04 (its md5 matched pg_get_functiondef), changed in one place:
-- the insert's meta gains sweep_bucket, and only a value in curation_mix_bucket_ids() (migration
-- 20270101090000_curation_mix_versions.sql, which must be applied first) is kept; anything else is dropped by
-- jsonb_strip_nulls, as the other optional keys are. pillar_id may now arrive null, which the column allows. A
-- recurrence (the same source url seen again) is written exactly as before.
--
-- Its grants stand (create or replace keeps them: postgres and service_role, read 2026-12-04). Idempotent: safe to run
-- twice. Not applied by this pull request: the main session applies it with apply_migration after 20270101090000.
-- Undo: re-run this file without the sweep_bucket line.

begin;

CREATE OR REPLACE FUNCTION public.upsert_inspiration_seed(p jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
DECLARE
  v_id uuid;
  v_class text := COALESCE(NULLIF(p->>'temporal_class',''), 'developing');
  v_days int;
  v_score int := COALESCE(NULLIF(p->>'brand_fit_score','')::int, 6);
  v_state text; v_horizon text; v_expires timestamptz;
  v_day date := COALESCE(NULLIF(p->>'day','')::date, current_date);
  v_url text := NULLIF(p->>'source_url','');
BEGIN
  IF v_url IS NULL THEN
    RETURN jsonb_build_object('action','skipped','reason','no source_url');
  END IF;
  IF v_class NOT IN ('ephemeral','developing','durable') THEN v_class := 'developing'; END IF;
  v_days := COALESCE(NULLIF(p->>'expires_in_days','')::int,
                     CASE v_class WHEN 'ephemeral' THEN 10 WHEN 'developing' THEN 30 ELSE NULL END);
  IF v_days IS NOT NULL THEN v_days := GREATEST(3, LEAST(v_days, 90)); END IF;

  SELECT id INTO v_id FROM public.content_ideas
  WHERE source_type = 'inspiration_sweep' AND source_url = v_url
    AND buried_at IS NULL AND parent_idea_id IS NULL
  ORDER BY created_at LIMIT 1;

  IF v_id IS NOT NULL THEN
    UPDATE public.content_ideas SET
      meta = jsonb_set(COALESCE(meta,'{}'::jsonb), '{recurrences}',
               COALESCE(meta->'recurrences','[]'::jsonb) || jsonb_build_object(
                 'day', to_char(v_day,'YYYY-MM-DD'),
                 'label', p->>'source_label',
                 'newsletter_key', p->>'newsletter_key'))
             || jsonb_strip_nulls(jsonb_build_object(
                 'contrarian', p->'contrarian',
                 'adjacent_stories', p->'adjacent_stories')),
      source_captured_at = now(),
      expires_at = CASE WHEN expires_at IS NOT NULL
                        THEN GREATEST(expires_at, now() + interval '7 days')
                        ELSE expires_at END
    WHERE id = v_id;
    RETURN jsonb_build_object('action','recurrence','id',v_id);
  END IF;

  v_state   := CASE WHEN v_score >= 9 THEN 'researching' ELSE 'seeded' END;
  v_horizon := CASE WHEN v_class = 'durable' THEN 'evergreen' ELSE 'news' END;
  v_expires := CASE WHEN v_state = 'seeded' AND v_days IS NOT NULL
                    THEN now() + make_interval(days => v_days) ELSE NULL END;

  INSERT INTO public.content_ideas
    (idea, thesis, distribution, confidence, quality_score, brand_fit_score,
     source_type, source_ref, source_url, source_snippet, source_captured_at,
     state, assigned_to, pillar_id, horizon, expires_at, meta)
  VALUES (
    p->>'idea', p->>'thesis',
    COALESCE(p->'distribution', '["linkedin"]'::jsonb),
    COALESCE(NULLIF(p->>'confidence','')::numeric, 0.8),
    COALESCE(NULLIF(p->>'quality_score',''), 'amber'),
    v_score,
    'inspiration_sweep',
    COALESCE(NULLIF(p->>'source_ref',''), 'inspiration-sweep-' || to_char(current_date,'YYYY-MM-DD')),
    v_url, p->>'source_excerpt', now(),
    v_state, 'cleo', p->>'pillar_id', v_horizon, v_expires,
    jsonb_strip_nulls(jsonb_build_object(
      'contrarian',       p->'contrarian',
      'adjacent_stories', p->'adjacent_stories',
      'evidence_present', p->'evidence_present',
      'source_label',     p->>'source_label',
      'newsletter_key',   p->>'newsletter_key',
      'temporal_class',   v_class,
      'image_source',     p->'image_source',
      'poster_name',      p->'poster_name',
      -- new: screenshot seeds keep the handle and the originating Drive file,
      -- so a LinkedIn-sourced take can credit the poster and be traced back.
      'poster_handle',    p->'poster_handle',
      'drive_file_id',    p->'drive_file_id',
      -- the bucket the sweep's model guessed: a hint only, kept when it is one of the curation mix's bucket ids;
      -- the engine's own tag is meta.curation.
      'sweep_bucket',     CASE WHEN (p->>'sweep_bucket') = ANY (public.curation_mix_bucket_ids())
                               THEN p->>'sweep_bucket' END)))
  ON CONFLICT DO NOTHING
  RETURNING id INTO v_id;

  IF v_id IS NULL THEN
    RETURN jsonb_build_object('action','recurrence_race','id',NULL);
  END IF;
  RETURN jsonb_build_object('action','inserted','id',v_id);
END $function$
;

revoke all on function public.upsert_inspiration_seed(jsonb) from public, anon, authenticated;
grant execute on function public.upsert_inspiration_seed(jsonb) to service_role;

commit;
