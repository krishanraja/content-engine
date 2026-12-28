"""Trick inputs for the News Bill look: every value it prints or draws, given to the real makers wrong.

Every round of judges found another way for a wrong thing to pass, and this file keeps them all, in the order of the table
"Every value it prints" in docs/ve/cards/library/NEWS-BILL.md: the figure, the whole it is drawn out of, its unit, a date,
an outlet, a quote, a highlight, a company's mark, a picture and its licence, on the covers, the slides, the article figures
and a cut's landing. (The landing card's own setting is billLanding.test.ts.) It remembers; tests/news_bill_property_test.py
searches for the ones nobody has met.

Each trick goes through the whole maker (make_covers.build, bill_carousel.build, render_figure's own check, the cut's
compiler), never only the function that should catch it. What must not pass is refused; what no program can settle is put
to a person in words; and what is allowed is drawn and read back from its pixels. A new way for a wrong thing to pass is a
new row here.
Runs in CI's browser job; without Playwright it skips here and fails there."""
import copy
import html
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
import bill_cards
import bill_carousel as bc
import figure_check
import make_covers
import news_bill
from velib import compile as ve_compile

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get('CI'):
        raise

QUOTE = 'A worker built a board so the team can compete to be the top user'
SENTENCE = 'In all, 60 trillion tokens went by in 30 days on one board in the office.'
EVIDENCE, FIGURE = {'wide': 'number', 'vertical': 'figure'}, {'wide': 'evidence', 'vertical': 'receipt'}   # what was published last
RECORD = {'file': 'scene.png', 'subject': [.38, .36, .24, .28], 'artist': 'Ada Reed', 'license': 'CC0 1.0', 'file_page': 'https://thejournalpaper.net/scene'}


def mark(path, solid=False):
    """A company's mark as the logo files keep them: a shape on a clear ground, or one with a ground of its own."""
    image = Image.new('RGBA', (400, 300), (255, 255, 255, 255 if solid else 0))
    ImageDraw.Draw(image).ellipse((40, 40, 260, 260), fill=(20, 20, 20, 255))
    image.save(path)


def says(facts, line):
    """One more sentence on record from the piece's first source."""
    entry, address = facts['sources']['s1']
    producer, title = entry.split(': ', 1)
    facts['sources']['s1'] = {'title': title, 'producer': producer, 'url': address, 'facts': [line]}


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class Tricks(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.base / 'logos').mkdir()
        for name in ('meta', 'google', 'krafton'):
            mark(self.base / f'logos/{name}.png')
        mark(self.base / 'logos/solid.png', solid=True)
        Image.new('RGB', (2400, 1600), '#DDE6EC').save(self.base / 'scene.png')
        desk = Image.new('RGB', (2400, 1350), '#E6E0DD')
        for x in range(90, 2400, 240):
            ImageDraw.Draw(desk).rectangle((x, 90, x + 135, 1260), fill='#7A2230')
        desk.save(self.base / 'desk.png')
        # A subject that stands from near the top of its photograph to the foot of it.
        tall = Image.new('RGB', (1000, 1300), '#DDE6EC')
        ImageDraw.Draw(tall).rectangle((420, 90, 580, 1300), fill='#7A2230')
        tall.save(self.base / 'tall.png')
        self.facts = {
            'subchannel': 'mind.the.gap', 'date': '2026-11-13', 'piece_id': 'story', 'headline': 'Piece',
            'sources': {'s1': [f'The Journal, 9 April 2026: {QUOTE}', 'https://thejournalpaper.net/board'],
                        's2': ['CNBC, 27 October 2026: A memo to the engineers', 'https://thejournalpaper.net/memo']},
            'cover': {'headline': ['Staff were ranked by use.', 'They gamed it.'],
                      'proof': {'source': 's1', 'tag': 'Journal', 'alt': f'The Journal, 9 April 2026: {QUOTE}'}},
            'thumbs': {'headline': ['THEY FAKED', 'THE USE']},
            'image_led': {'figure': {'value': ['60', 'trillion'], 'caption': 'tokens in 30 days on one board', 'source': 's1', 'sentence': SENTENCE},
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
                                                  'data': {'rows': [{'n': 60}], 'source': 's1', 'sentence': SENTENCE}},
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
        if change is None:   # a trick about the source's own record gives that record itself
            data = {'sentence': f'{headline} {body}', **data}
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
    def drawn(self, headline, body, n, whole=None, **more):
        """The number slide's page without its script, or the words it was refused with."""
        records, said = self.number(headline, body, {'rows': [{'n': n}], **({'whole': dict(zip(('words', 'number', 'unit'), whole))} if whole else {})}, **more)
        return ('', said) if said else (bc.document(self.slide(0), self.facts, '#FF6A4D').split('<script>')[0], '')

    def test_a_bar_draws_the_headlines_own_figure(self):
        self.refused(self.drawn('40%', 'of staff said yes, and 9% said no, in one survey', 9), 'the headline says 40%')
        self.refused(self.number('40 staff', 'of the 60 who used the board quit it', {'rows': [{'n': 40, 'label': 'staff'}]}), 'label is gone')
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': '40 of 60 staff quit it', 'body_1': 'And 9 of them came back.',
                                                      'data': {'rows': [{'n': 9}], 'source': 's1'}}]}), 'the headline says 40')

    def test_a_number_whose_whole_is_not_named_draws_no_bar(self):
        for value, n in (('31%', 31), ('40 staff', 40), ('2.7 billion', 2.7), ('150%', 150)):
            with self.subTest(value):
                page, said = self.drawn(value, 'of the ones who used the board in its first month', n)
                self.assertEqual(said, '')
                self.assertNotIn('data-scale', page)
        self.refused(self.number('40 staff', 'of the 60 staff who used the board', {'rows': [{'n': 40}], 'of': 60}), 'needs its whole named in full')

    def test_a_whole_is_one_the_slide_states(self):
        for headline, body, n, whole in (('40 staff', 'of the 60 staff who used the board', 40, ('staff who used the board', '50', 'staff')),
                                         ('2 blocked', 'of the apps it was asked about', 2, ('apps', '6', 'apps')),
                                         ('40 staff', 'left in 30 days, or 60 weeks, of the team', 40, ('staff', '60', 'staff')),
                                         ('40 million', 'of the 60 thousand who used the board', 40, ('people who used the board', '60 thousand', 'people')),
                                         ('40 million', 'of the 60 million who used the board', 40, ('people who used the board', '60', 'people'))):
            with self.subTest(body, whole=whole):
                self.refused(self.drawn(headline, body, n, whole), 'data.whole')

    def test_a_scale_says_the_whole_in_full(self):
        # "40m people of the 60m" once ended its scale on "60 people".
        for headline, body in (('40m people', 'of the 60m people who used the board opened it that week'), ('40 million staff', 'of the 60 million staff who used the board opened it')):
            unit = headline.split()[-1]
            page, said = self.drawn(headline, body, 40, (f'{unit} who used the board', '60 million', unit))
            self.assertEqual(said, '')
            self.assertIn(f'60 million {unit}', page)
            self.assertTrue(any('drawn out of 60 million' in line for line in json.loads(json.dumps(bc.slides(json.loads((self.base / 'cover-facts.json').read_text()), self.base, 'piece-nb')[0]['compare']))))

    def test_a_rise_a_fall_and_a_change_are_never_a_share_of_a_bar(self):
        after = 'in the first year after the firm brought in the board'
        for headline, body, n in (('+7%', f'sales {after}', 7), ('30% more', f'sales {after}', 30), ('Prices rise 30%', after, 30), ('30%', f'surged {after}', 30), ('30%', f'year over year {after}', 30),
                                  ('30% raise', after, 30), ('Hiring fell 40%', after, 40), ('40% less', f'hiring {after}', 40), ('150%', f'of last year, {after}', 150)):
            with self.subTest(headline, body=body):
                page, said = self.drawn(headline, body, n, source='The Journal, April 2026')
                self.assertEqual(said, '')
                self.assertNotIn('data-scale', page)
                self.refused(self.drawn(headline, body, n, ('sales', '100%', '%')), 'data.whole')

    def test_a_figure_names_its_source_and_a_person_compares_it(self):
        self.refused(self.cover(lambda f: f['image_led']['figure'].pop('source')), 'names no source|value, caption, source')
        record = self.cover()
        self.assertEqual((record['status'], record['issues']), ('passed', []))
        self.assertTrue(any(line.startswith('compare this figure with the source: "60 trillion tokens in 30 days on one board"') and 'https://thejournalpaper.net/board' in line
                            for line in record['compare']), record['compare'])
        records, _ = self.number('60 trillion', 'tokens in 30 days on one board in the office', {'rows': [{'n': 60}]})
        self.assertTrue(any('compare this figure with the source: "60 trillion tokens in 30 days' in line for line in bc.compare_with(records)))

    def test_a_figure_is_in_its_sources_own_magnitude_and_currency(self):
        def recorded(title): return lambda f: (f['sources']['s1'].__setitem__(0, f'The Journal, 9 April 2026: {title}'), f['image_led']['figure'].pop('sentence'))   # its title is all there is
        self.refused(self.cover(recorded('Staff used 60 billion tokens in 30 days')), "says 60 trillion tokens, and its source's recorded entry says 60 billion tokens")
        self.refused(self.number('$600,000', 'a year is what the contract cost the firm', {'rows': [{'n': 600000}]}, recorded('The contract cost \u20ac600,000 a year')), '\u20ac600,000')
        self.refused(self.number('$5 million', 'is what the contract cost the firm in one year', {'rows': [{'n': 5}]}, recorded('The contract cost \u00a35 million')), '\u00a35 million')
        self.refused(self.number('60 tokens', 'went on the board in thirty days at one firm', {'rows': [{'n': 60}]}, recorded('Staff used 60 trillion tokens')), '60 trillion')

    def test_a_title_with_another_figure_is_named_in_full(self):
        # The Journal's own title said 74 trillion and the cover printed 60, and no line told the person comparing them.
        titled = lambda f: (f['sources']['s1'].__setitem__(0, 'The Journal, 9 April 2026: Staff used 74 trillion tokens on one board'), f['image_led']['figure'].pop('sentence'))
        self.refused(self.cover(titled), '74 trillion')

    def test_an_amount_nobody_can_read_in_full_is_refused(self):
        self.refused(self.number('60 squillion', 'tokens went on the board in thirty days', {'rows': [{'n': 60}]}, lambda f: f['sources']['s1'].__setitem__(0, 'The Journal, 9 April 2026: 60 trillion tokens')), '60')
        self.refused(self.number('2.7.1 billion', 'tokens went on the board in thirty days', {'rows': [{'n': 2.7}]}), 'cannot be read')

    # ---- an outlet and a date
    def test_the_words_name_no_outlet_but_the_sources(self):
        self.refused(self.cover(lambda f: f['image_led']['figure'].update(caption='tokens in 30 days on one board, per CNBC')), 'CNBC')
        for said in ('tokens in 30 days on one board, per CNBC', 'tokens in 30 days on one board, CNBC says', 'tokens in 30 days on one board, Reuters reports'):
            with self.subTest(said):
                self.refused(self.number('60 trillion', said, {'rows': [{'n': 60}]}), 'CNBC|Reuters')

    def test_a_date_is_read_whole_however_it_is_written(self):
        entry = {'title': QUOTE, 'producer': 'The Journal', 'published': '2026-04-09', 'url': 'https://thejournalpaper.net/board'}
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
                # A piece with a picture takes the picture page (round ten), so a quote page is a piece without one.
                f['image_led'].pop('stills', None)
                f.pop('still', None)
            return change
        for quote, short in (('A judge said the board was unlawful and it was shut in a week', 'lawful and it was shut in a week'),
                             ('A judge said the board was unlawful and it was shut in a week', 'the board was un'),
                             ('A judge said the board was not lawful and it was shut in a week', 'lawful and it was shut in a week')):
            with self.subTest(short):
                self.refused(self.cover(wide(quote, short, 'shut in' if 'shut in' in short else 'the board'), EVIDENCE, ('wide',)), 'inside a word|turns the meaning round|leaves out "not"')

    def test_a_quote_shortened_on_a_slide_says_so(self):
        records, said = self.quoted(quote={'words': 'the team can compete to be the top user', 'source': 's1', 'mark': 'the top user'})
        self.assertEqual(said, '')
        self.assertTrue(any('A worker built a board so' in line for line in bc.look_at(records)), bc.look_at(records))   # what was left out, named
        slide = self.slide(1)
        self.assertIn('\u201c\u2026the team can compete', bc.document(slide, self.facts, '#FF6A4D'))
        self.refused(self.quoted(quote={'words': 'he team can compete to be the top user', 'source': 's1', 'mark': 'the top user'}), 'inside a word')

    def test_a_quote_with_no_whole_sentence_on_record_is_refused(self):
        def cut(f):
            f['sources']['s1'][0] = 'The Journal, 9 April 2026'
            f['cover']['proof']['alt'] = 'A page of The Journal'
            f['image_led'].update(proof_quote='built a board so the team can compete to be the top user')
            f['image_led'].pop('proof_quote_wide')
        self.refused(self.cover(cut, EVIDENCE), 'no whole sentence is on record')
        self.refused(self.quoted(cut), 'no whole sentence is on record')

    def test_a_cut_that_drops_a_limit_waits_for_a_person(self):
        whole = 'Staff may use the board in Texas and only until June'
        def cut(sentence, words, **confirmed):
            def change(f):
                f['sources']['s1'][0] = 'The Journal, 9 April 2026'
                f['image_led'].update(proof_quote=words, proof_sentence=sentence, proof_mark=' '.join(words.split()[-2:]), **confirmed)
                f['image_led'].pop('proof_quote_wide')
            return change
        for sentence, words in ((whole, 'Staff may use the board'), ('A judge said the board was not lawful and it shut in a week', 'lawful and it shut in a week'),
                                ('Nobody needed the tasks unless they wanted to win the prize', 'they wanted to win the prize'), ('The board was fair, except to the staff who lost', 'The board was fair')):
            with self.subTest(words):
                self.refused(self.cover(cut(sentence, words), EVIDENCE), 'only|not|unless|except')
                self.refused(self.quoted(cut(sentence, words)), 'only|not|unless|except')
        # A person who has read both may confirm that exact cut, and no other.
        yes = {'printed': 'Staff may use the board', 'left_out': ['', 'in Texas and only until June'], 'by': 'an editor', 'on': '2026-12-27'}
        records, said = self.quoted(cut(whole, 'Staff may use the board', proof_cut_confirmed=yes))
        self.assertEqual(said, '')
        self.assertTrue(any('in Texas and only until June' in line for line in bc.look_at(records)), bc.look_at(records))
        self.refused(self.quoted(cut(whole, 'Staff may use the board in Texas', proof_cut_confirmed=yes)), 'only')

    def test_a_highlight_is_whole_words(self):
        said = 'Staff said the AI board was a game and nobody wanted to lose it'
        def change(f):
            f['cover']['proof']['alt'] = f'The Journal, 9 April 2026: {said}'
            f['image_led'].update(proof_quote=said, proof_mark='AI')
            f['image_led'].pop('proof_quote_wide')
        record = self.cover(change, EVIDENCE)
        self.assertEqual((record['status'], record['issues']), ('passed', []))
        records, words = self.quoted(quote={'words': said, 'sentence': said, 'source': 's1', 'mark': 'AI'})
        self.assertEqual(words, '')
        page = bc.document(self.slide(1), self.facts, '#FF6A4D')
        self.assertIn('the <span class="mk">AI</span> board', page)
        self.refused(self.quoted(quote={'words': 'Staff said it was a game that nobody wanted to lose', 'sentence': 'Staff said it was a game that nobody wanted to lose', 'source': 's1', 'mark': 'ai'}), 'inside|must be words')

    # ---- a company's mark
    def test_no_company_stands_beside_words_about_another(self):
        def google(f):
            f['cover']['rows'] = [{'name': 'Meta', 'logo': 'logos/meta.png'}]
            f['thumbs']['headline'] = ['GOOGLE FAKED', 'THE USE']
            f['image_led']['figure'].update(caption="words in 30 days fed to Google's Gemini", sentence="Staff fed 60 trillion words in 30 days to Google's Gemini.")
        record = self.cover(google)
        self.assertEqual(record['status'], 'passed', record['issues'])
        self.assertFalse(any(row.get('logos') for row in record['files']), [row.get('logos') for row in record['files']])
        self.refused(self.cover(lambda f: (google(f), f['image_led'].update(logo_names=['Meta']))), "the mark is Meta's and the words beside it name Google")
        tools = lambda f: (f.update(tools=[{'name': 'Meta', 'logo': 'logos/meta.png'}]), says(f, 'Google backed down on Friday.'))
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'Google backed down', 'body_1': 'It said so on Friday.', 'logos': ['Meta']}]}, tools), "the mark is Meta's")

    def test_a_mark_beside_words_that_name_nobody_is_put_to_a_person(self):
        record = self.cover(lambda f: f['cover'].update(rows=[{'name': 'Meta', 'logo': 'logos/meta.png'}]))
        self.assertTrue(any(row.get('logos') for row in record['files']))
        card, = [one for one in record['cards'] if one['kind'] == 'mark']
        self.assertEqual(([row['words'] for row in card['lines']], card['doubts']), (['Meta'], []))   # asked once a set, with no doubt: the words name no other company

    def test_a_line_of_ours_with_no_number_is_shown_to_a_person_from_the_page_itself(self):
        # "Meta fired its AI fakers." stood across a finished cover, and the only question was about the cup's photograph.
        record = self.cover(lambda f: (f['thumbs'].update(headline=['META FIRED ITS', 'AI FAKERS']), says(f, 'Meta shut the board.')))
        self.assertEqual(record['status'], 'passed', record['issues'])
        ours = [row['words'].casefold() for one in record['cards'] if one['kind'] == 'own' for row in one['lines']]
        self.assertIn('meta fired its ai fakers', ours)
        self.refused(self.cover(lambda f: f['thumbs'].update(headline=['GOOGLE STAFF', 'FAKED IT'])), 'names Google, and no source of the piece does')
        records, said = self.slides({})
        self.assertEqual(said, '')
        for row in records:   # a slide with only words carries them, so it cannot pass the gate with nothing to answer
            self.assertTrue(row['claims'], row['file'])
        ours = [line for row in records for one in row['claims'] if one['kind'] == 'own' for line in one['lines']]
        self.assertEqual(ours, ['They gamed it.', 'Nobody needed the tasks, only the tokens', 'The chart counted use.', 'Then the firm backed down', 'It shut the board.', 'Whatever you count, people learn to make.'])
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'Then the firm backed down', 'body_1': 'It said sorry to Zuckerberg.'}]}), 'names Zuckerberg, and no source')

    def test_our_own_headline_is_never_signed_with_somebody_elses_name(self):
        # 24 October: "I tested both", which Krish wrote, stood over "Source: AI for Mortals, 6 October 2026".
        def tested(facts, picture):
            facts['sources'] = {'s1': {'title': 'Three assistants, the same jobs', 'publisher': 'AI for Mortals', 'date': '6 October 2026', 'url': 'https://www.aiformortals.co/blog/a'}}
            facts['cover'].update(headline=['Can an agent run my life?', 'I tested both.'], proof={'source': 's1'})
            facts['image_led'] = {'wide_headline': {'youtube': 'Can an agent run my life?'}, 'previous_published': facts['image_led']['previous_published'],
                                  **({'stills': {'existing': dict(RECORD)}} if picture else {})}
        for picture in (True, False):
            with self.subTest(picture=picture):
                record = self.cover(lambda f: tested(f, picture), last=EVIDENCE, systems=('wide',))
                self.assertEqual(record['status'], 'passed', record['issues'])
                for row in record['files']:
                    self.assertNotIn('Mortals', json.dumps([row['claims'], row.get('lines')], ensure_ascii=False), row['file'])
                page = news_bill.document(json.loads((self.base / 'cover-facts.json').read_text()), self.base, 'youtube', 'object',
                                          self.base / 'scene.png' if picture else None, None, 'side' if picture else 'headline')[0]
                self.assertNotIn('Mortals', page)
                self.assertNotIn('Source:', page)
                self.assertIn('mind.the.gap, 13 November 2026', html.unescape(page).replace('\xa0', ' '))

    def test_a_first_slide_that_takes_no_picture_says_so_and_draws_none(self):
        record = self.cover(lambda f: f['image_led']['stills'].update(carousel=False))
        self.assertEqual(record['status'], 'passed', record['issues'])
        slide, = [row for row in record['files'] if row['format'] == 'carousel']
        self.assertFalse(slide.get('picture'))
        self.assertNotIn('<img class="ph', self.bare_page())

    def bare_page(self):
        return news_bill.document(json.loads((self.base / 'cover-facts.json').read_text()), self.base, 'carousel', 'figure', None)[0]

    def test_a_logo_file_is_that_companys_and_has_a_clear_ground(self):
        self.refused(self.cover(lambda f: (f['cover'].update(rows=[{'name': 'Meta', 'logo': 'logos/google.png'}]))), "which is Google's")
        self.refused(self.cover(lambda f: (f['cover'].update(rows=[{'name': 'Krafton', 'logo': 'logos/solid.png'}]))), 'one solid block')
        tools = lambda f: f.update(tools=[{'name': 'Krafton', 'logo': 'logos/solid.png'}])
        self.refused(self.slides({'carousel-nb-why': [{'headline_1': 'Krafton backed down', 'body_1': 'It said so on Friday.', 'logos': ['Krafton']}]}, tools), 'one solid block')

    # ---- a picture and its licence
    def test_a_licence_in_doubt_is_no_licence(self):
        for doubt in ('Public domain? unknown', 'Public domain (disputed)', 'CC0 requested, not granted', 'public domain claimed; Getty owns it',
                      'Public domain claimed, not confirmed', 'probably CC0 1.0', 'not CC BY 4.0', 'CC BY 4.0 pending', 'CC0 (published 2024, claim disputed)',
                      'Public domain (published 1931, copyright renewal unclear)'):
            with self.subTest(doubt):
                self.refused(self.cover(lambda f: f['image_led']['stills']['existing'].update(license=doubt)), 'licence|license')
        photo = lambda **own: {'carousel-nb-why': [{'headline_1': 'They gamed it by hand', 'body_1': 'Nobody needed the tasks.'}],
                               'images': {'carousel-nb-why': [{'photo_1': {'src': 'desk.png', **{key: value for key, value in RECORD.items() if key != 'file'}, **own}}, {}]}}
        self.refused(self.slides(photo(license='Public domain (disputed)')), 'licence|license')
        records, said = self.slides(photo(license='CC-BY-4.0'))
        self.assertEqual(said, '')
        self.assertTrue(any('https://thejournalpaper.net/scene' in line and 'Photo: Ada Reed, CC BY 4.0' in line for line in bc.compare_with(records)), bc.compare_with(records))
        # A picture made for the piece that also names somebody's rights is held to those rights.
        self.refused(self.cover(lambda f: f['image_led']['stills']['existing'].update(made_for='this piece, by Ada Reed', license='All rights reserved, Getty Images')), 'licence|license')

    def test_no_picture_and_no_number_is_shown_twice(self):
        whys = [{'headline_1': 'They gamed it by hand', 'body_1': 'Nobody needed the tasks.'}, {'headline_1': 'Then the firm stopped', 'body_1': 'It shut the board.'}]
        photo = {'photo_1': {'src': 'desk.png', **{key: value for key, value in RECORD.items() if key != 'file'}}}
        self.refused(self.slides({'carousel-nb-why': whys, 'images': {'carousel-nb-why': [photo, photo]}}), 'is the picture on slide')
        self.refused(self.slides({'carousel-nb-why': [{**why, 'why': {'n': 2, 'of': 5}} for why in whys]}), 'count up by one')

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
        records, said = self.slides({'carousel-nb-why': [{'headline_1': 'What the makers of Nestl\u00e9 \u00c5de gamed', 'body_1': 'Nobody needed the tasks.'}]},
                                    lambda f: says(f, 'The makers of Nestl\u00e9 \u00c5de gamed the board.'))
        self.assertEqual(said, '')
        self.assertEqual(len(records), 5)

    def test_every_letter_is_one_the_typefaces_have(self):
        self.refused(self.cover(lambda f: f['image_led']['figure'].update(caption='tokens in 30 days in \u6df1\u5733 on one board')), '\u6df1')
        for letter in ('\U0001F916', '\u0645', '\u0416'):
            self.refused(self.slides({'carousel-nb-why': [{'headline_1': f'They gamed it {letter} now', 'body_1': 'Nobody needed the tasks.'}]}), letter)
            self.assertIn(letter, ' '.join(self.figure('<div class="big">31%</div>', f'Half {letter} target')[0]))

    # ---- the picture
    def test_a_tall_covers_strip_is_the_series_colour_and_cuts_no_subject(self):
        # What runs off the foot of its own photograph cannot stand whole over the strip a phone's grid cuts away.
        record = self.cover(lambda f: f['image_led']['stills']['existing'].update(file='tall.png', subject=[.42, .07, .16, .93]))
        self.assertIn('cannot fill its box here with the whole of its subject in view', ' '.join(record['issues']))
        whole = Image.new('RGB', (1800, 1800), '#DDE6EC')
        ImageDraw.Draw(whole).rectangle((700, 700, 1100, 1080), fill='#7A2230')
        whole.save(self.base / 'whole.png')
        record = self.cover(lambda f: f['image_led']['stills']['existing'].update(file='whole.png', subject=[.38, .38, .24, .23]))
        self.assertEqual(record['status'], 'passed', record['issues'])
        image = self.pixels('cover-1080x1920.png')
        self.assertEqual({image.getpixel((x, y)) for x in range(0, 1080, 20) for y in range(0, 290, 10)}, {(255, 106, 77)})
        self.assertGreater(image.getpixel((540, 1500))[0], image.getpixel((540, 1500))[1] + 40)   # the subject, whole, under the words

    # ---- what a set says twice, or in two sizes
    def test_a_sets_numbered_slides_hold_one_size(self):
        records, said = self.slides({'carousel-nb-why': [{'headline_1': 'They gamed it by hand', 'body_1': 'Nobody needed the tasks, only the tokens.'},
                                                         {'headline_1': 'Then the firm stopped', 'body_1': 'It shut the board.'}],
                                     'images': {'carousel-nb-why': [{}, {'photo_1': {**{key: value for key, value in RECORD.items() if key != 'file'}, 'src': 'desk.png'}}]}})
        self.assertEqual(said, '')
        tops = []
        for name in ('slide-04.png', 'slide-05.png'):
            image = self.pixels(name)
            tops.append(next(y for y in range(200, 900) if image.getpixel((4, y)) == (255, 106, 77)))
        self.assertEqual(tops[0], tops[1])

    # ---- an article figure
    def figure(self, card, heading='Half the queries', source='The Journal, April 2026'):
        article = ('The Journal reported it in April 2026. And 31% of the queries were off-task. Total queries fell by 30% once the target was halved. '
                   'The song reached number two in the chart.')
        (self.base / 'article.md').write_text(article, encoding='utf-8')
        path = self.base / 'figure.html'
        path.write_text('<!doctype html><html class="coral"><head><meta name="figure-form" content="scale"><meta name="figure-article" content="article.md">'
                        '<link rel="stylesheet" href="figure-news-bill.css"></head><body><div class="wrap">'
                        f'<h1>{heading}</h1><div class="card">{card}</div><div class="src">{source}</div></div></body></html>', encoding='utf-8')
        return figure_check.check(path), path

    def test_solid_ink_on_a_figure_is_the_number_beside_it(self):
        parts = '<div class="parts"><span>Off-task</span><span>The rest</span></div>'
        bar = lambda n, width, kind='bar', of='queries': f'<div class="{kind}" data-figure="{n}%" data-whole="100%" data-of="{of}"><i style="width:{width}%"></i></div>'
        good, path = self.figure(f'<div class="big">31%</div>{bar(31, 31)}{parts}')
        self.assertEqual(good, [])
        self.assertTrue(any('31% of the queries were off-task' in line for line in figure_check.look_at(path)))
        for card, words in ((f'<div class="big">31%</div>{bar(31, 69, "bar fall")}{parts}', 'read one way'),
                            (f'<div class="big">31%</div>{bar(31, 69)}{parts}', 'is solid to 69%'),
                            (f'<div class="big">30%</div>{bar(30, 30)}{parts}', 'do not say "30% of queries"'),
                            (f'<div class="big">31%</div><div class="bar"><i style="width:31%"></i></div>{parts}', 'does not say what it is a share of'),
                            (f'<div class="big">31%</div>{bar(31, 31)}', 'does not name its two parts')):
            with self.subTest(words):
                self.assertRegex(' '.join(self.figure(card)[0]), words)

    def test_a_figures_largest_type_and_its_source_are_held_too(self):
        self.assertRegex(' '.join(self.figure('<div class="big">Number two</div>', 'The song reached number two')[0]), 'the headline already says it')
        self.assertRegex(' '.join(self.figure('<div class="big">31%</div>', source='Wired')[0]), 'names "Wired"')
        for wrong in ('$31 million', '31 trillion', '31'):
            self.assertRegex(' '.join(self.figure(f'<div class="big">{wrong} queries</div>')[0]), 'as the article has it', wrong)

    def rendered(self, html):
        """render_figure's run on one page, as anybody runs it. It asks Node for playwright; Python's own copy of it carries the same
        browser on every machine."""
        import playwright
        if not (self.base / 'node').exists():
            (self.base / 'node').mkdir()
            shutil.copytree(Path(playwright.__file__).parent / 'driver/package', self.base / 'node/playwright')
        path = self.base / 'figure.html'
        path.write_text(html.replace('href="figure-news-bill.css"', f'href="{(ROOT / "scripts/pages/figure-news-bill.css").as_uri()}"'), encoding='utf-8')
        return subprocess.run([shutil.which('node'), str(ROOT / 'scripts/pages/render_figure.mjs'), str(path), str(self.base / 'figure.png')],
                              env={**os.environ, 'NODE_PATH': str(self.base / 'node'), 'PYTHON': sys.executable}, capture_output=True, text=True, encoding='utf-8')

    def test_a_drawn_figure_is_measured_and_every_other_shape_is_refused(self):
        parts = '<div class="parts"><span>Off-task</span><span>The rest</span></div>'
        bar = '<div class="bar" data-figure="31%" data-whole="100%" data-of="queries"><i style="width:31%"></i></div>'
        _, path = self.figure(f'<div class="big">31%</div>{bar}{parts}')
        good, picture = path.read_text(encoding='utf-8'), self.base / 'figure.png'
        run = self.rendered(good)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        # It keeps its cards beside it and goes nowhere until they are answered.
        kept = json.loads((self.base / 'figure.png.bill-cards.json').read_text(encoding='utf-8'))
        self.assertEqual(sum(card['kind'] == 'own' for card in kept['cards']), 1)   # and the words no source gave
        card = next(card for card in kept['cards'] if 'solid part' in card['printed'])
        self.assertIn('The solid part of the bar: Off-task. The rest: The rest', card['printed'])
        self.assertEqual(card['recorded'], 'And 31% of the queries were off-task.')
        self.assertRegex(bill_cards.refusal([('figure.png', picture)]), 'no reader has answered this card')
        style = lambda rule: good.replace('</head>', f'<style>{rule}</style></head>')
        for name, page, says in (
                ('one rule on the solid part', style('.bar i{min-width:80%}'), r'drawn solid over 80\.\d% of its length, and its number is 31%'),
                ('a whole of another length', style('.bar{background:linear-gradient(90deg,#0C1613 60%,#fff 60%)}'), 'drawn solid over 6'),
                ('a solid part moved off the start', style('.bar i{margin-left:20%}'), 'drawn solid over'),
                ('a short bar', style('.bar{width:20%}'), 'not drawn at its own size'),
                ('a drawing by hand', good.replace(parts, parts + '<svg width="900" height="80"><rect width="800" height="80"/></svg>'), '<svg> is a drawn shape that is not a bar'),
                ('an empty block', good.replace(parts, parts + '<div style="width:800px;height:80px;background:#0C1613"></div>'), '<div> is a drawn shape that is not a bar'),
                ('a block made of a border', good.replace(parts, parts + '<div style="border-top:80px solid #0C1613"></div>'), '<div> is a drawn shape that is not a bar'),
                ('a block behind the words', good.replace('class="big"', 'class="big" style="background:#0C1613"'), 'is a coloured block the sheet does not draw'),
                ('a block before the words', style('.big::before{content:"";display:block;width:700px;height:60px;background:#0C1613}'), '::before draws a shape the sheet does not'),
                ('a shadow', style('.big{box-shadow:600px 0 0 #0C1613}'), 'has a shadow'),
                ('the sheet pasted in, not linked', good.replace('<link rel="stylesheet" href="figure-news-bill.css">', "<style>body{font-family:'Epunda Slab'}</style>"), 'does not link|figure-article|not')):
            with self.subTest(name):
                picture.unlink(missing_ok=True)
                run = self.rendered(page)
                self.assertNotEqual(run.returncode, 0, 'it was drawn')
                self.assertRegex(run.stdout + run.stderr, says)
                self.assertFalse(picture.exists())
        # Its two names swapped is words, so it is drawn, and the card says so first.
        run = self.rendered(good.replace('<span>Off-task</span><span>The rest</span>', '<span>The rest</span><span>Off-task</span>'))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        card = next(card for card in bill_cards.cards_of(self.base) if 'solid part' in card['printed'])
        self.assertEqual((card['wording']['lead'], len(card['doubts'])), ("These are our words, not the source's.", 1))
        self.assertIn('the words of the sentence stand under the pale part ("Off-task")', card['doubts'][0])

    def test_a_figures_number_never_runs_off_its_page(self):
        for size, stands in ((200, True), (246, False)):
            _, path = self.figure(f'<div class="big" style="font-size:{size}px">Number two</div>')
            run = self.rendered(path.read_text(encoding='utf-8'))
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

    def test_a_landings_figure_is_the_one_he_says_in_every_part(self):
        def land(shows, said):
            beats = [{'landing': {'shows': shows, 'open_question': 'What would you count?'}}]
            try:
                return ve_compile.landing_said(beats, [{'w': word} for word in said.split()]), ''
            except ValueError as error:
                return [], str(error)
        for shows, said in (('It took 60 hours.', 'it took sixty days'), ('It cost \u20ac60bn.', 'it cost sixty billion dollars'), ('A trillion tokens.', 'a billion tokens'), ('It took 60%.', 'it took sixty people')):
            with self.subTest(shows):
                self.refused(land(shows, said), 'he never says in this cut')
        for shows, said in (('It cost 2.7 billion.', 'it cost two point seven billion'), ('It cut 1,000 jobs.', 'it cut a thousand jobs'), ('Sixty trillion tokens.', 'they used 60 trillion tokens')):
            with self.subTest(shows):
                lines, refusal = land(shows, said)
                self.assertEqual(refusal, '')
                self.assertTrue(any(shows in line for line in lines))


if __name__ == '__main__':
    unittest.main()
