"""Every line of ours that the News Bill prints is shown to a person (scripts/covers/bill_printed.py), and what a card says of a
number, a quote and a mark is what its reader needs. Judged on 28 December 2026: "Meta fired its AI fakers." stood across a finished
cover, and the only question asked was about the cup's photograph.

The lines are read from the finished page, so a new field, a new template and a new line cannot stand outside the rule. No browser."""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import unittest.mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('tests', 'scripts', 'scripts/covers', 'scripts/library', 'scripts/pages', 'scripts/edition', 'scripts/post-pack')]
import news_bill_covers_test as covers  # noqa: E402
import news_bill_carousel_test as carousel  # noqa: E402
import bill_cards  # noqa: E402
import bill_printed  # noqa: E402
import bill_truth  # noqa: E402
import cover_facts  # noqa: E402
import news_bill  # noqa: E402

FORTUNE = "Fortune, 9 April 2026: A Meta employee created a dashboard so coworkers can compete to be the company's No. 1 AI token user"
SENTENCE = 'In a 30-day period, total employee usage on the dashboard exceeded 60 trillion tokens, and the highest-ranked individual user averaged 281 billion tokens.'


def own(claims):
    return [row if isinstance(row, str) else row['words'] for one in claims if one['kind'] == 'own' for row in one['lines']]


class WhatIsPrinted(unittest.TestCase):
    """bill_printed reads a finished page, and what no card holds is a line of ours."""

    def test_a_block_of_type_is_one_line_and_what_is_not_drawn_is_none(self):
        page = ('<html><head><title>no</title><style>no</style></head><body><div class="bill"><span class="ln">They</span> <span class="ln">gamed it.</span></div>'
                '<div>a <b>bold</b> word<div>under it</div>after it</div><div hidden>no</div><div style="display:none">no</div><svg><title>no</title><text>A label</text></svg>'
                '<script>no</script><p>R&amp;D</p></body></html>')
        self.assertEqual(bill_printed.lines(page), ['They gamed it.', 'a bold word', 'under it', 'after it', 'A label', 'R&D'])

    def test_a_line_is_held_by_a_card_only_when_the_card_prints_all_of_it(self):
        quote = bill_cards.card('quote', '\u201cZuckerberg denied that Meta fired staff\u201d', 'Zuckerberg denied that Meta fired staff', FORTUNE, 'https://fortune.com/2026/04/09/board/', credit='Fortune, 9 April 2026')
        page = lambda *texts: ''.join(f'<div>{text}</div>' for text in texts)
        said = bill_printed.unclaimed(page('Zuckerberg denied that Meta fired staff', 'Fortune, <span>9 April 2026</span>', 'META FIRED STAFF', 'makeyourmindup.ai'), [quote])
        self.assertEqual(said, ['META FIRED STAFF'])
        figure = bill_cards.card('figure', 'Over 60 trillion tokens on one board', SENTENCE, FORTUNE, 'https://fortune.com/2026/04/09/board/')
        self.assertEqual(bill_printed.unclaimed(page('tokens on one board', 'Over', '60 trillion', 'It was a game'), [figure]), ['It was a game'])
        self.assertEqual(bill_printed.unclaimed(page('Over', '60 trillion', 'tokens on a new board'), [figure]), ['Over', '60 trillion', 'tokens on a new board'])


    def test_no_stylesheet_of_the_look_prints_words_of_its_own(self):
        """The lines are read from the page's text, so words a stylesheet puts there would be on no card."""
        homes = ROOT / 'scripts/covers/templates/news-bill', ROOT / 'docs/ve/cards/library/news-bill'
        for path in [*(file for home in homes for file in home.rglob('*') if file.suffix in ('.css', '.html')), ROOT / 'scripts/pages/figure-news-bill.css']:
            for said in re.findall(r'(?<![-\w])content:\s*([^;}]+)', re.sub(r'<meta[^>]*>', '', path.read_text(encoding='utf-8'))):
                self.assertIn(said.strip(), ("''", '""', 'none'), path)

    def test_a_name_of_two_words_is_said_as_one(self):
        with self.assertRaisesRegex(bill_truth.Untrue, 'names Suno and Ultra Nat\u00e9, and no source'):
            bill_printed.names('HUGEL rebuilt it and Ultra Nat\u00e9 sang it with Suno', 'why', ['HUGEL answers'])


class Covers(unittest.TestCase):
    def setUp(self):
        self.piece = covers.NewsBillCoversTest('documents')
        self.piece.setUp()
        self.addCleanup(self.piece.doCleanups)
        self.facts, self.base = self.piece.facts, self.piece.base
        self.facts['thumbs']['headline'] = ['They faked', 'the use']
        self.facts['image_led']['figure'].update(value=['3 of 60'], caption='sessions had the wrong data', sentence='Novices found the wrong data in 3 of 60 sessions.')
        self.facts['image_led']['previous_published'] = {'families': {'wide': 'number', 'vertical': 'receipt'}}

    def drawn(self, name='made'):
        record, _ = self.piece.render(self.base / name, 'news-bill')
        return record

    def refused(self, pattern):
        self.assertRegex(' '.join(self.drawn('refused')['issues']), pattern)

    def test_every_line_of_ours_is_on_one_card_with_the_pictures_it_is_on(self):
        record = self.drawn()
        self.assertEqual(record['issues'], [])
        cards = [one for one in record['cards'] if one['kind'] == 'own']
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]['asks'], 'Is each of these true, and does the article say it?')
        said = bill_cards.in_words(cards[0])
        self.assertIn('Our own words. Nothing has compared these with a source.', said)
        lines = {row['words'].casefold(): row['files'] for row in cards[0]['lines']}
        self.assertEqual(len(lines), len(cards[0]['lines']), 'a line stands on the card once')
        for line, files in lines.items():
            self.assertTrue(files, line)
            self.assertIn(f'"{line}"', said.casefold())
        self.assertTrue(all(row['claims'] for row in record['files']), 'no file passes the gate with nothing to answer')

    def test_a_changed_line_with_no_number_and_no_quote_is_shown(self):
        self.facts['image_led'].setdefault('wide_headline', {})['youtube'] = 'Staff were fired.'
        record = self.drawn()
        self.assertEqual(record['issues'], [])
        youtube = next(row for row in record['files'] if 'youtube' in row['file'] or row.get('format') == 'youtube')
        # The line that says where the headline is from is ours as well (round ten): a person checks that it is from there.
        self.assertEqual(own(youtube['claims']), ['Staff were fired.', 'Source: Fortune, 9 April 2026'])

    def test_a_company_the_sources_do_not_name_is_refused_in_a_line_with_no_number(self):
        for words in ('Google staff faked their AI use', 'GOOGLE STAFF FAKED IT', 'Altman gamed it.'):
            with self.subTest(words):
                self.facts['image_led'].setdefault('wide_headline', {})['youtube'] = words
                self.refused(r'names (Google|GOOGLE|Altman), and no source of the piece does')

    def test_no_drawn_text_is_on_no_card_and_no_fixed_list(self):
        """A field nobody told the cards about, put into every template and into the page itself."""
        templates = sorted((ROOT / 'scripts/covers/templates/news-bill').glob('*.html'))
        read = Path.read_text

        def with_a_new_field(path, *args, **kwargs):
            text = read(path, *args, **kwargs)
            return text + '<div class="slab">A line nobody asked about</div>' if path in templates else text
        with unittest.mock.patch.object(Path, 'read_text', with_a_new_field):
            record = self.drawn()
        for row in record['files']:
            self.assertIn('A line nobody asked about', own(row['claims']), row['file'])

    def test_an_answer_holds_for_the_lines_it_was_given_for(self):
        self.drawn()
        folder = self.base / 'made'
        first = next(one for one in bill_cards.cards_of(folder) if one['kind'] == 'own')
        for one in bill_cards.cards_of(folder):
            bill_cards.answer(folder, one['id'], 'Ada Reed', True)
        self.assertEqual(bill_cards.problems(folder), [])
        self.facts['image_led'].setdefault('wide_headline', {})['youtube'] = 'Staff were fired.'
        self.drawn()
        held = bill_cards.problems(folder)
        self.assertTrue(any('Staff were fired.' in line for line in held), held)
        with self.assertRaisesRegex(ValueError, 'a changed word or picture is a new card'):   # the id a reader noted before the words changed
            bill_cards.answer(folder, first['id'], 'Ada Reed', True)

    def test_a_piece_with_a_stand_in_address_is_refused(self):
        for address in ('https://weraveyou.com/x', 'https://deezer.com/x', 'https://cases.stretto.com/x.pdf', 'https://example.com/board', 'https://www.example.org/a/b', 'https://news.test/board',
                        'http://localhost/board', 'https://fortune.com/todo', 'https://fortune.com/xxx', 'https://fortune.com/...', 'https://...'):
            with self.subTest(address):
                self.facts['sources']['s1'][1] = address
                self.refused('stands in for the page')
        for address in ('https://fortune.com/2026/04/09/board/', 'https://x.com/klarnaseb/status/1896698293759230429', 'https://clevelandart.org/art/1968.30.a', 'https://en.wikipedia.org/wiki/X', 'https://www.legislation.gov.uk/ukpga/1998/42/section/6', 'https://www.mckinsey.com/', 'our-test.csv'):
            self.assertIsNone(cover_facts.stand_in(address), address)


class Slides(unittest.TestCase):
    def test_every_field_a_slide_prints_is_on_a_card_or_the_fixed_list(self):
        """The whole filled deck of the carousel tests, page by page, with one line more in each template."""
        bc = carousel.bc
        facts = carousel.facts()
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for slide in bc.slides(facts, base, 'piece-nb'):
            page = bc.document(slide, facts, '#FF6A4D', 0)
            claims = bc.claims_on(slide, facts, page.replace('</body>', '<p>A line nobody asked about</p></body>'))
            self.assertIn('A line nobody asked about', own(claims), slide['template'])
            # What is printed and what the cards hold, side by side.
            for line in bill_printed.lines(page):
                shown = json.dumps(claims, ensure_ascii=False)
                held = bill_printed.key(line) in bill_printed.key(shown) or bill_printed.fixed(line)
                number = slide.get('why') and line == str(slide['why']['n'])
                self.assertTrue(held or number, f'{slide["template"]}: {line}')


class TheCard(unittest.TestCase):
    """What a card tells the person who reads it."""

    def test_a_quote_is_shown_with_the_line_that_signs_it(self):
        one = bill_cards.card('quote', 'It is a game', 'It is a game', FORTUNE, 'https://fortune.com/2026/04/09/board/', credit='Zuckerberg, Fortune, 9 April 2026')
        said = bill_cards.in_words(bill_cards.gather([('a.png', 'a' * 64, [one])])[0])
        self.assertIn('signed:   Zuckerberg, Fortune, 9 April 2026', said)
        self.assertIn("Are these this person's own words, in this place, on this date?", said)
        self.assertIn('Zuckerberg, Fortune, 9 April 2026', bill_cards.as_html(bill_cards.gather([('a.png', 'a' * 64, [one])])))
        self.assertNotEqual(bill_cards.identity(one), bill_cards.identity({**one, 'credit': 'Fortune, 9 April 2026'}))

    def test_a_limit_that_differs_or_is_left_out_is_pointed_at(self):
        half = 'Deezer: AI-made tracks passed 50% of the new music uploaded every day'
        for printed, recorded, expect in (
                ('60 trillion tokens in 30 days', SENTENCE, 'says "exceeded" of 60 trillion tokens, and the printed words leave it out'),
                ('Under 60 trillion tokens in 30 days', SENTENCE, 'printed words say "Under" of 60 trillion tokens, and the recorded sentence says "exceeded"'),
                ('Nearly 60 trillion tokens in 30 days', SENTENCE, '"Nearly" of 60 trillion'),
                ('About 60 trillion tokens in 30 days', SENTENCE, '"About"'), ('At least 60 trillion tokens', SENTENCE, '"At least"'), ('Up to 60 trillion tokens', SENTENCE, '"Up to"'),
                ('Over 60 trillion tokens for each Meta employee', SENTENCE, '"each"'), ('Over 60 trillion tokens by one Meta employee', SENTENCE, '"one"'),
                ('Over 60 trillion tokens per person', SENTENCE, '"per"'), ('Over 60 trillion tokens from all staff', SENTENCE, '"all"'),
                ('50% AI of the new music', half, '"passed"'), ('$20 for the board', 'It costs $20 each for the board', '"each"'),
                ('Almost 40 staff left', 'More than 40 staff left', '"Almost"')):
            with self.subTest(printed):
                doubts = ' '.join(bill_cards.card('figure', printed, recorded, FORTUNE, 'https://fortune.com/2026/04/09/board/')['doubts'])
                self.assertIn(expect, doubts)
        for printed, recorded in (('Over 60 trillion tokens in 30 days', SENTENCE), ('More than 60 trillion tokens', SENTENCE), ('Over 50% of the new music', half),
                                  ('60 trillion tokens, per Fortune', '60 trillion tokens went by'), ('Under 40 staff', 'Fewer than 40 staff left'), ('1 in 3 staff', 'One in three staff left'),
                                  ('40 staff talked about the board', '40 staff talked about the board')):
            with self.subTest(printed):
                self.assertEqual(bill_cards.card('figure', printed, recorded, FORTUNE, 'https://fortune.com/2026/04/09/board/')['doubts'], [])

    def test_our_numbers_takes_the_words_its_own_refusal_names(self):
        for text in ('Sign for a year and they stop', 'Do it twice', 'Read it for five minutes', 'A dozen ways to say it', 'The two of you', '3 things to do tomorrow', 'Pay by the month for 6 months',
                     'Half of it is free', 'It takes a week', 'Save $20 a month', 'One in five will', 'Try it daily for 30 days', 'It is 10x faster'):
            with self.subTest(text):
                try:
                    bill_truth.loose(text, [], 'the headline')
                except bill_truth.Untrue as error:
                    named = re.search(r'list its words in our_numbers: "([^"]+)"', str(error))
                    self.assertIsNotNone(named, str(error))
                    listed = bill_truth.ours({'our_numbers': [found for found in re.findall(r'list its words in our_numbers: "([^"]+)"', str(error))]})
                    while True:   # one refusal names one number; a line may have two
                        try:
                            bill_truth.loose(text, [], 'the headline', ours=listed)
                            break
                        except bill_truth.Untrue as more:
                            also = re.search(r'list its words in our_numbers: "([^"]+)"', str(more))[1]
                            self.assertNotIn(also, listed, 'listing the very words did not help')
                            listed = bill_truth.ours({'our_numbers': [*listed, also]})

    def test_the_marks_stand_one_to_a_line_with_a_doubt_only_about_another_company(self):
        self.assertIsNone(bill_truth.check_mark('Then three companies backed down', 'Meta', 'logos', ['Duolingo', 'Amazon']))
        claims = [bill_cards.card('mark', name, adds=[name]) for name in ('Meta', 'Duolingo', 'Amazon')]
        one, = bill_cards.gather([('slide-05.png', 'a' * 64, claims)])
        self.assertEqual(one['doubts'], [])
        said = bill_cards.in_words(one).splitlines()
        self.assertEqual([line.strip() for line in said if line.strip().startswith('- ')], ['- Meta, on slide-05.png', '- Duolingo, on slide-05.png', '- Amazon, on slide-05.png'])
        with self.assertRaises(bill_truth.Untrue):
            bill_truth.check_mark('Google paid for it', 'Meta', 'logos')

    def test_a_front_page_is_pointed_at(self):
        doubts = bill_cards.card('figure', '32% of firms', '32% of firms skipped it', 'McKinsey, 25 August 2026: The State of AI', 'https://www.mckinsey.com/')['doubts']
        self.assertIn('front page', ' '.join(doubts))


class TheReader(unittest.TestCase):
    """Answering is quick, and it is still one person reading one card."""

    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        patched = unittest.mock.patch.object(bill_cards, 'DRAWN', self.base / 'drawn')
        patched.start()
        self.addCleanup(patched.stop)

    def picture(self, name, claims, colour):
        Image.new('RGB', (108, 135), colour).save(self.base / name)
        bill_cards.beside(self.base / name, claims)

    def test_a_sitting_takes_one_name_and_an_answer_a_card(self):
        figure = bill_cards.card('figure', 'Over 60 trillion tokens', SENTENCE, FORTUNE, 'https://fortune.com/2026/04/09/board/')
        self.picture('a.png', [figure, bill_printed.card(['They gamed it.'])], '#FF6A4D')
        self.picture('b.png', [figure, bill_printed.card(['They faked it.'])], '#7EF0C0')
        self.assertEqual(len(bill_cards.cards_of(self.base)), 2)
        out = io.StringIO()
        said = iter(['maybe', 'n', '', 'the page says 74', 's'])
        with contextlib.redirect_stdout(out):
            bill_cards.sit(self.base, 'Ada Reed', ask=lambda prompt: next(said))
        rows = bill_cards.answers_of(self.base)
        self.assertEqual([(row['answer'], row['by'], row.get('why')) for row in rows], [('no', 'Ada Reed', 'the page says 74')])
        with contextlib.redirect_stdout(out):
            bill_cards.sit(self.base, 'Ada Reed', ask=lambda prompt: 'y')
        # The card answered no is asked again only when the piece is corrected, so the sitting says it stands.
        self.assertEqual(len(bill_cards.answers_of(self.base)), 2)
        self.assertIn('a.png, b.png', out.getvalue())
        with self.assertRaisesRegex(ValueError, 'names nobody'):
            bill_cards.sit(self.base, 'the editor', ask=lambda prompt: 'y')

    def test_a_sitting_needs_a_person_at_a_keyboard(self):
        self.picture('a.png', [bill_printed.card(['They gamed it.'])], '#FF6A4D')
        with unittest.mock.patch.object(sys, 'stdin', io.StringIO('y\ny\ny\n')), contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit):
            bill_cards.main([str(self.base), '--sit', '--by', 'Ada Reed'])
        self.assertIn('keyboard', said.getvalue())
        self.assertEqual(bill_cards.answers_of(self.base), [])

    def test_the_page_has_each_card_once_and_a_held_set_is_never_all_answered(self):
        figure = bill_cards.card('figure', 'Over 60 trillion tokens', SENTENCE, FORTUNE, 'https://fortune.com/2026/04/09/board/')
        for name, colour in (('a.png', '#FF6A4D'), ('b.png', '#7EF0C0')):
            self.picture(name, [figure], colour)
        with tempfile.TemporaryDirectory() as away:
            page = bill_cards.page(self.base, Path(away) / 'review.html').read_text(encoding='utf-8')
            self.assertEqual(page.count('class="sources"'), 1)
            self.assertRegex(page, r'Printed on.*a\.png, b\.png')
            held = self.base / 'held'
            held.mkdir()
            (held / 'covers.json').write_text(json.dumps({'look': 'news-bill', 'status': 'failed', 'files': [], 'cards': [], 'issues': ['youtube: the quote is too long.']}), encoding='utf-8')
            page = bill_cards.page(held, Path(away) / 'held.html').read_text(encoding='utf-8')
            self.assertNotIn('All answered', page)
            self.assertIn('Nothing is drawn', page)
            self.assertIn('the quote is too long', page)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(bill_cards.main([str(held)]), 1)
            self.assertNotIn('Every card is answered', out.getvalue())


class OtherMakers(unittest.TestCase):
    def test_a_landing_with_no_figure_is_shown_and_names_nobody_he_does_not(self):
        from velib import compile as ve_compile
        words = [{'w': word} for word in 'Staff were ranked by use. So they gamed the board.'.split()]
        claims = []
        ve_compile.landing_said([{'landing': {'shows': 'Whatever you count, people learn to make', 'open_question': 'What do you count?'}}], words, claims)
        self.assertEqual(own(claims), ['Whatever you count, people learn to make', 'What do you count?'])
        with self.assertRaisesRegex(ValueError, 'names Google'):
            ve_compile.landing_said([{'landing': {'shows': 'Google staff faked it', 'open_question': 'What do you count?'}}], words, [])

    def test_an_article_figures_title_and_notes_are_shown(self):
        import figure_check
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / 'article.md').write_text('A family was sent a hospital bill for $195,000. It came down to $33,000 after they read it line by line.\n', encoding='utf-8')
            (base / 'figure.html').write_text('<html><head><title>x</title><link rel="stylesheet" href="figure-news-bill.css"><meta name="figure-article" content="article.md"></head>'
                                              '<body><div class="wrap"><h1>Read the bill</h1><div class="lab">The hospital bill</div><div class="n">$195,000</div><p class="small">Read it line by line</p></div></body></html>', encoding='utf-8')
            said = own(figure_check.claims(base / 'figure.html'))
            self.assertIn('Read the bill', said)
            self.assertIn('Read it line by line', said)
            self.assertNotIn('$195,000', ' '.join(said))

    def test_the_weekly_emails_headings_are_shown_and_hold_the_file(self):
        import edition
        import send
        package = json.loads((ROOT / 'tests/fixtures/edition/week-2026-11-09/edition.json').read_text(encoding='utf-8'))
        package.pop('_about', None)
        with tempfile.TemporaryDirectory() as folder:
            folder, drawn = Path(folder) / 'made', Path(folder) / 'drawn'
            folder.mkdir()
            draft, page = folder.parent / 'draft.json', folder / 'edition.preview.html'
            draft.write_text(json.dumps(package), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(bill_cards, 'DRAWN', drawn):
                self.assertEqual(edition.main(['render', str(draft), '--out', str(page), '--look', 'news-bill']), 0)
                one, = bill_cards.cards_of(folder)
                said = [row['words'] for row in one['lines']]
                self.assertIn(package['subject'], [bill_printed.plain(line) for line in said])
                for head in edition.config()['section_heads'].values():
                    self.assertNotIn(head, said)
                with self.assertRaisesRegex(send.SendError, 'no reader has answered this card'):
                    send.plan(Path(folder), '3 Posts/2026-11-14 Sat mind.the.gap - Brain Food/0 Publish', 'the edition')
                bill_cards.answer(folder, one['id'], 'Ada Reed', True)
                send.plan(Path(folder), '3 Posts/2026-11-14 Sat mind.the.gap - Brain Food/0 Publish', 'the edition')
                # The plain preview is asked nothing.
                edition.main(['render', str(draft), '--out', str(Path(folder) / 'plain.html')])
            self.assertIsNone(bill_cards.stated(Path(folder) / 'plain.html'))

    def test_the_manifest_refuses_a_picture_of_this_look_with_no_receipt(self):
        import piece_manifest
        with tempfile.TemporaryDirectory() as folder, unittest.mock.patch.object(bill_cards, 'DRAWN', Path(folder) / 'drawn'):
            base = Path(folder)
            Image.new('RGB', (108, 192), '#FF6A4D').save(base / 'cover.png')
            bill_cards.mark(base / 'cover.png', [bill_printed.card(['They gamed it.'])])
            import hashlib
            row = {'name': 'vertical_cover', 'sha256': hashlib.sha256((base / 'cover.png').read_bytes()).hexdigest()}
            # Its file is beside the record, by name or not: the mark inside it says what it is.
            self.assertRegex(' '.join(piece_manifest.reader_problems({'assets': [{**row, 'file': 'cover.png'}]}, base)), 'its receipt is not beside it')
            self.assertRegex(' '.join(piece_manifest.reader_problems({'assets': [row]}, base)), 'its receipt is not beside it')


if __name__ == '__main__':
    unittest.main()
