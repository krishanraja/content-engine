"""Trick inputs for the News Bill look: every value it prints or draws, given to the real makers wrong.

Two rounds of judges each found another way for a wrong thing to pass, so this file follows the table "Every value it
prints" in docs/ve/cards/library/NEWS-BILL.md row by row, and not the examples they happened to try: the figure, the whole
it is drawn out of, its unit, a date, an outlet, a quote, a highlight, a company's mark, a picture and its licence, on the
covers, the slides, the article figures and a cut's landing. (The landing card's own setting is billLanding.test.ts.)

Each trick goes through the whole maker (make_covers.build, bill_carousel.build, render_figure's own check, the cut's
compiler), never only the function that should catch it. What must not pass is refused; what no program can settle is put
to a person in words; and what is allowed is drawn and read back from its pixels. A new way for a wrong thing to pass is a
new row here.
Runs in CI's browser job; without Playwright it skips here and fails there."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('scripts', 'scripts/library', 'scripts/covers', 'scripts/pages')]
import bill_carousel as bc
import figure_check
import make_covers
from velib import compile as ve_compile

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get('CI'):
        raise

QUOTE = 'A worker built a board so the team can compete to be the top user'
EVIDENCE, FIGURE = {'wide': 'number', 'vertical': 'figure'}, {'wide': 'evidence', 'vertical': 'receipt'}   # what was published last
RECORD = {'file': 'scene.png', 'artist': 'Ada Reed', 'license': 'CC0 1.0', 'file_page': 'https://example.org/scene'}


def mark(path, solid=False):
    """A company's mark as the logo files keep them: a shape on a clear ground, or one with a ground of its own."""
    image = Image.new('RGBA', (400, 300), (255, 255, 255, 255 if solid else 0))
    ImageDraw.Draw(image).ellipse((40, 40, 260, 260), fill=(20, 20, 20, 255))
    image.save(path)


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class Tricks(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.base / 'logos').mkdir()
        for name in ('meta', 'google', 'krafton'):
            mark(self.base / f'logos/{name}.png')
        mark(self.base / 'logos/solid.png', solid=True)
        Image.new('RGB', (1600, 900), '#DDE6EC').save(self.base / 'scene.png')
        # A subject that stands from near the top of its photograph to the foot of it.
        tall = Image.new('RGB', (1000, 1300), '#DDE6EC')
        ImageDraw.Draw(tall).rectangle((420, 90, 580, 1300), fill='#7A2230')
        tall.save(self.base / 'tall.png')
        self.facts = {
            'subchannel': 'mind.the.gap', 'date': '2026-11-13', 'piece_id': 'story', 'headline': 'Piece',
            'sources': {'s1': [f'The Journal, 9 April 2026: {QUOTE}', 'https://example.org/board'],
                        's2': ['CNBC, 27 October 2026: A memo to the engineers', 'https://example.org/memo']},
            'cover': {'headline': ['Staff were ranked by use.', 'They gamed it.'],
                      'proof': {'source': 's1', 'tag': 'Journal', 'alt': f'The Journal, 9 April 2026: {QUOTE}'}},
            'thumbs': {'headline': ['THEY FAKED', 'THE USE']},
            'image_led': {'figure': {'value': ['60', 'trillion'], 'caption': 'tokens in 30 days on one board', 'source': 's1'},
                          'wide_headline': {'youtube': 'They faked it.'}, 'proof_caption': 'The Journal, 9 April 2026',
                          'proof_mark': 'the top user', 'proof_quote': QUOTE, 'proof_quote_wide': 'the team can compete to be the top user',
                          'stills': {'existing': dict(RECORD)}, 'previous_published': {'families': FIGURE}}}

    # ---- the makers
    def cover(self, change=None, last=FIGURE, systems=('vertical',)):
        """The receipt of a real build, or the words it was refused with."""
        facts = copy.deepcopy(self.facts)
        facts['image_led']['previous_published']['families'] = last
        if change:
            change(facts)
        (self.base / 'cover-facts.json').write_text(json.dumps(facts), encoding='utf-8')
        self.out = Path(tempfile.mkdtemp(dir=self.base))
        try:
            return make_covers.build(self.base, self.out, list(systems), look='news-bill')
        except ValueError as error:
            return {'status': 'refused', 'issues': [str(error)], 'warnings': []}

    def slides(self, library, change=None):
        """(records, '') of a real draw, or ([], the words it was refused with)."""
        facts = copy.deepcopy(self.facts)
        # A set runs whole and in its order, so a trick is one slide of a set that is otherwise sound.
        facts['library'] = {'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
                            'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days on one board in the office',
                                                  'data': {'rows': [{'n': 60}], 'source': 's1'}},
                            'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                            'carousel-nb-close': {'body_1': 'Whatever you count, people learn to make.', 'label_1': 'makeyourmindup.ai'}, **library}
        why = [{'headline_1': 'Nobody needed the tasks, only the tokens', 'body_1': 'The chart counted use.'},
               {'headline_1': 'Then the firm backed down', 'body_1': 'It shut the board.'}]
        given = facts['library'].get('carousel-nb-why', [])
        facts['library']['carousel-nb-why'] = given + why[len(given):]
        if change:
            change(facts)
        path = self.base / 'cover-facts.json'
        path.write_text(json.dumps(facts), encoding='utf-8')
        self.out = Path(tempfile.mkdtemp(dir=self.base))
        try:
            return bc.build(path, 'piece-nb', self.out)[1], ''
        except bc.BillError as error:
            return [], str(error)

    def number(self, headline, body, data, change=None, source='The Journal, 9 April 2026'):
        return self.slides({'carousel-nb-chart': {'headline_1': headline, 'body_1': body, 'source': source, 'data': {'source': 's1', **data}}}, change)

    def quoted(self, change=None, quote=None, source='The Journal, 9 April 2026'):
        return self.slides({'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': source, **({'quote': quote} if quote else {})}}, change)

    def slide(self, index):
        return bc.slides(json.loads((self.base / 'cover-facts.json').read_text(encoding='utf-8')), self.base, 'piece-nb')[index]

    def refused(self, record, words):
        said = ' '.join(record['issues']) if isinstance(record, dict) else record[1]
        self.assertNotEqual(said, '', 'it was drawn')
        self.assertRegex(said, words)

    def pixels(self, name):
        with Image.open(next(self.out.rglob(name))) as image:
            return image.convert('RGB')

    # ---- a figure, its whole and its unit
    def test_a_bar_draws_the_headlines_own_figure(self):
        self.refused(self.number('40%', 'of staff said yes, and 9% said no, in one survey', {'rows': [{'n': 9}]}), 'the headline says 40%')
        self.refused(self.number('40 staff', 'of the 60 who used the board quit it', {'rows': [{'n': 55, 'label': '55 staff'}], 'of': 60}), 'number of its own')
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': '40 of 60 staff quit it', 'body_1': 'And 9 of them came back.',
                                                      'data': {'rows': [{'n': 9}], 'of': 60, 'source': 's1'}}]}), 'the headline says 40')

    def test_a_whole_is_one_the_slide_states(self):
        self.refused(self.number('40 staff', 'of the 60 staff who used the board', {'rows': [{'n': 40}], 'of': 50}), 'do not state 50')
        self.refused(self.number('2 blocked', 'of the apps it was asked about', {'rows': [{'n': 2}], 'of': 6}), 'do not state 6')
        self.refused(self.number('40 staff', 'left in 30 days, or 60 weeks, of the team', {'rows': [{'n': 40}], 'of': 60}), 'do not state 60')

    def test_a_part_and_its_whole_are_counted_in_one_unit(self):
        self.refused(self.number('40 million', 'of the 60 thousand who used the board', {'rows': [{'n': 40}], 'of': 60}), 'not counted in one unit')
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'Then the costs moved', 'body_1': 'From $40 billion to 9%.',
                                                      'data': {'rows': [{'n': 40, 'label': 'Before'}, {'n': 9, 'label': 'After'}], 'of': 40, 'source': 's1'}}]}), 'percentages and some are counts')

    def test_a_scale_says_the_unit_the_words_say(self):
        records, said = self.number('40 million', 'of the 60 million who used the board', {'rows': [{'n': 40}], 'of': 60})
        self.assertEqual(said, '')
        self.assertIn('60 million', bc.document(self.slide(0), self.facts, '#FF6A4D'))
        self.assertTrue(any('compare the drawing with the words: 40 drawn out of 60 million' in line for line in bc.look_at(records)))

    def test_a_decimal_figure_is_drawn_as_a_number_and_never_as_blocks(self):
        for value, n in (('$2.7 billion', 2.7), ('5.4%', 5.4), ('\\u00a31.25 million'.encode().decode('unicode_escape'), 1.25)):
            with self.subTest(value):
                records, said = self.number(value, 'is what the board cost the firm in one year of use', {'rows': [{'n': n}]})
                self.assertEqual((said, len(records)), ('', 5))

    def test_more_than_all_and_a_rise_are_never_a_share_of_a_bar(self):
        for value, n in (('150%', 150), ('30% more', 30), ('+7%', 7)):
            with self.subTest(value):
                records, said = self.number(value, 'sales in the first year after the firm brought in the board', {'rows': [{'n': n}]}, source='The Journal, April 2026')
                self.assertEqual((said, len(records)), ('', 5))
                slide = self.slide(0)
                self.assertEqual(slide['data']['of'], n)
                self.assertNotIn('data-scale', bc.document(slide, self.facts, '#FF6A4D').split('<script>')[0])

    def test_a_figure_names_its_source_and_a_person_compares_it(self):
        self.refused(self.cover(lambda f: f['image_led']['figure'].pop('source')), 'names no source|value, caption, source')
        record = self.cover()
        self.assertEqual((record['status'], record['issues']), ('passed', []))
        self.assertTrue(any(line.startswith('compare this figure with the source: "60 trillion tokens in 30 days on one board", from https://example.org/board')
                            for line in record['warnings']), record['warnings'])
        records, _ = self.number('60 trillion', 'tokens in 30 days on one board in the office', {'rows': [{'n': 60}]})
        self.assertTrue(any('compare this figure with the source: "60 trillion tokens in 30 days' in line for line in bc.look_at(records)))

    def test_a_figure_is_in_its_sources_own_magnitude_and_currency(self):
        def recorded(title): return lambda f: f['sources']['s1'].__setitem__(0, f'The Journal, 9 April 2026: {title}')
        self.refused(self.cover(recorded('Staff used 60 billion tokens in 30 days')), "says 60 trillion, and its source's recorded entry says 60 billion")
        self.refused(self.number('$600,000', 'a year is what the contract cost the firm', {'rows': [{'n': 600000}]}, recorded('The contract cost \u20ac600,000 a year')),
                     'recorded entry says \u20ac600,000')

    # ---- an outlet and a date
    def test_the_words_name_no_outlet_but_the_sources(self):
        self.refused(self.cover(lambda f: f['image_led']['figure'].update(caption='tokens in 30 days on one board, per CNBC')), 'CNBC')
        self.refused(self.number('60 trillion', 'tokens in 30 days on one board, per CNBC', {'rows': [{'n': 60}]}), 'CNBC')

    def test_a_date_is_read_whole_however_it_is_written(self):
        entry = {'title': QUOTE, 'producer': 'The Journal', 'published': '2026-04-09', 'url': 'https://example.org/board'}
        wrong = lambda line: lambda f: (f['sources'].update(s1=entry), f['image_led'].update(proof_caption=line))
        for line, words in (('The Journal, 3 March 2026', 'not one the source'), ('The Journal, 10 April 2026', 'not one the source'), ('The Journal, 2026-04-10', 'not one the source'),
                            ('The Journal, 09/04/2026', 'one day to one reader'), ('The Journal, 31 April 2026', 'not a day in any calendar')):
            with self.subTest(line):
                self.refused(self.cover(wrong(line), EVIDENCE), words)
        self.refused(self.quoted(lambda f: f['sources'].update(s1=entry), source='The Journal, 3 March 2026'), 'not one the source')
        for line in ('The Journal, 9th April 2026', 'The Journal, April 2026'):
            with self.subTest(line):
                record = self.cover(wrong(line), EVIDENCE)
                self.assertEqual((record['status'], record['issues']), ('passed', []))

    def test_a_line_says_no_more_than_the_source_entry_does(self):
        def month(f): f['sources']['s1'][0] = f'The Journal, April 2026: {QUOTE}'
        self.refused(self.cover(month, EVIDENCE), 'says more than the source')
        def undated(f): f['sources']['s1'][0] = f'The Journal: {QUOTE}, a board that shut on 9 April 2026'
        self.refused(self.cover(undated, EVIDENCE), 'cannot be checked')

    # ---- a quote and its highlight
    def test_a_quote_is_cut_between_words_and_never_turned_round(self):
        def wide(quote, short, clause):
            def change(f):
                f['cover']['proof']['alt'] = f'The Journal, 9 April 2026: {quote}'
                f['image_led'].update(proof_quote=quote, proof_quote_wide=short, proof_mark=clause)
            return change
        for quote, short in (('A judge said the board was unlawful and it was shut in a week', 'lawful and it was shut in a week'),
                             ('A judge said the board was unlawful and it was shut in a week', 'the board was un'),
                             ('A judge said the board was not lawful and it was shut in a week', 'lawful and it was shut in a week')):
            with self.subTest(short):
                self.refused(self.cover(wide(quote, short, 'shut in' if 'shut in' in short else 'the board'), EVIDENCE, ('wide',)), 'inside a word|turns the meaning round')

    def test_a_quote_shortened_on_a_slide_says_so(self):
        records, said = self.quoted(quote={'words': 'the team can compete to be the top user', 'source': 's1', 'mark': 'the top user'})
        self.assertEqual(said, '')
        self.assertTrue(any('the quote is shortened to' in line and QUOTE in line for line in bc.look_at(records)), bc.look_at(records))
        slide = self.slide(1)
        self.assertIn('\u201c\u2026the team can compete', bc.document(slide, self.facts, '#FF6A4D'))
        self.refused(self.quoted(quote={'words': 'he team can compete to be the top user', 'source': 's1', 'mark': 'the top user'}), 'inside a word')

    def test_a_quote_that_opens_mid_sentence_with_no_longer_line_is_put_to_a_person(self):
        def cut(f):
            f['sources']['s1'][0] = 'The Journal, 9 April 2026'
            f['cover']['proof']['alt'] = 'The Journal, 9 April 2026: a board so the team can compete to be the top user'
            f['image_led'].update(proof_quote='built a board so the team can compete to be the top user')
            f['image_led'].pop('proof_quote_wide')
        record = self.cover(cut, EVIDENCE)
        self.assertTrue(any('opens in the middle of a sentence ("built ...")' in line for line in record['warnings']), record['warnings'])
        records, said = self.quoted(cut)
        self.assertEqual(said, '')
        self.assertTrue(any('opens in the middle of a sentence' in line for line in bc.look_at(records)), bc.look_at(records))

    def test_a_highlight_is_whole_words(self):
        said = 'Staff said the AI board was a game and nobody wanted to lose it'
        def change(f):
            f['cover']['proof']['alt'] = f'The Journal, 9 April 2026: {said}'
            f['image_led'].update(proof_quote=said, proof_mark='AI')
            f['image_led'].pop('proof_quote_wide')
        record = self.cover(change, EVIDENCE)
        self.assertEqual((record['status'], record['issues']), ('passed', []))
        records, words = self.quoted(quote={'words': said, 'source': 's1', 'mark': 'AI'})
        self.assertEqual(words, '')
        page = bc.document(self.slide(1), self.facts, '#FF6A4D')
        self.assertIn('the <span class="mk">AI</span> board', page)
        self.refused(self.quoted(quote={'words': 'Staff said it was a game that nobody wanted to lose', 'source': 's1', 'mark': 'ai'}), 'inside|must be words')

    # ---- a company's mark
    def test_no_company_stands_beside_words_about_another(self):
        def google(f):
            f['cover']['rows'] = [{'name': 'Meta', 'logo': 'logos/meta.png'}]
            f['thumbs']['headline'] = ['GOOGLE FAKED', 'THE USE']
            f['image_led']['figure'].update(caption="words in 30 days fed to Google's Gemini")
        record = self.cover(google)
        self.assertEqual(record['status'], 'passed', record['issues'])
        self.assertFalse(any(row.get('logos') for row in record['files']), [row.get('logos') for row in record['files']])
        self.refused(self.cover(lambda f: (google(f), f['image_led'].update(logo_names=['Meta']))), "the mark is Meta's and the words beside it name Google")
        tools = lambda f: f.update(tools=[{'name': 'Meta', 'logo': 'logos/meta.png'}])
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'Google backed down', 'body_1': 'It said so on Friday.', 'logos': ['Meta']}]}, tools), "the mark is Meta's")

    def test_a_mark_beside_words_that_name_nobody_is_put_to_a_person(self):
        record = self.cover(lambda f: f['cover'].update(rows=[{'name': 'Meta', 'logo': 'logos/meta.png'}]))
        self.assertTrue(any(row.get('logos') for row in record['files']))
        self.assertTrue(any('the Meta mark stands beside words that do not name Meta' in line for line in record['warnings']), record['warnings'])

    def test_a_logo_file_is_that_companys_and_has_a_clear_ground(self):
        self.refused(self.cover(lambda f: (f['cover'].update(rows=[{'name': 'Meta', 'logo': 'logos/google.png'}]))), "which is Google's")
        self.refused(self.cover(lambda f: (f['cover'].update(rows=[{'name': 'Krafton', 'logo': 'logos/solid.png'}]))), 'one solid block')
        tools = lambda f: f.update(tools=[{'name': 'Krafton', 'logo': 'logos/solid.png'}])
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'Krafton backed down', 'body_1': 'It said so on Friday.', 'logos': ['Krafton']}]}, tools), 'one solid block')

    # ---- a picture and its licence
    def test_a_licence_in_doubt_is_no_licence(self):
        for doubt in ('Public domain? unknown', 'Public domain (disputed)', 'CC0 requested, not granted', 'public domain claimed; Getty owns it',
                      'Public domain claimed, not confirmed', 'probably CC0 1.0', 'not CC BY 4.0', 'CC BY 4.0 pending'):
            with self.subTest(doubt):
                self.refused(self.cover(lambda f: f['image_led']['stills']['existing'].update(license=doubt)), 'licence|license')
        photo = lambda **own: {'carousel-nb-why': [{'headline_1': 'They gamed it by hand', 'body_1': 'Nobody needed the tasks.'}],
                               'images': {'carousel-nb-why': [{'photo_1': {'src': 'scene.png', **{key: value for key, value in RECORD.items() if key != 'file'}, **own}}, {}]}}
        self.refused(self.slides(photo(license='Public domain (disputed)')), 'licence|license')
        records, said = self.slides(photo(license='CC-BY-4.0'))
        self.assertEqual(said, '')
        self.assertTrue(any('open https://example.org/scene and check that it gives this picture as "Photo: Ada Reed, CC BY 4.0"' in line for line in bc.look_at(records)), bc.look_at(records))

    # ---- the letters
    def clear_rows(self, image, left, right):
        """The runs of rows with no ink between the first and the last inked row of a column of the page."""
        ink = [any(sum(image.getpixel((x, y))) < 90 for x in range(left, right, 2)) for y in range(image.height)]
        first, last = ink.index(True), len(ink) - 1 - ink[::-1].index(True)
        runs, at = [], None
        for y in range(first, last + 1):
            if not ink[y]:
                at = y if at is None else at
            elif at is not None:
                runs.append((at, y))
                at = None
        return runs

    def test_an_accent_touches_no_line_over_it(self):
        def named(f):
            f['thumbs']['headline'] = ['THE MAKERS', 'OF NESTL\u00c9 \u00c5DE']
            f['image_led']['proof_quote'] = QUOTE
        record = self.cover(named, EVIDENCE)
        self.assertEqual((record['status'], record['issues']), ('passed', []))
        image = self.pixels('cover-1080x1920.png')
        lines = next(row for row in record['files'] if row['format'] == 'vertical')
        text = [r for r in lines['regions'] if r['role'] == 'text'][:2]
        # Between the foot of the first line and the top of the accents on the second there are rows with no ink at all.
        self.assertGreater(text[1]['top'], text[0]['bottom'])
        gap = [y for y in range(int(text[0]['bottom']) - 2, int(text[1]['top']) + 3) if not any(sum(image.getpixel((x, y))) < 90 for x in range(80, 1000, 2))]
        self.assertGreaterEqual(len(gap), 3)
        records, said = self.slides({'carousel-nb-why': [{'headline_1': 'What the makers of Nestl\u00e9 \u00c5de gamed', 'body_1': 'Nobody needed the tasks.'}]})
        self.assertEqual(said, '')
        self.assertEqual(len(records), 5)

    def test_every_letter_is_one_the_typefaces_have(self):
        self.refused(self.cover(lambda f: f['image_led']['figure'].update(caption='tokens in 30 days in \u6df1\u5733 on one board')), 'has no "\u6df1"')
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'They gamed it \U0001F916 now', 'body_1': 'Nobody needed the tasks.'}]}), 'has no')

    # ---- the picture
    def test_a_tall_subject_is_never_cut_in_two_by_the_words(self):
        record = self.cover(lambda f: f['image_led']['stills']['existing'].update(file='tall.png'))
        self.assertEqual(record['status'], 'passed', record['issues'])
        image = self.pixels('cover-1080x1920.png')
        self.assertEqual({image.getpixel((x, y)) for x in range(0, 1080, 20) for y in range(0, 290, 10)}, {(255, 106, 77)})
        self.assertGreater(image.getpixel((540, 1500))[0], image.getpixel((540, 1500))[1] + 40)   # the subject, whole, under the words

    # ---- what a set says twice, or in two sizes
    def test_a_sets_numbered_slides_hold_one_size(self):
        records, said = self.slides({'carousel-nb-why': [{'headline_1': 'They gamed it by hand', 'body_1': 'Nobody needed the tasks, only the tokens.'},
                                                         {'headline_1': 'Then the firm stopped', 'body_1': 'It shut the board.'}],
                                     'images': {'carousel-nb-why': [{}, {'photo_1': {**{key: value for key, value in RECORD.items() if key != 'file'}, 'src': 'tall.png'}}]}})
        self.assertEqual(said, '')
        tops = []
        for name in ('slide-04.png', 'slide-05.png'):
            image = self.pixels(name)
            tops.append(next(y for y in range(200, 900) if image.getpixel((4, y)) == (255, 106, 77)))
        self.assertEqual(tops[0], tops[1])

    # ---- an article figure
    def figure(self, card, heading='Half the target', source='The Journal, April 2026'):
        article = ('The Journal reported it in April 2026. Of the queries, 31% were off-task. Total queries fell by 30% once the target was halved. '
                   'The song reached number two in the chart.')
        (self.base / 'article.md').write_text(article, encoding='utf-8')
        path = self.base / 'figure.html'
        path.write_text('<!doctype html><html class="coral"><head><meta name="figure-form" content="scale"><meta name="figure-article" content="article.md">'
                        '<link rel="stylesheet" href="figure-news-bill.css"></head><body><div class="wrap">'
                        f'<h1>{heading}</h1><div class="card">{card}</div><div class="src">{source}</div></div></body></html>', encoding='utf-8')
        return figure_check.check(path), path

    def test_solid_ink_on_a_figure_is_the_number_beside_it(self):
        parts = '<div class="parts"><span>Off-task</span><span>The rest</span></div>'
        good, path = self.figure(f'<div class="big">31%</div><div class="bar"><i style="width:31%"></i></div>{parts}')
        self.assertEqual(good, [])
        self.assertTrue(any('31% were off-task' in line for line in figure_check.look_at(path)))
        for card, words in ((f'<div class="big">30%</div><div class="bar fall"><i style="width:70%"></i></div>{parts}', 'read one way'),
                            (f'<div class="big">30%</div><div class="bar"><i style="width:70%"></i></div>{parts}', 'no number beside it says so'),
                            ('<div class="big">31%</div><div class="bar"><i style="width:31%"></i></div>', 'does not name its two parts')):
            with self.subTest(words):
                self.assertRegex(' '.join(self.figure(card)[0]), words)

    def test_a_figures_largest_type_and_its_source_are_held_too(self):
        self.assertRegex(' '.join(self.figure('<div class="big">Number two</div>', 'The song reached number two')[0]), 'the headline already says it')
        self.assertRegex(' '.join(self.figure('<div class="big">31%</div>', source='Wired')[0]), 'names "Wired"')

    def test_a_figures_number_never_runs_off_its_page(self):
        # render_figure asks Node for playwright; Python's own copy of it carries the same browser on every machine.
        import playwright
        (self.base / 'node').mkdir()
        shutil.copytree(Path(playwright.__file__).parent / 'driver/package', self.base / 'node/playwright')
        env = {**os.environ, 'NODE_PATH': str(self.base / 'node')}
        for size, stands in ((200, True), (246, False)):
            _, path = self.figure(f'<div class="big" style="font-size:{size}px">Number two</div>')
            path.write_text(path.read_text(encoding='utf-8').replace('href="figure-news-bill.css"', f'href="{(ROOT / "scripts/pages/figure-news-bill.css").as_uri()}"'), encoding='utf-8')
            run = subprocess.run([shutil.which('node'), str(ROOT / 'scripts/pages/render_figure.mjs'), str(path), str(self.base / 'figure.png')], env=env, capture_output=True, text=True, encoding='utf-8')
            with self.subTest(size):
                self.assertEqual(run.returncode == 0, stands, run.stdout + run.stderr)
                if not stands:
                    self.assertRegex(run.stderr, r'"Number two" runs \d+ px past the page.s margin')

    # ---- a cut's landing
    def test_a_landing_states_no_figure_he_never_says(self):
        fixture = ROOT / 'fixtures/ve/my-test-19s'
        spec = json.loads((fixture / 'spec-v5.json').read_text(encoding='utf-8'))
        words = [dict(word, end_s=word['onset_s'] + .2) for word in json.loads((fixture / 'words.frames.json').read_text(encoding='utf-8'))]
        spec.setdefault('style', {})['look'] = 'news-bill'
        beat = spec['cuts']['proof-tall']['beats'][-1]
        beat.update(role='landing', landing={'shows': 'Seventy-three trillion tokens went on it.', 'open_question': 'What would you count?'})
        with self.assertRaisesRegex(ValueError, 'he never says in this cut'):
            ve_compile.compile_cut(copy.deepcopy(spec), 'proof-tall', words, fixture)
        beat['landing']['shows'] = 'Whatever you count, people learn to make.'
        props = ve_compile.compile_cut(copy.deepcopy(spec), 'proof-tall', words, fixture)
        self.assertEqual(props['beats'][-1]['landing']['shows'], beat['landing']['shows'])
        # The captions are the take's own words, in order, and nothing typed.
        self.assertEqual(' '.join(word['text'] for page in props['captions'] for word in page['words']).split(),
                         [word['word'] for word in words][:sum(len(page['words']) for page in props['captions'])])


if __name__ == '__main__':
    unittest.main()
