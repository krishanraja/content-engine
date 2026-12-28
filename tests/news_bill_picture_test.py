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
import bill_cards
import bill_picture
import cover_facts
import cover_outputs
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

    def test_a_photographs_cut_out_is_checked_as_any_other_picture_is(self):
        box = photograph(self.base / "photo.png", (1200, 800), (400, 200, 800, 700))
        cup(self.base / "cup.png")
        cup(self.base / "bad.png", ground=(156, 153, 145))
        photo = {"file": "photo.png", "subject": box, "artist": "Ada Reed", "license": "CC0", "cutout": {"file": "cup.png", "backdrop": "#9c9991"}}
        self.assertEqual(bill_picture.check(self.base / "photo.png", photo), box)
        self.assertEqual(bill_picture.cutout_of(photo), ("cup.png", {"artist": "Ada Reed", "license": "CC0", "backdrop": "#9c9991"}))
        for wrong, why in (("cup.png", "write it as"), ({"file": "cup.png", "artist": "Somebody Else"}, "write it as"), ({"file": "none.png"}, "not in the piece's folder"),
                           ({"file": "photo.png"}, "has a ground of its own: a cut-out is a PNG whose ground is clear"), ({"file": "cup.png"}, "does not say what ground it was cut from"),
                           ({"file": "bad.png", "backdrop": "#9c9991"}, "was not cut clean")):
            self.refused("photo.png", {**photo, "cutout": wrong}, why)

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
                if row["picture"]["how"] != "cut-out":   # and the receipt says where it stands, which the card page outlines
                    for said, drawn in zip(row["picture"]["seen_at"], (left / image.width, top / image.height, (right - left) / image.width, (foot - top) / image.height)):
                        self.assertAlmostEqual(said, drawn, delta=.012)
        return seen

    def test_a_landscape_a_very_wide_and_an_upright_photograph(self):
        for name, size, box, systems in (("landscape.png", (2400, 1600), (900, 560, 1500, 1040), ("wide", "vertical")), ("wide.png", (3600, 1600), (1500, 600, 2300, 1000), ("wide", "vertical")),
                                         ("upright.png", (1500, 2100), (450, 850, 1050, 1300), ("vertical",))):
            subject = photograph(self.base / name, size, box)
            for previous in ({"wide": "evidence", "vertical": "receipt"}, {"wide": "number", "vertical": "receipt"}):
                with self.subTest(picture=name, last=previous["wide"]):
                    if previous["wide"] == "number":
                        self.facts["cover"]["proof"]["alt"] = "The board, described"   # so the wide cover is the headline's
                    out, record = self.build(name, subject, previous, systems)
                    self.assertGreaterEqual(self.whole(out, record, (box[2] - box[0]) / (box[3] - box[1]), box[2] - box[0]), 2 * len(systems))
            self.facts["cover"]["proof"]["alt"] = "The Journal, 9 April 2026: A worker built a board so the team can compete to be the top user"

    def test_the_card_page_outlines_what_must_be_seen(self):
        out, record = self.build("scene.png", photograph(self.base / "scene.png", (2400, 1600), (900, 560, 1500, 1040)), artist="A. Person", license="CC0", file_page="https://thejournalpaper.net/photograph")
        page = Path(bill_cards.page(out, out.parent / "cards.html") or out.parent / "cards.html").read_text(encoding="utf-8")
        shown = [row for row in record["files"] if row.get("picture")]
        card = next(part for part in page.split('<section class="card">')[1:] if "Is this that picture" in part)
        self.assertEqual(card.count('<i class="must"'), len({row["sha256"] for row in shown}))
        for row in shown:
            self.assertIn(f'left:{100 * row["picture"]["seen_at"][0]:.2f}%', card)
        self.assertNotRegex(card, r"from \d+% to \d+% across")

    # Red follows x and green follows y, in even steps, and blue never moves: a px says where in the photograph it came from.
    CODE, BLUE = (40, 180), 90

    def coded(self, name, size):
        across, down = Image.linear_gradient("L").rotate(90).resize(size, Image.Resampling.BILINEAR), Image.linear_gradient("L").resize(size, Image.Resampling.BILINEAR)
        red, green = ([self.CODE[0] + self.CODE[1] * v // 255 for v in range(256)],) * 2
        Image.merge("RGB", (across.point(red), down.point(green), Image.new("L", size, self.BLUE))).save(self.base / name)

    # Everything the page prints over its picture is taken away, so what is left in the picture's box is what the page drew there.
    BARE = """() => { const s = document.createElement('style'); s.textContent = '*{visibility:hidden!important} img.ph{visibility:visible!important}'; document.head.append(s);
        const image = document.querySelector('img.ph'), box = image.parentElement; box.style.setProperty('visibility', 'visible', 'important');
        const a = box.getBoundingClientRect(), b = image.getBoundingClientRect(), ground = [];
        for (let e = box; e; e = e.parentElement) ground.push(getComputedStyle(e).backgroundImage, getComputedStyle(e, '::before').content, getComputedStyle(e, '::after').content);
        return {box: [a.left, a.top, a.right, a.bottom], at: [b.left, b.top, b.width, b.height], images: document.images.length, how: image.dataset.how, ground,
                flat: getComputedStyle(box).backgroundColor}; }"""

    def test_no_pixel_in_a_picture_box_is_made_up(self):
        self.coded("coded.png", (2400, 1600))
        cup(self.base / "cup.png")
        photo = {"file": "coded.png", "made_for": "this test", "subject": [.4, .38, .2, .24]}
        pages = [(fmt, family) for family, fmts in (("number", news_bill.WIDE), ("object", news_bill.WIDE), ("figure", ("vertical", "carousel")), ("receipt", ("vertical", "carousel"))) for fmt in fmts]
        with sync_playwright() as play:
            browser = play.chromium.launch()
            for (fmt, family), (kind, record) in ((page, picture) for page in pages for picture in (("photograph", photo), ("cut-out", {"file": "cup.png", "made_for": "this test"}))):
                self.facts["image_led"]["stills"] = {"existing": record}
                facts, still = covers.on_record(self.facts), self.base / record["file"]
                drawn = 0
                for layout, picture in news_bill.pages(facts, self.base, fmt, family, still):
                    if layout == "headline":   # the page with no picture has no picture box
                        continue
                    with self.subTest(fmt=fmt, family=family, layout=layout, kind=kind):
                        (self.base / "page.html").write_text(news_bill.document(facts, self.base, fmt, family, picture, None, layout)[0], encoding="utf-8")
                        width, height = covers.OUTPUTS[fmt][1]
                        page = browser.new_page(viewport={"width": width, "height": height})
                        page.goto((self.base / "page.html").as_uri())
                        try:
                            page.evaluate("window.coverReady")
                        except Exception as exc:
                            page.close()
                            self.assertRegex(str(exc), "cannot fill its box|does not fit|too long|too small|of the width and the least is")   # refused in words is not drawn wrong
                            continue
                        said = page.evaluate(self.BARE)
                        page.screenshot(path=str(self.base / "bare.png"))
                        page.close()
                        drawn += 1
                        self.assertEqual(said["how"], "crop" if kind == "photograph" else "cut-out")
                        self.assertEqual({g for g in said["ground"]} - {"none", "normal", '""'}, set(), "nothing is painted behind a picture")
                        box = tuple(round(v) for v in said["box"])
                        seen = Image.open(self.base / "bare.png").convert("RGB")
                        inside = (max(0, box[0]) + 2, max(0, box[1]) + 2, min(width, box[2]) - 2, min(height, box[3]) - 2)
                        left, top, wide, high = said["at"]
                        if kind == "photograph":
                            wrong = [(x, y) for y in range(inside[1], inside[3], 7) for x in range(inside[0], inside[2], 7)
                                     for px in [seen.getpixel((x, y))]
                                     if abs(px[2] - self.BLUE) > 3 or abs(px[0] - self.CODE[0] - self.CODE[1] * (x - left) / wide) > 4 or abs(px[1] - self.CODE[0] - self.CODE[1] * (y - top) / high) > 4]
                        else:
                            flat = tuple(int(v) for v in said["flat"].strip("rgba()").split(",")[:3])
                            flat = seen.getpixel((inside[0], inside[1])) if "rgba(0, 0, 0, 0)" in said["flat"] else flat
                            self.assertIn("#%02X%02X%02X" % flat, {"#F4EFE4", "#0C1512", "#FFFFFF", *(c.upper() for c in news_bill.SERIES.values())})
                            with Image.open(still) as whole:
                                object_ = Image.new("RGBA", whole.size, (*flat, 255))
                                object_.alpha_composite(whole.convert("RGBA"))
                            object_ = object_.convert("RGB").resize((round(wide), round(high)), Image.Resampling.LANCZOS)
                            # On the object's own edge a px is part object and part ground, and two renderers part it differently.
                            wrong = []
                            for y in range(inside[1], inside[3], 7):
                                for x in range(inside[0], inside[2], 7):
                                    u, v = round(x - left), round(y - top)
                                    near = [object_.getpixel((a, b)) for a in (u - 1, u, u + 1) for b in (v - 1, v, v + 1) if 0 <= a < object_.width and 0 <= b < object_.height] or [flat]
                                    px = seen.getpixel((x, y))
                                    if any(not min(n[i] for n in near) - 6 <= px[i] <= max(n[i] for n in near) + 6 for i in range(3)):
                                        wrong.append((x, y))
                        self.assertEqual(wrong[:5], [])
                self.assertTrue(drawn, (fmt, family, kind))
            browser.close()

    def test_a_photograph_that_cannot_fill_a_page_gives_way_to_its_own_cut_out(self):
        subject = photograph(self.base / "tower.png", (1000, 3000), (300, 40, 700, 2960), busy=True)
        cup(self.base / "cup.png")
        out, record = self.build("tower.png", subject, systems=("vertical",), cutout={"file": "cup.png", "backdrop": "#9c9991"})
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        self.assertEqual({row["picture"]["file"] for row in record["files"]}, {"cup.png"})
        self.assertEqual({row["picture"]["how"] for row in record["files"]}, {"cut-out"})

    def test_one_photograph_may_say_what_must_be_seen_for_each_shape(self):
        photograph(self.base / "sign.png", (2400, 1600), (900, 560, 1500, 1040))
        self.facts["image_led"]["stills"] = {"existing": {"file": "sign.png", "made_for": "this test", "subject": [.1, .1, .8, .3]},
                                             "wide": {"file": "sign.png", "made_for": "this test", "subject": [.4, .4, .2, .2]}}
        facts, still = covers.on_record(self.facts), self.base / "sign.png"
        self.assertEqual(news_bill.picture_record(facts, self.base, still, "youtube")["subject"], [.4, .4, .2, .2])
        self.assertEqual(news_bill.picture_record(facts, self.base, still, "vertical")["subject"], [.1, .1, .8, .3])

    def test_a_thin_upright_object_never_stands_alone_in_a_wide_strip(self):
        thin = Image.new("RGBA", (500, 1400), (0, 0, 0, 0))
        ImageDraw.Draw(thin).rectangle((150, 100, 350, 1300), fill=(200, 150, 42, 255))
        thin.save(self.base / "mic.png")
        for family in ("number", "object"):
            self.assertEqual(news_bill.wide_layouts(self.facts, family, self.base / "mic.png"), ("side", "headline") if family == "object" else ("side",))
        self.facts["cover"]["proof"]["alt"] = "The board, described"
        out, record = self.build("mic.png", None, {"wide": "number"}, ("wide",))
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        self.assertEqual({row["format"]: row["layout"] for row in record["files"]}, {"youtube": "side", "substack": "photo"})

    def test_a_set_with_one_refused_format_is_drawn_to_look_at_and_never_filed(self):
        subject = photograph(self.base / "low.png", (1920, 700), (800, 200, 1100, 440))   # tall enough for the wide covers alone
        out, record = self.build("low.png", subject, {"wide": "evidence", "vertical": "receipt"})
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), "vertical: The picture low.png cannot fill its box")
        self.assertIn("vertical", record["held"]["formats"])
        self.assertTrue(record["held"]["drawn"])
        for file in record["held"]["drawn"]:
            self.assertTrue(file.startswith(make_covers.NOT_FILED + "/") and (out / file).is_file(), file)
        # The filing route reads the receipt, and a held one hands over nothing.
        with self.assertRaises(ValueError):
            cover_outputs.receipt(out / "covers.json")

    def test_a_busy_photograph_is_cropped_round_its_subject_wherever_it_stands(self):
        for side, box in (("left", (200, 640, 640, 1000)), ("right", (1760, 640, 2200, 1000))):
            subject = photograph(self.base / f"{side}.png", (2400, 1600), box, busy=True)
            out, record = self.build(f"{side}.png", subject, systems=("vertical",))
            self.assertGreaterEqual(self.whole(out, record, 440 / 360, 440), 2)

    def test_a_picture_no_page_can_show_whole_is_refused_with_what_to_do(self):
        subject = photograph(self.base / "tower.png", (1400, 3000), (300, 40, 1100, 2960), busy=True)
        _, record = self.build("tower.png", subject, systems=("vertical",))
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), r"The picture tower.png cannot fill its box here with the whole of its subject in view: the box is [0-9]+ by [0-9]+ px, the room in it for the subject is "
                                                     r"[0-9.]+ times as (wide|tall) as it is (tall|wide), and the subject on record is 3.6 times as tall as it is wide. What to do, one of these: mark the smallest part "
                                                     r"of the picture that must be seen as its subject; cut the object out of its photograph and record the file as this picture's cutout; or choose another picture")

    def test_no_picture_is_enlarged_past_its_own_pixels(self):
        subject = photograph(self.base / "small.png", (300, 200), (100, 40, 200, 160))
        _, record = self.build("small.png", subject, systems=("vertical",))
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), "The picture small.png cannot fill its box .*the file is 300 by 200 and is never enlarged. What to do, one of these: use the same picture at [0-9.]+ times its size or more")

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

    def test_a_quote_too_long_for_a_wide_cover_gives_way_to_the_headline_and_says_so(self):
        """Without a picture a wide cover is the source's words, or the headline alone where those are too many (round ten). It used
        to be the number over a picture, and a piece with a picture takes that page now however short its quote is."""
        long = "A worker built a very long board indeed so that every last member of the team can compete to be the top user"
        self.facts["cover"]["proof"]["alt"] = f"The Journal, 9 April 2026: {long}"
        del self.facts["image_led"]["proof_quote_wide"]
        self.facts["image_led"]["stills"] = {"vertical": self.facts["image_led"]["stills"]["existing"]}
        self.assertGreater(len(long), cover_facts.WIDE_QUOTE)
        _, record = self.piece.build({}, ("wide",))
        self.assertEqual((record["families"]["wide"], record["status"], record["issues"]), ("object", "passed", []))
        self.assertEqual({row["layout"] for row in record["files"]}, {"headline"})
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
