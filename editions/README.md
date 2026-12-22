# Editions

An edition pairs a web page with the exact text and fact check behind it.
For new pages, follow [the page builder](../scripts/pages/README.md).
Its web and Substack copies must both carry every checked sentence. The
current house style is v5, locked on 25 November 2026. Archived pages keep
their original design.

## Open the September preview

[Who picks your AI?](2026-09-who-picks-your-ai/index.html) is a hand-built
mind.the.gap preview. **Krish approved the text and 75% on 28 September
2026. It was never published.** The dated prediction and the review
questions in the footer are part of this archive. The prices and sources
reflect the dates on the page.

Open the HTML in place in the checkout. It loads the four original
typefaces from [the bundled fonts](../assets/fonts/makeyourmindup/) and
uses [the local wordmark](../assets/brand/makeyourmindup/v5/oneline.svg).
Keep those relative paths intact. No `logo.png`, external font service or
API key is needed. The source and subscription links lead offsite only
when followed.

If your browser blocks local files, serve the checkout privately on the
loopback address. From the repository root, run

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the local preview](http://127.0.0.1:8000/editions/2026-09-who-picks-your-ai/)
and stop the server with Ctrl+C when done. Keep the server local, as it can
read other files in the checkout.

- Follow **Every fact checked twice** in the byline to see the outcomes
  for all 40 claims. The link also works offline and without scripts.
- Use Tab to enter the 40 flavours once and the arrow keys to change the
  choice. The order is an illustration. The two answers stay hidden until
  requested. No model receives a question.
- The worker slider changes the annual bill in $5 million steps. The price
  buttons compare the archived rates for a million tokens of writing.
  With a screen reader, check that moving from 90,000 to 90,500 workers
  gives $905,000,000 a year. Choose **Fast** and **Reads a long document
  first**. The announcement should pair Astra with $150.00, Sol with
  $30.00 and Luna with $1.50 in one comparison.
- Choose a future and set your confidence. Only these two values are saved,
  in the browser, under `myu-p2-fork` and `myu-p2-conf`. With storage blocked
  they last for the page visit. The reader's choice never changes the
  approved prediction or records an approval.
- Either pause control stops both scrolling strips. Reduced motion stops
  them automatically. With JavaScript disabled, the article, example
  prices, prediction, tally and sources remain readable.

## Check the text and evidence

| File | What to check |
|---|---|
| [body.md](2026-09-who-picks-your-ai/body.md) | The text that passed. Keep the words and numbers together with their receipt. |
| [edition.json](2026-09-who-picks-your-ai/edition.json) | Piece ID, subchannel, check time, hash, counts and approval status. |
| [index.html](2026-09-who-picks-your-ai/index.html) | Every checked sentence, plus the original illustrations, labels and sources. |

On 26 September 2026, 18 of 40 claims were confirmed by both checks,
22 by the primary source alone and zero by the independent web check
alone. The receipt sets aside 54 sentences. Each claim counts once.
The [fact gate](../apps/control-plane/api/_factGate.ts) defines these
verdicts. The archive records what was checked then. Opening the page
does not recheck sources or count as publication.

The September hash was taken before the confidence was set. Its historical
normalisation treats that one number as a placeholder. A separate test
pins the approved 75% in the body and the rendered text. This treatment
belongs only to the archive. Predictions retired on 24 November 2026.

From the repository root, after `npm ci`, run

```sh
npx --no-install vitest run tests/control-plane/editions.test.ts
```

The [text tests](../tests/control-plane/editions.test.ts) compare the
historical hash, sentence coverage, confidence, tally and local file paths.
A labelled row such as “Winners” can carry its label separately. These
checks cannot judge the truth of new copy or replace an editor's review.

For the [reader tests](../tests/editions_reader_test.py), install Playwright
for Python and Chromium as in [the page builder setup](../scripts/pages/README.md#setup).
Run

```sh
python3 tests/editions_reader_test.py -v
```

The tests intercept requests and serve only checked-in files. They exercise
ten widths at normal and doubled text size, keyboard controls, all 400
worker totals and all 18 prices across six combinations. They compare
the announced totals and prices with the visible figures. They also check
the byline link to the claim tally, the accessibility tree, saved choices
and the fallbacks for reduced motion, blocked storage and disabled scripts.

Without Playwright the browser suite reports skips. Check that the tests
actually ran. For system Chromium set `MYMU_BROWSER` to its executable path.
To repeat in a second engine on macOS or Linux, run

```sh
python3 -m playwright install firefox
MYMU_BROWSER=firefox python3 tests/editions_reader_test.py -v
```

## Repair a mismatch

If the mark or type is missing, check the paths above and restore the
bundled assets from the same revision. If the text, percentage or tally
drifts, compare the page with the checked body and receipt. Restore the
last matching page from version control and rerun both checks. Keep
historical approval intact. A material edit belongs on the current piece
and needs a fresh fact check and the applicable approvals before packaging.

The original house rules from 25 September 2026 still apply to this
preview. Write for a reading age of 12 with real humour. Name things by
what the reader sees, such as “Cisco's sums” and “Price list”. Keep the
dated line that ends with “Put it all together”, the three futures that
fork and never rejoin, and the dated prediction.
