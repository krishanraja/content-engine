-- One bounded repair of the missing comparison weeks. The daily job owns
-- subsequent arrivals. Preserve all other extractors and every prior match.
do $repair$
begin
  if not exists (select 1 from public.trend_entities where cardinality(aliases) > 0) then
    raise exception 'No registry for the December alias repair';
  end if;
  with names as materialized (
    select slug, word, ord,
      '(^|[^[:alnum:]])' || regexp_replace(word, '([^.[:alnum:] ]|[.])', '\\\1', 'g') ||
      '([^[:alnum:]]|$)' as pattern
    from public.trend_entities cross join lateral unnest(aliases) with ordinality a(word, ord)
    where word <> ''
  ), articles as materialized (
    select id, concat_ws(' ', title, snippet) as body
    from public.trend_observations
    where observed_on between date '2026-12-15' and date '2026-12-29'
  )
  insert into public.trend_observation_entities
    (observation_id, entity_slug, extractor, confidence, matched_on)
  select distinct on (id, slug) id, slug, 'alias', 1, word
  from names cross join articles
  where strpos(lower(body), lower(word)) > 0 and body ~* pattern
  order by id, slug, ord
  on conflict (observation_id, entity_slug, extractor) do nothing;
end
$repair$;
