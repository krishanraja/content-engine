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

On the board he does this himself: the take-placing job puts the editor on the
piece (`word_editor.py file PIECE --cut long --clock-a TAKE.words.json`; run it
by hand for a take placed before 31 December 2026), the card shows **Edit by words**, and
his Save files the edit on the piece. The production prompt names it, and
`word_editor.py fetch PIECE --cut long --out DIR` writes `edit.json` and the
`clock.json` it was made on, which `apply` needs as `--clock-a` with a second
clock of the same recording as `--clock-b`.

## Shorts inside a long cut

Once the long cut is approved, run
`python3 scripts/quick-edit/clip_finder.py find --words words.long.json --out clips.json`
and read the whole of `clips.md`. The order is by rule and cannot judge a
story, so choose by reading: a listed clip, or your own run of lines
(`pick --lines 12-18`), or none. `pick --script` gives the `edit.remove` of a
new 9:16 cut on ve, which then goes through every gate, his Approve cut press
included. `pick --master` gives `snackable.py` its plan, from an approved
tall master only.
