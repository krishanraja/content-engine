-- Research shelves for CTRL and Mindmake (Ruling, Krish, 2026-12-17: "Shelves yes", answering whether CTRL and Mindmake
-- get research-library shelves so their research stops landing in repository folders).
--
-- research_shelves (20261230090000_research_book_shelf.sql) is the registry of shelves apart from Make Your Mind Up's
-- pieces and days; until now it held only the book's. Two more rows:
--
--   - 'ctrl', owned by krishanraja/ctrl, serving mm_ctrl: CTRL's product, pricing and leader research.
--   - 'mindmake', owned by krishanraja/mindmake, serving mindmake: Mindmake's commercial, market and offer research.
--
-- Nothing else changes: a material on a shelf is filed with add_piece_material shelf=<slug> and searched with
-- find_research shelf=<slug>; Make Your Mind Up's search leaves every shelf out, and no shelf reaches the Drive research
-- library. Applied through the Supabase MCP apply_migration with Krish's yes (ORIGIN.md).

begin;

insert into public.research_shelves (slug, label, owner_repository, venture, why) values
  ('ctrl', 'CTRL research', 'krishanraja/ctrl', 'mm_ctrl',
   'Ruling (Krish, 2026-12-17): CTRL gets its own research shelf, so its product, pricing and leader research is filed in the library rather than in a repository folder.'),
  ('mindmake', 'Mindmake research', 'krishanraja/mindmake', 'mindmake',
   'Ruling (Krish, 2026-12-17): Mindmake gets its own research shelf, so its commercial, market and offer research is filed in the library rather than in a repository folder.')
on conflict (slug) do nothing;

commit;
