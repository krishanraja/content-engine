# Edit a take by its words, and find Shorts in a long cut

## When he wants to edit a take by its words

Only when he asks: production still never stops for him. Make the page with
`python3 scripts/quick-edit/word_editor.py page --clock-a TAKE.json --clock-b TAKE.json --script SCRIPT --name NAME --out edit.html`
(a ve take record holds both clocks) and send him the file. He opens his
recording in it, strikes words, hears the edit and gives back the small edit
file it saves. `word_editor.py apply` makes the cut through
`scripts/post-pack/edit_cut.py`; read out every run it names as still in. Then
transcribe the new file afresh before any caption or cue, and listen to it.
On a cut ve already conformed, `apply --script-words` writes the spec's
`edit.remove` instead. Never strike a word on the page for him.

## Shorts inside a long cut

Once the long cut is approved, run
`python3 scripts/quick-edit/clip_finder.py find --words words.long.json --out clips.json`
and read the whole of `clips.md`. The order is by rule and cannot judge a
story, so choose by reading: a listed clip, or your own run of lines
(`pick --lines 12-18`), or none. `pick --script` gives the `edit.remove` of a
new 9:16 cut on ve, which then goes through every gate, his Approve cut press
included. `pick --master` gives `snackable.py` its plan, from an approved
tall master only.
