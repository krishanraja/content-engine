"""The News Bill covers, drawn in Chromium (scripts/covers/news_bill.py, templates/news-bill/bill-fit.js).

A bill's safe-area box is the words' own ink, measured from the face, where v5 reports the taller box a browser keeps
around a line of type. So this proves, from the drawn pixels, that the reported boxes are where the ink is: no ink
outside them, and none of them larger than its ink. It also proves a whole set passes the same gates as v5 (the
160 px gate, the vertical safe area, Substack's 3:2 crop) and that a headline too long for a bill is refused.
Runs in CI's browser job; without Playwright it skips here and fails there."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/covers")]
from cover_outputs import OUTPUTS, pack_entries
import layout
import make_covers
import news_bill
from news_bill_fixtures import on_record

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get("CI"):
        raise

INK = (12, 21, 18)


def is_ink(pixel):
    return all(abs(a - b) <= 24 for a, b in zip(pixel[:3], INK))


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class NewsBillCoversBrowserTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.facts = {"cover": {"headline": ["Staff were ranked by use.", "They gamed it."],
                                "proof": {"source": "s1", "tag": "Journal",
                                          "alt": "The Journal, 9 April 2026: A worker built a board so the team can "
                                                 "compete to be the top user"}},
                      "thumbs": {"headline": ["THEY FAKED", "THE USE"]}, "headline": "Piece", "date": "2026-11-13",
                      "subchannel": "mind.the.gap", "piece_id": "story",
                      "sources": {"s1": ["The Journal, 9 April 2026: A worker built a board", "https://thejournalpaper.net/board"]},
                      "image_led": {"figure": {"value": ["60", "trillion"], "caption": "tokens in 30 days on one board",
                                               "source": "s1"},
                                    "wide_headline": {"youtube": "They faked it."},
                                    "proof_caption": "The Journal, 9 April 2026", "proof_mark": "the top user",
                                    "proof_quote_wide": "the team can compete to be the top user",
                                    "stills": {"existing": {"file": "scene.png", "made_for": "this test", "subject": [.38, .36, .24, .28]}}}}
        # A calm, light still: one flat sky. The gate's numbers then come from the layout alone.
        Image.new("RGB", (2400, 1600), "#DDE6EC").save(self.base / "scene.png")

    def build(self, previous, systems=("wide", "vertical")):
        self.facts["image_led"]["previous_published"] = {"families": previous}
        (self.base / "cover-facts.json").write_text(json.dumps(on_record(self.facts)), encoding="utf-8")
        out = self.base / ("out-" + "-".join(previous.values()))
        return out, make_covers.build(self.base, out, list(systems), look="news-bill")

    def without_a_picture_on_wide_covers(self):
        """A piece with a picture shows it on its wide covers. One whose picture is for the tall covers alone sets its quote there."""
        self.facts["image_led"]["stills"] = {"vertical": self.facts["image_led"]["stills"]["existing"]}

    def test_a_long_source_line_never_pushes_the_mark_under_the_length_badge(self):
        self.facts["sources"]["s1"][0] = "The Journal of Everyday Work, 13 October 2026: A worker built a board"
        self.facts["image_led"].update(proof_caption="The Journal of Everyday Work, 13 October 2026",
                                       proof_quote="A worker built a board so the team can compete to be the top user")
        self.without_a_picture_on_wide_covers()
        out, record = self.build({}, ("wide",))
        self.assertEqual((record["families"]["wide"], record["status"], record["issues"]), ("evidence", "passed", []))
        self.assertEqual([row["safe_area"] for row in record["files"]], [[], []])

    def test_no_word_of_a_caption_stands_alone_before_a_long_name(self):
        # "of Gemini 4 Argon" held together left "price" on a line of its own beside the figure.
        self.facts["image_led"]["figure"].update(value=["$2"], caption="per million input tokens: the introductory price of Gemini 4 Argon")
        _, record = self.build({"wide": "evidence", "vertical": "receipt"}, ("vertical",))
        self.assertEqual((record["families"]["vertical"], record["status"], record["issues"]), ("figure", "passed", []))
        regions = [r for r in next(row for row in record["files"] if row["format"] == "vertical")["regions"] if r["role"] == "text"]
        rows = {}
        for r in regions:
            if r["left"] >= 560 and r["bottom"] < 860:   # the caption beside the figure
                left, right = rows.get(r["top"], (9999, 0))
                rows[r["top"]] = min(left, r["left"]), max(right, r["right"])
        wide = [right - left for _, (left, right) in sorted(rows.items())]
        self.assertGreaterEqual(len(wide), 3)
        self.assertGreater(min(wide[:-1]), 140, wide)   # "price" alone is 105

    def test_both_sets_pass_every_gate_and_the_reported_boxes_are_the_ink(self):
        for previous, families in (({}, {"wide": "number", "vertical": "receipt"}),
                                   ({"wide": "number", "vertical": "receipt"}, {"wide": "object", "vertical": "figure"})):
            out, record = self.build(previous)
            with self.subTest(families=families):
                self.assertEqual(record["issues"], [])
                self.assertEqual((record["status"], record["look"], record["families"]), ("passed", "news-bill", families))
                rows = {row["format"]: row for row in record["files"]}
                for row in rows.values():
                    self.assertEqual((row["safe_area"], row["gate_160"]["fails"]), ([], []))
                    self.assertLess(row["gate_160"]["metrics"]["busy"], .42)
                self.assertEqual(rows["substack"]["crop_3x2"], [])
                self.assertGreaterEqual(rows["carousel"]["headline"]["px"], 120)
                self.assertEqual(" ".join(rows["carousel"]["headline"]["words"].split()), "THEY FAKED THE USE")
                self.assertEqual(len(pack_entries(out / "covers.json", "story")), 6)
                # The vertical cover: every word and the mark sit in the Reels and profile-grid safe box, and the
                # boxes the page reported are where the ink really is.
                regions = [r for r in rows["vertical"]["regions"] if r["role"] in ("text", "mark")]
                self.assertTrue(all(r["top"] >= 330 and r["bottom"] <= 1180 for r in regions))
                with Image.open(out / OUTPUTS["vertical"][0]) as image:
                    pixels = image.convert("RGB").load()
                    covered = lambda x, y: any(r["left"] - 3 <= x <= r["right"] + 3 and r["top"] - 3 <= y <= r["bottom"] + 3
                                               for r in regions)
                    # The date and the mark stand on one band of ink, edge to edge, from under the words to the picture, which
                    # has everything below it. There ink is the ground, so type outside its box is any pixel that is not ink.
                    band = [y for y in range(image.height) if is_ink(pixels[0, y]) and is_ink(pixels[1079, y])]
                    mark = next(r for r in regions if r["role"] == "mark")
                    self.assertEqual(band, list(range(band[0], band[0] + 109)))
                    self.assertTrue(940 <= band[0] <= mark["top"] - 12)
                    stray = [(x, y) for y in range(300, band[-1] + 1, 2) for x in range(0, 1080, 2)
                             if is_ink(pixels[x, y]) != (y >= band[0]) and not covered(x, y)]
                    self.assertEqual(stray[:5], [])
                    bills = [r for r in regions if r["role"] == "text" and r["bottom"] - r["top"] > 130]  # a slab line's box is 125 at most
                    self.assertGreaterEqual(len(bills), 2)
                    for r in bills:
                        inked = [(x, y) for y in range(round(r["top"]) - 4, round(r["bottom"]) + 5)
                                 for x in range(max(0, round(r["left"]) - 4), min(1080, round(r["right"]) + 5))
                                 if is_ink(pixels[x, y])]
                        xs, ys = [p[0] for p in inked], [p[1] for p in inked]
                        # Pixel n covers n to n + 1, so ink whose last pixel is 999 ends at 1000: a line reported from 80 to 1000 inks pixels
                        # 80 to 999. The right and bottom edges were once compared with the pixel's near side, one px short of where the ink ends.
                        for edge, found in ((r["left"], min(xs)), (r["right"], max(xs) + 1), (r["top"], min(ys)), (r["bottom"], max(ys) + 1)):
                            self.assertLess(abs(edge - found), 3)

    def test_a_line_keeps_one_shape_at_every_size(self):
        # The fit measures a line at 400 px and draws it at another size. GitHub's Chromium 151 rounded each letter's width to a
        # whole pixel at the size drawn, so a line stopped 4 px short of its reported box (28 Dec 2026). Both the page and the pen are held here.
        css = (ROOT / "scripts/covers/templates/news-bill/bill.css").read_text(encoding="utf-8").replace("$fonts", (ROOT / "assets/fonts/makeyourmindup").as_uri())
        page = self.base / "shape.html"
        page.write_text(f'<style>{css}</style><span class="bill" style="position:absolute">FAKED THE USE AVATAR</span>', encoding="utf-8")
        with sync_playwright() as engine:
            browser = engine.chromium.launch()
            tab = browser.new_page()
            tab.goto(page.as_uri())
            shapes = tab.evaluate('''async () => {
                await document.fonts.load('100px Anton');
                const line = document.querySelector('.bill'), pen = document.createElement('canvas').getContext('2d');
                return [57, 100, 133.7, 240.37, 268.4, 400].flatMap(size => {
                    line.style.fontSize = size + 'px';
                    pen.font = `400 ${size}px Anton`;
                    pen.textRendering = 'geometricPrecision';
                    return [line.getBoundingClientRect().width / size, pen.measureText(line.textContent).width / size];
                });
            }''')
            browser.close()
        self.assertLess(max(shapes) - min(shapes), .002, shapes)   # half a pixel at 268 px; the rounding moved it by .03

    def regions(self):
        """Every format's reported boxes, by format, filled as the maker draws."""
        seen, real = {}, make_covers.safe_area

        def keep(fmt, regions, crop_holds=None):
            seen[fmt] = regions
            return real(fmt, regions, crop_holds)
        patched = patch.object(make_covers, "safe_area", side_effect=keep)
        patched.start()
        self.addCleanup(patched.stop)
        return seen

    def cover(self, headline):
        """The tall set for one headline: its folder and its rows on the receipt, by format."""
        self.facts["thumbs"]["headline"] = headline
        out, record = self.build({}, ["vertical"])
        self.assertEqual(record["issues"], [], headline)
        return out, {row["format"]: row for row in record["files"]}

    def test_the_first_slide_may_carry_a_still_of_its_own_shape(self):
        # A cup drawn to stand whole at the foot of a 9:16 cover lost its rim on the carousel's shallower first slide.
        cup = Image.new("RGB", (2560, 1600), "#F4EFE4")
        ImageDraw.Draw(cup).rectangle((1180, 640, 1380, 960), fill="#1450D2")
        cup.save(self.base / "cup.png")
        stills = self.facts["image_led"]["stills"]
        stills["carousel"] = {"file": "cup.png", "made_for": "this test", "subject": [.46, .39, .08, .22]}
        out, record = self.build({}, ["vertical"])
        self.assertEqual(record["issues"], [])
        self.assertEqual(record["inputs"]["stills"]["carousel"]["file"], "cup.png")
        page = Image.open(out / "carousel/slide-01.png").convert("RGB")
        middle = next(x for x in range(1080) if any(page.getpixel((x, y)) == (20, 80, 210) for y in range(0, 1350, 10))) + 30
        blue = [y for y in range(1350) if page.getpixel((middle, y)) == (20, 80, 210)]
        above, below = page.getpixel((middle, blue[0] - 6)), page.getpixel((middle, blue[-1] + 6))
        self.assertEqual((above, below), ((244, 239, 228), (244, 239, 228)), "the whole cup, with its ground over and under it")
        tall = Image.open(out / "cover-1080x1920.png").convert("RGB")
        self.assertNotIn((20, 80, 210), {tall.getpixel((540, y)) for y in range(0, 1920, 4)})
        for wrong, words in (({"file": "none.png", "made_for": "this test", "subject": [.46, .39, .08, .22]}, "not in the piece's folder"),
                             ({"file": "cup.png", "artist": "A. Person", "license": "CC0, claim disputed", "subject": [.46, .39, .08, .22], "file_page": "https://thejournalpaper.net/photograph"}, "CC0, claim disputed")):
            stills["carousel"] = wrong
            _, record = self.build({}, ["vertical"])
            self.assertEqual(record["status"], "held")
            self.assertRegex(" ".join(record["issues"]), words)

    def test_a_short_headline_never_pushes_the_mark_off_the_page(self):
        (self.base / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M0 0h70v30h30v70H0z"/></svg>')
        seen = self.regions()
        for logo in (True, False):
            self.facts["cover"]["rows"] = [{"name": "Acme", "logo": "logo.svg"}] if logo else []
            for headline in (["WHO GETS", "PAID?"], ["WHO GOT", "IT?"]):
                with self.subTest(headline=headline, logo=logo):
                    out, rows = self.cover(headline)
                    mark = next(r for r in seen["carousel"] if r["role"] == "mark")
                    self.assertLessEqual(mark["bottom"], 1350 - 24)
                    with Image.open(out / OUTPUTS["carousel"][0]) as image:
                        # The foot is ink from edge to edge down to the last row: no part of it fell off the page.
                        self.assertTrue(all(is_ink(image.convert("RGB").getpixel((x, 1349))) for x in (0, 540, 1079)))
                    self.assertEqual(" ".join(" ".join(rows["carousel"]["lines"]).upper().split()), " ".join(headline))

    def test_every_line_fills_the_measure_or_has_a_companion(self):
        seen = self.regions()
        self.facts["sources"]["s1"][0] = "The Journal, 9 April 2026: A worker at Higgsfield built a board"
        for headline in (["WHO GETS", "PAID?"], ["THEY FAKED", "THE USE"], ["HIGGSFIELD", "USED THE MODEL"]):
            self.cover(headline)
            text = [r for r in seen["carousel"] if r["role"] == "text" and r["bottom"] - r["top"] > 110]
            self.assertGreaterEqual(len(text), 1)   # a short headline may take one full line, and give the picture the rest
            for r in text:
                self.assertLessEqual(abs(r["left"] - 86), 1.5, headline)
                self.assertGreaterEqual(r["right"] - r["left"], .7 * 908 - 2, headline)
                # A line is either full or clearly short: never a near miss.
                self.assertFalse(.96 * 908 < r["right"] - r["left"] < 908 - 2, headline)
        # "No. 2" is a short number: beside the picture it fills its own column, and the caption stands under it.
        self.facts["sources"]["s1"][0] = "The Journal, 9 April 2026: the song reached No. 2"
        self.facts["image_led"]["figure"] = {"value": "No. 2", "caption": "Official Singles Chart peak", "source": "s1"}
        self.facts["image_led"]["positions"] = {f: [50, 50] for f in OUTPUTS}
        _, record = self.build({"wide": "evidence", "vertical": "receipt"}, ["wide"])
        # Every printed figure is named for a person to compare, and that is all the maker has to say about this cover.
        self.assertEqual(record["status"], "passed", (record["issues"], record["warnings"]))
        self.assertTrue([w for w in record["compare"] if 'compare this figure with the source: "No. 2 Official Singles Chart peak"' in w], record["compare"])
        for fmt in ("youtube",):   # the Substack cover prints no figure
            text = [r for r in seen[fmt] if r["role"] == "text"]
            figure = max(text, key=lambda r: r["bottom"] - r["top"])
            caption = [r for r in text if r is not figure]
            self.assertTrue(caption, fmt)
            self.assertGreaterEqual(figure["right"] - figure["left"], max(r["right"] - r["left"] for r in caption), fmt)

    def test_a_short_word_with_nothing_to_stand_beside_it_is_refused_in_words(self):
        self.facts["cover"]["rows"] = []
        self.facts["thumbs"]["headline"] = ["IT"]
        _, record = self.build({}, ["vertical"])
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), '"IT" fills [0-9]+% of the width and the least is 85%: use a longer headline')

    def test_a_headline_breaks_where_its_sentence_does_and_a_maker_can_overrule_it(self):
        def said(headline, breaks=None):
            self.facts["cover"]["headline"] = [headline]
            self.facts["image_led"].update(wide_headline={}, breaks={"substack": breaks} if breaks else {})
            _, record = self.build({"wide": "number"}, ["wide"])
            self.assertEqual((record["families"], record["issues"]), ({"wide": "object"}, []))
            return " ".join(record["warnings"]), [line.lower() for line in next(r for r in record["files"] if r["format"] == "substack")["lines"]]
        # A page described and not quoted gives no evidence cover, so after a number cover comes the object cover.
        self.facts["cover"]["proof"]["alt"] = "The board, described"
        # Seven words in a column of four lines part "your" from its noun: a person is told.
        self.assertRegex(said("Who pays for your weekly food shopping?")[0], 'substack: the headline breaks between "your" and "weekly". Set image_led.breaks.substack')
        warned, lines = said("If an AI shops, who pays?")
        self.assertNotIn("the headline breaks between", warned)
        self.assertIn("shops,", [line.split()[-1] for line in lines])   # the line ends where the sentence breaks
        fixed = ["Who pays for", "your weekly", "food shopping?"]
        self.assertEqual(said("Who pays for your weekly food shopping?", fixed)[1], [line.lower() for line in fixed])

    def test_a_picture_stays_when_only_a_line_break_is_weak_and_its_page_signs_our_headline_with_our_series(self):
        self.facts["thumbs"]["headline"] = ["When an AI agent does your shopping, who gets paid?"]
        self.facts["image_led"]["wide_headline"] = {"substack": "They gamed it."}
        out, record = self.build({"wide": "number"}, ["wide"])
        self.assertEqual((record["families"]["wide"], record["issues"]), ("object", []))
        self.assertTrue(all(row["layout"] in (("photo",) if row["format"] == "substack" else ("full", "side")) and row["picture"] for row in record["files"]), record["files"])
        for row in record["files"]:
            # The headline is ours, so no source stands under it (finishing list, 28 Dec 2026).
            self.assertNotIn("The Journal, 9 April 2026", json.dumps(row["claims"]))
            self.assertNotIn("Source:", json.dumps(row["claims"]))

    def test_a_quote_that_leaves_its_page_empty_gives_way_to_the_headline_and_says_so(self):
        self.without_a_picture_on_wide_covers()
        _, record = self.build({}, ["wide"])
        self.assertEqual((record["families"]["wide"], record["status"]), ("evidence", "passed"))
        self.assertEqual({row["layout"] for row in record["files"]}, {"headline"})
        self.assertRegex(" ".join(record["notes"]), "the quote is not on this cover, so its headline stands alone. The quote's shortest line fills [0-9]+% of the measure")

    def test_a_short_headline_on_the_first_slide_takes_two_large_lines(self):
        self.facts["thumbs"]["headline"] = ["WHO GETS PAID?"]
        _, record = self.build({"vertical": "receipt"}, ["vertical"])
        row = next(row for row in record["files"] if row["format"] == "carousel")
        self.assertEqual((record["issues"], len(row["lines"])), ([], 2))
        self.assertGreater(row["headline"]["px"], 200)

    WARNER = ("v6, a new generation of music models developed with our industry partners, including Warner Music Group, BMG and Believe")

    def quote(self, words, mark, fmt, family, side=None, whole=None, step=None):
        """How one cover breaks a quote: each line's share of its box, and how many lines the highlight takes."""
        # A quote that says "our" names who is speaking in the line under it.
        self.facts["image_led"].update(proof_by="The Journal", proof_quote=words, proof_sentence=whole or words, proof_quote_wide=words if len(words) <= 70 else None, proof_mark=mark)
        page_file = self.base / "page.html"
        html = news_bill.document(on_record(self.facts), self.base, fmt, family, self.base / "scene.png", None, side)[0]
        page_file.write_text(html if step is None else list(news_bill.leaner(html))[step], encoding="utf-8")
        with sync_playwright() as play:
            browser = play.chromium.launch()
            try:
                width, height = OUTPUTS[fmt][1]
                page = browser.new_page(viewport={"width": width, "height": height})
                page.goto(page_file.as_uri())
                page.evaluate("window.coverReady")
                return page.evaluate("""() => {
                    const mk = document.querySelector('.mk'), box = mk.closest('[data-fit]'), range = document.createRange();
                    const rows = [], texts = [], walk = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
                    // The letters' own boxes: a line is a block, and its box is the whole measure however short its words are.
                    while (walk.nextNode()) { range.selectNodeContents(walk.currentNode); texts.push(...range.getClientRects()); }
                    for (const r of texts) {
                        const row = rows.find(o => Math.abs(o.mid - (r.top + r.bottom) / 2) < 12);
                        if (row) { row.left = Math.min(row.left, r.left); row.right = Math.max(row.right, r.right); }
                        else rows.push({mid: (r.top + r.bottom) / 2, left: r.left, right: r.right});
                    }
                    const marks = new Set([...box.querySelectorAll('.mk')].flatMap(m => [...m.getClientRects()]).map(r => Math.round(r.top)));
                    return {fill: rows.map(r => (r.right - r.left) / box.clientWidth), marks: marks.size};
                }""")
            finally:
                browser.close()

    def test_a_quote_breaks_evenly_and_never_through_its_highlight(self):
        # The 12 October quote: its first line stood at 22% of the measure, "v6, a new", and its highlight was cut in two.
        (self.base / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M0 0h70v30h30v70H0z"/></svg>')
        self.facts["cover"]["rows"] = [{"name": "Acme", "logo": "logo.svg"}]
        for words, mark, fmt, family in (
                (self.WARNER, "including Warner Music Group", "carousel", "receipt"),
                (self.WARNER, "including Warner Music Group", "vertical", "receipt"),
                ("developed with our industry partners, including Warner Music Group", "including Warner Music Group", "youtube", "evidence"),
                ("the share of tasks has fallen particularly sharply", "fallen particularly sharply", "youtube", "evidence")):
            with self.subTest(words=words, fmt=fmt):
                set_as = self.quote(words, mark, fmt, family, "quote" if family == "evidence" else None)
                # No line of it holds one word, and for that a long clause may run on to a second line of the shallow first slide.
                self.assertLessEqual(set_as["marks"], 2 if fmt == "carousel" else 1)
                self.assertGreaterEqual(min(set_as["fill"][:-1] or [1]), .6, set_as)

    def test_a_true_quote_whose_highlight_fits_no_line_turns_it_once_and_is_never_refused(self):
        # The 5 October quote was refused on the first slide and the tall cover: no setting kept its highlight on one line without a lone word.
        words = "Amazon blocks Meta's Muse and accuses Perplexity of misleading a court"
        for fmt in ("carousel", "vertical"):
            with self.subTest(fmt):
                self.assertLessEqual(self.quote(words, "blocks Meta's Muse", fmt, "receipt")["marks"], 2)

    def test_a_lilac_number_cover_is_drawn_from_a_common_photograph_size(self):
        self.facts["subchannel"] = "under.the.hood"
        still = Image.new("RGB", (2400, 1600), "#2F6FD0")
        still.paste("#F4F6F8", (900, 500, 1500, 1100))
        still.save(self.base / "scene.png")
        _, record = self.build({"wide": "evidence", "vertical": "receipt"})
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        self.assertEqual(record["families"], {"wide": "number", "vertical": "figure"})

    def test_a_one_line_figure_leaves_no_hole_on_the_tall_cover(self):
        self.facts["image_led"]["figure"] = {"value": "21 Oct", "caption": "The tool opened as a preview for paid plans in the US", "source": "s1"}
        seen = self.regions()
        _, record = self.build({"wide": "evidence", "vertical": "receipt"}, ["vertical"])
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        rows = sorted((r["top"], r["bottom"]) for r in seen["vertical"] if r["role"] in ("text", "mark"))
        gaps = [low[0] - high[1] for high, low in zip(rows, rows[1:])]
        self.assertLessEqual(max(gaps), 130, rows)

    def look(self, fmt, family, script, layout=None):
        # Drawn as make_covers.bill_page draws it: the layout before is passed over where its words do not fit.
        page_file, options = self.base / "look.html", news_bill.wide_layouts(on_record(self.facts), family, self.base / "scene.png") if fmt in news_bill.WIDE else (layout,)
        with sync_playwright() as play:
            browser = play.chromium.launch()
            try:
                width, height = OUTPUTS[fmt][1]
                page = browser.new_page(viewport={"width": width, "height": height})
                for option in options:
                    page_file.write_text(news_bill.document(on_record(self.facts), self.base, fmt, family, self.base / "scene.png", None, option)[0], encoding="utf-8")
                    page.goto(page_file.as_uri())
                    try:
                        return page.evaluate("window.coverReady"), page.evaluate(script)
                    except Exception:
                        if option == options[-1]:
                            raise
            finally:
                browser.close()

    MONEY = (("$195,000", "billed for four hours of intensive care, then cut to $33,000 with Claude"),
             ("$60 million", "paid by the studio for the team, says the Journal"), ("9%", "fewer junior jobs in the most exposed roles"),
             (["60", "trillion"], "tokens in 30 days on one board"), ("$2", "per million input tokens at the start"))

    def test_nothing_on_a_number_cover_touches_the_brand_mark_or_the_figures_own_foot(self):
        for value, caption in self.MONEY:
            self.facts["image_led"]["figure"] = {"value": value, "caption": caption, "source": "s1"}
            for fmt, family in (("youtube", "number"), ("substack", "number"), ("vertical", "figure"), ("carousel", "figure")):
                regions, hung = self.look(fmt, family, """() => [...document.querySelectorAll('[data-under]')].map(box => {
                    // How far the figure's own ink reaches: a comma's tail and a dollar's foot hang under the line.
                    const line = [...box.querySelectorAll('.ln')].at(-1), c = document.createElement('canvas').getContext('2d'), s = getComputedStyle(line);
                    c.font = `${s.fontSize} Anton`; const m = c.measureText(line.textContent.toUpperCase()), r = line.getBoundingClientRect();
                    return r.bottom + m.actualBoundingBoxDescent; })""")
                with self.subTest(value=value, fmt=fmt):
                    words = [r for r in regions if r["role"] == "text"]
                    for mark in (r for r in regions if r["role"] == "mark"):
                        for r in words:
                            across = max(mark["left"] - r["right"], r["left"] - mark["right"])
                            down = max(mark["top"] - r["bottom"], r["top"] - mark["bottom"])
                            self.assertGreaterEqual(max(across, down), 40 if fmt == "youtube" else 24, (r, mark))
                    # What hangs under the figure ends above the box of the first words below it, whose own ink starts lower still.
                    for foot in hung:
                        below = [r["top"] for r in words if r["top"] > foot - 30 and r["bottom"] > foot + 10]
                        if below:
                            self.assertGreaterEqual(min(below) - foot, 0, foot)

    def test_the_brand_mark_stands_in_one_place_on_every_youtube_cover(self):
        # It once met a word of whatever stood above it, so covers side by side had it at x 485, 595, 660, 710 and 750.
        seen = set()
        for family in ("evidence", "number", "object"):
            for words in ("They faked it.", "Who gets paid?", "Build it or buy it?"):
                self.facts["image_led"]["wide_headline"] = {"youtube": words}
                regions, _ = self.look("youtube", family, "() => 0")
                seen |= {(round(r["left"]), round(r["right"])) for r in regions if r["role"] == "mark"}
        self.assertEqual(len(seen), 1, seen)
        # On the left margin, clear of the length badge at the right of the foot.
        self.assertEqual(min(left for left, _ in seen), 44)

    def test_a_short_quote_never_stands_as_one_small_line(self):
        for fmt in ("youtube",):
            with self.subTest(fmt=fmt):
                said = "The board was just used to do the ranking of the team."
                self.facts["image_led"].update(proof_quote=said, proof_sentence=said, proof_quote_wide=None, proof_mark="the ranking of the team.")
                _, sizes = self.look(fmt, "evidence", """() => { const q = document.querySelector('[data-field="quote"]');
                    const pane = getComputedStyle(q.parentElement);
                    return [q.children.length, parseFloat(getComputedStyle(q).fontSize), q.parentElement.clientHeight - parseFloat(pane.paddingTop) - parseFloat(pane.paddingBottom)]; }""")
                lines, size, _ = sizes
                self.assertTrue(lines > 1 or size >= 84, sizes)

    def test_a_money_figure_stands_as_a_number_over_its_unit_on_the_tall_cover(self):
        self.facts["image_led"]["figure"] = {"value": "$60 million", "caption": "paid by the studio for the team", "source": "s1"}
        _, lines = self.look("vertical", "figure", "() => [...document.querySelectorAll('.bill')].map(b => [...b.querySelectorAll('.ln')].map(e => e.textContent))")
        self.assertIn(["$60", "million"], lines)

    def test_a_company_mark_far_smaller_than_its_words_is_left_out_and_said(self):
        # A wide wordmark beside a tall figure is a scrap of lettering.
        (self.base / "wide.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 100"><path d="M0 0h600v100H0zM640 0h260v40H640z"/></svg>')
        self.facts["cover"]["rows"] = [{"name": "Longname", "logo": "wide.svg"}]
        self.facts["thumbs"]["headline"] = ["WHO GETS", "PAID?"]
        seen = self.regions()
        _, rows = self.cover(["WHO GETS", "PAID?"])
        self.assertEqual([r for r in seen["carousel"] if r["role"] == "logo"], [])
        self.assertRegex(" ".join(rows["carousel"].get("notes", [])), "the Longname logo is left out: beside these words it would stand under 40% of their height")

    def test_a_refused_caption_names_its_field_and_how_much_the_room_holds(self):
        self.facts["image_led"]["figure"] = {"value": "9%", "source": "s1",
                                             "caption": "fewer junior jobs in the roles that the newest models can already do most of the work in, by the company's own count of its data over "
                                                        "the last year, and fewer still among the people who were hired straight from a university course"}
        # A caption no page can hold gives way to the headline over the same picture (round ten); it used to hold the set.
        self.facts["image_led"]["figure"]["caption"] += ", and fewer again among the people who came to the work from another trade in the same year"
        _, record = self.build({"wide": "evidence"}, ["wide"])
        self.assertEqual((record["status"], record["issues"]), ("passed", []))
        passed = [said for row in record["files"] for said in (row.get("passed_over") or {}).values()]
        self.assertRegex(" ".join(passed), r"figure caption overflows at the smallest size .*[0-9]+ characters")
        # On the tall covers there is no such page, so there the set is still held, and the field and the room are named.
        _, record = self.build({"vertical": "receipt"}, ["vertical"])
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), r"figure caption overflows at the smallest size .*[0-9]+ characters")

    def test_an_object_stands_whole_and_large_beside_its_words(self):
        clear = Image.new("RGBA", (700, 900), (0, 0, 0, 0))
        ImageDraw.Draw(clear).ellipse((60, 60, 640, 840), fill=(190, 150, 40, 255))
        clear.save(self.base / "cup.png")
        self.facts["image_led"]["stills"]["wide"] = {"file": "cup.png", "made_for": "this test"}
        for previous, family in (({"wide": "evidence"}, "number"), ({"wide": "number"}, "object")):
            if family == "object":  # A page described and not quoted gives no evidence cover.
                self.facts["cover"]["proof"]["alt"] = "The board, described"
            out, record = self.build(previous, ("wide",))
            self.assertEqual((record["families"]["wide"], record["status"], record["issues"]), (family, "passed", []))
            for row in record["files"]:
                with self.subTest(family=family, fmt=row["format"]):
                    self.assertEqual(row["layout"], "photo" if row["format"] == "substack" else "side")
                    self.assertNotIn("still_position", row)
                    image = Image.open(out / row["file"]).convert("RGB")
                    gold = [(x, y) for x in range(0, image.width, 4) for y in range(0, image.height, 4)
                            if all(abs(a - b) <= 14 for a, b in zip(image.getpixel((x, y)), (190, 150, 40)))]
                    left, right = min(x for x, _ in gold), max(x for x, _ in gold)
                    top, foot = min(y for _, y in gold), max(y for _, y in gold)
                    # Whole: its own shape, nothing cut off. Large: four fifths of the cover's height or more.
                    self.assertAlmostEqual((right - left) / (foot - top), 580 / 780, delta=.03)
                    if row["format"] == "substack":   # inside the box every crop keeps, and as large as that lets it be
                        self.assertTrue(72 <= left and right <= 1728 and 162 <= top and foot <= 1038, (left, right, top, foot))
                        self.assertGreater(right - left, .3 * image.width)
                    else:
                        self.assertGreater(foot - top, .78 * image.height)

    def test_a_credit_on_two_lines_breaks_at_a_comma(self):
        # "HUGEL, We Rave / You, 27 September 2026" once parted the outlet's name.
        self.facts["image_led"]["proof_caption"] = "A. Reed, The Long Journal, 27 September 2026"
        self.facts["sources"]["s1"][0] = "A. Reed, The Long Journal, 27 September 2026: A worker built a board"
        self.facts["cover"]["proof"]["alt"] = "A. Reed, The Long Journal, 27 September 2026: A worker built a board so the team can compete to be the top user"
        _, rows = self.look("carousel", "receipt", """() => { const e = [...document.querySelectorAll('.bal')].find(one => /Journal/.test(one.textContent)), lines = [];
            const walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), range = document.createRange();
            while (walk.nextNode()) for (let i = 0; i < walk.currentNode.length; i++) { range.setStart(walk.currentNode, i); range.setEnd(walk.currentNode, i + 1);
                const box = range.getClientRects()[0]; if (!box || !box.width) continue;
                if (!lines.length || box.top > lines.at(-1).top + 8) lines.push({top: box.top, words: ''}); lines.at(-1).words += walk.currentNode.data[i]; }
            return lines.map(line => line.words.replace(/\\u00a0/g, ' ').trim()); }""", "side")
        self.assertEqual(rows, ["A. Reed, The Long Journal,", "27 September 2026"])

    def test_a_photograph_is_half_the_cover_or_more_under_one_line(self):
        self.facts["image_led"]["wide_headline"] = {"youtube": "They faked the use.", "substack": "They gamed the board."}
        self.facts["cover"]["proof"]["alt"] = "The board, described"
        out, record = self.build({"wide": "number"}, ("wide",))
        self.assertEqual((record["families"]["wide"], record["status"], record["issues"]), ("object", "passed", []))
        for row in record["files"]:
            image = Image.open(out / row["file"]).convert("RGB")
            if row["format"] == "substack":   # there it fills the second sheet
                self.assertEqual((row["layout"], image.getpixel((1700, 600))), ("photo", (221, 230, 236)))
                continue
            sky = sum(all(abs(a - b) <= 12 for a, b in zip(image.getpixel((20, y)), (221, 230, 236))) for y in range(image.height))
            self.assertEqual(row["layout"], "full")
            self.assertGreaterEqual(sky, .5 * image.height, row["format"])

    def test_every_logo_file_in_the_repository_prints_what_it_holds_or_is_refused(self):
        # Drawn in one ink a file keeps its outline alone. These hold letters or a glyph in a second colour inside it.
        blank = {"marvel.svg", "star-wars.svg", "google-calendar.svg", "grammys.svg", "grammys-cream.svg", "grok.svg",
                 "salesforce-logo.svg", "shopify-light.svg"}
        script = (ROOT / "scripts/covers/templates/news-bill/bill-fit.js").read_text(encoding="utf-8")
        rule = script[script.index("  const lostInside = "):script.index("  // Words that do not fit at their smallest size")]
        files = [f for folder in ("assets/logos", "docs/plans", "apps/renderer/src/story/logos") for f in sorted((ROOT / folder).rglob("*.svg"))
                 if "logos" in f.relative_to(ROOT).parts]
        self.assertGreater(len(files), 90)
        with sync_playwright() as play:
            browser = play.chromium.launch()
            page = browser.new_page()
            refused = set()
            for file in files:
                lost = page.evaluate("async url => {" + rule + """
                    const image = new Image(); image.src = url; await image.decode();
                    const shape = image.naturalWidth / image.naturalHeight, w = Math.round(shape >= 1 ? 600 : 600 * shape), h = Math.round(shape >= 1 ? 600 / shape : 600);
                    const canvas = Object.assign(document.createElement('canvas'), {width: w, height: h}), brush = canvas.getContext('2d');
                    brush.drawImage(image, 0, 0, w, h);
                    return lostInside(brush.getImageData(0, 0, w, h).data, w, h);
                }""", layout.data_uri(file) if hasattr(layout, "data_uri") else news_bill.data_uri(file))
                if lost > .004:
                    refused.add(file.name)
            browser.close()
        self.assertEqual(refused, blank)

    def test_a_cover_refuses_a_logo_that_would_print_blank(self):
        (self.base / "tile.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24"/>'
                                            '<path d="M30 30h40v12H30zM30 58h40v12H30z" fill="#fff"/></svg>')
        self.facts["cover"]["rows"] = [{"name": "Tile", "logo": "tile.svg"}]
        self.facts["thumbs"]["headline"] = ["TILE", "WENT BLANK"]
        _, record = self.build({"wide": "evidence", "vertical": "figure"}, ("vertical",))
        self.assertEqual(record["status"], "held")
        self.assertRegex(" ".join(record["issues"]), "Tile's logo file sets a second colour inside its own shape.*Use the company's one-colour file")

    def test_a_headline_too_long_for_a_bill_is_refused(self):
        self.facts["thumbs"]["headline"] = ["THEY FAKED THE USE OF EVERY ONE OF THEIR TOOLS FOR A WHOLE YEAR", "TWICE"]
        _, record = self.build({})
        self.assertEqual(record["status"], "held")
        self.assertRegex(record["issues"][0], "headline is too long for this cover")


if __name__ == "__main__":
    unittest.main()
