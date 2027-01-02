# A broad research search no longer runs close to its time limit

Status: written and tested, not applied. On 2 January 2027 a broad search of the live library took 4.3 seconds against an 8 second limit, with the library about to double.
Changed: migration 20270104093000_research_search_words.sql keeps the word list of each research text once, in a table beside the texts that no server or browser role can read, so a search ranks what it found without cutting every match up again. It also works out who is asking once a search and not once a document. The results, their order and who may be given them are the same. tests/research-groups-db.mjs proves it on the real chain, and every rule about who finds what now runs on the faster search.
Next: apply it from main with the "Apply one migration" workflow, first with apply unticked, then time the same search again and compare its results with the ones from before.

North Star check (2027-01-02): holds.
