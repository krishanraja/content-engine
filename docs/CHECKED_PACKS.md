# Review a correction and recover a pack

Use this when an article changes, its evidence changes, or a render stops halfway. The editor owns the correction. Content Engine records the evidence and assembles the files. Krish decides what may publish in Control Center. Growth owns distribution and returns the posting receipt.

**First, keep the old files.** Check the revised article against the last complete pack. A successful local check proves the files match a manifest. It gives no permission to publish, and it cannot recall a queued post.

## Try the entire local drill

From the repository root, use the repository's Python 3.12 environment and a new directory. This exercise needs no account or credentials. It creates a private synthetic register, two versions of the article, captions and slide copy, four offline reviews and a receipt. It runs a replacement, a replay and two restores. It never contacts an engine, provider or channel.

```sh
python3 tests/post_pack_recovery_test.py --demo .cache/register-review
```

Each screen is a snapshot taken during the drill. Open the HTML files in order. They work without JavaScript.

| File | What to verify |
| --- | --- |
| `01-check-the-edit.html` | The proposed 24 conflicts with a pack that says 42. Tab to **Compare the two versions** and press Enter. Open the changed passages to read the later edits. The original export had 42 distinct IDs. |
| `02-review-the-files.html` | Open **Sources for the packed text**. The corrected export still has 42 rows. Rows 1 and 25 now share R-01, and 17 more pairs repeat. This leaves **24 distinct entries**. Compare `export-24.csv` with `export-42.csv`. |
| `03-interrupted-build.html` | A simulated writer holds a lock and a temporary copy lacks its captions. The current four files still verify. Open **Recovery history** to identify the previous text and affected files. The simulation cleans up its temporary copy and lock. |
| `04-check-the-forecast.html` | Open **Compare the two versions**. Follow **£60.00** to the revised estimate and press Enter again to return. At £2.50 per distinct ID, 42 IDs cost £105.00 and 24 cost £60.00. Check both dates. The inputs are `forecast-before.md` and `forecast-edit.md`. This separate comparison uses a temporary pack. |
| `receipt.json` | Two source hashes, one current package after replay and two restores, zero uploads and zero decisions. |

The source notes in the drill are calculations on synthetic rows. No judge, owner or publication decision is recorded. To repeat the exercise use a different directory. A second run refuses to overwrite the first.

With a screen reader, start at the first heading and read **Next step**. Tab reaches the sections below it. Enter or Space opens and closes each one. In **Files and checksums**, listen for the filename, its status and the digest as separate items. **Changed** means the file differs from the previous pack. The page states the approval boundary separately, near the top.

## Inspect the artwork

For a pack built with `cover_set`, keep the five original images, `covers.json` and its own
`repeat-gate.json` together. Use the [Library playbook](ve/cards/library/COVERS-PLAYBOOK.md#hand-off-five-files)
to make them. The drill above uses text only. To inspect an existing artwork pack, replace
`PACK` with its dated folder and `WORK` with an existing private directory outside the output.

```sh
python3 scripts/post-pack/build.py --inspect "PACK" --report "WORK/artwork.html"
python3 scripts/post-pack/send.py "PACK" --dry-run
```

Read **Next step** first. If a file has changed, keep both versions and rebuild from the originals.
An unavailable preview is a reason to open the original. Older packs can lack the artwork checks.

1. Open **Compare the Substack crop**. Use the arrow keys to switch between the whole cover, shaded edges
   and a centred 3:2 crop. Check the first and last letters, the figure and the credit. At 1,200 × 630
   the crop removes 127.5 pixels from each side. A feed can place it differently.
2. Open **Check the tall images**. Select **Show vertical cover** to switch from the tall JPEG to the PNG.
   Check the middle 3:4 in **Grid**, the account row in **Profile**, then **Reels**, **TikTok** and **Shorts**.
   A chart can sit behind a control even when the scan found no words. Read the image at phone size.
   A placement warning names the affected area and channels. If only the paper border is covered, check
   the figures and credit inside. If the picture is cropped, check its focal point.
3. Read the warnings in `READ ME.txt`, inspection and the dry run. A different cover date needs a human check.
   An unread corrections list is still unread. Check the list and any judge card before a real decision.
   A skipped text scan needs a manual check or a fresh build with FFmpeg and Tesseract available.
   The pack stores possible text overlap counts, affected regions and the guide version. It discards
   the recognised words. Older receipts without placement measurements need a visual check.
   If the channel guide changed, review a fresh build against the new guide.

Only an authorised production build can replace the dated package. Keep the HTML private. It contains
the actual pictures and can contain unpublished text. Build and send reject a marked report even when renamed.
For slides, use the [carousel review](CAROUSEL-STANDARD.md#review-a-held-layout). For a failed signed frame,
the [Library check](ve/cards/library/LOCKING.md#compare-two-machines) identifies the first difference.

## Check a real edit before replacing anything

In the commands below, replace `PACK` with the current dated folder, `DIR` with its parent and `WORK` with the private source directory. Use a short path such as `C:\packs` on Windows to leave room for archived names. Use `python` there if that is how Python 3.12 is installed.

**Use the original directory.** Windows sometimes abbreviates a parent directory with a name such as `EDITOR~1`. The short and full spellings of that directory share the same writer lock and history. Keep the dated pack folder name exactly as the builder wrote it. A symbolic link or a Windows junction redirects the work. If the inspector says **Check the folder**, leave both locations intact. Return to the original output directory and inspect the dated folder there before choosing a recovery code. A refusal through a link does not mean the manifest is lost.

```sh
python3 scripts/post-pack/build.py --inspect "PACK" --compare "WORK/body.md" --report "WORK/edit.html"
python3 scripts/post-pack/build.py --inspect "PACK" --max-days 1
python3 scripts/post-pack/send.py "PACK" --dry-run
```

These commands read local inputs. Only `--report` creates a file. Use a new private file outside all deliverable folders. Reports can include changed passages, source material, archive references and identifiers. Keep them with your working notes. The dry run lists destinations and purposes without checking a live board. The age check uses whole UTC calendar days since the recorded build. A limit of one accepts yesterday and today. Choose the limit for this job. An identical replay keeps the build time. Fresh files can still contain outdated facts.

| Exit | What the editor should do |
| --- | --- |
| 0 | The listed bytes match. Read the changes and check the current source and decisions before use. |
| 1 | The package or requested input cannot be verified, or a report could not be written. Keep the affected files aside. Read the named error and recover below. |
| 2 | A proposed edit differs, earlier work or wording needs review, a writer or unfinished copy needs attention, or the age exceeds the chosen limit. Review before proceeding. The command parser also uses 2 for invalid arguments and prints usage. |

### Read a long correction

Open **Compare the two versions**. The short excerpts show the first edit. Read the changed passages
below them. With five to 120 groups, **Jump to a passage** lists their opening words. Select a group
to focus it. If it is folded, press Enter to read it. Follow the return link to regain your place.

For five or more groups or one passage of at least 800 characters, the review looks for changed figures.
Dates, money and percentages come first. **Other figures and IDs** holds the remaining values when
there are both kinds. Select a number to read it in context. Press Enter again to go back to its link.
The line number belongs to that version, counting from the first line in the trimmed article.

Each side has its own list. A value can move or acquire a different meaning without changing its digits.
The index helps navigation. It cannot establish which facts are correct. A very large edit may have no
index or appear as one continuous block. Read both complete articles before making a decision.
The comparison normalises a UTF-8 BOM, line endings and outer whitespace. File hashes still cover the
exact bytes.

A report can flag unchanged files, renamed copies, asset hashes, channel copy, titles and alt text
from any verified earlier check, including a caption reintroduced several versions later. It cannot
infer the meaning of a changed image or prove a paraphrase correct. Check the spoken number,
on-screen text, cover, caption, each slide, title, alt text and channel copy together.

### Check a rewritten caption

After a correction, inspect the rebuilt pack. **Earlier wording** can identify a count that survived
a rewrite even when every file changed. The terminal labels each location **Wording**. In the
register example the export still has 42 rows, but only 24 distinct entries. A new caption saying
“I counted 42 distinct entries” needs a second look. “42 rows” remains correct.

1. Read the matching words and what the current article says. The report names the earlier pack.
   It uses the latest verified version with different article text, skipping builds of the same text.
   A proposed edit supplied with `--compare` stays separate from this check of the saved files.
2. Find the line in the named file or channel field. Count from one. An alt text number refers to the
   asset's position within that channel. Read across subtitle line breaks and listen to the recording.
   The earlier number may be a deliberate quote or comparison.
3. Compare the words with the original source. Correct any error in the working files, rebuild,
   repeat QA and check the actual output. A warning never edits a file or changes a decision.

The check looks for a number followed by one or two matching words. It skips ambiguous counts.
It reads UTF-8 `.srt`, `.vtt`, `.txt` and `.md` files in **3 Video** and **4 Social**, plus the
text, title and alt text in the publish draft. It covers up to 128 text files, 256 KiB per file and
1 MiB in total. Articles over 262,144 characters, unreadable text or more than 48 locations need
manual review. A clean check can miss paraphrases, bare numbers, speech and text in pictures.
Check them directly before relying on the correction.

## Compare the claim with its evidence

For an engine-bound article, keep the private JSON response from the authorised `GET /api/content-ideas/<id>/fact-check` read in your work directory. The optional command below reads that saved response without contacting a provider. Use a trusted copy and keep it out of the pack.

```sh
python3 scripts/post-pack/build.py --inspect "PACK" --evidence "WORK/check.json" --compare "WORK/body.md" --report "WORK/source-review.html"
```

**Sources for the packed text** places the article sentence beside the available on-file passage or independent web summary. A summary is labelled separately. Source links appear as plain host names without query strings. The review checks the piece ID, article digest and recorded gate result. It recomputes the parent digest from the saved fact check, the source hash for that run and the ordered citations. Changing the source label, switching the link, dropping an excerpt or editing a claim with its quote breaks the match. If the record belongs to an earlier check, is incomplete or the package is unbound, the command returns 1. A local copy cannot authenticate a file's origin or show a later revocation.

To find the underlying source, count from one in `fact_check.claims` and `receipts` in that same
saved record. A web summary points to the claim's `independent` check. An on-file excerpt lists
the receipt and every matching claim. **Packed line** appears only for one exact occurrence of the
wording. If it repeats or differs, check the surrounding paragraphs yourself. The portable report
keeps the host and usable title. Open the authorised record for the original URL, reporting period
and context.

A saved source record only applies to the packed text. A proposed edit always needs a new check. On-file excerpts can be missing, for instance after a manual review. Read the full ledger and the human decision before relying on any such claim. A file match alone cannot validate evidence.

If the article says “24 entries” and the extracted claim says only “there are entries”, the checker must account for 24. In “42 rows and 24 distinct entries”, two separate passages can support the two quantities. Swapping the values beside those same labels fails. A heading carrying the supporting figure stays visible in a receipt. If a stored passage is damaged, the free preflight counts the sentences that need another check and those that can keep their evidence.

Check the whole sentence, headline and cited page. The automatic check catches digits omitted in extraction, changes of sign, common currency symbols, percentages, magnitude words and repeated labels attached to the wrong numbers. The sweep also checks standalone figures and dates in headings. Structural labels such as “The 5 Whys” stay outside that count. A quote beginning with 24 cannot come from 124, a source address or the last line of a different document. A primary source needs its own HTTP or HTTPS address. It cannot establish that two paraphrases mean the same thing, detect every unit or decide whether a comparison uses the right period. A supported web verdict needs a usable citation and evidence for its figures. If the evidence falls short, go back to the original source.

## Correct the source and recheck the package

1. Find the claim in the evidence record. Keep the original receipt. Replace a wrong source, record the corrected passage and rerun the current fact check. A missing citation, changed quoted source, incomplete check or contradiction keeps the item on hold. Check the ledger before retrying a provider. A timeout gives no new verdict.
2. Keep the idea choice. Revisit the narrative lock if the story changes. Recheck revised scripts and the corresponding takes. Regenerate affected derivatives, inspect the actual output on a phone and run the applicable QA, cover, repeat and render checks. A clean text check cannot qualify a render.
3. Prepare the draft with [the existing piece manifest route](GROWTH-HANDOFF.md#the-piece-manifest-w28). Include one checked article and the exact draft for review in [the post record](../scripts/post-pack/README.md#build-a-posts-pack). These two entries belong inside its `files` array.

```json
[
  {"kind": "fact-checked-text", "file": "body.md"},
  {"category": "publish", "file": "manifest.draft.json", "purpose": "Review the exact files and channel words for this piece."}
]
```

4. Use the piece's existing UUID, dated folder and normal asset list. A build with a piece ID reads the engine and reports a making record. Run it only during authorised production. Use `--replace` only for the same piece. A checked package can be filed without a draft, but the publish decision needs the draft.

```sh
python3 scripts/post-pack/build.py "WORK/post.json" --out "DIR" --replace
python3 scripts/post-pack/build.py --inspect "PACK" --report "WORK/rebuilt.html"
```

5. Reconcile the making record, then follow [the library transfer procedure](../scripts/post-pack/README.md#send-it). A local build can succeed while the report to the engine failed. Retry that report for the verified build before filing. A library transfer receipt does not prove Drive sync or publication.
6. Check the current files in Control Center's **Content** tab. The exact publish press, a passing QA result and the current version must agree. If the decision was withdrawn, keep the package on hold. If a prior version was already queued, reconcile the actual slot with Growth before any further release. A local restore never edits an external queue.

## Recover without losing the previous version

Run `--inspect` first, even if the current pack is damaged. Use the saved excerpt and the affected files to distinguish versions, even when they share a date and file count. Check the UTC time and checksum. Replace `CODE` with its 12 hexadecimal characters, or use the full `.previous-…` name. Uppercase and lowercase hex digits both work. A short code must resolve to one unique manifest in that output directory. Use a full archive name exactly as printed.

```sh
python3 scripts/post-pack/build.py --out "DIR" --restore CODE
python3 scripts/post-pack/build.py --inspect "PACK"
```

The restore rechecks the archived manifest and file hashes, stages a copy and switches the local folder. The displaced version remains separate. A restored historical version can be read without reinstating its filing or approval authority. Only the dated folder with its matching `.pack.json` is eligible for a transfer check. Never send an archive, unfinished directory, subfolder or parent directory. Keep a separate backup for disk loss.

### A writer stopped during replacement

Run `--inspect` on the expected dated path even when the folder is missing. The old folder may already have moved to history. An interruption can leave a normal-looking marker on an archive or staged copy. Do not rename it or copy it into the current folder by hand.

1. Check the writer on the machine performing the operation. If it is still running or its status is uncertain, leave the lock and every directory in place.
2. After confirming the writer exited, move its empty `.packing-…` lock aside. Quarantine only the `.building-…` or `.restoring-…` directory you can identify as its work. Keep the entire directory outside the transfer path. Preserve all `.previous-…` folders.
3. Inspect again. Before the switch the original may still be current. After the switch the replacement may already be complete. If the dated folder is absent, select the verified previous version using its restore code. If there is no verified version, rebuild from the source.
4. Recheck the files and piece identity. Repeating an identical build keeps the same manifest and original timestamp. Reconcile the current engine record before filing.

The [interruption test](../tests/post_pack_switch_test.py) stops a separate local process before the move and after each of the three renames. It checks the lock, recovery point, byte-for-byte restore and second replay. A host power failure or failing disk still requires a separate backup.

### Other holds

| Observed problem | Recovery |
| --- | --- |
| Missing file, modified file, interrupted copy or render | Leave the last verified version in place. Repair the source or select a verified archive. Keep failed output out of delivery. |
| Missing or unreadable current manifest | Move the damaged directory aside intact before restoring. If no intact version exists, rebuild from original sources. Check piece identity and date before reuse. |
| Permission or path error | Close files held open by another program. Preserve the complete output tree including hidden folders. Retry under a shorter private root if necessary. |
| Stale page, moved day, missing file binding or changed source | Refresh the board. Check the current piece and folder. Rebuild and obtain fresh QA after the check. Do not copy a press between drafts or days. |
| Timeout, interrupted transfer or duplicate receipt | Check the last recorded status before retrying. The making client retries a stale row once. Recheck all files and reconcile partial uploads by hash. Replay a missing posting write-back with the same provider ID. Never create a second post to repair a receipt. |
| Visual refusal or mismatched signed frame | Read [the carousel standard](CAROUSEL-STANDARD.md). Verify on the signing host and preserve signed bytes. A local review image is ineligible for delivery. |

## What binds a release

| Record | Owner and boundary |
| --- | --- |
| Evidence | `content_ideas.body`, materials, the current fact check and its source ledger. Each claim needs a usable quote or cited web evidence under the [fact rules](CONTENT_ENGINE.md). A source replacement or removal invalidates the earlier result. Additional supporting material follows the existing ledger rule. |
| Idea, story and scripts | The picked idea and exact story and script decisions are separate. A changed or ambiguous option is held. Decisions remain visible in history. |
| Local files | `.pack.json` pins the folder, piece, exact file list, sizes, SHA-256 values and build time. A bound checked pack includes the checked text and server-derived parent hashes. The server binds the exact article, evidence ledger, run time and individual verdicts in one parent hash. |
| Making record | For a checked article, the `making` and `fact-check` reads expose the same `checked_article` with `parent_sha256`, `text_sha256` and `sources_sha256`, or null when held. `pack_current` checks the binding. A pack report includes `pack_sha256`, `checked_text_sha256`, `checked_parent_sha256` and, when present, `manifest_sha256`. The server derives its own parent. A later send report must identify the same recorded build. |
| Publish decision | The library's latest ready draft must match the recorded draft hash. QA and library readiness cannot precede the current fact check. The day, piece, actor, time and SHA-256 on the press must agree. Changing a file, QA time or words changes the draft. A general day answer cannot seal it. |
| Release and publication | The [board](PUBLISH_BOARDS.md#approve-for-publish-bound-to-the-manifest-contract-180) holds a stale package. Growth receives no positive day answer for such a checked package. An offline seal verifies its supplied draft and press only. Check the live decision, queue and current package separately. Only observed delivery counts. |

[The API](../apps/control-plane/api/_checkedArticle.ts) and [the offline reader](../scripts/post-pack/pack_evidence.py) compute the same SHA-256 over a compact UTF-8 JSON array, `[text_sha256, sources_sha256, fact_check, citations]`. Each citation contains `[sentence, quote, source.title, source.url]` from one receipt. Use the complete fact check, sort object keys recursively and preserve array order. The visible formatting and screen-fit hints do not change the binding. The source hash is the one used for the checked ledger. It may differ from the current `sources_hash` after filing additional evidence. Treat source titles as descriptive labels. Verify the attribution against the original source.

## Compatibility and verification

Update the control plane and Python tools together. On a mixed deployment, hold checked transfers until both sides expose these fields. Rebuild older checked packs that lack this binding. Save a fresh fact-check response for reviews that predate the source hash. The Saturday edition's two-file purpose list and unrelated brand-kit route retain their own checks. The closed Growth manifest schema is unchanged. If rolling back code, suspend affected transfers, revert both sides together and reconcile outstanding approvals before resuming. Preserve every receipt and version.

Run the focused checks below. The browser checks use Playwright 1.62.0 and its Chromium build in CI. The integration test supplies local database, storage, fact and decision fixtures to the real TypeScript and Python paths.

```sh
python3 tests/post_pack_recovery_test.py
python3 tests/post_pack_switch_test.py
python3 tests/post_pack_review_browser_test.py
python3 tests/editions_reader_test.py
npx --no-install vitest run tests/control-plane/fact-gate.test.ts tests/control-plane/fact-check-provider.test.ts tests/control-plane/receipts.test.ts
npx --no-install vitest run tests/control-plane/making.test.ts tests/control-plane/board-manifest.test.ts tests/control-plane/board-posted.test.ts tests/control-plane/board-yes.test.ts
```

The local tests exercise correction, replay, restore, malformed evidence and transfer refusal. They establish no live approval, judge score, audience result or publication rate. Use [the North Star](NORTH_STAR.md) for the commercial measure.
