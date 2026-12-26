# The transparent layer the clip device must draw

Added 26 Dec 2026. The clip device was specified on 9 Nov 2026 for one job: an outside video shown as itself. This
page adds the second job, so that a moving layer with clear parts can sit over Krish's footage.

## What the file is

A transparent layer is a video file whose pixels carry their own alpha channel. The engine makes one in two forms
with `python scripts/quick-edit/hyperframes_film.py layer` (`docs/production/HYPERFRAMES.md`, "Transparent layers"):

| Form | File | What the renderer is given |
|---|---|---|
| ProRes 4444 with alpha | one `.mov`, pixel format `yuva444p12le` | this is the form the device draws |
| RGBA frames | a folder of PNG files | kept for other tools; the device does not read a folder |

Every layer has a receipt beside it (`<file>.receipt.json`) that records the alpha measured in the file: the lowest
value read is 0 where the layer is clear and the highest is 255 where it is solid. A layer whose lowest alpha is 255
is refused when it is made, and so is a layer with nothing drawn on it and a layer that never moves, so a file that
reaches the device has clear parts, drawn parts and motion.

A layer is not meant to carry words or numbers: `config/ve/tools.json` registers HyperFrames for word-free,
number-free moving layers only, and words and figures in a cut come from the engine's own devices and the piece's
sourced data. `hyperframes_film.py layer` reads the page's files and runs the page in Chrome, and refuses a page in
which either finds a letter or a digit. That check cannot see words inside a picture or video file, words drawn by
WebGL, or words a script writes only between the moments it reads (`docs/production/HYPERFRAMES.md`, "What the word
check reads and what it cannot see"). The device therefore does not rely on it: it draws what the file holds, and a
person looks at every layer before a cut carries it.

## What the device does with it

1. `params.alpha` is `true` for such a file. The device then gives its `OffthreadVideo` the `transparent` property.
   This is the pattern `takeLayer` already uses in `apps/renderer/src/engine/FormatMaster.tsx` to draw the matte of
   Krish over type set behind him: `{...(transparent ? { transparent: true } : {})}`.
2. With `alpha`, the device paints nothing of its own in its box: no ground colour, no background, no shadow. What
   lies under the clip in the frame (his take, or the beat's plate) is what shows through the clear parts.
3. Everything else is unchanged: the video is always muted, it starts on the frame of its `enter` event, `from_s`
   sets the in-point, and the enter and exit moves are the same 13 frames on every frame.
4. With `alpha` absent or false the device never passes `transparent`, because Remotion then extracts frames as PNG
   and an opaque clip would render more slowly for no gain.

## What the engine checks before the device draws one

`scripts/velib/compile.py` (`generated_plate_problem`) lets a layer whose asset names the tool `hyperframes` be drawn
by the `clip` device, and only once the asset also names its job and its sha256, the same record every generated
clip needs. Any other generated asset is still refused in `clip`.

The tool name in a spec is a claim, so compile then reads the layer itself (`layer_receipt_problem`): the staged file
must match the sha256 the spec declares; `<file>.receipt.json` must be beside it and name the same tool, file and
job, say that no word or number was found, and record an alpha that is clear somewhere and solid somewhere; and,
where ffprobe is on the machine, the file must be a video with an alpha channel. A layer is therefore staged with
its receipt beside it. compile cannot tell a receipt written by hand from one the command wrote.
