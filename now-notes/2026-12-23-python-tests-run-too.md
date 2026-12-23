Status: Every Python test now runs after each merge, and before one when the pinned Python changes. Until 23 December a pull request that changed the pinned Python ran no Python test at all, and the full verify after merge left out the 124 that no vitest test starts, so #1209 broke `tests/story_wall_test.py` on main while both stayed green. All of them pass now.
Next: If "Full verify is red on main" opens and names a Python test, fix that test's cause: it is one nothing ran before.
Changed: `scripts/verify-quick.mjs` (`--python`), `.github/workflows/full-verify.yml`, `docs/AGENTS-REFERENCE.md`, one test.
North Star check (2026-12-23): holds.
