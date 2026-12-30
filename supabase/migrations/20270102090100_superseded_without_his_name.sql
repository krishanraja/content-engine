-- A proposal the engine folds into a newer copy of the same question is not Krish's decision.
--
-- Ruling (Krish, 2026-12-30): one sitting of the distinct open questions replaces the waiting taste proposals;
-- nothing is asked twice.
--
-- Until now every proposal that was not open had to carry decided_by = 'Krish', so marking a duplicate
-- 'superseded' meant writing his name on something he never decided. This widens that one rule: a superseded
-- proposal may have no name on it. Approved, corrected and rejected still require his name, and an open proposal
-- still carries no decision. Every row that satisfied the old rule satisfies the new one.
--
-- scripts/fold_duplicate_proposals.py reads this rule and writes nothing until it is applied.

alter table public.mindmake_studio_learning_proposals
  drop constraint if exists mindmake_studio_learning_decision_owner;

alter table public.mindmake_studio_learning_proposals
  add constraint mindmake_studio_learning_decision_owner check (
    (status = 'proposed' and decided_at is null and decided_by is null)
    or (status = 'superseded' and decided_at is not null and (decided_by is null or decided_by = 'Krish'))
    or (status in ('approved', 'corrected', 'rejected') and decided_at is not null and decided_by = 'Krish')
  );
