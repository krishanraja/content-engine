-- The taste ledger accepts Krish's rewording of a growth engine's draft before he approves it as taste evidence,
-- source engine_amend (taste-engine src/collect/engineAmends.ts; its krish_action rows, only the changed span kept).
-- Ruling (Krish, 2026-12-02): Krish's rewording of a growth engine's draft before he approves it is taste evidence
-- (source engine_amend) in his ledger.
-- Widens the allowed-source list only: every value the check held before stays, plus engine_amend. Idempotent.

alter table public.taste_evidence drop constraint if exists taste_evidence_source_check;
alter table public.taste_evidence add constraint taste_evidence_source_check check (source in (
  'learnings_json', 'title_verdicts', 'golden_examples', 'rejected_lines',
  'style_references', 'style_bank', 'drive_cold', 'drive_video',
  'what_i_like_sheet', 'idea_triage', 'feedback_hist', 'creator_move',
  'visibility_target', 'drive_artifact', 'inspiration_page', 'session_report',
  'engine_amend'
));
