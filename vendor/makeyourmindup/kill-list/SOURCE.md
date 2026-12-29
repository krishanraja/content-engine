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
- Commit: `e052a52df18afc785382077407e23b9ad9873b38` (main, checked 29 Dec 2026; first vendored from `54cd67d7795499e259fa4c400448b3e0bf809484` on main, 28 Oct 2026)
- This revision includes the website’s Brain door disclosure. Ordinary editorial copy still refuses CTRL.
- Rules version: `kill-list.v1`, adopted 2026-09-17

| Vendored file | Upstream path | Upstream sha256 | Vendored sha256 |
|---|---|---|---|
| `kill-list.mjs` | `scripts/qa/kill-list.mjs` | `96b135e2fbd0e8b5b4939a9f2d254638bd84db086a648e2ab86acc349d8027ae` | `1424420f9a0307ab0469a3558a8940ce860a71e03f6b006d4e2a15d5d21396ab` |
| `kill-list.v1.json` | `quality/panel/kill-list.v1.json` | `07c670096d7032f11ba92f444731b5a0de73fc96e15529fc82908253b8f82235` | `07c670096d7032f11ba92f444731b5a0de73fc96e15529fc82908253b8f82235` |
| `kill-list-self-test.mjs` | `scripts/qa/kill-list-self-test.mjs` | `8816209e293f5fef1630d97de72b84410f2f04e36db4aedf556fb600f1d9cab1` | `8816209e293f5fef1630d97de72b84410f2f04e36db4aedf556fb600f1d9cab1` |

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
