# Template approvals and rendering

Use `python render.py --changed` for normal rounds. After the first manifest, it captures only templates with changed inputs or a missing or damaged export. An unchanged run opens no renderer and leaves the existing files in place. Run these commands from `docs/ve/cards/library/`.

## Approve a template

When Krish approves a specific template, use its exact ID and his exact words. Run the command on the reviewed revision with the same renderer, fonts and media.

```text
python render.py --lock <id> --approved-by "Krish" --words "<verbatim approval>"
```

`lock.json` records the reviewer, UTC date, words, renderer and SHA-256 of the first and settled frames at native size. The hashes cover RGB pixels in row order. For motion, it also hashes all source RGB frames in playback order, then encodes the same frames at 25 fps and hashes the decoded YUV420p frames. A change confined to the middle of a clip can fail the lock. A second approval cannot overwrite an existing one.

## Verify every round

```text
python render.py --check-locks
```

The gate recaptures only the approved IDs into temporary storage. It reports every mismatch by ID and exits non-zero. Verification leaves the saved exports and approval records in place. With zero approvals it exits without capturing a frame. The round verifier, `python verify_static.py`, runs this gate too.

### Still-only exports

Krish approved separate still verification on 29 December 2026. `python render.py --check-still-sources`
checks the artwork, registry, scripts, signed approval ledger and fonts against `still-sources.json` from
`981b144a`. Text uses LF line endings. A missing or changed input stops the job. Review any intended change
with the Library maintainer before updating the source list. Never regenerate it just to pass a failed check.

A selected carousel or static social card pack and the News Bill carousel maker verify those inputs before
drawing and again before delivery. Layout, ink, cover and editorial checks still apply. A video item, a motion
request, a mixed or unbounded export and `--check-locks` keep the full frame check. A still result cannot
certify a video. No signed frame hash changed.

A round that revises an approved template must name its exact ID in its Markdown brief. Before editing, record that file as the unlock reason.

```text
python render.py --unlock <id> --reason ROUND-BRIEF.md
```

The command checks the ID in the brief and records the file name and hash alongside the original approval. A reviewer can also withdraw an approval with a plain-text reason. The item returns to pending approval. After a revision, present the new render to Krish and lock it with his new words.

## Compare two machines

If a lock differs, hold the affected production run. On the original signing machine and the machine
that failed, check out the same revision. From the **repository root** run the following once per host.
Pick a new JSON file in an existing private directory outside the checkout.

```sh
python3 -B docs/ve/cards/library/render.py --check-locks --report "$HOME/library-check.json"
```

Keep the exit code and the report together. The comparison comes from the same capture as the lock check.
Read `result` first. Only `match` with a successful exit verifies the recorded locks. `no-locks` means
there were no approved IDs. For `inputs-changed`, inspect `changed_inputs`, stop concurrent changes and
rerun. For `incomplete`, a missing report or truncated JSON, check the dependency or capture error and
use a new path. An interrupted run cannot establish a match.

For `mismatch`, compare `revision`, the file hashes in `sha256` and the two `runtime` records.
Read the affected template's `different`, `expected` and `observed` fields. The stage locates the
earliest difference. It cannot identify a cause on its own.

| Stage | First comparison |
| --- | --- |
| `geometry-or-timing` | Canvas, frame count and rate. |
| `before-encoding` | Source RGB, including the opening and settled frames. Compare browser build, OS, Playwright, fonts and Library inputs before investigating the encoder. |
| `decoded-video` | Source RGB matched. Compare the FFmpeg build, its available logical processors, encoding and decoding. |
| `capture-incomplete` | Check the capture error. Treat this run as unverified. |
| `other` | Compare all reported fields with the signed entry. |

Compare `runtime.ffmpeg` and `runtime.ffmpeg_logical_cores` together. The latter is the number of
logical processors FFmpeg detected for a separate, zero-frame check on this machine. It can be lower
than the host total when a process runs under a CPU limit. A missing field or `null` means unknown.
It does not tell you how many threads the encoder used.

For example, a private Linux check encoded the same 150 wide frames twice at each of five CPU limits.
FFmpeg 7.1.5 produced three different decoded pixel sequences. Changing the limit only for playback
left each sequence intact. Compare the source frames first. If `source_rgb24_sha256` differs, an
encoder setting cannot explain that earlier difference. Keep the same approved renderer and encoder
settings throughout the check.

[Why the two signed endings differ on Linux](LOCK-MISMATCH-LINUX.md) records one such comparison, the tests behind it
(`python3 scripts/library/lock_probe.py --report <new file outside the checkout>` runs them again, with
`--launch-settings`, `--revision <commit>` and `--browser <path>` for the comparisons that page lists) and a proposed
pinned render environment.

Keep the evidence private. Preserve the ledger and saved exports. Identical repeated failures on a
second machine do not authorise replacing a hash. The Library maintainer must establish a reproducible
match or follow the explicit revision and approval process above.

## What gets rendered

The first full or changed-only render creates `.scratch/library/out/render-manifest.json` at the worktree root. It records the inputs and file hashes for each active template. Earlier renders without a manifest need one baseline run. The planner follows the item's registry entry, nested slides, drawing functions, SVG symbols, fonts, crops, evidence and house stills. A shared mark or photograph invalidates its consumers. An edit to the common rendering code can affect every item.

| Command | Output |
| --- | --- |
| `python render.py --changed` | New or changed native item PNGs. |
| `python render.py --changed --phone` | Also updates missing or changed phone proofs. |
| `python render.py --changed --motion` | Also updates missing or changed individual motion exports. |
| `python render.py` | Full native items, sheets, stress proofs and layout checks. |
| `python render.py --motion` | All item films and named sequences. |

Changed-only runs verify affected approvals before replacing an export. The manifest advances after a successful batch. A per-piece `--carousel-pack` writes under `.scratch/library/out/packs/<pack-hash>/` so a story's copy and photographs have their own files.

Chromium is the host's default renderer. Use `--rasterizer resvg` with `--lock` only for a proof reviewed with that backend. The gate remembers the choice for each approval. The dependency planner uses the repository's Node dependencies, including TypeScript. Motion checks use FFmpeg and FFprobe.
