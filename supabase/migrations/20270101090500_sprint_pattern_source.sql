-- Sprint pattern (Ruling, Krish, 2026-12-17: "Allow Sprint patterns").
--
-- Step 5 of the loop Krish approved on 9 December 2026: a finished Mindmake
-- Sprint whose client consented (named or anonymised, under the day-30 words
-- consent-v1) and that Krish said yes to may become an idea candidate here.
-- It arrives as an anonymised pattern only: the tension, the move and the
-- lesson, never the client, never Mindmake, CTRL or Krish (makeyourmindup's
-- kill list, product_in_editorial and personal_name). Its source_ref is an
-- opaque story:S-<nn>, so the engine can count the pieces each story became
-- without naming anybody. The draft comes from mindmake's
-- scripts/story-loop/story-loop.mjs and is filed through POST
-- /api/content-ideas, which refuses a pattern that names a product or Krish.
--
-- This file only adds one row. It changes no constraint and no existing row.

begin;

insert into public.intake_sources (slug, label, what, active, owner, formerly, sort_order)
values
  ('sprint_pattern', 'Sprint pattern',
   'An anonymised pattern from a finished Sprint whose client consented and Krish approved (mindmake, src/features/story-loop). It names no client, no Mindmake, no CTRL and not Krish; source_ref is story:S-<nn>.',
   true, 'content-engine', null, 140)
on conflict (slug) do nothing;

-- Read back inside the same transaction: the row exists under the owner this
-- file names (a row already there under another owner is skipped by on
-- conflict, so it must fail here, not pass).
do $$
begin
  if not exists (
    select 1 from public.intake_sources s
      join public.intake_owners o on o.slug = s.owner
     where s.slug = 'sprint_pattern' and s.owner = 'content-engine'
  ) then
    raise exception 'sprint_pattern_source: expected sprint_pattern under content-engine';
  end if;
end
$$;

commit;
