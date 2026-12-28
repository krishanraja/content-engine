"""An amount in the News Bill is the source's, whole: both numbers of a pair, the unit, the currency, the period and amounts in
words. What the words around it mean is not judged by code (round eight): they are the source's own, unbroken, or the card
says first that they are not and shows the sentence. Each row is a case a judge got past an earlier commit, or an honest line that
commit refused, on every maker that prints figures. tests/news_bill_property_test.py searches for others."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from news_bill_property_test import MAKERS, base_facts, figure_check, news_bill, printed_by, slide, standing_of

import bill_truth  # noqa: E402

ARGON = "Gemini 4 Argon launches at an introductory price of $2 per million input tokens and $10 per million output tokens."
VALUED = "Higgsfield raises $400M Series B, quadrupling its valuation in 8 months to $5.4B."
STAFF = "Meta staff used 60 trillion tokens in 30 days."
FELL, FELL_TO = "The junior share of its technical hires fell 9%.", "The junior share of its technical hires fell to 9%."

# What arithmetic can be sure of. (the figure, its caption, the recorded sentence, a word the refusal must hold)
WRONG = [
    ("3 of 6", "sessions where novices checked the data", "Novices checked the data in 3 of 60 sessions.", "3 of 60"),
    ("1 in 2", "staff gave AI access it should not have", "1 in 5 staff gave AI access it should not have.", "1 in 5"),
    ("1 in 5", "staff gave AI access it should not have", "1 in 10 staff gave AI access it should not have.", "1 in 10"),
    ("4 out of 5", "firms have a policy", "4 out of 10 firms have a policy.", "4 out of 10"),
    ("9 to 1", "in favour of the deal", "They voted 9 to 2 in favour of the deal.", "9 to 2"),
    ("60 trillion", "tokens used by staff in 7 days", STAFF, "30 days"),
    ("60 trillion", "tokens used by staff in a week", STAFF, "30 days"),
    ("$5.4B", "is its valuation, tripled in 8 months", VALUED, "tripled"),
    ("$5.4B", "is its valuation, quadrupled in 6 months", VALUED, "8 months"),
    ("1 in 10", "of the queries came from staff", "Nine in ten of the queries came from staff.", "in ten"),
    ("One in ten", "of the queries came from staff", "Nine in ten of the queries came from staff.", "in ten"),
    ("50%", "of staff said yes", "1 in 5 staff said yes.", "1 in 5"),
    ("Two firms", "signed the deal", "Three firms signed the deal.", ""),
    ("24 hours", "a day, every day of the year", "The line is open 24 hours a week.", "week"),
    ("13 to 20", "tellers in the average city branch", "The number of tellers an average city branch needed fell from 20 to 13.", "20"),
    ("10x", "faster than the old one", "It is 100 times faster than the old one.", "100 times"),
    # Round eight, a judge's list: these printed clean, or with no card.
    ("500 staff", "let go in 2026", "The firm that built it let 500 staff go in 2023.", "2026"),
    ("31%", "of searches showed an AI answer in 2026", "In 2024, 31% of searches showed an AI answer.", "2026"),
    ("Billions", "wiped out in a day", "The shares lost $400 million in a day.", "Billions"),
    ("Sacked in nine minutes", "by a script", "The firm sacked him in ninety minutes.", "nine minutes"),
    ("Nine jobs", "gone", "Ninety jobs went at the firm.", "Nine"),
    ("Three words", "to fire him", "He was sent four words and then the firm fired him.", "Three"),
    ("Thousands", "lost work", "The firm cut 400 jobs.", "Thousands"),
]
# What only a reader can tell. Allowed, never as the source's own words: the card says so first, with the sentence under it.
REWORDED = [
    ("$2", "per million output tokens", ARGON),
    ("$10", "per million input tokens", ARGON),
    ("9%", "of its technical hires are junior", FELL),
    ("Up 9%", "the junior share of its technical hires", FELL),
    ("Up 9%", "the junior share of its technical hires", FELL_TO),
    ("Down 9%", "the junior share of its technical hires", FELL_TO),
    ("7%", "fall in monthly sales", "Monthly sales rose 7% after the change."),
    ("9% to 31%", "is how the share of staff moved", "The share of staff moved from 31% to 9%."),
    ("60%", "off the price of the plan", "60% of the price of the plan is tax."),
    ("Over 60 trillion", "tokens used", "Staff used less than 60 trillion tokens."),
    ("At least 60%", "of staff said yes", "At most 60% of staff said yes."),
    ("Nearly 3 million", "users", "It has more than 3 million users."),
    ("Up to 3 million", "users", "It has no fewer than 3 million users."),
    ("+7%", "in monthly sales", "Monthly sales fell 7% after the change."),
    ("\u22127%", "in monthly sales", "Monthly sales rose 7% after the change."),
    ("7%", "in monthly sales", "The change in monthly sales was \u22127%."),
    ("5,000", "managers were told to send their questions", "It told 5,000 of its employees to send their questions."),
    # Round eight, the same judge's list.
    ("$5 billion", "made in 2026", "The firm made $5 billion in 2025 and expects $9 billion in 2026."),
    ("31%", "rise in junk questions", "Junk made up 31% of questions."),
    ("60%", "of staff trust the AI", "60% of staff do not trust the AI."),
    ("$2 billion", "deal with the maker", "The $2 billion deal with the maker was called off."),
    ("$5 million", "fine for the firm", "The court overturned the $5 million fine for the firm."),
    ("$5 million", "paid by Google to Meta", "Meta paid Google $5 million."),
    ("40%", "of sales went to Google", "Meta took 40% of sales and Google took 12%."),
    ("Jobs cut", "500", "The firm did not cut 500 jobs."),
    ("12% of men", "said yes, and 40% of women", "12% of women said yes, and 40% of men did."),
]
HONEST = [
    ("3 of 60", "sessions where novices checked the data", "Novices checked the data in 3 of 60 sessions."),
    ("3 in 60", "sessions where novices checked the data", "Novices checked the data in three out of 60 sessions."),
    ("1 in 14", "answers came out right", "One in fourteen answers came out right."),
    ("One in fourteen", "answers came out right", "1 in 14 answers came out right."),
    ("$2", "per million input tokens", ARGON),
    ("$10", "per million output tokens", ARGON),
    ("$2", "for every million input tokens", ARGON),
    ("60 trillion", "tokens used by staff in 30 days", STAFF),
    ("$5.4B", "is its valuation, quadrupled in 8 months", VALUED),
    ("Half", "of staff said yes", "50% of staff said yes."),
    ("50%", "of staff said yes", "Half of staff said yes."),
    ("Down 9%", "the junior share of its technical hires", FELL),
    ("50%", "of staff said yes", "1 in 2 staff said yes."),
    ("3 in 10", "staff said yes", "30% of staff said yes."),
    ("9%", "of its technical hires are junior", FELL_TO),
    ("7 days", "is how long the board stayed up", "The board stayed up for a week."),
    ("+7%", "in monthly sales among sales staff", "Among sales staff, monthly sales went up by 7%, the researchers estimate."),
    ("\u22129%", "in the junior share of hires", "The junior share of its hires fell 9%."),
    ("Over 3 million", "users", "It has more than 3 million users."),
    ("9%", "is the share it fell to from 31%", "The share of staff fell from 31% to 9%."),
    ("13", "tellers in the average city branch", "The number of tellers an average city branch needed fell from 20 to 13."),
    ("20 to 13", "tellers in the average city branch", "The number of tellers an average city branch needed fell from 20 to 13."),
    ("5,000", "staff were told to send their questions", "It told 5,000 of its employees to send their questions."),
    # Round eight, the same judge's list of true wordings the look refused.
    ("31%", "of questions were junk", "Junk made up 31% of questions."),
    ("$20", "a month for the plan", "The plan costs $20/month."),
    ("8 million", "people use it daily", "It has 8 million daily active users."),
    ("10,000 songs", "a day", "10,000 songs are uploaded daily."),
    ("Three-quarters", "of staff said yes", "75% of staff said yes."),
    ("Two thirds", "of staff said yes", "Two-thirds of staff said yes."),
    ("30%", "rise in a year", "Sales rose 30% year over year."),
    ("600 jobs", "went at the firm", "The firm laid off 600 people."),
    ("Down from 27%", "to 9%", "The share fell from 27% to 9%."),
    ("4x", "faster than the old one", "It is four times faster than the old one."),
]


class Amounts(unittest.TestCase):
    maxDiff = None

    def test_a_wrong_part_of_an_amount_is_refused_by_every_maker_and_says_what_the_source_says(self):
        for value, caption, recorded, says in WRONG:
            for maker in MAKERS:
                with self.subTest(maker=maker, printed=f"{value} {caption}", recorded=recorded):
                    drawn, said, _ = printed_by(maker, value, caption, recorded)
                    self.assertFalse(drawn, said)
                    self.assertIn(says, said)

    def test_a_line_only_a_reader_can_judge_never_passes_as_the_sources_own_words(self):
        for value, caption, recorded in REWORDED:
            for maker in MAKERS:
                with self.subTest(maker=maker, printed=f"{value} {caption}", recorded=recorded):
                    drawn, said, cards = printed_by(maker, value, caption, recorded)
                    self.assertTrue(drawn, said)
                    card = next(card for card in cards if card.get("wording") and all(word in card["printed"].casefold() for word in value.casefold().split()))
                    self.assertEqual(card["recorded"], recorded)
                    said = card["wording"]
                    if said["state"] == "cut":   # an unbroken run of the sentence, whose other words are named and marked: "was called off"
                        self.assertIn("The source also says the words marked in it", said["lead"])
                        self.assertTrue(any(re.search("called off|overturned", recorded[a:b]) for a, b in said["recorded_marks"][0]), said)
                    else:
                        self.assertEqual((said["state"], said["lead"]), ("reworded", "These are our words, not the source's."))
                        self.assertTrue(said["printed_marks"] or any(said["recorded_marks"]), "no word is marked")

    def test_an_honest_line_is_drawn_however_the_amount_is_written(self):
        for value, caption, recorded in HONEST:
            for maker in MAKERS:
                with self.subTest(maker=maker, printed=f"{value} {caption}", recorded=recorded):
                    drawn, said, cards = printed_by(maker, value, caption, recorded)
                    self.assertTrue(drawn, said)
                    self.assertIn(standing_of(value, cards), ("whole", "cut", "reworded"))
                    self.assertIn(recorded, [card["recorded"] for card in cards if card.get("wording")])

    def test_a_figure_has_a_recorded_sentence_or_is_owned_by_the_piece(self):
        facts = base_facts()
        facts["image_led"]["figure"] = {"value": ["60 trillion"], "caption": "tokens", "source": "s1", "sentence": "Staff used 60 trillion tokens."}
        routine, doubts, cards = news_bill.notes(facts, "vertical", "figure")
        self.assertIn('which the piece records as "Staff used 60 trillion tokens."', routine[0])
        self.assertEqual((doubts, cards[0]["recorded"]), ([], "Staff used 60 trillion tokens."))
        del facts["image_led"]["figure"]["sentence"]
        with self.assertRaisesRegex(bill_truth.Untrue, "says 60 trillion tokens, and no sentence the piece records says so. The entry in full is .* which gives no figure"):
            news_bill.notes(facts, "vertical", "figure")
        facts["our_numbers"] = ["60 trillion tokens"]
        _, doubts, cards = news_bill.notes(facts, "vertical", "figure")
        self.assertEqual((cards[0]["recorded"], cards[0]["wording"]["lead"]), (None, "The piece records no sentence of a source for these words."))
        self.assertIn("60 trillion tokens is the piece's own number", doubts[0])
        # Owning a number never overrules a sentence that is on record and says another.
        facts["image_led"]["figure"]["sentence"] = "Staff used 6 trillion tokens."
        with self.assertRaisesRegex(bill_truth.Untrue, "does not say 60 trillion"):
            news_bill.notes(facts, "vertical", "figure")

    def test_a_softening_the_page_leaves_out_and_words_it_adds_are_marked_on_the_card(self):
        # The article's own line: "usage on the dashboard passed 60 trillion tokens".
        marked = lambda text, spans: [text[a:b] for a, b in spans]
        for said, recorded, added, left in (("60 trillion tokens used", "Usage on the dashboard passed 60 trillion tokens.", ["used"], ["Usage on the dashboard passed"]),
                                            ("60 trillion tokens at every firm in the world", "One firm used 60 trillion tokens.", ["at every firm in the world"], ["One firm used"]),
                                            ("Over 3 million users", "It has 3 million users.", ["Over"], ["It has"])):
            with self.subTest(said=said):
                words = bill_truth.wording(said, [recorded])
                self.assertEqual((words["state"], marked(said, words["printed_marks"]), marked(recorded, words["recorded_marks"][0])), ("reworded", added, left))

    def test_a_number_no_source_gives_is_refused_or_is_owned_as_ours_and_asked_about(self):
        entry = "Fortune, 9 April 2026: Staff compete to be the company's No. 1 AI token user"
        for headline, says in ((["NO. 1 AT", "META IN 2025."], "2025"), (["THE NO. 2", "TOKEN USER"], "2"), (["85% FAKED", "THE USE"], "85%"), (["USE TRIPLED", "IN A WEEK"], "TRIPLED")):
            facts = base_facts(entry)
            facts["image_led"]["proof_quote"] = "Staff compete to be the company's No. 1 AI token user"
            facts["thumbs"]["headline"] = headline
            with self.subTest(headline=headline), self.assertRaisesRegex(bill_truth.Untrue, f"the headline says .*{says}.*no sentence the piece records says so"):
                news_bill.notes(facts, "vertical", "receipt")
            # Recorded among its source's facts, as the refusal says, it is backed.
            kept = {**facts, "sources": {"s1": {"title": entry.partition(": ")[2], "producer": "Fortune", "published": "2026-04-09", "url": "https://thejournalpaper.net/board", "facts": [f"The page says {' '.join(headline).lower()} in 2025."]}}}
            self.assertEqual(news_bill.notes(kept, "vertical", "receipt")[1], [])
            # Owned by the piece as a number of its own, in the words that are printed, it is drawn and is the first thing asked.
            facts["our_numbers"] = [" ".join(headline)]
            _, doubts, cards = news_bill.notes(facts, "vertical", "receipt")
            with self.subTest(headline=headline):
                self.assertRegex(" ".join(doubts), f"the headline states .*{says}.* which the piece gives as our own number")
                self.assertIn(" ".join(headline), [card["printed"] for card in cards if card["kind"] == "words" and card["doubts"]])
        for wrong in ("2025", ["no number here"], ["in another line 2025"]):
            facts["our_numbers"], facts["thumbs"]["headline"] = wrong, ["NO. 1 AT", "META IN 2025."]
            with self.subTest(wrong=wrong), self.assertRaises(bill_truth.Untrue):
                news_bill.notes(facts, "vertical", "receipt")
        del facts["our_numbers"]
        facts["thumbs"]["headline"] = ["NO. 1 AT", "META IN 2026."]
        _, doubts, cards = news_bill.notes(facts, "vertical", "receipt")
        self.assertEqual((doubts, [card["recorded"] for card in cards if card["kind"] == "words"]), ([], ["Staff compete to be the company's No. 1 AI token user"]))

    def test_the_words_after_a_slides_figure_are_held_to_their_own_sources(self):
        facts = lambda f: f["sources"].update(s2=["The Times, 1 May 2026: The firm cut 40 jobs", "https://thejournalpaper.net/times"])
        rows = [{"headline_1": "The firm cut 40 jobs", "body_1": "The chart counted use."}, {"headline_1": "Then the firm backed down", "body_1": "It took the chart away."}]
        page, made = slide("carousel-nb-why", rows, facts)
        self.assertEqual([(card["recorded"], card["link"]) for card in made["claims"]], [("The firm cut 40 jobs", "https://thejournalpaper.net/times")])
        rows[0]["headline_1"] = "The firm cut 400 jobs"
        self.assertRegex(slide("carousel-nb-why", rows, facts)[1], r"says 400 jobs, and no sentence the piece records says so")
        rows[0]["headline_1"] = "3 things to do"
        self.assertRegex(slide("carousel-nb-why", rows, facts)[1], "list its words in our_numbers")
        _, made = slide("carousel-nb-why", rows, lambda f: (facts(f), f.update(our_numbers=["3 things to do"])))
        self.assertRegex(made["claims"][0]["doubts"][0], "3 things.* which the piece gives as our own number")

    def test_the_publications_own_test_is_a_source_with_its_file_behind_it(self):
        """6 November's numbers were its own: four work questions put to three assistants on 23 October 2026. The file that records
        the test is in the repository, so the source is that file at the bytes that were read."""
        import cover_facts
        named = "docs/plans/2026-10-23-friday/pack/figure-our-test.html"
        test = {"test": "the same four work questions put to Claude, ChatGPT and DeepSeek three times each", "date": "23 October 2026", "by": "Ada Reed", "file": named,
                "sha256": cover_facts.sha_of_text(cover_facts.ROOT / named)}
        recorded = "The same work questions to Claude, ChatGPT and DeepSeek on 23 October, three times each."
        # A reader is shown the whole line of the file, so nothing the piece left out of it is out of sight (round ten).
        line = "A UK clothing company's supplier, then a board briefing. " + recorded
        self.assertIsNone(cover_facts.own_test_problem(test))
        self.assertEqual(cover_facts.source_entry(test), ("Our own test, 23 October 2026: the same four work questions put to Claude, ChatGPT and DeepSeek three times each, run by Ada Reed", named))
        for change, says in (({"by": ""}, "leaves out by"), ({"sha256": ""}, "leaves out sha256"), ({"date": "October 2026"}, "write the day the test was run in full"), ({"by": "us"}, "names nobody"),
                             ({"file": "docs/plans/no-such-file.md"}, "is no file of this repository"), ({"file": "../../etc/hosts"}, "is no file of this repository"), ({"sha256": "0" * 64}, "has changed since it was recorded")):
            with self.subTest(says=says):
                self.assertIn(says, cover_facts.own_test_problem({**test, **change}))

        def facts(f, **more):
            f["sources"]["ours"] = {**test, **more}
        page, made = slide("carousel-nb-chart", {"headline_1": "Three times", "body_1": "each, the same work questions", "data": {"rows": [{"n": 3}], "source": "ours", "sentence": recorded}}, facts)
        self.assertIsNotNone(page, made)
        card = made["claims"][0]
        self.assertEqual((card["date"], card["link"], card["recorded"]), ("2026-10-23", f"{named} (sha256 {test['sha256'][:12]})", line))
        self.assertEqual([line for line in card["doubts"] if "word for word" in line or "file" in line], [])
        # A sentence that is not in the file is said so, first, and a record that changed since draws nothing.
        _, made = slide("carousel-nb-chart", {"headline_1": "Three times", "body_1": "each, the same work questions", "data": {"rows": [{"n": 3}], "source": "ours", "sentence": "We asked all of them three times"}}, facts)
        self.assertIn("does not hold this sentence word for word", " ".join(made["claims"][0]["doubts"]))
        page, said = slide("carousel-nb-why", [{"headline_1": "Nobody needed it", "body_1": "It was a chart."}, {"headline_1": "Then it shut", "body_1": "It went."}], lambda f: facts(f, sha256="0" * 64))
        self.assertIsNone(page)
        self.assertIn("has changed since it was recorded", said)

    def test_can_left_out_of_a_quote_is_put_to_a_person_and_a_real_limit_is_refused(self):
        whole = "Employees can now ask the assistant to book travel, file expenses and answer routine questions"
        kept = bill_truth.whole_of("book travel, file expenses and answer routine questions", "quote.words", whole)
        self.assertIn("Employees can now ask", bill_truth.left_out_line("slide 2", "x", kept))
        for limit in ("cannot", "may", "can only"):
            with self.subTest(limit=limit), self.assertRaisesRegex(bill_truth.Untrue, "may turn the meaning round"):
                bill_truth.whole_of("book travel, file expenses and answer routine questions", "quote.words", whole.replace("can", limit))

    def test_an_article_card_is_read_as_one_line_its_label_and_its_number(self):
        article = "Among sales staff, monthly sales went up by 7%, the researchers estimate. The firm lowered the target, and queries fell 30%. GPT-5 use tripled, and half of it was junk."
        card = lambda label, big: figure_check.bill_problems(f'<div class="wrap"><h1>More sales</h1><div class="card"><div class="k">{label}</div><div class="big"><span class="up">{big}</span></div></div></div>', article)
        self.assertEqual(card("Rise in monthly sales, among sales staff", "7%"), [])
        self.assertEqual(figure_check.bill_problems('<div class="wrap"><h1>More sales</h1><p class="sub">The firm lowered the target from 200 a month to 100.</p></div>',
                                                    "Staff had to send at least 200 a month. Then the firm lowered the target to 100 a month."), [])

    def test_bold_in_the_article_is_no_part_of_a_number(self):
        page = '<div class="wrap"><h1>What it cost</h1><div class="big">$9 billion</div></div>'
        self.assertEqual(figure_check.bill_problems(page, "**Easy to misread: the $9 billion.** It is a ceiling, and _not_ a bill."), [])
        self.assertNotEqual(figure_check.bill_problems(page, "**Easy to misread: the $90 billion.** It is a ceiling."), [])

    def test_the_numbers_of_numbered_steps_are_the_figures_own_and_a_cards_number_never_is(self):
        rows = lambda *words: '<div class="wrap"><h1>Try it</h1>' + "".join(f"<p>{row}</p>" for row in words) + "</div>"
        self.assertEqual(figure_check.bill_problems(rows("1 Open the page", "2 Copy the thread", "3 Ask"), "Open the page, copy the thread and ask."), [])
        for wrong in (rows("1 Open the page", "3 Copy the thread"), rows("4 staff left"), rows("1 of 6 left", "2 of 6 stayed"),
                      '<div class="wrap"><h1>Try it</h1><div class="card"><div class="big">1</div></div><div class="card"><div class="big">2</div></div></div>'):
            with self.subTest(page=wrong):
                self.assertNotEqual(figure_check.bill_problems(wrong, "Open the page, copy the thread and ask."), [])

    def test_a_dated_line_is_spaced_by_date_or_says_it_is_not_to_scale(self):
        def line(style="", foot="", dates=("April 2026", "September 2026", "October 2026")):
            steps = "".join(f"<div><b>{when}</b><span>A thing happened</span></div>" for when in dates)
            return figure_check.bill_problems(f'<div class="wrap"><h1>What happened</h1><div class="line"{style}>{steps}</div><div class="small">{foot}</div></div>',
                                              "What happened? In April 2026, in September 2026 and in October 2026 a thing happened. So it was in May 2026 and June 2026.")
        self.assertRegex(" ".join(line()), r"equal steps, and they are 5, 1 months apart.*5fr 1fr 1fr.*Not to scale")
        self.assertEqual(line(foot="Not to scale"), [])
        self.assertEqual(line(style=' style="grid-template-columns:5fr 1fr 1fr"'), [])
        self.assertNotEqual(line(style=' style="grid-template-columns:2fr 1fr 1fr"'), [])
        self.assertEqual(line(dates=("April 2026", "May 2026", "June 2026")), [])

    def test_what_is_not_an_amount_is_not_read_as_one(self):
        for text in ("Open 24/7", "GPT-5 shipped", "On 9 April 2026", "The third quarter was good"):
            with self.subTest(text=text):
                self.assertEqual([q.said for q in bill_truth.amounts(text) if bill_truth.counts(q)], [])


if __name__ == "__main__":
    unittest.main()
