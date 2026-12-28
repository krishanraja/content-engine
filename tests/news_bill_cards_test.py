"""A set in the News Bill look is filed only when a named reader has answered each of its cards (scripts/covers/bill_cards.py).

The covers and slides here come from the real makers with their pixels stubbed, so the receipts, the pack builder and the review
pages are the ones a real piece meets."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import unittest.mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("tests", "scripts", "scripts/covers", "scripts/library", "scripts/post-pack")]
import news_bill_covers_test as covers  # noqa: E402
import bill_cards  # noqa: E402
import build  # noqa: E402
import carousel_format  # noqa: E402
import pack_cover  # noqa: E402
import pack_review  # noqa: E402
import piece_manifest  # noqa: E402

LINK = "https://thejournalpaper.net/fortune"


class Cards(unittest.TestCase):
    """One piece with a figure on its tall covers and a quote on its wide ones."""

    def setUp(self):
        self.piece = covers.NewsBillCoversTest("documents")
        self.piece.setUp()
        self.addCleanup(self.piece.doCleanups)
        self.base = self.piece.base
        self.facts = self.piece.facts
        self.facts["thumbs"]["headline"] = ["Video hook", "again"]
        self.facts["image_led"]["figure"].update(value=["3 of 60"], caption="sessions had the wrong data", sentence="Novices found the wrong data in 3 of 60 sessions.")
        self.facts["image_led"]["previous_published"] = {"families": {"wide": "number", "vertical": "receipt"}}
        # Its picture is for the tall covers alone: a piece with a picture for its wide ones shows it there, and no quote.
        self.facts["image_led"]["stills"] = {"vertical": self.facts["image_led"]["stills"]["existing"]}
        self.facts["image_led"]["figure"]["caption"] = "sessions with the wrong data"

    def drawn(self, name="made", look="news-bill"):
        record, _ = self.piece.render(self.base / name, look, {"file": "scene.jpg", "how": "crop", "scale": .5})   # as a real browser says it
        self.assertEqual(record["issues"], [])
        return self.base / name, record

    def answer_all(self, folder, by="Ada Reed"):
        for one in bill_cards.cards_of(folder):
            bill_cards.answer(folder, one["id"][:12], by, True)

    def planned(self, folder, names=None):
        files = sorted(p for p in folder.rglob("*") if p.suffix in (".png", ".jpg") and (names is None or p.name in names))
        return [{"kind": "image", "section": "Covers", "name": p.name, "path": f"Covers/{p.name}", "source": p, "source_hash": build.sha256_of(p)} for p in files]

    def test_each_card_holds_what_is_printed_and_the_whole_recorded_sentence(self):
        _, record = self.drawn()
        by = {one["kind"]: one for one in record["cards"]}
        self.assertEqual((by["figure"]["printed"], by["figure"]["recorded"]), ("3 of 60 sessions with the wrong data", "Novices found the wrong data in 3 of 60 sessions."))
        self.assertEqual((by["quote"]["recorded"], by["quote"]["link"], by["quote"]["date"]), (covers.QUOTE, LINK, "2026-04-09"))
        self.assertIn("Fortune, 9 April 2026", by["figure"]["source"])
        self.assertEqual(by["made"]["printed"], "Made for this piece: this test")
        # Each names the exact pictures it is on, by the bytes on disk.
        shas = {row["file"]: row["sha256"] for row in record["files"]}
        self.assertEqual([len(by[kind]["files"]) for kind in ("quote", "figure", "made")], [1, 3, 3])   # the quote is on YouTube alone
        self.assertTrue(all(shas[row["file"]] == row["sha256"] for one in record["cards"] for row in one["files"]))

    def test_nothing_is_filed_until_every_card_is_answered(self):
        folder, record = self.drawn()
        files = self.planned(folder)
        with self.assertRaises(build.PackError) as held:
            build.reader_cards_or_refuse(files)
        said = str(held.exception)
        for one in record["cards"]:
            self.assertIn(one["id"][:8], said)
            for words in [row["words"] for row in one["lines"]] if "lines" in one else [one["printed"]]:
                self.assertIn(words, said.replace("[", "").replace("]", ""))
        # What was added, left out or moved stands in brackets, in our words and in the source's.
        self.assertIn("These are our words, not the source's.", said)
        self.assertIn("printed:  3 of 60 sessions [with the wrong data]", said)
        self.assertIn("recorded: [Novices found the wrong data in] 3 of 60 sessions.", said)
        self.assertIn(LINK, said)
        cards = bill_cards.cards_of(folder)
        for one in cards[:-1]:
            bill_cards.answer(folder, one["id"], "Ada Reed", True)
        with self.assertRaisesRegex(build.PackError, r"1 to settle"):
            build.reader_cards_or_refuse(files)
        bill_cards.answer(folder, cards[-1]["id"], "Ada Reed", True)
        added = build.reader_cards_or_refuse(files)
        self.assertEqual([item["name"] for item in added], ["bill-answers.json"])

    def test_a_no_holds_it_and_says_who_and_why(self):
        folder, record = self.drawn()
        self.answer_all(folder)
        bill_cards.answer(folder, record["cards"][0]["id"], "Ada Reed", False, "the page says 3 of 600")
        with self.assertRaisesRegex(build.PackError, r"Ada Reed answered no to this card, because the page says 3 of 600"):
            build.reader_cards_or_refuse(self.planned(folder))

    def test_a_changed_word_a_changed_sentence_or_a_changed_picture_asks_again(self):
        folder, record = self.drawn()
        self.answer_all(folder)
        self.assertEqual(bill_cards.problems(folder), [])
        # The same words and pictures drawn again keep their answers.
        self.drawn()
        self.assertEqual(bill_cards.problems(folder), [])
        self.facts["image_led"]["figure"]["caption"] = "sessions with wrong data"
        self.drawn()
        self.assertRegex("\n".join(bill_cards.problems(folder)), "no reader has answered this card\n.*figure")
        self.facts["image_led"]["figure"]["caption"] = "sessions with the wrong data"
        self.facts["image_led"]["figure"]["sentence"] = "In 3 of 60 sessions novices found the wrong data."
        self.drawn()   # the claim is kept inside each file, so the three files it stands on are new, and so is every question about them
        held = bill_cards.problems(folder)
        self.assertEqual(len(held), 3)
        self.assertIn("Our own words. Nothing has compared these with a source.", held[0])
        self.assertIn("recorded: [In] 3 of 60 sessions [novices found] the wrong data.", held[1])
        self.assertIn("Was this picture made for this piece", held[2])
        # A picture changed on disk is not the one anybody compared.
        self.facts["image_led"]["figure"]["sentence"] = "Novices found the wrong data in 3 of 60 sessions."
        self.drawn()
        self.assertEqual(bill_cards.problems(folder), [])
        picture = next(folder.rglob("slide-01.png"))
        with Image.open(picture) as image:
            image.convert("RGB").transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(picture)
        with self.assertRaisesRegex(build.PackError, "is not a picture its receipts in .* drew"):
            build.reader_cards_or_refuse(self.planned(folder))

    def test_an_answer_typed_into_the_receipt_or_for_another_card_counts_for_nothing(self):
        folder, record = self.drawn()
        path = folder / "covers.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for one in data["cards"]:
            one["answer"], one["by"] = "yes", "Ada Reed"
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(len([line for line in bill_cards.problems(folder) if "no reader" in line]), len(record["cards"]))
        # The list of cards is worked out from what each picture prints, and that is kept inside the picture: a list edited or
        # emptied by hand changes nothing, and claims edited or emptied by hand are not the ones it was drawn with.
        self.drawn()
        self.answer_all(folder)
        data = json.loads(path.read_text(encoding="utf-8"))
        said = json.dumps(data)
        for change in (lambda d: d["files"][0]["claims"][0].update(recorded="Another sentence."), lambda d: d["files"][0]["claims"].pop(),
                       lambda d: (d.update(cards=[]), [row.update(claims=[]) for row in d["files"]])):
            data = json.loads(said)
            change(data)
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertRegex(bill_cards.problems(folder)[0], "prints other claims than its receipt lists")
        data = {**json.loads(said), "cards": []}
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(len(bill_cards.cards_of(folder)), len(record["cards"]))
        # A receipt with its cards taken out is not one with nothing to compare.
        del data["cards"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertRegex(bill_cards.problems(folder)[0], "draw the set again")

    def test_a_reader_has_a_name_and_answers_one_card(self):
        folder, record = self.drawn()
        one = record["cards"][0]["id"]
        for nobody in ("", "  ", "a reader", "Someone", "the editor", "xx", "me", "AI", "n/a", None):
            with self.subTest(nobody=nobody), self.assertRaisesRegex(ValueError, "names nobody"):
                bill_cards.answer(folder, one, nobody, True)
        with self.assertRaisesRegex(ValueError, "say what is wrong"):
            bill_cards.answer(folder, one, "Ada Reed", False)
        for wrong in ("", "all", "*", one[:4], "0" * 12):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                bill_cards.answer(folder, wrong, "Ada Reed", True)
        # A name written straight into the file is held to the same rule.
        (folder / bill_cards.ANSWERS).write_text(json.dumps({"answers": [{"card": card["id"], "answer": "yes", "by": "someone", "on": "2026-12-27"} for card in record["cards"]]}))
        self.assertEqual(len(bill_cards.problems(folder)), len(record["cards"]))

    def test_the_command_lists_answers_and_refuses(self):
        folder, record = self.drawn()

        def run(*args):
            said = io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                try:
                    code = bill_cards.main([str(folder), *args])
                except SystemExit as stop:
                    code = stop.code
            return code, said.getvalue()
        code, said = run()
        self.assertEqual((code, said.count("NOT ANSWERED")), (1, len(record["cards"])))
        self.assertIn("recorded: [Novices found the wrong data in] 3 of 60 sessions.", said)
        self.assertEqual(run("--answer", record["cards"][0]["id"][:8], "--by", "Ada Reed")[0], 2)
        for one in record["cards"]:
            code, said = run("--answer", one["id"][:8], "--by", "Ada Reed", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("Every card is answered", said)
        with tempfile.TemporaryDirectory() as private:
            page = Path(private) / "review.html"
            self.assertEqual(run("--page", str(page))[0], 0)
            html = page.read_text(encoding="utf-8")
        self.assertIn("<mark>Novices found the wrong data in</mark> 3 of 60 sessions.", html)
        self.assertIn("Yes, by Ada Reed", html)
        self.assertNotIn("<script", html)
        self.assertNotIn("<form", html)
        self.assertEqual(html.count("data:image/"), len(record["files"]), "each picture is in the page once")

    def test_v5_and_every_other_look_is_not_asked(self):
        proof = self.base / "proof.png"
        Image.new("RGB", (100, 40), "#FFFFFF").save(proof)
        self.facts["image_led"].update(proof_capture="proof.png", proof_photo_free=True)
        folder, record = self.drawn("v5", None)
        self.assertNotIn("cards", record)
        self.assertEqual(build.reader_cards_or_refuse(self.planned(folder)), [])
        self.assertEqual(build.reader_cards_or_refuse([{"path": "Article/a.md", "name": "a.md", "text": "Words"}]), [])

    def test_a_slide_taken_out_of_its_folder_is_not_filed_beside_the_set(self):
        folder, _ = self.drawn()
        self.answer_all(folder)
        away = self.base / "elsewhere"
        away.mkdir()
        Image.new("RGB", (108, 135), "#0C1613").save(away / "slide-02.png")   # not marked as a picture of this look
        with self.assertRaisesRegex(build.PackError, "slide-02.png is a slide with no receipt beside it"):
            build.reader_cards_or_refuse(self.planned(folder) + self.planned(away))

    def test_a_picture_copied_away_from_its_receipt_is_still_asked_for_its_cards(self):
        folder, record = self.drawn()
        away = self.base / "away"
        away.mkdir()
        for name in {Path(row["file"]).suffix: row["file"] for row in record["files"]}.values():   # one PNG, one JPEG
            with self.subTest(file=name):
                (away / Path(name).name).write_bytes((folder / name).read_bytes())
                self.assertTrue(bill_cards.marked(away / Path(name).name))
                # Renamed too, it is known by its bytes, and asked for the cards of the folder it was drawn in.
                renamed = (away / Path(name).name).rename(away / f"picture{Path(name).suffix}")
                (folder / bill_cards.ANSWERS).unlink(missing_ok=True)
                with self.assertRaisesRegex(build.PackError, "no reader has answered this card"):
                    build.reader_cards_or_refuse(self.planned(away, [renamed.name]))
                self.answer_all(folder)
                build.reader_cards_or_refuse(self.planned(away, [renamed.name]))
                # On a machine that never drew it, the mark inside the file says what it is, and nobody can say what was compared.
                with unittest.mock.patch.object(bill_cards, "DRAWN", self.base / "another machine"), \
                        self.assertRaisesRegex(build.PackError, "was drawn in the News Bill, and its receipt is not beside it"):
                    build.reader_cards_or_refuse(self.planned(away, [renamed.name]))
                renamed.rename(away / Path(name).name)
                # The same file from its own folder is filed, and the mark changed no pixel of it.
                build.reader_cards_or_refuse(self.planned(folder, [Path(name).name]))
                before = (away / Path(name).name).read_bytes()
                row = next(row for row in json.loads((folder / "covers.json").read_text(encoding="utf-8"))["files"] if row["file"] == name)
                bill_cards.mark(away / Path(name).name, row["claims"])
                self.assertEqual(before, (away / Path(name).name).read_bytes())

    def test_the_mark_changes_no_pixel(self):
        for name, kind in (("a.png", "PNG"), ("a.jpg", "JPEG")):
            picture = Image.effect_noise((64, 48), 60).convert("RGB")
            picture.save(self.base / name, kind)
            with Image.open(self.base / name) as plain:
                pixels = plain.tobytes()
            self.assertFalse(bill_cards.marked(self.base / name))
            bill_cards.mark(self.base / name)
            self.assertTrue(bill_cards.marked(self.base / name))
            with Image.open(self.base / name) as again:
                again.load()
                self.assertEqual(again.tobytes(), pixels)

    def test_the_pack_is_built_only_with_the_answers_and_its_review_shows_them(self):
        folder, record = self.drawn()
        text = "The weekly register.\n\nCount each ID once."
        (self.base / "article.md").write_text(text, encoding="utf-8")
        post = self.base / "post.json"
        post.write_text(json.dumps({"date": "2026-10-20", "subject": "A register", "subchannel": "mind.the.gap", "headline": "The weekly register",
                                    "files": [{"kind": "fact-checked-text", "file": "article.md"}, {"category": "covers", "file": "made/covers.json", "name": "covers.json", "purpose": "The covers' own record."},
                                              *({"category": "covers", "file": f"made/{row['file']}", "purpose": "A cover."} for row in record["files"])]}), encoding="utf-8")
        with self.assertRaisesRegex(build.PackError, "only when a named reader has compared"):
            build.build(post, self.base / "packs", today="2026-12-20")
        self.assertEqual([p for p in (self.base / "packs").iterdir()], [])
        self.answer_all(folder)
        made = Path(build.build(post, self.base / "packs", today="2026-12-20")["path"])
        self.assertEqual(json.loads(next(made.rglob("bill-answers.json")).read_text(encoding="utf-8"))["answers"][0]["by"], "Ada Reed")
        # Its private page is dressed in the look and shows each card with who answered it, beside its picture.
        self.assertEqual(pack_review.look_of(made), "news-bill")
        shown = pack_cover._sources(pack_review.review(made).current, record)
        self.assertEqual(shown.count("<img "), 2)
        self.assertEqual(shown.count("Yes, by Ada Reed"), len(record["cards"]))
        self.assertIn("<mark>Novices found the wrong data in</mark> 3 of 60 sessions.", shown)
        self.assertEqual(pack_cover._sources(None, {**record, "look": None}), "")

    def test_the_carousel_review_and_the_manifest_ask_for_the_same_answers(self):
        import carousel_review
        folder, _ = self.drawn()
        slides, claims = [], bill_cards.card("figure", "3 of 60 sessions", "Novices found the wrong data in 3 of 60 sessions.", "Fortune, 9 April 2026: A title", LINK)
        for n in range(1, 6):
            path = folder / f"carousel/slide-{n:02d}.png"
            Image.new("RGB", (1080, 1350), (n * 20, 0, 0)).save(path)
            slides.append((path, hashlib.sha256(path.read_bytes()).hexdigest()))
        cards = bill_cards.gather([(f"carousel/{slides[1][0].name}", slides[1][1], [claims])])
        receipt = {"schema": "carousel-receipt/1", "passed": True, "problems": [], "set": "piece-nb", "piece": "story", "deck_sha256": "a" * 64, "made_by": "carousel_make", "look": "news-bill",
                   "first_slide_sha256": slides[0][1], "slides": [{"file": p.name, "sha256": digest} for p, digest in slides], "cards": cards}
        (folder / "carousel-receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
        (folder / "covers.json").unlink()
        spec = {"assets": [{"name": f"carousel_slide_{n}", "sha256": digest} for n, (_, digest) in enumerate(slides, 1)], "carousel_receipt": "carousel-receipt.json"}
        self.assertEqual(piece_manifest.carousel_problems(spec, folder), [])
        held = piece_manifest.reader_problems(spec, folder)
        self.assertEqual(len(held), 1, held)
        self.assertRegex(held[0], "no reader has answered this card")
        self.assertRegex(piece_manifest.carousel_problems({**spec, "carousel_receipt": receipt}, folder)[0], "as the path of carousel-receipt.json")
        self.assertIn("Not answered yet", bill_cards.as_html(cards))
        bill_cards.answer(folder, cards[0]["id"], "Ada Reed", True)
        self.assertEqual(piece_manifest.reader_problems(spec, folder), [])
        deck = {"set": "piece-nb", "slides": [{"template": f"t{n}", "text": {"headline": {"words": "Words"}}} for n in range(1, 6)]}
        layout = [{"size": [1080, 1350], "headline_px": None, "picture_pct": 1, "empty_rows_pct": 1, "smallest_body_ink_px": None}] * 5
        with tempfile.TemporaryDirectory() as private, unittest.mock.patch.object(carousel_format, "drawn_problems", return_value=[]):
            page = carousel_review.save(Path(private) / "review.html", [p for p, _ in slides], deck, receipt, layout, [], exclude=[folder])
            html = Path(page).read_text(encoding="utf-8")
        second = html.split('id="card-2"')[1].split('id="card-3"')[0]
        self.assertIn("<mark>Novices found the wrong data in</mark> 3 of 60 sessions.", second)
        self.assertIn("Yes, by Ada Reed", second)
        self.assertNotIn("Compare with the source", html.split('id="card-3"')[1])


if __name__ == "__main__":
    unittest.main()
