# Research on an idea

Every idea on the ideas board lists its research (Krish, 2026-12-22: "Ensure that each piece and its ideas show all of the
research"), so file each document where its idea finds it: kind and role `research`, one document per call.

- **A publishing day's idea** has a piece: file on the piece. One the engine holds no record of yet (a fresh `id`, which
  his Approve turns into a record): file on its week and day, with the first line of the note `idea: <its id>`.
- **An off-day idea** has none until he approves it: file on its week and day, with the first line of the note exactly
  `idea: off-tue-<id>` (`--idea off-tue-<id>` on `board_session.py <day> add` writes it). It goes onto the piece with his
  Approve.
- **An idea still in the pool with no id**: its week and day, or the week alone, and `idea: <short-name>`. When you put it
  on the board as an option, give the option `"slug": "<short-name>"` so that research is found.

Title it `<what it is>: <the idea in plain words>`. Head the parts a script stands on `## The short answer`,
`## The numbers`, `## The five whys` and `## Sources`: a document too long for a writer gives those and says the rest is on
file. The whole rule: `docs/PUBLISH_BOARDS.md`, "Research on an idea".
