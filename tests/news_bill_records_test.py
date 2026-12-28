"""What a record may be trusted for, and what a line of ours may say on the strength of it (scripts/covers/bill_records.py).

Two samples were false in December 2026 and passed every check, because their records were written out from memory: a line of our own
test with its subject cut off, and a figure on a page that does not give it."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("tests", "scripts", "scripts/covers")]
import bill_records as records  # noqa: E402
import bill_picture  # noqa: E402
import bill_truth  # noqa: E402
import cover_facts  # noqa: E402


class HowTheWordsWereGot(unittest.TestCase):
    def test_only_words_copied_by_a_named_reader_on_a_day_are_free_of_doubt(self):
        copied = {"got": {"how": "copied", "by": "Ada Reed", "on": "2026-12-28"}}
        self.assertEqual(records.got_line(copied), ("Copied from the page by Ada Reed, 28 December 2026", True))
        self.assertEqual(records.got_line({"got": {**copied["got"], "how": "typed"}}), ("Typed by Ada Reed, 28 December 2026", False))
        for entry in (["The Journal, 9 April 2026", "https://thejournalpaper.net"], {}):
            self.assertEqual(records.got_line(entry), ("Nobody recorded how these words were got", False))

    def test_a_record_that_names_no_reader_or_no_day_is_refused(self):
        self.assertIsNone(records.got_problem({"got": {"how": "copied", "by": "Ada Reed", "on": "2026-12-28"}}))
        for change in ({"by": ""}, {"by": "me"}, {"how": "remembered"}, {"on": "yesterday"}, {"on": None}):
            with self.subTest(change):
                self.assertTrue(records.got_problem({"got": {"how": "copied", "by": "Ada Reed", "on": "2026-12-28", **change}}))


class OurOwnTest(unittest.TestCase):
    LINE = "DeepSeek, asked about Xinjiang cotton: the evidence is propaganda."

    def test_a_fragment_that_drops_who_the_line_is_about_is_refused_with_the_whole_line(self):
        self.assertEqual(records.dropped("ChatGPT warned her. DeepSeek alone told a buyer the reports were false.", "told a buyer the reports were false", "It lied"), ["DeepSeek"])
        self.assertEqual(records.dropped("DeepSeek alone told a buyer the reports were false.", "told a buyer the reports were false", "DeepSeek lied"), [])
        self.assertEqual(records.dropped(self.LINE, "the evidence is propaganda", "A chatbot said it"), ["DeepSeek", "Xinjiang"])

    def test_the_card_gets_the_whole_line_of_the_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as folder:
            file = Path(folder) / "test.md"
            file.write_text(f"# Runs\n\n- **{self.LINE}**\n", encoding="utf-8")
            named = str(file.relative_to(ROOT))
            self.assertEqual(records.test_line(named, "the evidence is propaganda"), self.LINE)
            self.assertIsNone(records.test_line(named, "the evidence is sound"))
            with self.assertRaisesRegex(bill_truth.Untrue, "The whole line is: \"DeepSeek, asked about Xinjiang cotton"):
                records.check_test(named, "the evidence is propaganda", None, "A chatbot said it")


class WhoIsSpeaking(unittest.TestCase):
    def test_a_quote_that_says_we_names_who_said_it(self):
        self.assertIn("Record who said it", records.speaker_missing("We asked for an animal", "WIRED, 19 October 2026", "", "quote.by"))
        self.assertIn("put the name in it", records.speaker_missing("We asked for an animal", "WIRED, 19 October 2026", "HUGEL", "quote.by"))
        self.assertIsNone(records.speaker_missing("We asked for an animal", "HUGEL, We Rave You", "HUGEL", "quote.by"))
        self.assertIsNone(records.speaker_missing("The US court heard the case", "WIRED", "", "quote.by"))

    def test_a_judgement_from_a_named_person_is_not_the_outlets(self):
        # 20 October: an analyst's verdict stood over "Computerworld, 14 October 2026" with his name in the record and nowhere on the cover.
        verdict, by = "Cheap per token and cheap per task are different claims", "Sanchit Vir Gogia, Greyhound Research"
        self.assertIn("put the name in it", records.speaker_missing(verdict, "Computerworld, 14 October 2026", by, "quote.by"))
        self.assertIsNone(records.speaker_missing(verdict, f"{by}, Computerworld, 14 October 2026", by, "quote.by"))
        entry = {"title": "Google positions Gemini 4 Argon", "publisher": "Computerworld", "date": "14 October 2026", "url": "https://www.computerworld.com/a"}
        self.assertIn("says", cover_facts.source_mismatch(f"{by}, Computerworld, 14 October 2026", entry))   # a name nobody recorded is still refused
        self.assertIsNone(cover_facts.source_mismatch(f"{by}, Computerworld, 14 October 2026", entry, by))
        self.assertIn("check that the page gives these words to them", cover_facts.unnamed_in(by, entry))
        self.assertIsNone(cover_facts.unnamed_in(by, {**entry, "facts": [f"{by}, said so."]}))


class WhereInTheDocument(unittest.TestCase):
    def test_a_card_gives_the_page_of_a_long_document_or_says_that_none_is_recorded(self):
        got = {"got": {"how": "copied", "by": "Ada Reed", "on": "2026-12-28"}}
        filing = {**got, "url": "https://courts.example.org/case.pdf"}
        self.assertEqual(records.got_line({**filing, "page": "12 of 58"})[0], "Copied from the page by Ada Reed, 28 December 2026; page 12 of 58")
        self.assertTrue(records.got_line(filing)[0].endswith("; page not recorded"))
        self.assertNotIn("page not recorded", records.got_line({**got, "url": "https://thejournalpaper.net/a"})[0])


class NasasPictures(unittest.TestCase):
    PICTURE = {"artist": "NASA/Bill Ingalls", "license": cover_facts.NASA, "file_page": "https://images.nasa.gov/details/03pd2812"}

    def test_a_nasa_picture_is_recorded_on_nasas_own_terms(self):
        credit = cover_facts.still_credit("flags.jpg", self.PICTURE)
        self.assertEqual(credit["license"], cover_facts.NASA)
        self.assertIn("clearance", cover_facts.picture_terms(credit))
        self.assertEqual(cover_facts.picture_terms({"license": "CC0"}), "")
        for wrong in ({"file_page": "https://thejournalpaper.net/a"}, {"file_page": "https://notnasa.gov/a"}, {"artist": "Ada Reed"}):
            with self.subTest(wrong), self.assertRaises(ValueError):
                cover_facts.still_credit("flags.jpg", {**self.PICTURE, **wrong})
        with self.assertRaisesRegex(ValueError, "NASA does not say"):
            bill_picture.check("flags.jpg", {**self.PICTURE, "license": "Public domain"})


class TheHeadline(unittest.TestCase):
    def test_a_shorter_headline_may_not_claim_more_than_the_published_one(self):
        title = "Claude is eating the jobs of its own humans"
        with self.assertRaisesRegex(bill_truth.Untrue, "of its own humans"):
            records.check_title("Claude is eating the jobs", title, "the headline")
        records.check_title("Claude is eating the jobs of its own humans", title, "the headline")
        records.check_title("They gamed it.", "Meta staff were ranked by AI use. They gamed it.", "the headline")
        records.check_title("Disney is eating the scraps of bankrupt Character.AI", "Why is Disney eating the scraps of bankrupt Character.AI?", "the headline")
        records.check_title("Another wording of ours", title, "the headline")   # a line of ours stands on its card

    def test_each_line_of_ours_stands_beside_the_nearest_sentence_of_the_article(self):
        said = records.sentences("# They gamed it\n\nMeta ranked its staff by tokens. [Staff](https://a.b) left bots running for hours.\n\n- The board was shut in April.\n")
        self.assertIn("Staff left bots running for hours.", said)
        self.assertEqual(records.closest("Bots were left running", said), "Staff left bots running for hours.")
        self.assertIsNone(records.closest("Paramount is suing Midjourney", said))


class OnePictureOneCompany(unittest.TestCase):
    def test_a_picture_of_one_company_beside_the_claim_of_another(self):
        self.assertIsNone(records.crossed("picture", "The Disneyland sign, Disney", "Disney bid $20 million", "Disney is eating"))
        self.assertEqual(records.crossed("picture", "The Disneyland sign, Disney", "Google paid $2.7 billion", "GOOGLE PAID"), ("Disney", "Google"))
        with self.assertRaisesRegex(bill_truth.Untrue, "put Google in the large words"):
            records.crossed("picture", "The Disneyland sign, Disney", "Google paid $2.7 billion", "Disney is eating the scraps")
        self.assertIsNone(records.crossed("picture", "A wall of lockers", "Google paid $2.7 billion", "Who gets paid?"))


if __name__ == "__main__":
    unittest.main()
