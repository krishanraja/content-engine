Status: Every recording the engine places on its piece from now on also gets its words and an Edit by words page (`recording_match.py --editor`), and the board view carries it as `word_edits` (contract 1.43.0). Control Centre draws the button. What Krish saves there rides in the piece's production prompt as final. Not yet tried on a real recording.
Next: When Krish's next recording is placed on its piece, open Edit by words on its card, save one edit, and check the cut takes out exactly those words.
Changed: `apps/control-plane/api/board/_wordEdits.ts`, `scripts/quick-edit/word_editor.py` (`file`, `fetch`), `scripts/post-pack/recording_match.py`, `.github/workflows/place-takes.yml`.

North Star check (2026-12-31): holds.
