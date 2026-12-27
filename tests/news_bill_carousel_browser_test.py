"""The News Bill carousels, drawn in Chromium and measured by the repository's own layout check.

Krish approved pictures that fail config/carousel-layout.json as drawn (a cover 1.23 times the inside headlines where
1.3 is asked, type in a 60 px margin, body ink of 29 px, lines set off centre, a document slide with no picture).
The templates are those pictures recomposed, and this proves the recomposed slides pass the real check with its
limits untouched: a piece carousel, a good-news roundup and a how-to, each behind the cover make_covers.py draws in
the same look. It also proves that words too long for a slide are refused by name and nothing is drawn smaller.
Runs in CI's browser job; without Playwright it skips here and fails there."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts/library'), str(ROOT / 'scripts/covers')]
import bill_carousel as bc
import carousel_layout
import make_covers

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get('CI'):
        raise

CLOSE = {'body_1': 'Whatever you count, people learn to make.', 'label_1': 'makeyourmindup.ai'}


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class NewsBillCarouselBrowserTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.facts = {'subchannel': 'mind.the.gap', 'date': '2026-11-13', 'piece_id': 'story', 'headline': 'Piece',
                      'sources': {'s1': ['The Journal, 9 April 2026', 'https://example.org/a']},
                      'cover': {'headline': ['Staff were ranked by use.', 'They gamed it.'],
                                'proof': {'source': 's1', 'tag': 'Journal',
                                          'alt': 'The Journal, 9 April 2026: A worker built a board so the team can '
                                                 'compete to be the top user'}},
                      'thumbs': {'headline': ['THEY FAKED', 'THE USE']},
                      'image_led': {'figure': {'value': ['60', 'trillion'], 'caption': 'tokens in 30 days on one board',
                                               'source': 's1'},
                                    'proof_caption': 'The Journal, 9 April 2026', 'proof_mark': 'compete to be the top user',
                                    'stills': {'existing': {'file': 'scene.png', 'made_for': 'this test'}},
                                    'previous_published': {'families': {'wide': 'evidence', 'vertical': 'receipt'}}}}
        # A calm, light still: one flat sky. The measures then come from the layout alone.
        Image.new('RGB', (1600, 900), '#DDE6EC').save(self.base / 'scene.png')
        # A story's photograph, darker than any ground, so the check reads it as the picture it is.
        # Many tones, as a photograph has: one flat colour would be read as the card's ground.
        story = Image.new('RGB', (1600, 900))
        story.putdata([(40 + (x * 7 + y * 3) % 90, 70 + (x * 5 + y * 11) % 80, 110 + (x * 3 + y * 13) % 100)
                       for y in range(900) for x in range(1600)])
        story.save(self.base / 'story.png')

    def draw(self, set_name, library):
        self.facts['library'] = library
        facts_file = self.base / 'cover-facts.json'
        facts_file.write_text(json.dumps(self.facts), encoding='utf-8')
        out = self.base / ('out-' + set_name)
        cover = make_covers.build(self.base, out, ['vertical'], look='news-bill')
        self.assertEqual(cover['status'], 'passed', cover.get('issues'))
        _, records = bc.build(facts_file, set_name, out)
        slides = sorted((out / 'carousel').glob('slide-*.png'))
        self.assertEqual(len(slides), len(records) + 1)
        return slides, records

    def test_the_worked_example_is_drawn_whole_and_passes_its_checks(self):
        # docs/ve/cards/library/news-bill/example, the piece NEWS-BILL.md walks a new maker through.
        sys.path.insert(0, str(ROOT / 'tests'))
        import news_bill_example_test as example
        base, out = self.base / 'example', self.base / 'example-out'
        example.lay_out(base)
        record = make_covers.build(base, out, ['wide', 'vertical'], look='news-bill')
        self.assertEqual((record['status'], record['issues']), ('passed', []))
        self.assertEqual([c['license'] for c in record['credits']], ['Public domain'])
        _, slides = bc.build(base / 'cover-facts.json', 'piece-nb', out, deck=json.loads((base / 'deck.json').read_text(encoding='utf-8')))
        drawn = sorted((out / 'carousel').glob('slide-*.png'))
        self.assertEqual((len(slides), len(drawn)), (5, 6))
        self.assertEqual(carousel_layout.problems([str(path) for path in drawn])[0], [])

    def test_a_piece_carousel_passes_the_layout_check_behind_its_cover(self):
        slides, records = self.draw('piece-nb', {
            'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
            'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days on one board, per the Journal',
                                  'data': {'rows': [{'n': 60}], 'source': 's1'}},
            'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
            'carousel-nb-why': [{'headline_1': 'Nobody needed the tasks, only the tokens', 'body_1': 'The chart counted use'},
                                {'headline_1': 'Then three companies backed down',
                                 'data': {'rows': [{'n': 3, 'label': '3 companies stopped counting'}], 'of': 5, 'source': 's1'}}],
            'carousel-nb-close': CLOSE})
        found, cards = carousel_layout.problems([str(path) for path in slides])
        self.assertEqual(found, [])
        bars = carousel_layout.bars()
        cover, rest = cards[0], cards[1:]
        heads = sorted(card['headline_px'] for card in rest)
        self.assertGreaterEqual(cover['headline_px'], bars['cover']['headline_ratio'] * heads[len(heads) // 2])
        for card in rest:
            self.assertEqual(card['type_outside_safe'], [])
            self.assertGreaterEqual(card['picture_pct'], bars['body']['picture_min_pct'])
        self.assertEqual(records[0]['data'], {'rows': [{'n': 60, 'label': ''}], 'of': 60, 'source': 's1'})
        self.assertEqual([r.get('why') for r in records[2:4]], [{'n': 1, 'of': 2}, {'n': 2, 'of': 2}])
        for record in records:
            self.assertGreaterEqual(record['smallest_type_px'], 52)
            with Image.open(self.base / 'out-piece-nb' / record['file']) as drawn:
                self.assertEqual(drawn.size, (1080, 1350))

    def test_a_good_news_roundup_and_a_how_to_pass_it_too(self):
        items = [{'headline_1': 'Half the target, more sales', 'body_1': 'Monthly sales went up by 7%', 'mark': 'up by 7%'},
                 {'headline_1': 'A clinic cut its waiting list', 'body_1': 'Patients were seen two weeks sooner'},
                 {'headline_1': 'A school got its library back', 'body_1': 'Volunteers rebuilt it in a month'},
                 {'headline_1': 'A river ran clean again', 'body_1': 'Fish came back within a year', 'credit': 'Photo: A. Person'}]
        slides, records = self.draw('good-news-nb', {
            'order': ['carousel-nb-news-item'] * 4, 'carousel-nb-news-item': items, 'carousel-nb-close': CLOSE,
            'images': {'carousel-nb-news-item': [{'photo_1': {'src': 'story.png', 'artist': 'A. Person', 'license': 'CC BY 4.0', 'file_page': 'https://example.org/p'}}] * 4}})
        self.assertEqual(carousel_layout.problems([str(path) for path in slides])[0], [])
        self.assertEqual([len(r.get('credits', [])) for r in records], [1, 1, 1, 1, 0])
        # The roundup alternates its ground: the series colour, then cream.
        grounds = []
        for path in slides[1:5]:
            with Image.open(path) as drawn:
                grounds.append(drawn.convert('RGB').getpixel((4, 4)))
        self.assertEqual(grounds[0], grounds[2])
        self.assertEqual(grounds[1], grounds[3])
        self.assertNotEqual(grounds[0], grounds[1])
        steps = [{'step_1': 'Take the ranking out of the review', 'prompt': 'What got done?', 'counter': 'Step 1 of 3'},
                 {'step_1': 'Ask what the work was for', 'prompt': 'Who needed this?', 'counter': 'Step 2 of 3'},
                 {'step_1': 'Count the result, never the use', 'prompt': 'Did sales move?', 'counter': 'Step 3 of 3'}]
        slides, _ = self.draw('how-to-nb', {'order': ['carousel-nb-howto-step'] * 3, 'carousel-nb-howto-step': steps,
                                            'carousel-nb-close': CLOSE})
        self.assertEqual(carousel_layout.problems([str(path) for path in slides])[0], [])

    def one(self, name, item, picture=None, extra=None):
        """One why or close or number slide drawn by itself, or the BillError that refuses it."""
        library = {'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
                   'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days on one board, per the Journal',
                                         'data': {'rows': [{'n': 60}], 'source': 's1'}},
                   'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                   'carousel-nb-why': [{'headline_1': 'Then three companies backed down', 'body_1': 'One by one, and in public'}] * 2,
                   'carousel-nb-close': CLOSE}
        library[name] = [item, item] if name == 'carousel-nb-why' else item
        self.facts['library'] = library
        self.facts['cover'].update(extra or {})
        out = self.base / 'one'
        out.mkdir(exist_ok=True)
        slide = next(s for s in bc.slides(self.facts, self.base, 'piece-nb') if s['template'] == name)
        records = bc.draw([slide], self.facts, out, 'piece-nb')
        with Image.open(out / records[0]['file']) as drawn:
            return drawn.convert('RGB').copy()

    def test_the_closing_mark_keeps_its_margins_whatever_the_takeaway_leaves_it(self):
        for takeaway in ('Ask who did it.', 'Ask who did which bit.', 'Whatever you count, people learn to make.'):
            page = self.one('carousel-nb-close', {'body_1': takeaway, 'label_1': 'makeyourmindup.ai'})
            # The ink over the takeaway: the mark alone. Everything that is not the page's own ink.
            mask = page.convert('L').point(lambda v: 255 if v > 60 else 0)
            left, _, right, _ = mask.crop((0, 0, 1080, 800)).getbbox()
            self.assertGreaterEqual(left, 84, takeaway)
            self.assertLessEqual(right, 996, takeaway)
            self.assertLessEqual(abs((left + right) / 2 - 540), 6, takeaway)

    def test_a_percentage_draws_and_its_scale_reads(self):
        for said, n in (('50% AI', 50), ('7% AI', 7)):
            self.one('carousel-nb-chart', {'headline_1': said, 'body_1': 'of the songs sent in were made by a machine',
                                           'data': {'rows': [{'n': n}], 'source': 's1'}})

    def test_one_logo_fills_its_band_and_a_logo_with_small_lettering_is_named(self):
        square = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M0 0h100v100H0z"/></svg>'
        (self.base / 'acme.svg').write_text(square, encoding='utf-8')
        rows = {'rows': [{'name': 'Acme', 'logo': 'acme.svg'}, {'name': 'Small Print', 'logo': 'small.svg'}]}
        words = {'headline_1': 'Then three companies backed down', 'body_1': 'One by one, and in public'}
        page = self.one('carousel-nb-why', {**words, 'logos': ['Acme']}, extra=rows)
        self.assertEqual(page.getpixel((540, 1130)), (255, 106, 77))
        # A mark with a line of 24 px letters under it, drawn as shapes: the logo is at fault and the words are fine.
        letters = ''.join(f'<path d="M{x} 86h2.2v5h2.2v-5h2.2v9h-6.6z"/>' for x in range(8, 200, 10))
        (self.base / 'small.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 100"><path d="M70 0h70v70H70z"/>'
                                             + letters + '</svg>', encoding='utf-8')
        with self.assertRaisesRegex(bc.BillError, 'the Small Print logo has lettering too small to read at phone size: use its symbol') as refused:
            self.one('carousel-nb-why', {**words, 'logos': ['Small Print']}, extra=rows)
        self.assertNotIn('body type', str(refused.exception))

    def test_a_mark_or_a_logo_outside_the_safe_box_is_refused(self):
        real = bc._stylesheet
        self.addCleanup(setattr, bc, '_stylesheet', real)
        bc._stylesheet = lambda: real() + '.s3hbox{width:975px}'
        with self.assertRaisesRegex(bc.BillError, 'the closing mark is outside the safe box'):
            self.one('carousel-nb-close', {'body_1': 'Ask who did it.', 'label_1': 'makeyourmindup.ai'})

    def test_words_too_long_for_a_slide_are_refused_and_nothing_is_drawn_smaller(self):
        # One word of 40 letters cannot be broken, so its line would need a capital under the 96 px floor.
        self.facts['library'] = {
            'order': ['carousel-nb-howto-step'], 'carousel-nb-close': CLOSE,
            'carousel-nb-howto-step': {'step_1': 'Counterinstitutionalisationallymindednes', 'prompt': 'Did sales move?'}}
        facts_file = self.base / 'cover-facts.json'
        facts_file.write_text(json.dumps(self.facts), encoding='utf-8')
        out = self.base / 'out-long'
        out.mkdir()
        with self.assertRaisesRegex(bc.BillError, r'slide 2 \(carousel-nb-howto-step\): The headline is too long'):
            bc.build(facts_file, 'how-to-nb', out)
        self.assertEqual(list((out / 'carousel').glob('slide-02.png')), [])


if __name__ == '__main__':
    unittest.main()
