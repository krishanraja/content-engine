# Which look a piece is drawn in

Ruling (Krish, 2026-12-28): "put everything live". A new piece is drawn in the News Bill. A piece made or signed before 28 December
2026 stays v5, and so does any piece whose own receipt, spec or `cover-facts.json` says v5.

- **One piece, one look.** The first asset drawn writes `"look"` in the piece's `cover-facts.json`, and every maker reads it there.
- **To draw a new piece in v5**, choose it for the whole piece before the first asset: `python3 scripts/look.py --piece <piece> --look v5`.
  Do that for a quiz, meme, simple-advice or explainer carousel. A refusal that ends in v5 prints this command.
- **A cover with his face never moves the piece.** Name his cutout, `"image_led": {"his_face": {"photo": "<file>"}}`, and the same
  `make_covers.py` run draws the piece's own covers and, in `his-face/`, his face in v5. It is the one v5 file a News Bill piece may hold, and only on the
  channels the cover plan gives it (`config/look.json`, `his_face`).
- **A carousel's deck names the twin set** (`piece-nb`, `good-news-nb`, `how-to-nb`, or `piece-words-nb` for a story with no number) and its
  `carousel-nb-*` templates (`docs/CAROUSEL-STANDARD.md`). `carousel_make.py` still takes `--set piece`.
- **A single card** (a meme, a Notes image) is a piece of its own, in its own folder with its own `cover-facts.json`, drawn with `--look v5`.
- **No picture:** `make_covers.py <piece> --wide` draws the two wide covers with the headline alone. A tall cover needs a picture in either look.
- **The cards.** A named person, never a session, answers every card of a News Bill set before any file leaves
  (`docs/ve/cards/library/NEWS-BILL.md`, "When a person answers"). A v5 set has none.
- **A video** names its look in its spec, `style.look`: `news-bill`, or `v5` by name. `ve lint` asks for it.

The whole of it: `docs/ve/cards/library/NEWS-BILL.md`, "Which look a piece takes".
