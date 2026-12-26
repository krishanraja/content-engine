# HyperFrames page inspection scripts, vendored

Two scripts that run inside a web page and report what is wrong with its layout and its text contrast. They come
from HyperFrames, HeyGen's open-source tool that turns HTML into video. content-engine's video engine (ve) loads them
into the page of a cut's own composition and reads what they find (`python scripts/ve.py qc <cut> --page`,
`python scripts/ve.py page <page.html>`; `scripts/velib/qc_page.py`; `apps/renderer/scripts/ve-page-audit.mjs`).

Only these two files are used. No other part of HyperFrames is installed or called by them, they contact no server,
and they need no account.

## Where they came from

- Repository: `https://github.com/heygen-com/hyperframes`
- Commit: `199c12c743425dcdbef7feecef6284c3b3998b9e` (short `199c12c`, 26 Dec 2026), package version 0.10.75
- Licence: Apache License 2.0, Copyright 2026 HeyGen, Inc. The full text is in `LICENSE` beside this file.

| Vendored file | Upstream path | sha256 (upstream and vendored are the same) |
|---|---|---|
| `layout-audit.browser.js` | `packages/cli/src/commands/layout-audit.browser.js` | `b81ff995ebdd5f3831de4cfdce4836925a458eabec89e1391e0b9a0036d49878` |
| `contrast-audit.browser.js` | `packages/cli/src/commands/contrast-audit.browser.js` | `0973449401535183729db7a21921118f57f0517ec061686e1f017de9777db619` |
| `LICENSE` | `LICENSE` | `4259155fb06f127687ee7b0a8a3682d45132db0f2da26cbc0b7a2d1e796436b8` |

## No local change

Both scripts are byte for byte the upstream files. Nothing was edited, so they carry no change notice. The hashes
above are also in `config/ve/page-checks.json` (`vendor.files`), and `tests/ve_page_checks_test.py` fails when a
file here stops matching its hash. `.gitattributes` keeps their line endings as they are.

## What each one does

- `layout-audit.browser.js` defines `window.__hyperframesLayoutAudit({ time, tolerance, proseCoverageFloor, faces })`.
  It returns a list of findings, each with a code, a severity, the element, its rectangle and a hint. The codes
  include text cut off by its box (`clipped_text`, `text_box_overflow`), blocks covering each other
  (`content_overlap`), text hidden behind something (`text_occluded`), text that is not painted at all
  (`text_not_painted`) and a block that leaves its container or the canvas. It looks for HyperFrames markup first and
  falls back to the whole page, which is why it works on a Remotion page.
- `contrast-audit.browser.js` defines `window.__contrastAuditPrepare()` and `window.__contrastAuditRestoreIfPending()`.
  The first hides each text's own paint and returns the texts with their colours and boxes. The caller takes one
  screenshot, so the pixels behind the letters can be read, and then calls the second, which puts the paint back.

## Code written here from HyperFrames ideas

`scripts/velib/qc_page.py` holds a Python version of the small routine that reads those pixels and works out the
contrast ratio. It is ported from `packages/cli/src/commands/contrast-measure.ts`, `contrast-sample.ts` and
`contrast-bg.ts` at the same commit and says so in its own notice. The thresholds in `config/ve/page-checks.json`
name HyperFrames' numbers beside this repository's own; where they differ, this repository's signed number is used.

## Updating

1. Check out the new upstream commit and copy the two files and `LICENSE` here without editing them.
2. Put the new commit and the new hashes in this file and in `config/ve/page-checks.json`.
3. Run `python tests/ve_page_checks_test.py` and `python tests/ve_page_browser_test.py`. The second one runs both
   scripts on a page with planted faults in a real browser, and fails if a fault is no longer found.
