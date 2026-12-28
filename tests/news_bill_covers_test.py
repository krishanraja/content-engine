"""The News Bill covers (scripts/covers/news_bill.py, templates/news-bill): the look beside v5.

Ruling (Krish, 2026-12-25): "The rest you can upgrade". What these hold: the look is chosen only through
scripts/look.py and recorded on the receipt; v5 is what a maker draws when nobody asks; the templates carry none of
the things the look bans; every word on a cover is the piece's own, escaped, set as HTML text the checks can read;
evidence is set from the source's own words or not at all; no cover with a face is drawn in this look.
The drawn pixels are checked in tests/news_bill_covers_browser_test.py, which needs a browser."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from contextlib import nullcontext
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts/covers"), str(ROOT / "scripts/post-pack")]
import cover_facts
from cover_outputs import OUTPUTS, outputs, pack_entries
import layout
import make_covers
import news_bill

TEMPLATES = ROOT / "scripts/covers/templates/news-bill"
QUOTE = "A Meta employee created a dashboard so coworkers can compete <to be> No. 1"


class NewsBillCoversTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.facts = {"cover": {"headline": ["Article <&>", "second line"],
                                "proof": {"source": "s1", "tag": "Journal", "alt": "Fortune, 9 April 2026: " + QUOTE,
                                          "page": {"url": "https://thejournalpaper.net", "crop": [0, 0, 1, 1]}},
                                "rows": [{"name": "Acme & Co", "logo": "logo.svg"}]},
                      "thumbs": {"headline": ["Video & hook", "two"]}, "headline": "Piece", "our_numbers": ["two"], "date": "2026-11-10",
                      "subchannel": "mind.the.gap", "piece_id": "story",
                      "sources": {"s1": ["Fortune, 9 April 2026: Staff compete on a dashboard", "https://thejournalpaper.net/fortune"]},
                      "image_led": {"figure": {"value": ["27%", "less"], "caption": "Chart <2026>", "source": "s1", "sentence": "27% less Chart <2026>"},
                                    "proof_caption": "Fortune, 9 April 2026", "proof_mark": "compete <to be> No. 1",
                                    "proof_quote_wide": "coworkers can compete <to be> No. 1",
                                    "stills": {"existing": {"file": "scene.jpg", "made_for": "this test", "subject": [.3, .2, .4, .6]}}}}
        Image.new("RGB", (100, 60), "#776644").save(self.base / "scene.jpg")
        (self.base / "logo.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 2"><rect width="4" height="2"/></svg>')

    def documents(self):
        for system, families in cover_facts.FAMILIES.items():
            for family in families:
                if family == "portrait":
                    continue
                for fmt in (("youtube", "substack") if system == "wide" else ("vertical", "carousel")):
                    yield family, fmt, layout.document(self.facts, self.base, fmt, family, self.base / "scene.jpg",
                                                       None, "news-bill")[0]

    def test_the_templates_carry_none_of_what_the_look_bans(self):
        files = sorted(TEMPLATES.glob("*"))
        self.assertEqual({f.name for f in files if f.suffix == ".html"},
                         {f"{family}-{fmt}.html" for family in news_bill.FAMILIES
                          for fmt in (("youtube",) if family == "evidence" else ("youtube", "side-youtube")
                                      if family in cover_facts.FAMILIES["wide"] else ("vertical", "carousel"))}
                         | {"receipt-side-carousel.html", "bare-carousel.html", "headline-youtube.html", "headline-substack.html"}
                         | {"sheets-substack.html", "sheets-over-substack.html", "sheets-youtube.html", "sheets-vertical.html", "sheets-carousel.html"})   # bill_sheets.py
        css = (TEMPLATES / "bill.css").read_text(encoding="utf-8")
        # Two faces only, both local: Anton for the bill and Epunda Slab for every other line.
        self.assertEqual(re.findall(r'@font-face\{font-family:"([^"]+)"', css), ["Anton", "Epunda Slab"])
        self.assertEqual(css.count("text-transform"), 1)
        self.assertRegex(css, r"\.bill\{[^}]*text-transform:uppercase")
        for file in files:
            text = file.read_text(encoding="utf-8")
            with self.subTest(file=file.name):
                for banned in ("italic", "oblique", "mono", "rotate(", "skew", "box-shadow", "text-shadow", "blur(",
                               "backdrop-filter", "border-radius", "border-left", "radial-gradient", "grain",
                               "opacity", "\u2014", "http:", "https:"):
                    self.assertNotIn(banned, text)
                # Type is never tracked out. A tightened line (a negative value) is the slab's own setting. The one line
                # opened at all is a carousel headline held at its cap, by a hair (news_bill_carousel_browser_test.py).
                self.assertEqual(re.findall(r"letter-spacing:\s*(?![-0])[^;\"]+", text), [])
                if file.suffix == ".html":
                    self.assertNotIn("text-transform", text)
                    self.assertNotIn("<svg", text)
                    self.assertNotIn("<text", text)
        # The one gradient is the solid block behind the evidence: one flat colour, top to bottom.
        self.assertEqual(re.findall(r"[a-z-]*gradient\(([^)]*)\)", css), ["var(--block"])
        self.assertIn("linear-gradient(var(--block),var(--block))", css)

    def test_every_family_sets_the_pieces_own_words_as_escaped_html_text(self):
        seen = 0
        for family, fmt, doc in self.documents():
            seen += 1
            with self.subTest(family=family, fmt=fmt):
                body = doc[doc.index("<body>"):doc.index("<script>")]
                # Substack post covers carry no mark, the quote cover included (Krish, 3 Dec 2026). Every other format carries one.
                self.assertEqual(body.count('class="wm"'), 0 if fmt == "substack" else 1)
                self.assertNotIn("fonts.googleapis", doc)
                self.assertNotIn("<text", body)
                self.assertIn('class="ln"', body)
                self.assertEqual(len(re.findall(r"data-box", body)) >= 1, True)
                self.assertRegex(body, r'data-box[^>]*>\s*<div class="bill fit')
                if fmt == "substack":   # a page of two sheets, whatever the family: the headline, and no quote or figure
                    self.assertIn("Article &lt;&amp;&gt;", body)
                    self.assertNotIn("27%", body)
                    self.assertNotIn("Fortune", body)
                    continue
                if family in ("evidence", "receipt"):
                    self.assertIn("compete &lt;to be&gt; No.\u00a01", body)
                    self.assertEqual("A Meta employee" in body, fmt in ("vertical", "carousel"))
                    self.assertIn("Fortune, 9 April 2026", body)
                    self.assertNotIn("<img", body.replace('<img class="ph', ""))
                if family in ("number", "figure"):
                    self.assertIn("Chart &lt;2026&gt;", body)
                    self.assertIn("27%", body)
                if family in ("object", "evidence"):
                    self.assertIn("Video &amp; hook", body)
                if family == "receipt" or (family == "figure" and fmt == "carousel"):
                    self.assertIn('<span class="ln">Video &amp; hook</span><span class="ln">two</span>', body)
                if family == "figure" and fmt == "vertical":
                    self.assertIn('aria-label="Acme &amp; Co"', body)
                self.assertNotIn("<&>", body)
        self.assertEqual(seen, 10)

    def test_nothing_sits_under_youtubes_length_badge(self):
        under = {"role": "text", "left": 900, "right": 1200, "top": 640, "bottom": 700}
        self.assertEqual(len(make_covers.safe_area("youtube", [under], crop_holds=True)), 1)
        self.assertEqual(make_covers.safe_area("youtube", [under]), [])  # v5 is as it was
        self.assertEqual(make_covers.safe_area("youtube", [{**under, "right": 1060}], crop_holds=True), [])

    def test_the_carousel_cover_never_opens_where_its_slides_do(self):
        self.assertFalse(news_bill.photo_first({}))
        self.assertFalse(news_bill.photo_first({"library": {"order": ["carousel-nb-chart"]}}))
        self.assertTrue(news_bill.photo_first({"library": {"order": ["carousel-nb-news-item"]}}))

    def test_the_mark_is_the_locked_one_line_mark_and_stands_on_ink(self):
        locked = (ROOT / "assets/brand/makeyourmindup/v5/oneline.svg").read_text(encoding="utf-8")
        self.assertEqual(news_bill.wordmark().replace('class="wm" ', ""), locked)
        for page in sorted((ROOT / "scripts/covers/templates/news-bill").glob("*.html")):
            text = page.read_text(encoding="utf-8")
            if "$wordmark" in text:
                self.assertIn("onink", text, f"{page.name}: the mark needs its ink band")

    def test_evidence_is_the_sources_own_words_or_nothing(self):
        self.assertEqual(cover_facts.source_quote(self.facts), QUOTE)
        described = json.loads(json.dumps(self.facts))
        described["cover"]["proof"]["alt"] = "Anthropic's model status table: three models active"
        self.assertIsNone(cover_facts.source_quote(described))
        described["image_led"]["proof_quote"] = " The table lists three active models "
        self.assertEqual(cover_facts.source_quote(described), "The table lists three active models")
        doc = layout.document(self.facts, self.base, "youtube", "evidence", None, None, "news-bill")[0]
        self.assertIn('<span class="mk">compete &lt;to be&gt; No.\u00a01</span>', doc)
        self.facts["image_led"]["proof_mark"] = "words the source never wrote"
        with self.assertRaisesRegex(ValueError, "proof_mark"):
            layout.document(self.facts, self.base, "youtube", "evidence", None, None, "news-bill")

    def test_the_highlight_is_a_named_part_of_the_quote_and_covers_its_full_stop(self):
        with self.assertRaisesRegex(ValueError, "Name the clause to highlight"):
            news_bill.marked("They gamed it.", None)
        with self.assertRaisesRegex(ValueError, "covers 93% of the quote and the most is 60%"):
            news_bill.marked("They gamed it.", "They gamed it")
        self.assertEqual(news_bill.marked("The AI was used to do the vocal.", "the vocal"),
                         'The AI was used to do <span class="mk">the vocal.</span>')

    def test_a_wide_cover_takes_a_short_run_of_the_same_quote(self):
        long = json.loads(json.dumps(self.facts))
        del long["image_led"]["proof_quote_wide"]
        with self.assertRaisesRegex(ValueError, "74 characters and a wide cover takes 70"):
            news_bill.cover_quote(long, "youtube")
        self.assertEqual(news_bill.cover_quote(long, "vertical"), QUOTE)
        long["image_led"]["proof_quote_wide"] = "coworkers compete"
        with self.assertRaisesRegex(ValueError, "one unbroken run"):
            news_bill.cover_quote(long, "youtube")

    def test_a_photograph_says_whose_it_is(self):
        stills = self.facts["image_led"]["stills"]
        self.facts["image_led"]["previous_published"] = {"families": {"wide": "evidence", "vertical": "receipt"}}
        for entry, said in (("scene.jpg", "No licence is on record for the photograph scene.jpg"),
                            ({"file": "scene.jpg", "artist": "A. Person", "license": "CC BY-SA 4.0", "subject": [.3, .2, .4, .6],
                              "file_page": "https://thejournalpaper.net/photograph"}, "must be shared under the same licence")):
            stills["existing"] = entry
            record, seen = self.render(self.base / "refused", "news-bill")
            self.assertEqual((record["status"], seen), ("held", []))
            self.assertRegex(" ".join(record["issues"]), said)
        stills["existing"] = {"file": "scene.jpg", "artist": "A. Person", "license": "CC BY 4.0", "file_page": "https://thejournalpaper.net/photograph", "subject": [.3, .2, .4, .6]}
        record, _ = self.render(self.base / "credited", "news-bill")
        self.assertEqual([c for c in record["credits"] if c["line"] == "Photo: A. Person, CC BY 4.0"][0]["file_page"], "https://thejournalpaper.net/photograph")
        # Whoever makes a v5 cover is asked for nothing new.
        stills["existing"] = "scene.jpg"
        Image.new("RGB", (100, 40), "#FFFFFF").save(self.base / "proof.png")
        self.facts["image_led"].update(proof_capture="proof.png", proof_photo_free=True)
        self.assertEqual(self.render(self.base / "v5-plain")[0]["status"], "passed")

    def test_only_a_known_free_licence_or_one_paid_for_passes(self):
        def credit(licence, **more):
            return cover_facts.still_credit("a.jpg", {"artist": "A. Person", "license": licence, "file_page": "https://thejournalpaper.net/photograph", **more})
        for licence in ("Public domain", "CC0", "CC0 1.0", "CC BY 4.0", "CC BY 2.0"):
            self.assertEqual(credit(licence)["license"], licence)
        for licence, said in (("unknown", "is not one this look knows"), ("All rights reserved, Getty Images", "keeps all its rights"),
                              ("editorial use only", "editorial use only"), ("CC BY-NC 4.0", "allows no commercial use"),
                              ("CC BY-ND 4.0", "allows no changed copies"), ("CC BY-NC-ND 4.0", "allows no commercial use"),
                              ("CC BY", "names no version"), ("found on a blog", "is not one this look knows"),
                              ("CC BY 4.0, all rights reserved", "keeps all its rights"),
                              # A licence's own name with anything beside it is a licence nobody has.
                              ("CC0 (published 2024, claim disputed)", "other words beside the licence's own name"), ("CC0 1.0, see the talk page", "other words beside"),
                              ("Public domain since 1931", "other words beside"), ("Public domain?", "other words beside"), ("CC BY 4.0 pending", "other words beside")):
            with self.subTest(licence=licence), self.assertRaisesRegex(ValueError, said):
                credit(licence)
        paid = {"from": "A Picture Agency", "reference": "INV-1", "date": "2026-11-13"}
        self.assertEqual(credit("Royalty free", paid_licence=paid)["paid_licence"], paid)
        for missing in paid:
            with self.assertRaisesRegex(ValueError, "The paid licence for the photograph a.jpg is not on record"):
                credit("Royalty free", paid_licence={k: v for k, v in paid.items() if k != missing})
        with self.assertRaisesRegex(ValueError, "editorial use only"):
            credit("editorial use only", paid_licence=paid)
        with self.assertRaisesRegex(ValueError, "nothing here reads"):
            credit("CC0", note="the licence is disputed")
        for nobody in ("Unknown", "Anonymous", "unknown artist"):
            with self.assertRaisesRegex(ValueError, "credits nobody"):
                credit("CC BY 4.0", artist=nobody)
        # Made for the piece never switches off a licence named beside it.
        with self.assertRaisesRegex(ValueError, "keeps all its rights"):
            credit("All rights reserved", made_for="Drawn for this piece by Codex")
        self.assertEqual(cover_facts.still_credit("a.jpg", {"made_for": "Drawn for this piece by Codex"})["line"], "Made for this piece: Drawn for this piece by Codex")

    def test_the_colour_a_photograph_can_give_a_page_is_its_own_coloured_pixels(self):
        for size in ((1200, 800), (4800, 3200), (600, 400)):
            still = Image.new("RGB", size, "#777777")
            still.paste("#C03020", (0, 0, size[0] // 2, size[1]))
            still.save(self.base / "still.jpg", quality=95)
            self.assertAlmostEqual(cover_facts.coloured(self.base / "still.jpg") / (size[0] * size[1]), .5, delta=.02)

    def test_a_shortened_quote_says_so_and_the_receipt_keeps_the_whole_line(self):
        self.assertEqual(news_bill.sentence_of(self.facts, "youtube")["cut"], [True, False])
        self.assertTrue(news_bill.quoted(self.facts, "youtube").startswith("\u201c\u2026coworkers"))
        self.assertTrue(news_bill.quoted(self.facts, "youtube").endswith("</span>\u201d"))
        self.assertNotIn("\u2026", news_bill.quoted(self.facts, "vertical"))
        self.facts["image_led"]["proof_quote_wide"] = "created a dashboard so coworkers can compete <to be> No."
        self.facts["image_led"]["proof_mark"] = "created a dashboard"
        self.assertEqual(news_bill.sentence_of(self.facts, "substack")["cut"], [True, True])
        said = news_bill.quote_record(self.facts, "substack")
        self.assertEqual((said["sentence"], said["shortened"], said["left_out"]), (QUOTE, True, ["A Meta employee", "1"]))
        self.assertRegex(said["set"], "^\u201c\u2026created .*\u2026\u201d$")
        self.assertIn('Left out: before it, "A Meta employee" and after it, "1"', news_bill.notes(self.facts, "substack", "evidence")[1][0])
        # A whole quote gets the routine line and no other, and one card. An amount in the headline is asked about.
        self.assertEqual(news_bill.notes(self.facts, "vertical", "receipt")[1], ["vertical: the headline states two, which the piece gives as our own number. Check that no source should stand behind it"])
        self.facts["thumbs"]["headline"] = ["Video & hook", "again"]
        routine, doubts, cards = news_bill.notes(self.facts, "vertical", "receipt")
        self.assertEqual((len(routine), doubts, [(one["kind"], one["recorded"], one["link"], one["date"]) for one in cards]),
                         (1, [], [("quote", QUOTE, "https://thejournalpaper.net/fortune", "2026-04-09")]))

    def test_an_outlet_or_a_date_that_is_not_the_sources_own_is_refused_and_the_words_are_put_to_a_person(self):
        said = "Fortune, 9 April 2026: Staff compete on a dashboard"
        for line in ("Fortune, 9 April 2026", "Fortune, April 2026", "Fortune (9 April 2026)"):
            self.assertIsNone(cover_facts.source_mismatch(line, [said, "https://thejournalpaper.net"]), line)
        for line, why in (("The Times, 9 April 2026", "Times"), ("Fortune, 8 April 2026", "the date in"), ("Fortune, 9 April 2025", "the date in"),
                          ("Fortune", "leaves out the date"), ("9 April 2026", "names no publisher")):
            self.assertRegex(cover_facts.source_mismatch(line, [said, "https://thejournalpaper.net"]) or "", why, line)
        self.assertIsNone(cover_facts.source_mismatch("Amazon memo, via CNBC, 27 October 2026",
                                                      ["CNBC, 27 October 2026: Amazon memo tells staff to stop", ""]))
        note = news_bill.notes(self.facts, "vertical", "receipt")[0][0]
        for part in ("compare these words with the source", QUOTE, "Fortune, 9 April 2026", "https://thejournalpaper.net/fortune"):
            self.assertIn(part, note)
        record, _ = self.render(self.base / "right", "news-bill")
        self.assertEqual(record["status"], "passed")
        quote = next(row["quote"] for row in record["files"] if row["format"] == "vertical")
        self.assertEqual((quote["outlet"], quote["source_entry"], quote["address"]), ("Fortune, 9 April 2026", said, "https://thejournalpaper.net/fortune"))
        self.assertTrue(any(QUOTE in line and "https://thejournalpaper.net/fortune" in line for line in record["compare"]))
        self.facts["image_led"].update(proof_caption="The Times, 9 April 2026", proof_quote=QUOTE)
        record, _ = self.render(self.base / "wrong", "news-bill")
        self.assertEqual(record["status"], "held")
        self.assertIn("image_led.proof_caption", record["issues"][0])

    def test_the_mark_beside_words_is_the_company_those_words_name(self):
        rows = [{"name": "Google", "logo": "logo.svg"}, {"name": "Disney", "logo": "logo.svg"}]
        self.facts["cover"]["rows"] = rows
        self.facts["sources"]["s1"] = {"title": self.facts["sources"]["s1"][0], "url": self.facts["sources"]["s1"][1], "facts": ["Google, Disney and OpenAI are three companies."]}

        def beside(headline, **art):
            self.facts["thumbs"]["headline"] = headline
            self.facts["image_led"] = {**self.facts["image_led"], "logo_names": art.get("names")}
            if art.get("names") is None:
                self.facts["image_led"].pop("logo_names")
            doc = layout.document(self.facts, self.base, "carousel", "receipt", self.base / "scene.jpg", None, "news-bill")[0]
            return set(re.findall(r'class="logo" role="img" aria-label="([^"]+)"', doc))
        self.assertEqual(beside(["SO DISNEY TOOK", "THE TEAM"]), {"Disney"})
        self.assertEqual(beside(["WHO GETS", "PAID?"]), set())            # two companies, and the words name neither
        self.assertEqual(beside(["GOOGLE VS", "DISNEY"]), set())          # the words name both: one mark would mislead
        self.assertEqual(beside(["GOOGLE VS", "OPENAI"]), set())          # so they do when only one of the two is in the piece's list
        # The maker's own choice stands beside words that name nobody, while nothing else on the page names somebody else.
        with self.assertRaisesRegex(ValueError, "the mark is Google's and the words beside it name Meta"):
            beside(["WHO GETS", "PAID?"], names=["Google"])
        self.facts["cover"]["proof"]["alt"] = self.facts["cover"]["proof"]["alt"].replace("A Meta employee", "An employee")
        self.assertEqual(beside(["WHO GETS", "PAID?"], names=["Google"]), {"Google"})
        self.facts["cover"]["rows"] = rows[:1]
        self.assertEqual(beside(["WHO GETS", "PAID?"]), {"Google"})       # the story's only company

    def test_a_held_cover_says_the_number_the_limit_and_the_cure(self):
        busy = {"busy": .4351}
        self.assertEqual(news_bill.held(self.facts, "carousel", "receipt", "busy", busy),
                         "carousel: 160 px busy, busy .435 and the limit is under .42. What to change: use a calmer photograph, or another "
                         "crop of it (image_led.positions.carousel), or quote a shorter run of the source.")
        self.assertIn("set a shorter image_led.wide_headline.substack", news_bill.held(self.facts, "substack", "evidence", "busy", busy))
        self.assertIn("use a photograph with strong colour in it", news_bill.held(self.facts, "tall", "figure", "colour", {"colour": .04}))
        self.assertRegex(news_bill.refusal(self.facts, "vertical", "receipt", "Page.evaluate: Error: The headline is too long for this cover: x"),
                         "^vertical: The headline is too long.*thumbs.headline")

    def test_a_tall_cover_with_nothing_to_draw_says_what_to_add(self):
        self.facts["cover"]["proof"]["alt"] = "A description of the page"
        del self.facts["image_led"]["figure"]
        with self.assertRaisesRegex(ValueError, "The tall covers need a figure or the source's own words"):
            cover_facts.pick(self.facts, self.base, "vertical", {}, "news-bill")

    def test_a_pale_series_needs_a_coloured_photograph_for_its_number_cover(self):
        self.facts["subchannel"] = "under.the.hood"
        self.facts["image_led"]["previous_published"] = {"families": {"wide": "evidence", "vertical": "receipt"}}
        Image.new("RGB", (100, 60), "#777777").save(self.base / "scene.jpg")
        record, seen = self.render(self.base / "grey", "news-bill")
        # The set is held and none of its number covers is drawn; its wide covers, whose words bring the colour, still are, to look at.
        self.assertEqual((record["status"], {row[0] for row in seen} - {"youtube", "substack"}), ("held", set()))
        self.assertRegex(" ".join(record["issues"]), "This series needs a coloured photograph for a number cover")
        Image.new("RGB", (1000, 600), "#C03020").save(self.base / "scene.jpg")
        record, _ = self.render(self.base / "red", "news-bill")
        self.assertEqual(record["issues"], [])
        # A piece without a picture sets the source's words, whose block brings the colour, and the other two series bring their own.
        del self.facts["image_led"]["stills"], self.facts["image_led"]["previous_published"]
        self.assertEqual(self.render(self.base / "words", "news-bill")[0]["families"], {"wide": "evidence", "vertical": "receipt"})
        self.assertEqual([news_bill.pale({"subchannel": s}) for s in ("mind.the.gap", "under.the.hood", "follow.the.money")], [False, True, False])

    def test_fixed_breaks_are_the_headlines_own_words(self):
        self.facts["image_led"]["breaks"] = {"youtube": ["Video", "& hook two"]}
        self.assertEqual(news_bill.headline_rows(self.facts, "youtube", "object"), (["Video", "& hook two"], True))
        self.facts["image_led"]["breaks"] = {"youtube": ["Video", "and hook two"]}
        with self.assertRaisesRegex(ValueError, "breaks.youtube must be the headline's own words"):
            news_bill.headline_rows(self.facts, "youtube", "object")

    def test_a_logo_kept_once_is_found_where_same_as_points(self):
        (self.base / "logos").mkdir()
        (self.base / "logos/SAME-AS.txt").write_text("suno.svg: assets/brand/makeyourmindup/v5/oneline.svg\nout.svg: ../../etc/passwd\n")
        self.assertEqual(cover_facts.logo_path(self.base, "logos/suno.svg"), ROOT / "assets/brand/makeyourmindup/v5/oneline.svg")
        self.assertIsNone(cover_facts.logo_path(self.base, "logos/out.svg"))
        self.assertIsNone(cover_facts.logo_path(self.base, "logos/other.svg"))

    def test_family_choice_in_this_look(self):
        person = {"own_story": True, "company_accusation": False, "name": "Jane", "artist": "Photographer",
                  "license": "CC BY-SA 4.0", "file_page": "https://commons.wikimedia.org/wiki/File:Jane.jpg",
                  "image": "scene.jpg"}
        self.facts["image_led"]["person"] = person
        # v5 leads with the person; this look draws no cover with a face, so it never picks one.
        self.assertEqual(cover_facts.pick(self.facts, self.base, "wide", {}), "portrait")
        # The piece has a picture, so its wide covers show it; without one they are the source's words.
        self.assertEqual(cover_facts.pick(self.facts, self.base, "wide", {}, "news-bill"), "number")
        self.assertEqual(cover_facts.pick(self.facts, self.base, "wide", {"wide": "number"}, "news-bill"), "object")
        bare = {**self.facts, "image_led": {k: v for k, v in self.facts["image_led"].items() if k != "stills"}}
        self.assertEqual(cover_facts.pick(bare, self.base, "wide", {}, "news-bill"), "evidence")
        self.assertEqual(cover_facts.pick(self.facts, self.base, "vertical", {}, "news-bill"), "receipt")
        with self.assertRaisesRegex(ValueError, "no portrait cover"):
            layout.document(self.facts, self.base, "youtube", "portrait", self.base / "scene.jpg", None, "news-bill")
        # A page described, not quoted, gives no evidence cover here; v5 still has its screenshot.
        self.facts["cover"]["proof"]["alt"] = "A description of the page"
        self.facts["image_led"]["person"] = None
        self.assertEqual(cover_facts.pick(self.facts, self.base, "wide", {}), "evidence")
        self.assertEqual(cover_facts.pick(self.facts, self.base, "wide", {}, "news-bill"), "number")
        self.assertEqual(cover_facts.pick(self.facts, self.base, "vertical", {}, "news-bill"), "figure")
        with self.assertRaisesRegex(ValueError, "No cover templates"):
            layout.document(self.facts, self.base, "youtube", "number", self.base / "scene.jpg", None, "someday")

    def render(self, out, look=None, picture=None):
        (self.base / "cover-facts.json").write_text(json.dumps(self.facts))
        seen = []

        def shot(browser, html, fmt, dest, crop_holds=None):
            seen.append((fmt, crop_holds, html.read_text(encoding="utf-8")))
            im = Image.new("RGB", outputs("news-bill" if crop_holds else None)[fmt][1], "black")
            w, h = im.size
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, w // 3, h), fill="red")
            d.rectangle((w // 3, 0, 2 * w // 3, h), fill="white")
            im.save(dest)
            wide = {"cap_height_px": 9, "local_contrast": 8} if fmt in ("youtube", "substack") else None
            fitted = {"words": "The fitted title", "px": 121} if fmt == "carousel" else wide
            if crop_holds:
                fitted = {**(fitted or {}), "drawn": {"lines": ["The fitted", "title"], "logos": [], **({"picture": picture} if picture else {})}}
            return [], fitted, [{"role": "text", "left": 200, "top": 400, "right": 600, "bottom": 500}]

        with patch.object(make_covers, "browser_session", return_value=nullcontext(object())), \
                patch.object(make_covers, "screenshot", side_effect=shot):
            return make_covers.build(self.base, out, ["wide", "vertical"], look=look), seen

    def test_every_missing_or_malformed_field_is_named_at_once_in_plain_words(self):
        good = json.loads(json.dumps(self.facts))

        def held(change):
            self.facts = json.loads(json.dumps(good))
            change(self.facts)
            record, _ = self.render(self.base / "held", "news-bill")
            self.assertEqual(record["status"], "held")
            said = " | ".join(record["issues"])
            self.assertNotRegex(said, r"object is not|NoneType|KeyError|Invalid isoformat|has no attribute|^'\w+'$")
            return said
        self.assertRegex(held(lambda f: f.pop("date")), "date is missing: give the day the piece is published")
        self.assertRegex(held(lambda f: f.update(date="13 November 2026")), 'date is "13 November 2026", which is not a day written year first')
        self.assertRegex(held(lambda f: f.update(date=None)), "date is missing")
        self.assertRegex(held(lambda f: f.update(thumbs=None)), "thumbs is missing")
        self.assertRegex(held(lambda f: f.update(cover=None)), "cover is missing")
        self.assertRegex(held(lambda f: f.update(sources="Fortune")), "sources is missing")
        self.assertRegex(held(lambda f: f["sources"].update(s1="Fortune")), "sources.s1 needs its outlet, date and title, and its address")
        self.assertRegex(held(lambda f: f.update(image_led=None)), "image_led is missing")
        self.assertRegex(held(lambda f: f["image_led"].update(figure="60")), "image_led.figure is an object")
        self.assertRegex(held(lambda f: f["image_led"]["figure"].update(value=60)), "image_led.figure.value is 60, and it is printed as words")
        self.assertRegex(held(lambda f: f["image_led"].update(stills=["scene.jpg"])), "image_led.stills is an object")

        # A piece with five faults hears of all five in one run.
        def five(f):
            f.update(date=None, thumbs={"headline": []}, subchannel="somewhere")
            f["image_led"]["figure"] = {"value": ["27%"], "source": "s9"}
            f["image_led"]["stills"]["existing"] = {"file": "scene.jpg", "artist": "Ada Reed"}
        said = held(five)
        for words in ("date is missing", "thumbs.headline is missing", "subchannel is 'somewhere'", "image_led.figure.caption is missing", "image_led.figure.source names no source"):
            self.assertIn(words, said)

    def test_a_wrong_date_or_outlet_is_named_even_when_no_quote_is_recorded(self):
        for line, wrong in (("Fortune, 10 April 2026", 'the date in "Fortune, 10 April 2026"'), ("The Guardian, 9 April 2026", '"The Guardian, 9 April 2026" does not name the publisher')):
            self.facts["cover"]["proof"]["alt"] = "A page"
            self.facts["image_led"].update(proof_caption=line)
            for key in ("proof_quote", "proof_mark", "proof_quote_wide"):
                self.facts["image_led"].pop(key, None)
            self.facts["sources"]["s1"][0] = "Fortune, 9 April 2026"
            record, _ = self.render(self.base / "held", "news-bill")
            self.assertIn(wrong, " ".join(record["issues"]))

    def test_the_maker_draws_v5_unless_asked_and_a_redraw_keeps_its_look(self):
        Image.new("RGB", (100, 40), "#FFFFFF").save(self.base / "proof.png")
        self.facts["image_led"].update(proof_capture="proof.png", proof_photo_free=True)
        record, seen = self.render(self.base / "v5")
        self.assertEqual(record["status"], "passed")
        # With the look off the receipt is the one main writes: these keys, and nothing about a look.
        self.assertEqual(set(record), {"piece_id", "date", "facts", "facts_sha256", "previous_published", "renderer", "families",
                                       "inputs", "credits", "still_briefs", "files", "issues", "status"})
        self.assertEqual({key for row in record["files"] for key in row},
                         {"format", "file", "dimensions", "sha256", "logos", "gate_160", "headline",
                          "safe_area", "regions"} | ({"crop_3x2"} if any("crop_3x2" in row for row in record["files"]) else set()))
        self.assertTrue(all("Epunda" not in html and crop is None for _, crop, html in seen))
        self.assertIn("file", record["inputs"]["proof"])

        record, seen = self.render(self.base / "bill", "news-bill")
        self.assertEqual((record["status"], record["look"], record["issues"]), ("passed", "news-bill", []))
        self.assertEqual(record["renderer"], "scripts/covers/make_covers.py")
        self.assertEqual(record["families"], {"wide": "number", "vertical": "receipt"})
        # The source's words are the evidence, so no page was captured; the quote is on the receipt.
        self.assertEqual(record["inputs"]["proof"]["quote"], QUOTE)
        self.assertNotIn("file", record["inputs"]["proof"])
        # This look holds its words inside Substack's 3:2 crop; v5 only measures it.
        self.assertEqual({fmt: crop for fmt, crop, _ in seen}, dict.fromkeys(OUTPUTS.keys() - {"tall"}, True))
        self.assertTrue(all('font-family:"Epunda Slab"' in html for _, _, html in seen))
        # The receipt is still the one post-pack reads, under the same names.
        self.assertEqual(len(pack_entries(self.base / "bill/covers.json", "story")), 6)

        # Drawn again with no look named, each set keeps the look it was made in.
        self.assertEqual(self.render(self.base / "bill")[0]["look"], "news-bill")
        self.assertNotIn("look", self.render(self.base / "v5")[0])
        self.assertNotIn("look", self.render(self.base / "v5", "legacy")[0])
        # A maker can see, and override, the breaks and the photograph's position.
        self.facts["image_led"]["previous_published"] = {"families": {"wide": "evidence", "vertical": "receipt"}}
        self.facts["image_led"]["positions"] = {"youtube": [40, 20]}
        cropped = {"file": "scene.jpg", "how": "crop", "scale": .5}
        record, _ = self.render(self.base / "number", "news-bill", cropped)
        rows = {row["format"]: row for row in record["files"]}
        self.assertEqual(rows["youtube"]["still_position"], {"at": [40, 20], "from": "image_led.positions.youtube"})
        self.assertEqual(rows["youtube"]["lines"], ["The fitted", "title"])
        # A place nobody asked for is not recorded: the subject box decides, and the receipt says how the picture was used.
        self.assertNotIn("still_position", rows["substack"])
        self.assertEqual(rows["substack"]["picture"], cropped)
        # What is compared on every cover is apart from what is in doubt about this one.
        self.assertRegex(record["compare"][0], "compare this figure with the source: \"27% less Chart <2026>\", which the piece records as \"27% less Chart <2026>\", from https://thejournalpaper.net/fortune")
        counted = [line for line in record["warnings"] if "the headline states two" in line]
        self.assertEqual(len(counted), 3, record["warnings"])   # the headline's own number is asked about too
        warned = [line for line in record["warnings"] if line not in counted]
        self.assertEqual(len(warned), 1, warned)
        self.assertRegex(warned[0], "recorded as made for the piece")
        held, _ = self.render(self.base / "other", "someday")
        self.assertEqual(held["status"], "held")
        self.assertRegex(held["issues"][0], "Unknown look")

    def test_a_photograph_runs_the_full_width_and_an_object_stands_whole_beside_the_words(self):
        base = self.base / "layouts"
        base.mkdir()
        Image.new("RGB", (400, 300), "white").save(base / "photo.jpg")
        for name, size in (("tall.png", (300, 400)), ("long.png", (400, 200))):
            clear = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
            clear.paste(Image.new("RGBA", size, (200, 150, 0, 255)), (40, 30))
            clear.save(base / name)
        # A picture with a see-through hole in it, or a rounded corner, is still a photograph.
        framed = Image.new("RGBA", (400, 300), (9, 9, 9, 255))
        framed.putpixel((0, 0), (0, 0, 0, 0))
        framed.save(base / "framed.png")
        self.assertIsNone(news_bill.cut_out(base / "photo.jpg"))
        self.assertIsNone(news_bill.cut_out(base / "framed.png"))
        self.assertEqual(news_bill.cut_out(base / "tall.png"), (40, 30, 340, 430))
        for family in ("object", "number"):
            layouts = lambda name: news_bill.wide_layouts(self.facts, family, base / name)
            # The headline alone comes last: it is drawn only when no page with the picture passes.
            last = ("headline",) if family == "object" else ()
            self.assertEqual(layouts("photo.jpg"), ("full", "side", *last))
            self.assertEqual(layouts("tall.png"), ("side", "full", *last))
            self.assertEqual(layouts("long.png"), ("full", "side", *last))
        named = {**self.facts, "image_led": {**self.facts["image_led"], "wide_layout": "side"}}
        self.assertEqual(news_bill.wide_layouts(named, "object", base / "photo.jpg"), ("side",))
        named["image_led"]["wide_layout"] = "collage"
        with self.assertRaisesRegex(ValueError, "wide_layout is 'collage' and the object cover has full and side and headline"):
            news_bill.wide_layouts(named, "object", base / "photo.jpg")

    def test_a_wide_cover_is_one_of_three_pages_picked_by_what_fills_it(self):
        # Until round ten the quote page came in two layouts that took turns by date, and the one with the quote beside the words
        # left blank cream wherever its lines were short. The page is now the picture's wherever there is one, whatever the day is.
        self.assertFalse(hasattr(news_bill, "quote_turn"))
        self.assertEqual(news_bill.LAYOUTS["evidence"], news_bill.wide_layouts(self.facts, "evidence"))
        self.assertNotIn("side", news_bill.LAYOUTS["evidence"])
        for day in ("2026-11-02", "2026-11-04", "2026-11-06"):
            self.facts["date"] = day
            self.assertNotEqual(cover_facts.pick(self.facts, self.base, "wide", {}, "news-bill"), "evidence")
        del self.facts["image_led"]["stills"]
        self.assertEqual(cover_facts.pick(self.facts, self.base, "wide", {}, "news-bill"), "evidence")
        # Without a picture the headline stands alone, and never on a page with an empty place for one.
        self.assertEqual(news_bill.wide_layouts(self.facts, "object"), ("headline",))

    def test_a_full_colour_logo_with_a_one_colour_file_on_record_is_refused_by_name(self):
        logos = ROOT / "assets/logos"
        with self.assertRaisesRegex(ValueError, "Salesforce's full-colour logo, and this look draws a mark in one ink. Use Salesforce's one-colour file: assets/logos/salesforce-symbol.svg"):
            news_bill.one_ink(logos / "salesforce-logo.svg")
        for name in ("salesforce-symbol.svg", "meta-logo.svg", "google-symbol.svg"):
            self.assertEqual(news_bill.one_ink(logos / name), logos / name)

    def test_a_sentence_on_record_that_opens_mid_sentence_opens_with_dots(self):
        whole = lambda text, cut=(False, False): {"whole": text, "cut": list(cut)}
        self.assertEqual(news_bill.cuts(whole("on the Xinjiang question DeepSeek wrote an answer")), (True, False))
        self.assertEqual(news_bill.cuts(whole("DeepSeek wrote an answer")), (False, False))
        self.assertEqual(news_bill.cuts(whole("DeepSeek wrote an answer", (False, True))), (False, True))


if __name__ == "__main__":
    unittest.main()
