# makeyourmindup's kill list, vendored

The deterministic gate from makeyourmindup's editorial canon: em dashes,
exclamation marks, retired names, Mindmake and CTRL inside an editorial piece,
Krish's name with its spellings and handles, corporate filler and closing
morals. No model, no network, no secrets. The make-piece skill runs it on the
scripts and the public copy before any paid call, beside the copy lint
(`scripts/post-pack/copy_lint.py`). makeyourmindup owns the rules;
content-engine only runs them (plan of 28 Oct 2026, W2).

    node vendor/makeyourmindup/kill-list/kill-list.mjs <paths...>
    node vendor/makeyourmindup/kill-list/kill-list.mjs --stdin < script.md

Exit 1 on any veto. Warnings never fail the run.

## Where it came from

- Repository: `krishanraja/makeyourmindup`
- Commit: `be03bded93422f7c8346c5e2f933b5e4e218b206` (main, 21 Dec 2026; first vendored from `54cd67d7795499e259fa4c400448b3e0bf809484` on main, 28 Oct 2026)
- Last changed upstream: `kill-list.mjs` and `kill-list-self-test.mjs` in `64f771fe906b58c08020fff47a9bea6607bbbe61` (26 Nov 2026, Windows line endings in the front matter); `kill-list.v1.json` in `aed9b26a4210b3b20956764304c6e3fb54eb23e7` (29 Oct 2026, the `personal_name` veto)
- Rules version: `kill-list.v1`, adopted 2026-09-17

| Vendored file | Upstream path | Upstream sha256 | Vendored sha256 |
|---|---|---|---|
| `kill-list.mjs` | `scripts/qa/kill-list.mjs` | `efc9d13e8eb536c2ceb04e89f6aba04bfe153f67756cde36c7b8e9ed5689524a` | `c29975ea8442bd1a9fb9ef9ea1b9e440c41ab6fcc0badd8d3fd929b8d29922ca` |
| `kill-list.v1.json` | `quality/panel/kill-list.v1.json` | `87f1698f78fc1cdaa36d93a259c7175c55a7215cc80a0eb7f4e4c481e48a40b0` | `87f1698f78fc1cdaa36d93a259c7175c55a7215cc80a0eb7f4e4c481e48a40b0` |
| `kill-list-self-test.mjs` | `scripts/qa/kill-list-self-test.mjs` | `08304aad55c9a7ec6960950321afebb89bbe3dee52487dd3e2b65ec3bdfdee37` | `08304aad55c9a7ec6960950321afebb89bbe3dee52487dd3e2b65ec3bdfdee37` |

## The one local change

Upstream, the gate reads its rules two folders up. Here they sit beside it, so
one line of `kill-list.mjs` differs and nothing else does:

- Upstream line: `const RULES = JSON.parse(readFileSync(join(HERE, '../../quality/panel/kill-list.v1.json'), 'utf8'))`
- Vendored line: `const RULES = JSON.parse(readFileSync(join(HERE, 'kill-list.v1.json'), 'utf8'))`

`tests/vendor-kill-list.test.ts` checks every vendored file against its hash
here, puts the upstream line back and checks the upstream hash too, so no other
change can hide, and runs the upstream self-test on the vendored copy.

## Updating it

Never edit the rules here: a rule changes in makeyourmindup, its canon, and is
vendored again. To take a newer version, copy the three files from a newer
makeyourmindup commit, make the one change above, put the commit and the six
hashes in this file, and run `npx vitest run tests/vendor-kill-list.test.ts`.
