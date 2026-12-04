-- The three mandates' THE BEAT clause names business leaders broadly.
--
-- Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
-- of bucket shares, set by him and versioned, steers every stage. His words: "business leaders broadly, sliders replace
-- the bans, go. I dont want a smallest step first, I want this built out fully".
--
-- 20261224091000_mandates_creative_beat.sql appended a THE BEAT clause to each live mandate (applied 2026-11-25) that
-- named the creative industries only and ended "Not governance, regulation, security or data breaches." That last
-- sentence was a topic ban written into the test every judge reads. Policy, regulation and safety are now a bucket of
-- the curation mix (config/curation-mix.json, bucket policy), at 0 by default and moved only by his slider, so the
-- mandate no longer bans a topic: it names who the series is for and leaves how much of each kind of story reaches the
-- board to the mix.
--
-- Each update replaces the exact clause as it stands live (read on 2026-12-04 from venture_formats.mandate, one clause
-- in each of the three rows, at the end of the text) and touches nothing else in the mandate. The mandates stay in the
-- database only (AGENTS.md, "The mandate is the test"): this file carries the replaced and the replacing text and
-- nothing else. Safe to run again: a row whose old clause is gone is skipped, so a second run changes nothing.

update public.venture_formats
set mandate = replace(mandate,
      'THE BEAT: who gets paid when AI helps make creative work, in music, film and TV, games, art and design, theatre, media and creator tech: the money behind the hit, the royalty, the licence and the tool. Not governance, regulation, security or data breaches.',
      'THE BEAT: who pays, who gets paid and what it costs as AI moves through the economy and through any business, written for business leaders broadly: the money behind the move, the price, the margin and the deal.'),
    updated_at = now()
where slug = 'follow_the_money'
  and position('THE BEAT: who gets paid when AI helps make creative work, in music, film and TV, games, art and design, theatre, media and creator tech: the money behind the hit, the royalty, the licence and the tool. Not governance, regulation, security or data breaches.' in mandate) > 0;

update public.venture_formats
set mandate = replace(mandate,
      'THE BEAT: one creative tool or one finished work taken apart, a song, a film, a game, a design or a creator''s channel, to show how AI was used to make it and what that changed. Not governance, regulation, security or data breaches.',
      'THE BEAT: one AI tool, model or finished piece of work taken apart, in any business or creative field, to show business leaders broadly how AI was used to make it and what that changed.'),
    updated_at = now()
where slug = 'under_the_hood'
  and position('THE BEAT: one creative tool or one finished work taken apart, a song, a film, a game, a design or a creator''s channel, to show how AI was used to make it and what that changed. Not governance, regulation, security or data breaches.' in mandate) > 0;

update public.venture_formats
set mandate = replace(mandate,
      'THE BEAT: the gap between what makers, performers and creators are promised about AI and what the record shows, in their earnings, their audiences and their work. Not governance, regulation, security or data breaches.',
      'THE BEAT: the gap between what business leaders, the people who work for them and the makers they buy from are promised about AI and what the record shows, in their costs, their earnings, their customers and their work.'),
    updated_at = now()
where slug = 'mind_the_gap'
  and position('THE BEAT: the gap between what makers, performers and creators are promised about AI and what the record shows, in their earnings, their audiences and their work. Not governance, regulation, security or data breaches.' in mandate) > 0;
