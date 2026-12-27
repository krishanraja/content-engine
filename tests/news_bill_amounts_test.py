"""An amount in the News Bill is the source's, whole: both numbers of a pair, the rate, the period, the direction, and amounts in
words. Each row is a case a judge got past an earlier commit, or an honest line that commit refused, on every maker that prints
figures. tests/news_bill_property_test.py searches for others."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import news_bill_property_test as world
from news_bill_property_test import MAKERS, base_facts, bc, figure_check, news_bill, printed_by, slide

import bill_numbers  # noqa: E402  the path is set by the module above
import bill_truth  # noqa: E402

ARGON = "Gemini 4 Argon launches at an introductory price of $2 per million input tokens and $10 per million output tokens."
VALUED = "Higgsfield raises $400M Series B, quadrupling its valuation in 8 months to $5.4B."
STAFF = "Meta staff used 60 trillion tokens in 30 days."
FELL, FELL_TO = "The junior share of its technical hires fell 9%.", "The junior share of its technical hires fell to 9%."

# (the figure, its caption, the recorded sentence, a word the refusal must hold)
WRONG = [
    ("3 of 6", "sessions where novices checked the data", "Novices checked the data in 3 of 60 sessions.", "3 of 60"),
    ("1 in 2", "staff gave AI access it should not have", "1 in 5 staff gave AI access it should not have.", "1 in 5"),
    ("1 in 5", "staff gave AI access it should not have", "1 in 10 staff gave AI access it should not have.", "1 in 10"),
    ("4 out of 5", "firms have a policy", "4 out of 10 firms have a policy.", "4 out of 10"),
    ("9 to 1", "in favour of the deal", "They voted 9 to 2 in favour of the deal.", "9 to 2"),
    ("$2", "per million output tokens", ARGON, "input tokens"),
    ("$10", "per million input tokens", ARGON, "output tokens"),
    ("60 trillion", "tokens used by staff in 7 days", STAFF, "30 days"),
    ("60 trillion", "tokens used by staff in a week", STAFF, "30 days"),
    ("$5.4B", "is its valuation, tripled in 8 months", VALUED, "tripled"),
    ("$5.4B", "is its valuation, quadrupled in 6 months", VALUED, "8 months"),
    ("9%", "of its technical hires are junior", FELL, "fall"),
    ("Up 9%", "the junior share of its technical hires", FELL, "rise"),
    ("Up 9%", "the junior share of its technical hires", FELL_TO, "rise"),
    ("Down 9%", "the junior share of its technical hires", FELL_TO, "to 9%"),
    ("7%", "fall in monthly sales", "Monthly sales rose 7% after the change.", "rise"),
    ("1 in 10", "of the queries came from staff", "Nine in ten of the queries came from staff.", "in ten"),
    ("One in ten", "of the queries came from staff", "Nine in ten of the queries came from staff.", "in ten"),
    ("50%", "of staff said yes", "1 in 5 staff said yes.", "1 in 5"),
    ("9% to 31%", "is how the share of staff moved", "The share of staff moved from 31% to 9%.", "31%"),
    ("60%", "off the price of the plan", "60% of the price of the plan is tax.", "share"),
    ("Over 60 trillion", "tokens used", "Staff used less than 60 trillion tokens.", "less than 60 trillion"),
    ("At least 60%", "of staff said yes", "At most 60% of staff said yes.", "at most 60%"),
    ("Nearly 3 million", "users", "It has more than 3 million users.", "more than 3 million"),
    ("Up to 3 million", "users", "It has no fewer than 3 million users.", "no fewer than 3 million"),
    ("Two firms", "signed the deal", "Three firms signed the deal.", ""),
    ("24 hours", "a day, every day of the year", "The line is open 24 hours a week.", "week"),
    ("+7%", "in monthly sales", "Monthly sales fell 7% after the change.", "a fall"),
    ("\u22127%", "in monthly sales", "Monthly sales rose 7% after the change.", "a rise"),
    ("7%", "in monthly sales", "The change in monthly sales was \u22127%.", "\u22127%"),
    ("13 to 20", "tellers in the average city branch", "The number of tellers an average city branch needed fell from 20 to 13.", "20"),
    ("5,000", "managers were told to send their questions", "It told 5,000 of its employees to send their questions.", "5,000"),
    ("10x", "faster than the old one", "It is 100 times faster than the old one.", "100 times"),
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

    def test_an_honest_line_is_drawn_however_the_amount_is_written(self):
        for value, caption, recorded in HONEST:
            for maker in MAKERS:
                with self.subTest(maker=maker, printed=f"{value} {caption}", recorded=recorded):
                    drawn, said, cards = printed_by(maker, value, caption, recorded)
                    self.assertTrue(drawn, said)
                    if maker in ("cover", "slide"):
                        self.assertIn(recorded, [card["recorded"] for card in cards if card["kind"] == "figure"])

    def test_the_compare_line_prints_the_recorded_sentence_or_says_there_is_none(self):
        for recorded, words in (("Staff used 60 trillion tokens.", 'which the piece records as "Staff used 60 trillion tokens."'), (None, "for which the piece records no sentence")):
            facts = base_facts()
            facts["image_led"]["figure"] = {"value": ["60 trillion"], "caption": "tokens", "source": "s1", **({"sentence": recorded} if recorded else {})}
            routine, doubts, cards = news_bill.notes(facts, "vertical", "figure")
            self.assertIn(words, routine[0])
            self.assertEqual((bool(doubts), cards[0]["recorded"]), (recorded is None, recorded))

    def test_a_softening_the_page_leaves_out_and_words_it_adds_are_put_to_a_person(self):
        # The article's own line: "usage on the dashboard passed 60 trillion tokens".
        _, doubts = bill_truth.check_figure("60 trillion tokens", ["A, 1 May 2026", "https://x.org"], "f", "Usage on the dashboard passed 60 trillion tokens.")
        self.assertRegex(" ".join(doubts), 'the source says "passed" of 60 trillion')
        self.assertEqual(bill_truth.added("60 trillion tokens at every firm in the world", "One firm used 60 trillion tokens."), ["every", "world"])

    def test_a_word_that_sets_a_side_is_read_whole(self):
        for said, recorded, held in (("No more than 3 million users", "It has no fewer than 3 million users.", True), ("No fewer than 3 million users", "It has at least 3 million users.", False),
                                     ("Under 3 million users", "It has nearly 3 million users.", False), ("Nearly 3 million users", "It passed 3 million users in May.", True)):
            with self.subTest(said=said, recorded=recorded):
                if held:
                    with self.assertRaisesRegex(bill_truth.Untrue, "and the source says"):
                        bill_truth.check_figure(said, ["A, 1 May 2026", "https://x.org"], "f", recorded)
                else:
                    bill_truth.check_figure(said, ["A, 1 May 2026", "https://x.org"], "f", recorded)
        _, doubts = bill_truth.check_figure("Over 3 million users", ["A, 1 May 2026", "https://x.org"], "f", "It has 3 million users.")
        self.assertRegex(" ".join(doubts), 'the page says "over" of 3 million, and the recorded sentence does not')

    def test_a_wrong_year_rank_or_amount_in_a_headline_is_a_doubt_and_a_card(self):
        entry = "Fortune, 9 April 2026: Staff compete to be the company's No. 1 AI token user"
        for headline, says in ((["NO. 1 AT", "META IN 2025."], "2025"), (["THE NO. 2", "TOKEN USER"], "2"), (["85% FAKED", "THE USE"], "85%"), (["USE TRIPLED", "IN A WEEK"], "TRIPLED")):
            facts = base_facts(entry)
            facts["image_led"]["proof_quote"] = "Staff compete to be the company's No. 1 AI token user"
            facts["thumbs"]["headline"] = headline
            _, doubts, cards = news_bill.notes(facts, "vertical", "receipt")
            with self.subTest(headline=headline):
                self.assertRegex(" ".join(doubts), f"the headline states .*{says}.* which nothing the piece records backs")
                self.assertIn(" ".join(headline), [card["printed"] for card in cards if card["kind"] == "words" and card["doubts"]])
        facts["thumbs"]["headline"] = ["NO. 1 AT", "META IN 2026."]
        _, doubts, cards = news_bill.notes(facts, "vertical", "receipt")
        self.assertEqual((doubts, [card["recorded"] for card in cards if card["kind"] == "words"]), ([], ["Staff compete to be the company's No. 1 AI token user"]))

    def test_the_words_after_a_slides_figure_are_held_to_their_own_sources(self):
        facts = lambda f: f["sources"].update(s2=["The Times, 1 May 2026: The firm cut 40 jobs", "https://example.org/times"])
        rows = [{"headline_1": "The firm cut 40 jobs", "body_1": "The chart counted use."}, {"headline_1": "Then the firm backed down", "body_1": "It took the chart away."}]
        page, made = slide("carousel-nb-why", rows, facts)
        self.assertEqual([(card["recorded"], card["link"]) for card in made["claims"]], [("The firm cut 40 jobs", "https://example.org/times")])
        rows[0]["headline_1"] = "The firm cut 400 jobs"
        _, made = slide("carousel-nb-why", rows, facts)
        self.assertRegex(made["claims"][0]["doubts"][0], "400 jobs")

    def test_can_left_out_of_a_quote_is_put_to_a_person_and_a_real_limit_is_refused(self):
        whole = "Employees can now ask the assistant to book travel, file expenses and answer routine questions"
        kept = bill_truth.whole_of("book travel, file expenses and answer routine questions", "quote.words", whole)
        self.assertIn("Employees can now ask", bill_truth.left_out_line("slide 2", "x", kept))
        for limit in ("cannot", "may", "can only"):
            with self.subTest(limit=limit), self.assertRaisesRegex(bill_truth.Untrue, "may turn the meaning round"):
                bill_truth.whole_of("book travel, file expenses and answer routine questions", "quote.words", whole.replace("can", limit))

    def test_a_change_the_source_never_states_is_refused_where_there_is_no_card_and_put_to_a_reader_where_there_is(self):
        told = "31% was the share of junk under the old target."
        for maker in MAKERS:
            with self.subTest(maker=maker):
                drawn, said, cards = printed_by(maker, "Down 31%", "junk under the old target", told)
                if maker in ("cover", "slide"):
                    self.assertTrue(drawn, said)
                    self.assertIn("the page says 31% is a fall, and the recorded sentence says neither", " ".join(note for card in cards for note in card["doubts"]))
                else:
                    self.assertFalse(drawn)
                    self.assertRegex(said, "31% is a fall, and (the article|he) never says so")

    def test_an_article_card_is_read_as_one_line_its_label_and_its_number(self):
        article = "Among sales staff, monthly sales went up by 7%, the researchers estimate. The firm lowered the target, and queries fell 30%. GPT-5 use tripled, and half of it was junk."
        card = lambda label, big: figure_check.bill_problems(f'<div class="wrap"><h1>More sales</h1><div class="card"><div class="k">{label}</div><div class="big"><span class="up">{big}</span></div></div></div>', article)
        self.assertEqual(card("Rise in monthly sales, among sales staff", "7%"), [])
        self.assertEqual(figure_check.bill_problems('<div class="wrap"><h1>More sales</h1><p class="sub">The firm lowered the target from 200 a month to 100.</p></div>',
                                                    "Staff had to send at least 200 a month. Then the firm lowered the target to 100 a month."), [])
        self.assertRegex(" ".join(card("Fall in monthly sales, among sales staff", "7%")), "7% is a fall, and the source says a rise")
        self.assertRegex(" ".join(card("Share of monthly sales, among sales staff", "7%")), "as if it were a share")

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

    def test_a_change_told_further_off_in_the_same_clause_is_read(self):
        npr = "400,000 bookkeeping and accounting clerk jobs have gone away. But 600,000 accounting jobs have been added."
        page = '<div class="wrap"><h1>The job grew</h1><div class="col"><p class="big">{}</p><p>{}</p></div></div>'
        self.assertEqual(figure_check.bill_problems(page.format("\u2212400,000", "bookkeeping and accounting clerk jobs"), npr), [])
        self.assertEqual(figure_check.bill_problems(page.format("+600,000", "accounting jobs"), npr), [])
        self.assertRegex(" ".join(figure_check.bill_problems(page.format("+400,000", "bookkeeping and accounting clerk jobs"), npr)), "is a rise, and the article never says so")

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
        for text in ("Three things you can do", "Open 24/7", "GPT-5 shipped", "On 9 April 2026", "The third quarter was good"):
            with self.subTest(text=text):
                self.assertEqual([q.said for q in bill_truth.amounts(text) if bill_truth.counts(q)], [])
        self.assertEqual(bill_numbers.stance("It serves up to 9% of users", bill_truth.amounts("It serves up to 9% of users")[0]), ("", ""))


if __name__ == "__main__":
    unittest.main()
