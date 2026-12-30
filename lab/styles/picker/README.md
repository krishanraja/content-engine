# Pick a video style before filming

Use **Control Centre → Content → Video styles** for the weekly plan, or **Look → Video styles** inside a piece.
Choose the pairing, check the guide and save it on the video. The pairing sets motion and captions in one
board press. Where the treatment is available, the engine carries the framing notes into the recording brief.

## Offline reference and print copy

Open the generated HTML in a browser. Pick the point the viewer should take away, press Play and switch to
**Camera guide**. Record five seconds vertically with the lens at eye level. **Try my photo or clip** puts that
shot behind the guides. Switch to **Cut preview** to check the crop. The words, timing and evidence are examples.
The file stays on the device. **Print guide** uses the illustration. **Save engine preset** saves the styling
separately from the take.

| Pairing | What to record | What the draft needs |
|---|---|---|
| Key word | Stress the decisive word. | Speech only and The underline |
| The reversal | Pause before the second line. | Speech only and The turn |
| Straight talk | Look at the lens. Leave silence at each end. | Speech only and Quiet |
| The number | Say the count and leave a second to read it. | Measure line and The column, with a sourced count and total |
| In writing | Explain the consequence. Allow two seconds to read. | Source fold and Quiet, with an attributed quote |
| A price drop | Say the old price first. Pause before the new one. | Measure line and The underline, with two decreasing readings in the same unit |

For the first three, place your eyes 40% down the raw frame. These use a vertical shot throughout.
For the last three, place them 47% down. The edit puts the presenter below the evidence in portrait and
beside it in landscape. Check the actual face track and caption clearance on the recorded take.

## Build privately

Run from the repository root with the engine dependencies installed.

```sh
python3 scripts/ve.py lab picker --out .ve-work/styles.html
python3 scripts/ve.py lab picker --out .ve-work/illustrated.html --references PATH_TO_LOCAL_FOLDER
node lab/styles/picker/check.mjs .ve-work/illustrated.html
```

The first command builds all interactive pairings and a text catalogue. The illustrated version reads
`dynamic-captions.zip`, `ad-editor-looks-pack-v2.0.zip`, `50-Motion-Design-Prompts.txt` and
`50-Motion-Design-Prompts.pdf`. Keep them together outside the checkout. The builder checks the versions
in `config/ve/reference-catalog.json`, reads named images and text, and uses Poppler’s `pdftoppm` for the
optional page thumbnails. It never runs code from the packs. Keep the illustrated file private.

The 50 captions, 50 motion ideas and ten looks are references. The PDF and text file cover the same prompts.
Each example points to a house treatment in `config/ve/pairings.json`. Only native renderer components draw the
previews. The series sets the final colour. The browser check uses Playwright with Chromium. Set `CHROMIUM_PATH`
if using an installed browser.

## Prepare a draft

```sh
python3 scripts/ve.py lab pair key-word-9x16.json --spec draft.json --out styled.json
python3 scripts/ve.py lab pair in-writing --spec draft-with-both-cuts.json --out styled-both.json
```

An export applies to one aspect. A pairing ID works across cuts if every cut supports the layout. Supply an
unsigned News Bill draft with the presenter take, its audio, and word timings. Speech only needs anchor beats
without graphics. For the evidence treatments include a visible presenter band in each cut and cue the relevant
object. A quote card needs an entrance and a source. A figure needs an entrance and a count cue on sourced data.
For a price drop use two count cues on different words and omit the denominator. The importer retains the old
price on screen for the comparison. No sample facts, words or media enter a draft.

The command checks compatibility and writes a new file. Existing files and signed work stay untouched.
Run the normal [lint and storyboard review](../../../docs/ve/RUNBOOK.md) before using it for production.
