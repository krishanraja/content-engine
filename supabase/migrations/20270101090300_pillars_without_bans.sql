-- The topic bans come off the content pillars: content_pillars.anti_patterns keeps its quality rules and loses the
-- terms that refused a story for its subject.
--
-- Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
-- of bucket shares, set by him and versioned, steers every stage. Governance, regulation, law, security, privacy,
-- safety and breaches are now the policy bucket of config/curation-mix.json, held at 0 by default: at 0 a policy story
-- never fills a slot on the board, and when he slides it up it comes in. A ban kept in a pillar row would still
-- refuse those stories at intake, before the mix could ever see them, so the slider would move nothing.
--
-- What it removes, from every row, active or not (read live 2026-12-04: six rows, all active; Control Center
-- migration 20261224092000_creative_economy_pillar.sql added the first six terms to every row and the seventh to
-- pillar:creative_economy only):
--   governance
--   regulation or government policy
--   compliance
--   security
--   privacy rights, consent or surveillance
--   data breaches or leaks
--   enterprise productivity with no creative angle   (the creative-sector-only reader, retired by the same ruling)
-- and the terms that refused the subject of the practical bucket (a tool, a prompt, a method, a how-to) or of a
-- whole bucket's ground (read live 2026-12-04: the first four and the sixth in pillar:ai_decision_making, the fifth
-- and the seventh in pillar:builder_economy):
--   prompt engineering tips
--   10 prompts that will change your life
--   use AI to be more productive
--   bullet-pointed productivity hacks
--   10 ways to use ChatGPT
--   AI literacy
--   the creator economy as a category
--
-- What it keeps: every other anti-pattern, all of them about how a story is told rather than what it is about
-- ("generic AI hype", "buzzword soup", "AI fluency as a buzzword", "doom-takes without a deal", "the creator economy
-- as a category with no named maker", "a tool launch with no maker, work or money attached" and the rest), and every
-- evidence_required list. The rows, their ids and their order stay as they are.
--
-- Who reads the column (2026-12-04): the live n8n Cleo Inspiration Sweep (Load Pillars, into Build Extraction Prompt,
-- whose new code in Control Center's mirror scripts/n8n/cleo-inspiration-sweep.workflow.json prints only the kept
-- terms, as a short never-extract quality list, and leaves out every term above even before this runs),
-- the n8n Cleo Synthesis Engine (Load Pillars, into Build Synthesis Prompt), and this repository's Drive scan
-- (apps/control-plane/api/inspiration/drive-scan.ts into _prompt.ts). discover-creator-posts.ts and _investigation.ts
-- read other columns of the same rows and are not changed by this.
--
-- Idempotent: a row is written only while it still holds one of the terms, so a second run changes nothing and leaves
-- updated_at where it was. Not applied by this pull request: the main session applies it with apply_migration.
-- Undo: append the fourteen terms again (the 2026-11-25 migration's section 2 shows the append-only pattern).

begin;

with bans(term) as (
  select unnest(array[
    'governance',
    'regulation or government policy',
    'compliance',
    'security',
    'privacy rights, consent or surveillance',
    'data breaches or leaks',
    'enterprise productivity with no creative angle',
    'prompt engineering tips',
    '10 prompts that will change your life',
    'use AI to be more productive',
    'bullet-pointed productivity hacks',
    '10 ways to use ChatGPT',
    'AI literacy',
    'the creator economy as a category'
  ]::text[])
)
update public.content_pillars p
   set anti_patterns = coalesce((
         select jsonb_agg(e.value order by e.ord)
           from jsonb_array_elements(p.anti_patterns) with ordinality as e(value, ord)
          where not (jsonb_typeof(e.value) = 'string' and (e.value #>> '{}') in (select term from bans))
       ), '[]'::jsonb),
       updated_at = now()
 where jsonb_typeof(p.anti_patterns) = 'array'
   and p.anti_patterns ?| (select array_agg(term) from bans);

commit;
