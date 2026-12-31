Status: One question can now be put to every research document at once (`/api/research-library/ask`): it brings back the passages that match, and gives an answer made only of claims that quote their passage, or says the research does not hold it. The search is free and brought back the right passage in its first 8 for 28 of 32 test questions on public pages. It is not live: its database migration is not applied, and the answers and the search by meaning are switched off because they call a model. No real question has been answered yet.
Next: Krish says yes or no to applying `20270103090000_research_passages.sql`, which only adds read functions and turns on the free search.
Changed: `apps/control-plane/api/_researchPassages.ts`, `_researchAnswer.ts`, `research-library/ask.ts`, `_researchChunks.ts` (the older documents, off), `apps/control-plane/scripts/eval/retrieval.ts`.

North Star check (2026-12-31): holds.
