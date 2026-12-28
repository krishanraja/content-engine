"""The two-sheet covers (scripts/covers/bill_sheets.py): the design of the Substack covers live since 28 December 2026, and the way a piece
with no picture has a whole set of covers.

The pages are drawn in Chromium by the real maker, on a made-up piece. What they hold: a company's mark only where the piece names it, all of
the companies a headline names or none, a person only of the story and with a credit, a framed source only with its words on record, seven
words at the most, and everything on a card. Runs in CI's browser job; without Playwright the drawn half skips here and fails there."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("scripts", "scripts/covers", "scripts/post-pack", "tests")]
import bill_sheets
import build
import cover_facts
import cover_outputs
import make_covers
import news_bill

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get("CI"):
        raise

SQUARE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M0 0h70v30h30v70H0z"/></svg>'
COMMONS = "https://commons.wikimedia.org/wiki/File:Ada_Reed_2026.jpg"


class Piece(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.base / "logos").mkdir()
        for name in ("acme", "bolt"):
            (self.base / f"logos/{name}.svg").write_text(SQUARE)
        self.facts = {"cover": {"headline": ["Acme or Bolt?"], "rows": [{"name": "Acme", "logo": "logos/acme.svg"}, {"name": "Bolt", "logo": "logos/bolt.svg"}]},
                      "thumbs": {"headline": ["ACME OR", "BOLT FIRST?"]}, "headline": "Piece", "date": "2027-01-08", "subchannel": "mind.the.gap", "piece_id": "story",
                      "sources": {"s1": ["The Journal, 9 April 2026: Acme and Bolt both build a board", "https://thejournalpaper.net/board"]},
                      "image_led": {}, "look": "news-bill"}

    def marks(self, words):
        return [(name, doubt) for name, _, doubt in bill_sheets.marks_of(self.facts, self.base, words)]

    def person(self, **changes):
        Image.new("RGB", (1200, 1600), "#1450D2").save(self.base / "ada.jpg")
        self.facts["image_led"]["person"] = {"name": "Ada Reed", "role": "Acme", "image": "ada.jpg", "file_page": COMMONS, "artist": "B. Lee", "license": "CC BY 2.0",
                                             "own_story": True, "company_accusation": False, "subject": [.25, .1, .5, .5], **changes}

    def framed(self, **changes):
        page = Image.new("RGB", (1200, 460), "white")
        ImageDraw.Draw(page).rectangle((40, 40, 900, 120), fill="black")
        page.save(self.base / "page.png")
        self.facts["cover"]["proof"] = {"source": "s1"}
        self.facts["image_led"].update({"proof_capture": "page.png", "proof_photo_free": True, "proof_caption": "The Journal, 9 April 2026",
                                        "proof_shows": "Acme and Bolt both build a board", **changes})


class WhatMayBeShown(Piece):
    def test_a_mark_stands_only_where_the_piece_names_its_company(self):
        self.assertEqual(self.marks("Acme or Bolt?"), [("Acme", None), ("Bolt", None)])
        self.assertEqual(self.marks("Who pays Acme?"), [("Acme", None)])
        # A headline that names nobody takes the listed companies, each with a doubt a person answers.
        self.assertEqual([name for name, doubt in self.marks("Who gets paid?") if "the headline does not name" in doubt], ["Acme", "Bolt"])
        self.facts["cover"]["rows"][1]["name"] = "Crane"
        with self.assertRaisesRegex(ValueError, "nothing the piece records names Crane"):
            self.marks("Who gets paid?")

    def test_a_company_the_headline_names_is_never_quietly_left_out(self):
        with self.assertRaisesRegex(ValueError, "the headline also names ChatGPT, whose mark the piece does not list"):
            self.marks("Acme or ChatGPT?")
        self.facts["image_led"]["logo_names"] = ["Acme"]
        (_, doubt), = self.marks("Acme or ChatGPT?")
        self.assertIn("the headline also names ChatGPT, whose mark is not on this cover", doubt)
        self.facts["image_led"]["logo_names"] = ["Dyno"]
        with self.assertRaisesRegex(ValueError, "names Dyno, which cover.rows does not list"):
            self.marks("Acme or Bolt?")

    def test_a_mark_with_no_file_or_too_many_marks_are_refused(self):
        (self.base / "logos/bolt.svg").unlink()
        with self.assertRaisesRegex(ValueError, "Bolt has no logo file"):
            self.marks("Acme or Bolt?")
        self.facts["cover"]["rows"] = [{"name": f"Acme {n}", "logo": "logos/acme.svg"} for n in "ABCDE"]
        with self.assertRaisesRegex(ValueError, "lists 5 companies and this page takes 4"):
            self.marks("Who gets paid?")

    def test_a_person_is_shown_only_in_their_own_story_with_a_licence_and_a_credit(self):
        self.person()
        self.facts["sources"]["s1"][0] = "The Journal, 9 April 2026: Ada Reed builds a board"
        shown = bill_sheets.person_of(self.facts, self.base)
        self.assertEqual((shown["said"], shown["credit"]["line"], shown["doubt"]), ("Ada Reed, Acme", "Photo: B. Lee, CC BY 2.0", None))
        for changes, said in (({"own_story": False}, "own_story true"), ({"company_accusation": True}, "company_accusation false"), ({"license": "All rights reserved"}, "licence"),
                              ({"file_page": "https://thejournalpaper.net/ada"}, "Wikimedia Commons"), ({"license": "CC BY-SA 4.0"}, "share"), ({"subject": None}, "where the face is")):
            with self.subTest(changes=changes):
                self.person(**changes)
                with self.assertRaisesRegex(ValueError, said):
                    bill_sheets.person_of(self.facts, self.base)
        self.person(role="Crane", name="Cy Dunn")
        with self.assertRaisesRegex(ValueError, "nothing the piece records names Cy Dunn"):
            bill_sheets.person_of(self.facts, self.base)

    def test_a_framed_source_needs_its_words_and_a_look_for_photographs(self):
        self.framed()
        self.assertEqual(bill_sheets.source_piece(self.facts, self.base)["line"], "The Journal, 9 April 2026")
        for changes, said in (({"proof_photo_free": False}, "no photograph"), ({"proof_shows": " "}, "proof_shows is missing"), ({"proof_caption": "The Gazette, 9 April 2026"}, "publisher")):
            with self.subTest(changes=changes):
                self.framed(**changes)
                with self.assertRaisesRegex(ValueError, said):
                    bill_sheets.source_piece(self.facts, self.base)

    def test_the_best_ground_comes_first_and_a_maker_may_name_another(self):
        self.framed()
        self.person()
        self.facts["sources"]["s1"][0] = "The Journal, 9 April 2026: Acme and Bolt both build a board, says Ada Reed"
        names = lambda: [name for name, _ in bill_sheets.pages(self.facts, self.base, "substack", "Acme or Bolt?")[0]]
        self.assertEqual(names(), ["person", "source", "marks-over", "marks"])
        self.facts["video_title"] = "Acme or Bolt?"   # a video post's play button leaves the stacked page no middle
        self.assertEqual(names(), ["person", "source", "marks"])
        self.facts["image_led"]["substack_ground"] = "source"
        self.assertEqual(names(), ["source"])
        self.facts["image_led"]["substack_ground"] = "photo"
        with self.assertRaisesRegex(ValueError, "asks for photo, and the piece has none"):
            names()

    def test_seven_words_and_the_first_short_line_the_piece_has(self):
        self.facts["cover"]["headline"] = ["This one runs to nine words in all here"]
        self.assertEqual(bill_sheets.short_line(self.facts), ["ACME OR", "BOLT FIRST?"])
        self.facts["image_led"]["wide_headline"] = {"substack": "One two three four five six seven eight"}
        with self.assertRaisesRegex(ValueError, "takes 7 words and this one has 8"):
            news_bill.check_facts(self.facts, "object", "substack")
        self.assertEqual(bill_sheets.parts(["Acme shut Bolt out. Crane didn't."]), ("Acme shut Bolt out.", "Crane didn't."))

    def test_two_neighbours_never_share_a_sheet_and_one_sheet_is_always_light(self):
        self.assertEqual(bill_sheets.pair(self.facts), ["coral", "cream"])
        self.assertEqual(bill_sheets.pair(self.facts, ["coral", "cream"])[0], "butter")
        self.assertTrue(all(set(pair) & bill_sheets.LIT for pair in bill_sheets.BESIDE.items()))
        for wrong in (["cream", "mint"], ["mint", "mint"], ["pink", "mint"], ["mint"], ["coral", "lilac"]):
            self.facts["image_led"]["sheets"] = wrong
            with self.assertRaisesRegex(ValueError, "image_led.sheets"):
                bill_sheets.pair(self.facts)
        self.facts["image_led"]["sheets"] = ["mint", "coral"]
        with self.assertRaisesRegex(ValueError, "as the last published piece did"):
            bill_sheets.pair(self.facts, ["mint", "cream"])

    def test_nothing_stands_outside_the_box_or_under_a_play_button(self):
        text = lambda left, top, right, bottom: {"role": "text", "left": left, "top": top, "right": right, "bottom": bottom}
        button = {"role": "button", "left": 722, "top": 422, "right": 1078, "bottom": 778}
        self.assertEqual(make_covers.safe_area("substack", [text(72, 162, 700, 900), button], True), [])
        self.assertIn("play button", make_covers.safe_area("substack", [text(72, 500, 800, 700), button], True)[0])
        self.assertIn("outside", make_covers.safe_area("substack", [text(20, 200, 700, 900)], True)[0])

    def test_v5_keeps_its_own_files_and_its_own_pick(self):
        self.assertEqual(cover_outputs.outputs(None), cover_outputs.OUTPUTS)
        self.assertEqual(cover_outputs.outputs("v5")["substack"], ("cover-1200x630.png", (1200, 630)))
        self.assertNotIn("marks", cover_facts.FAMILIES["vertical"])
        self.assertEqual(cover_facts.pick(self.facts, self.base, "vertical", {}, "news-bill"), "marks")
        with self.assertRaisesRegex(ValueError, "No supported vertical family"):
            cover_facts.pick(self.facts, self.base, "vertical", {})


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class DrawnInTheBrowser(Piece):
    def build(self, *systems, name="out"):
        (self.base / "cover-facts.json").write_text(json.dumps(self.facts), encoding="utf-8")
        record = make_covers.build(self.base, self.base / name, list(systems or ("wide", "vertical")))
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        return self.base / name, record, {row["format"]: row for row in record["files"]}

    def test_a_piece_with_no_picture_has_every_cover_and_every_mark_is_on_a_card(self):
        out, record, rows = self.build()
        self.assertEqual(record["families"], {"wide": "object", "vertical": "marks"})
        self.assertEqual(set(rows), set(cover_outputs.OUTPUTS))
        for name, row in rows.items():
            with self.subTest(format=name):
                self.assertTrue(row["layout"].startswith("marks"), row["layout"])
                self.assertEqual((row["logos"], row["safe_area"], row["gate_160"]["fails"]), (["Acme", "Bolt"], [], []))
                asked = " ".join(json.dumps(one) for one in row["claims"])
                self.assertIn("Acme", asked)
                self.assertIn("Bolt", asked)
        with Image.open(out / "cover-1800x1200.png") as cover:
            self.assertEqual(cover.size, (1800, 1200))
        # The pack files it under its own size, and takes the six as it takes any set.
        entry = next(row for row in cover_outputs.pack_entries(out / "covers.json", "story") if row["kind"] == "substack-cover")
        self.assertEqual(entry["name"], "substack-cover-1800x1200.png")
        self.assertEqual(build.own_size(entry["file"], "substack-cover", (1200, 630)), (1800, 1200))
        # The next piece's cover reads this one's sheets and takes others.
        self.facts["image_led"]["previous_published"] = str(out / "covers.json")
        _, after, _ = self.build("wide", name="next")
        self.assertNotEqual(after["sheets"][0], record["sheets"][0])

    def test_a_person_a_framed_source_and_a_video_post_each_stand_clear(self):
        plain = copy.deepcopy(self.facts)
        self.facts["video_title"] = "Acme or Bolt?"
        self.framed()
        out, record, rows = self.build("wide", name="source")
        self.assertEqual(rows["substack"]["layout"], "source")
        card = next(one for one in rows["substack"]["claims"] if one["kind"] == "quote")
        self.assertEqual((card["printed"], card["link"]), ("Acme and Bolt both build a board", "https://thejournalpaper.net/board"))
        self.facts = plain
        self.person()
        self.facts["sources"]["s1"][0] = "The Journal, 9 April 2026: Ada Reed of Acme builds a board"
        self.facts["cover"]["headline"] = ["Why does Acme pay her more?"]
        for flip in (False, True):
            self.facts["image_led"]["flip"] = flip
            out, record, rows = self.build("wide", name=f"person-{flip}")
            self.assertEqual((rows["substack"]["layout"], rows["substack"]["logos"]), ("person", ["Acme"]))
            self.assertIn(COMMONS, json.dumps(rows["substack"]["claims"]))
            self.assertIn("Photo: B. Lee, CC BY 2.0", json.dumps(record["credits"]))
            with Image.open(out / "cover-1800x1200.png") as cover:   # the photograph is on the side it was asked for
                self.assertEqual([cover.convert("RGB").getpixel((x, 700))[2] > 190 for x in (40, 1760)], [flip, not flip])


if __name__ == "__main__":
    unittest.main()
