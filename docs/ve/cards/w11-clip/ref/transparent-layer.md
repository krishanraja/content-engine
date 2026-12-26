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
is refused when it is made, so a file that reaches the device does have clear parts.

A layer never carries words or numbers. `hyperframes_film.py layer` refuses a page that draws either, and
`config/ve/tools.json` registers HyperFrames for word-free, number-free moving layers only. Words and figures in a cut
come from the engine's own devices and the piece's sourced data.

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
