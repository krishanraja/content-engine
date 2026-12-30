-- The view of Krish's instructions in force now says where each instruction's subject came from.
--
-- An instruction in force is his exact words. What it was about (about_label) is not always his: the taste engine's
-- judge can name it from context recovered later (the title of the session he said it in, the work that session made),
-- and it files such a subject as about_origin 'model_guess'. The view showed the label with no origin, so a maker could
-- not tell a subject a session sent, or the conversation proved, from one the engine guessed.
--
-- This adds the one column, last, so every reader of the older columns reads what it read before. Nothing else in the
-- view changes, and no row is written.

create or replace view public.taste_in_force
with (security_invoker = true) as
select j.id,
       j.venture,
       j.instruction,
       j.about_kind,
       j.about_label,
       j.about_part,
       j.reader,
       j.scope,
       j.why,
       j.why_origin,
       e.lane,
       e.occurred_at as said_at,
       e.meta->>'said_where' as said_where,
       j.about_origin
from public.taste_judgements j
join public.taste_evidence e on e.id = j.evidence_id
where j.in_force
  and j.superseded_at is null
  and j.struck_at is null
  and e.withdrawn_at is null
  and e.attribution = 'krish_words';

comment on view public.taste_in_force is
  'Krish''s instructions in force, in his exact words. about_origin says where the subject came from: session, source or transcript are firm; model_guess is the engine''s guess and is shown as one.';
