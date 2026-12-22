-- The taste ledger accepts the read-aloud rules Krish kept or reworded as taste evidence, source spoken_rules
-- (taste-engine src/collect/spokenRules.ts, built and waiting on this list: its sourceAccepted() writes nothing until the
-- check names the source). They are his decisions on the proposals keyed spoken:* that learning/compile.ts makes from
-- the words he swaps out on camera, read from mindmake_studio_learning_proposals.
-- Widens the allowed-source list only: every value the check held before stays, plus spoken_rules. Touches no row.
-- Idempotent. Applied by hand through the Apply one migration workflow (docs/OPERATIONS.md), never by a merge.

alter table public.taste_evidence drop constraint if exists taste_evidence_source_check;
alter table public.taste_evidence add constraint taste_evidence_source_check check (source in (
  'learnings_json', 'title_verdicts', 'golden_examples', 'rejected_lines',
  'style_references', 'style_bank', 'drive_cold', 'drive_video',
  'what_i_like_sheet', 'idea_triage', 'feedback_hist', 'creator_move',
  'visibility_target', 'drive_artifact', 'inspiration_page', 'session_report',
  'engine_amend', 'spoken_rules'
));
