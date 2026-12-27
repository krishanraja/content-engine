Status: The hub now also serves measured numbers for makeyourmindup.ai, at GET /api/hub/numbers. They are fifteen series the AI observatory already reads from their publishers, such as how many US businesses use AI and how many media jobs are advertised in the UK. Only the series named in config/hub-numbers.json can be served. Private meters and the observatory's calls cannot. Krish asked for it on 27 December 2026.
Next: Merge the pages in krishanraja/makeyourmindup that show these numbers, once this route answers on the live address.
Changed: `apps/control-plane/api/hub/numbers.ts`, `apps/control-plane/lib/hub/numbers.ts`, `config/hub-numbers.json`, `docs/HUB-PIPELINE.md`.
North Star check (2026-12-27): holds.
