"""One rule for every picture in the News Bill look: what a picture is of is never cut (scripts/covers/bill_picture.py,
[data-subject] and [data-cut] in bill-fit.js). Proved from the drawn pixels: the subject is painted with a border of one
colour, and on every cover the whole border has to be there, in its own shape, and no larger than the file drew it."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/covers"), str(ROOT / "tests")]
import bill_picture
import cover_facts
import make_covers
import news_bill
import news_bill_covers_browser_test as covers

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get("CI"):
        raise

SKY, EDGE, BODY = "#DDE6EC", (255, 100, 215), "#E3C07A"


def photograph(path, size, box, busy=False):
    """A photograph of `size` whose subject is `box`: a body with a border of one colour, on a plain or a busy ground."""
    image = Image.new("RGB", size, SKY)
    draw = ImageDraw.Draw(image)
    if busy:
        for x in range(0, size[0], 60):
            draw.rectangle((x, 0, x + 28, size[1]), fill="#8FA7B5")
    line = max(8, min(31, min(box[2] - box[0], box[3] - box[1]) // 16))
    draw.rectangle(box, fill=EDGE)
    draw.rectangle((box[0] + line, box[1] + line, box[2] - line, box[3] - line), fill=BODY)
    image.save(path)
    return [box[0] / size[0], box[1] / size[1], (box[2] - box[0]) / size[0], (box[3] - box[1]) / size[1]]


def cup(path, ground=None, scrap=False):
    """An object cut out of its photograph, clean or with what a bad cut leaves."""
    clear = Image.new("RGBA", (1100, 1400), (0, 0, 0, 0))
    draw = ImageDraw.Draw(clear)
    if ground:
        draw.ellipse((92, 92, 1008, 1308), fill=(*ground, 255))
    draw.ellipse((100, 100, 1000, 1300), fill=(200, 150, 42, 255))
    draw.ellipse((400, 500, 700, 900), fill=(120, 78, 20, 255))   # metal has its lights and darks: a flat shape is an engraving's
    if scrap:
        draw.ellipse((20, 20, 44, 44), fill=(*(ground or (156, 153, 145)), 255))
    clear.save(path)


class WhatAPictureIsOf(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def refused(self, name, record, why):
        with self.assertRaisesRegex(ValueError, why):
            bill_picture.check(self.base / name, record)

    def test_a_photograph_says_what_must_be_seen_in_it(self):
        photograph(self.base / "p.png", (1200, 800), (400, 200, 800, 700))
        self.refused("p.png", {}, "does not say what must be seen in it. Give its record `subject`")
        for wrong in ([.1, .1, .5], [.6, .1, .6, .5], ["a", 0, 1, 1], [-.1, 0, .5, .5], "middle", [0, 0, True, 1]):
            self.refused("p.png", {"subject": wrong}, "which is no box inside the picture")
        self.refused("p.png", {"subject": [.5, .5, .01, .01]}, "a detail and no subject")
        self.assertEqual(bill_picture.check(self.base / "p.png", {"subject": [.33, .25, .34, .63]}), [.33, .25, .34, .63])
        self.refused("p.png", {"subject": [.33, .25, .34, .63], "backdrop": "#dde6ec"}, "it has a ground of its own")

    def test_a_plain_backdrop_runs_on_and_a_busy_one_or_a_cropped_subject_does_not(self):
        box = photograph(self.base / "plain.png", (1200, 800), (400, 200, 800, 700))
        self.assertEqual(set(bill_picture.plain_sides(self.base / "plain.png", box).values()), {True})
        box = photograph(self.base / "busy.png", (1200, 800), (400, 200, 800, 700), busy=True)
        sides = bill_picture.plain_sides(self.base / "busy.png", box)
        self.assertFalse(sides["top"] or sides["bottom"])
        box = photograph(self.base / "foot.png", (1200, 800), (400, 200, 800, 799))
        sides = bill_picture.plain_sides(self.base / "foot.png", box)
        self.assertEqual((sides["top"], sides["left"], sides["bottom"]), (True, True, False))

    def test_a_cut_out_with_its_old_ground_at_the_edge_is_refused_with_the_cause(self):
        grey = {"backdrop": "#9c9991"}
        cup(self.base / "clean.png")
        self.assertEqual([round(v, 2) for v in bill_picture.check(self.base / "clean.png", grey)], [.09, .07, .82, .86])
        cup(self.base / "fringe.png", ground=(156, 153, 145))
        self.refused("fringe.png", grey, r"not cut clean: [0-9.]+% of its edge is still the ground it was cut from \(#9c9991\)")
        cup(self.base / "scrap.png", scrap=True)
        self.refused("scrap.png", grey, "not cut clean: 1 loose scrap of it stands apart from the object")
        # Nobody can check an edge against a ground nobody recorded, but for an object drawn on nothing for the piece.
        self.refused("clean.png", {}, "does not say what ground it was cut from. Give its record `backdrop`")
        self.refused("clean.png", {"backdrop": "grey"}, "write the colour as six digits after a #")
        self.refused("clean.png", {**grey, "subject": [0, 0, 1, 1]}, "all of it is its subject")
        bill_picture.check(self.base / "clean.png", {"made_for": "this piece"})

    def test_an_engraving_in_one_ink_is_all_its_own_strokes(self):
        lines = Image.new("RGBA", (900, 600), (0, 0, 0, 0))
        draw = ImageDraw.Draw(lines)
        draw.ellipse((200, 100, 800, 500), fill=(12, 21, 18, 255))
        draw.line((60, 60, 160, 90), fill=(12, 21, 18, 255), width=8)   # a whisker that touches nothing
        lines.save(self.base / "rat.png")
        bill_picture.check(self.base / "rat.png", {})


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class TheWholeSubjectIsInEveryFrame(unittest.TestCase):
    def setUp(self):
        piece = covers.NewsBillCoversBrowserTest("build")
        piece.setUp()
        self.addCleanup(piece.doCleanups)
        self.piece, self.base, self.facts = piece, piece.base, piece.facts

    def build(self, name, subject=None, previous=None, systems=("wide", "vertical"), **more):
        self.facts["image_led"]["stills"] = {"existing": {"file": name, "made_for": "this test", **({"subject": subject} if subject else {}), **more}}
        return self.piece.build(previous or {"wide": "evidence", "vertical": "receipt"}, systems)

    def whole(self, out, record, shape, own):
        """On every file that carries the picture: the border's box has the subject's shape, touches no edge and is no larger than the file's."""
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        seen = 0
        for row in record["files"]:
            if not row.get("picture"):
                continue
            seen += 1
            image = Image.open(out / row["file"]).convert("RGB")
            at = [(x, y) for y in range(0, image.height, 2) for x in range(0, image.width, 2) if all(abs(a - b) <= 40 for a, b in zip(image.getpixel((x, y)), EDGE))]
            with self.subTest(file=row["file"], how=row["picture"]["how"]):
                xs, ys = [x for x, _ in at], [y for _, y in at]
                left, right, top, foot = min(xs), max(xs), min(ys), max(ys)
                # Its own shape, give or take the edge a small picture and a JPEG blur.
                self.assertAlmostEqual(right - left, shape * (foot - top), delta=max(9, .04 * (right - left)))
                self.assertTrue(left > 0 and top > 0 and right < image.width - 2 and foot < image.height - 2, (left, top, right, foot))
                self.assertLessEqual(right - left, own + 3)
                self.assertLessEqual(float(row["picture"]["scale"]), 1)
        return seen

    def test_a_landscape_a_very_wide_and_a_very_narrow_photograph(self):
        for name, size, box in (("landscape.png", (2400, 1600), (800, 300, 1600, 1400)), ("wide.png", (5200, 900), (900, 150, 4300, 750)),
                                ("narrow.png", (1000, 4200), (250, 300, 750, 3900))):
            subject = photograph(self.base / name, size, box)
            for previous in ({"wide": "evidence", "vertical": "receipt"}, {"wide": "number", "vertical": "figure"}):
                with self.subTest(picture=name, last=previous["wide"]):
                    if previous["wide"] == "number":
                        self.facts["cover"]["proof"]["alt"] = "The board, described"   # so the wide cover is the headline's
                        previous = {"wide": "number", "vertical": "receipt"}
                    out, record = self.build(name, subject, previous)
                    self.assertEqual(self.whole(out, record, (box[2] - box[0]) / (box[3] - box[1]), box[2] - box[0]), 4 + ("tall" in {r["format"] for r in record["files"]}))
            self.facts["cover"]["proof"]["alt"] = "The Journal, 9 April 2026: A worker built a board so the team can compete to be the top user"

    def test_a_busy_photograph_is_cropped_round_its_subject_wherever_it_stands(self):
        for side, box in (("left", (120, 500, 720, 1100)), ("right", (1680, 500, 2280, 1100))):
            subject = photograph(self.base / f"{side}.png", (2400, 1600), box, busy=False)
            out, record = self.build(f"{side}.png", subject, systems=("vertical",))
            self.assertGreaterEqual(self.whole(out, record, 1, 600), 2)

    def test_a_picture_no_page_can_show_whole_is_refused_with_the_shape_that_would_do(self):
        subject = photograph(self.base / "tower.png", (1000, 3000), (300, 40, 700, 2960), busy=True)
        _, record = self.build("tower.png", subject, systems=("vertical",))
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), r"The picture tower.png cannot show the whole of its subject here: the room is [0-9]+ by [0-9]+ px, .*its backdrop cannot run on past the file \(it is not plain, or the subject meets the edge\). "
                                                     r"What will do: a picture at least [0-9]+ by [0-9]+ px whose subject stands inside")

    def test_no_picture_is_enlarged_past_its_own_pixels(self):
        subject = photograph(self.base / "small.png", (300, 200), (100, 40, 200, 160))
        _, record = self.build("small.png", subject, systems=("vertical",))
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), "The picture small.png is too small for this cover: .*no picture is enlarged past its own pixels. Use the same picture at [0-9.]+ times its size")

    def test_one_cut_out_stands_whole_on_every_cover(self):
        cup(self.base / "cup.png")
        out, record = self.build("cup.png", backdrop="#9c9991")
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        for row in record["files"]:
            image = Image.open(out / row["file"]).convert("RGB")
            gold = [(x, y) for y in range(0, image.height, 3) for x in range(0, image.width, 3) if all(abs(a - b) <= 12 for a, b in zip(image.getpixel((x, y)), (200, 150, 42)))]
            xs, ys = [x for x, _ in gold], [y for _, y in gold]
            with self.subTest(file=row["file"]):
                self.assertEqual(row["picture"]["how"], "cut-out")
                self.assertAlmostEqual((max(xs) - min(xs)) / (max(ys) - min(ys)), 900 / 1200, delta=.03)
        cup(self.base / "bad.png", ground=(156, 153, 145))
        _, record = self.build("bad.png", backdrop="#9c9991")
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), "was not cut clean")

    def test_a_grey_photograph_gives_a_pale_series_no_number_cover_even_when_drawn(self):
        self.facts["subchannel"] = "under.the.hood"
        Image.new("RGB", (2400, 1600), "#808080").save(self.base / "grey.png")
        _, record = self.build("grey.png", [.3, .2, .4, .6], systems=("vertical",))
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), "This series needs a coloured photograph for a number cover")


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class TheWordsRoundIt(unittest.TestCase):
    def setUp(self):
        TheWholeSubjectIsInEveryFrame.setUp(self)

    def test_over_is_printed_in_front_of_a_figure_the_source_says_was_passed(self):
        self.facts["image_led"]["figure"].update(before="Over", value="60 trillion", sentence="Total usage exceeded 60 trillion tokens in 30 days on one board.")
        _, record = self.piece.build({"wide": "evidence", "vertical": "receipt"})
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        self.assertTrue(any(card["printed"].startswith("Over 60 trillion") for card in record["cards"]), [card["printed"] for card in record["cards"]])
        self.facts["image_led"]["figure"]["before"] = "Rather more than about"
        _, record = self.piece.build({"wide": "evidence", "vertical": "receipt"})
        self.assertEqual(record["status"], "held")

    def test_a_quote_too_long_for_a_wide_cover_gives_way_to_the_number_and_says_so(self):
        long = "A worker built a very long board indeed so that every last member of the team can compete to be the top user"
        self.facts["cover"]["proof"]["alt"] = f"The Journal, 9 April 2026: {long}"
        del self.facts["image_led"]["proof_quote_wide"]
        self.assertGreater(len(long), cover_facts.WIDE_QUOTE)
        _, record = self.piece.build({}, ("wide",))
        self.assertEqual((record["families"]["wide"], record["status"], record["issues"]), ("number", "passed", []))
        self.assertRegex(" ".join(record["notes"]), "70")

    def test_a_caption_a_few_letters_too_long_for_the_big_picture_says_how_many(self):
        self.facts["image_led"]["figure"]["caption"] = "tokens in 30 days on one leaderboard that a worker built for their colleagues"
        clear = self.base / "cup.png"
        cup(clear)
        self.facts["image_led"]["stills"]["existing"] = {"file": "cup.png", "made_for": "this test", "backdrop": "#9c9991"}
        _, record = self.piece.build({"wide": "evidence"}, ("wide",))
        self.assertEqual(record["status"], "passed", record["issues"])
        self.assertRegex(" ".join(record["notes"]), "the caption is [0-9]+ letters too long")


if __name__ == "__main__":
    unittest.main()
