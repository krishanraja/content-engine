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
import unittest.mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts/library'), str(ROOT / 'scripts/covers')]
import bill_carousel as bc
import carousel_layout
import make_covers
from news_bill_fixtures import on_record

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get('CI'):
        raise

HIGGSFIELD = 'Higgsfield raises $400M Series B, quadrupling its valuation in 8 months to $5.4B'
CLOSE = {'body_1': 'Whatever you count, people learn to make.', 'label_1': 'makeyourmindup.ai'}


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class NewsBillCarouselBrowserTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.facts = {'subchannel': 'mind.the.gap', 'date': '2026-11-13', 'piece_id': 'story', 'headline': 'Piece',
                      # The second records who the headlines below may name.
                      'sources': {'s1': ['The Journal, 9 April 2026', 'https://thejournalpaper.net/april'],
                                  'who': ['The Journal, 9 April 2026: Disney, the firm Tall and the Grammys', 'https://thejournalpaper.net/names']},
                      'cover': {'headline': ['Staff were ranked by use.', 'They gamed it.'],
                                'proof': {'source': 's1', 'tag': 'Journal',
                                          'alt': 'The Journal, 9 April 2026: A worker built a board so the team can '
                                                 'compete to be the top user'}},
                      'thumbs': {'headline': ['THEY FAKED', 'THE USE']},
                      'image_led': {'figure': {'value': ['60', 'trillion'], 'caption': 'tokens in 30 days on one board',
                                               'source': 's1'},
                                    'proof_caption': 'The Journal, 9 April 2026', 'proof_mark': 'compete to be the top user',
                                    'stills': {'existing': {'file': 'scene.png', 'made_for': 'this test', 'subject': [.38, .36, .24, .28]}},
                                    'previous_published': {'families': {'wide': 'evidence', 'vertical': 'receipt'}}}}
        # A calm, light still: one flat sky. The measures then come from the layout alone.
        Image.new('RGB', (2400, 1600), '#DDE6EC').save(self.base / 'scene.png')
        # A story's photograph, darker than any ground, so the check reads it as the picture it is.
        # Many tones, as a photograph has: one flat colour would be read as the card's ground.
        story = Image.new('RGB', (1600, 900))
        story.putdata([(40 + (x * 7 + y * 3) % 90, 70 + (x * 5 + y * 11) % 80, 110 + (x * 3 + y * 13) % 100)
                       for y in range(900) for x in range(1600)])
        story.save(self.base / 'story.png')
        for name, turn in (('story-2', Image.Transpose.ROTATE_180), ('story-3', Image.Transpose.FLIP_LEFT_RIGHT), ('story-4', Image.Transpose.FLIP_TOP_BOTTOM)):
            story.transpose(turn).save(self.base / f'{name}.png')   # a deck shows each picture once

    def draw(self, set_name, library):
        self.facts['library'] = library
        facts_file = self.base / 'cover-facts.json'
        facts_file.write_text(json.dumps(on_record(self.facts)), encoding='utf-8')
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
        self.assertEqual({c['license'] for c in record['credits']}, {'CC0'})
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
                                {'headline_1': 'Then 3 of the 5 companies stopped',
                                 'data': {'rows': [{'n': 3}], 'source': 's1', 'whole': {'words': 'companies', 'number': '5', 'unit': 'companies'}}}],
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
        self.assertIsNone(records[0]['data']['of'])
        self.assertEqual((records[3]['data']['rows'], records[3]['data']['of'], records[3]['data']['whole']),
                         ([{'n': 3}], 5, {'words': 'companies', 'number': '5', 'unit': 'companies'}))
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
            'images': {'carousel-nb-news-item': [{'photo_1': {'src': name, 'subject': [.3, .2, .4, .6], 'artist': 'A. Person', 'license': 'CC BY 4.0', 'file_page': 'https://thejournalpaper.net/photograph'}}
                                                 for name in ('story.png', 'story-2.png', 'story-3.png', 'story-4.png')]}})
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
        said = {'source': 'The Journal, 9 April 2026'}
        steps = [{'step_1': 'Take the ranking out of the review', 'prompt': 'What got done?', 'counter': 'Step 1 of 3', **said},
                 {'step_1': 'Ask what the work was for', 'prompt': 'Who needed this?', 'counter': 'Step 2 of 3', **said},
                 {'step_1': 'Count the result, never the use', 'prompt': 'Did sales move?', 'counter': 'Step 3 of 3', **said}]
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
        if 'why' in item:   # two numbered slides count up by one, so its neighbour is the number before or after it
            n, of = item['why']['n'], item['why']['of']
            library[name] = [{**item, 'why': {'n': n - 1, 'of': of}}, item] if n > 1 else [item, {**item, 'why': {'n': n + 1, 'of': of}}]
        self.facts['library'] = library
        self.facts['cover'].update(extra or {})
        out = self.base / 'one'
        out.mkdir(exist_ok=True)
        slide = next(s for s in bc.slides(on_record(self.facts), self.base, 'piece-nb') if s['template'] == name and s.get('why') == item.get('why', s.get('why')))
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
        # The solid ink ends where the scale under it says, whatever the number: two rows of blocks over one scale once
        # showed 37% ending at 74.
        for n in (7, 31, 37, 50):
            page = self.one('carousel-nb-chart', {'headline_1': f'{n}%', 'body_1': 'of the songs sent in were made by a machine',
                                                  'data': {'rows': [{'n': n}], 'source': 's1', 'whole': {'words': 'songs sent in', 'number': '100%', 'unit': '%'}}})
            ink = page.convert('L').point(lambda v: 255 if v < 60 else 0)
            # The bars' own rows: the tallest run of ink down the left edge of the measure, on the band of the series colour.
            runs, start = [], None
            for y in range(400, 1300):
                dark = bool(ink.getpixel((95, y))) and not ink.getpixel((40, y))
                start = y if dark and start is None else start
                if not dark and start is not None:
                    runs.append((y - start, start + (y - start) // 2))
                    start = None
            tall, middle = max(runs)
            self.assertGreater(tall, 90, n)
            # Columns that are ink from top to bottom. An outline's side is 8 px at most; a solid part is wider.
            full = [all(ink.getpixel((x, y)) for y in range(middle - 20, middle + 21, 4)) for x in range(86, 994)] + [False]
            solid = max(i for i in range(9, 909) if all(full[i - 9:i]))
            self.assertLessEqual(abs(solid / 908 - n / 100), .01, (n, solid))

    def test_one_logo_fills_its_band_and_a_logo_with_small_lettering_is_named(self):
        square = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M0 0h75v25h25v75H0z"/></svg>'
        (self.base / 'acme.svg').write_text(square, encoding='utf-8')
        rows = {'rows': [{'name': 'Acme', 'logo': 'acme.svg'}, {'name': 'Small Print', 'logo': 'small.svg'}]}
        words = {'headline_1': 'Then three companies backed down', 'body_1': 'One by one, and in public'}
        page = self.one('carousel-nb-why', {**words, 'logos': ['Acme']}, extra=rows)
        self.assertEqual(page.getpixel((540, 1130)), (255, 106, 77))
        # A mark with a line of 26 px letters under it, drawn as shapes: the logo is at fault and the words are fine.
        letters = ''.join(f'<path d="M{x} 86h2v3h2v-3h2v6h-6z"/>' for x in range(8, 200, 10))
        (self.base / 'small.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 100"><path d="M70 0h70v70H70z"/>'
                                             + letters + '</svg>', encoding='utf-8')
        with self.assertRaisesRegex(bc.BillError, 'the Small Print logo has lettering too small to read at phone size: use its symbol') as refused:
            self.one('carousel-nb-why', {**words, 'logos': ['Small Print']}, extra=rows)
        self.assertNotIn('body type', str(refused.exception))

    def test_a_sentence_never_starts_with_one_word_at_a_lines_end(self):
        # "The puppy is free. The / next 15 years are not." cut the second sentence from its first word, and "free. The next /" from its first two.
        slide = self.filled('carousel-nb-why', {'headline_1': 'Cheap to write, expensive to own', 'body_1': 'The puppy is free. The next 15 years are not.'})
        rows = self.look(slide, "() => [...document.querySelectorAll('.say [data-set] > *, .say[data-set] > *')].map(line => line.textContent)")
        self.assertEqual([' '.join(row.split()) for row in rows][0], 'The puppy is free.', rows)

    def test_more_lines_of_the_same_size_never_leave_a_word_alone(self):
        # "DeepSeek / wrote / an answer, / then deleted it": four lines no larger than three, and one of them a single word.
        slide = self.filled('carousel-nb-document', {'headline_1': 'Your AI has a passport', 'source': 'The Journal, 9 April 2026', 'quote': {
            'words': 'DeepSeek wrote an answer, then deleted it', 'sentence': 'DeepSeek wrote an answer, then deleted it. 3 of 3 answered', 'source': 's1', 'mark': 'then deleted it'}})
        rows = self.look(slide, "() => [...document.querySelectorAll('[data-set] > *')].map(line => line.textContent)")
        self.assertTrue(rows and all(len(row.split()) > 1 for row in rows), rows)

    def test_a_short_headline_under_a_quote_takes_two_large_lines_where_the_band_has_room(self):
        self.facts['image_led'].update(proof_mark='quadrupling its valuation')
        # Two full lines stand 187 px tall, so the deck's cover must be large enough to stay the biggest thing in it.
        with unittest.mock.patch.object(bc, 'CAP', 200):
            page = self.one('carousel-nb-document', {'headline_1': 'Higgsfield, taken apart', 'source': 'The Journal, 9 April 2026', 'quote': {
                'words': HIGGSFIELD, 'sentence': HIGGSFIELD, 'source': 's1', 'mark': 'quadrupling its valuation'}})
        ink = [y for y in range(760, 1340) if sum(page.getpixel((x, y))[0] < 60 for x in range(86, 994, 6)) > 20]
        self.assertGreater(ink[-1] - ink[0], 260)

    SHAPES = {'Acme': (100, 100), 'Wide': (420, 100), 'Tall': (70, 100), 'Long': (300, 90)}

    def companies(self, *names):
        for name in names:
            w, h = self.SHAPES[name]
            (self.base / f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><path d="M0 0h{w * .75}v{h / 4}h{w / 4}v{h * .75}H0z"/></svg>',
                                                   encoding='utf-8')
        return {'rows': [{'name': name, 'logo': f'{name}.svg'} for name in names]}

    def test_two_three_and_four_logos_fill_their_band_under_a_short_and_a_long_headline(self):
        for names in (('Acme', 'Wide'), ('Acme', 'Wide', 'Tall'), ('Acme', 'Wide', 'Tall', 'Long')):
            for headline in ('Three backed down', 'Then the companies backed down'):
                for body in ({'body_1': 'One by one, and in public'}, {}):
                    with self.subTest(names=names, headline=headline, body=bool(body)):
                        self.one('carousel-nb-why', {'headline_1': headline, 'logos': list(names), **body}, extra=self.companies(*names))

    def test_a_number_slide_takes_a_company_beside_any_figure(self):
        rows = self.companies('Acme')
        for said, words, data in (('50%', 'of the songs sent in were made by a machine', {'rows': [{'n': 50}], 'whole': {'words': 'songs', 'number': '100%', 'unit': '%'}}),
                                  ('2 agents', 'of the 6 it was asked to let in were blocked', {'rows': [{'n': 2}], 'whole': {'words': 'agents', 'number': '6', 'unit': 'agents'}}),
                                  ('3 companies', 'of the 5 that ranked their staff stopped', {'rows': [{'n': 3}], 'whole': {'words': 'companies', 'number': '5', 'unit': 'companies'}})):
            with self.subTest(said=said):
                self.one('carousel-nb-chart', {'headline_1': said, 'body_1': words, 'logos': ['Acme'],
                                               'data': {**data, 'source': 's1'}}, extra=rows)

    def test_a_long_and_a_short_quote_both_fill_the_evidence_slide(self):
        self.facts['image_led'].update(proof_mark='a fast start')
        for words in ('The team made a fast start', 'The board was built in one afternoon by a worker who wanted a fast start and a way to see who was ahead of whom'):
            with self.subTest(words=words):
                self.one('carousel-nb-document', {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026',
                                                  'quote': {'words': words, 'sentence': words, 'source': 's1', 'mark': 'a fast start'}})

    def look(self, slide, script, cap=None, hold=False):
        """What `script` reads off one filled slide's page, once the page has set itself."""
        page_file = self.base / 'look.html'
        page_file.write_text(bc.document(slide, on_record(self.facts), '#FF6A4D', **({'cap': cap} if cap else {}), hold=hold), encoding='utf-8')
        with sync_playwright() as play:
            browser = play.chromium.launch()
            try:
                page = browser.new_page(viewport={'width': 1080, 'height': 1350})
                page.goto(page_file.as_uri())
                page.evaluate('window.coverReady')
                return page.evaluate(script)
            finally:
                browser.close()

    def filled(self, name, item, extra=None):
        library = {'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
                   'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days', 'data': {'rows': [{'n': 60}], 'source': 's1'}},
                   'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                   'carousel-nb-why': [{'headline_1': 'Then three companies backed down', 'body_1': 'One by one'}] * 2, 'carousel-nb-close': CLOSE}
        library[name] = [item, item] if name == 'carousel-nb-why' else item
        self.facts['library'] = library
        self.facts['cover'].update(extra or {})
        return next(s for s in bc.slides(on_record(self.facts), self.base, 'piece-nb') if s['template'] == name)

    LINES = """() => [...document.querySelectorAll('.hl .ln')].map(e => { const r = document.createRange(); r.selectNodeContents(e);
        const b = r.getBoundingClientRect(); return [e.textContent, Math.round(b.left), Math.round(b.right)]; })"""

    def test_a_headline_is_one_shape_and_never_a_zigzag(self):
        # Lines either both meet the edges of the measure or stand on one centre: never one flush left and one flush right.
        for said in ('So Disney took the team.', 'So every country wants one', 'Neither one runs your life', 'Three companies keep moving the price', 'Your budget is the prize'):
            slide = self.filled('carousel-nb-why', {'headline_1': said, 'body_1': 'One by one, and in public'})
            lines = self.look(slide, self.LINES)
            with self.subTest(said=said, lines=lines):
                self.assertEqual(' '.join(text for text, _, _ in lines), said)
                for _, left, right in lines:
                    self.assertLessEqual(abs((left + right) / 2 - 540), 12)
                # No line stops on a word the next one needs.
                for text, _, _ in lines[:-1]:
                    self.assertNotIn(text.split()[-1].casefold(), {'the', 'a', 'an', 'of', 'so', 'every'})

    def test_the_company_beside_a_headline_is_the_one_it_names(self):
        rows = self.companies('Acme', 'Tall')
        said = {'headline_1': 'So Tall took the team.', 'source': 'The Journal, 9 April 2026'}
        names = "() => [...document.querySelectorAll('.logo,.mask')].filter(e => e.offsetWidth).map(e => e.getAttribute('aria-label'))"
        slide = self.filled('carousel-nb-document', said, rows)
        self.assertNotIn('Acme', self.look(slide, names))

    def test_a_mark_whose_lettering_would_be_too_small_is_not_set_beside_a_headline(self):
        # A symbol with a line of tiny capitals under it, as an awards body signs itself: read at arm's length it is dirt.
        capitals = ''.join(f'<path d="M{4 + i * 28} 270h20v26h-20z"/>' for i in range(14))
        (self.base / 'fine.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"><path d="M0 0h200v240H0zM240 90h160v150H240z"/>{capitals}</svg>')
        (self.base / 'plain.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"><path d="M0 0h200v300H0zM240 90h160v210H240z"/></svg>')
        # And a wordmark, the company's name in its own lettering, is never set beside that same name.
        (self.base / 'wide.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 300"><path d="M0 0h260v300H0zM320 90h480v210H320z"/></svg>')
        shown = "() => [[...document.querySelectorAll('.mask')].filter(e => e.offsetWidth).length, document.body.dataset.scrapWhy || '']"
        found = {}
        for logo in ('plain.svg', 'fine.svg', 'wide.svg'):
            self.facts['cover'].update(rows=[{'name': 'Grammys', 'logo': logo}], strip=[])
            slide = self.filled('carousel-nb-why', {'headline_1': 'The Grammys could not file it', 'body_1': 'Out for the writing, maybe in for the singing'})
            # Held at its cap, where its lines leave room for a mark: let go, they are set larger, meet both edges and need none.
            found[logo] = self.look(slide, shown, 110, True)[0]
            self.assertEqual(self.look(slide, shown, 110)[0], 0)
        self.assertEqual(found, {'plain.svg': 1, 'fine.svg': 0, 'wide.svg': 0})

    def test_a_turned_quote_slide_puts_its_headline_over_the_quote(self):
        # Drawn only when the front cover looks like the slides after it (bill_carousel.draw).
        slide = self.filled('carousel-nb-document', {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'})
        tops = "() => ['[data-bill]', '[data-field=quote]'].map(at => document.querySelector(at).getBoundingClientRect().top)"
        headline, quote = self.look(slide, tops)
        self.assertGreater(headline, quote)
        headline, quote = self.look({**slide, 'turned': True}, tops)
        self.assertLess(headline, quote)

    def test_the_labels_of_a_scale_never_run_together(self):
        chart = lambda label: {'headline_1': '40 of 60', 'body_1': f'{label} were made by a machine',
                               'data': {'rows': [{'n': 40}], 'source': 's1', 'whole': {'words': label, 'number': '60', 'unit': label}}}
        boxes = "() => [...document.querySelector('[data-scale]').children].map(e => { const r = e.getBoundingClientRect(); return [e.textContent, r.left, r.right]; })"
        for label in ('songs', 'sound files'):
            found = sorted(self.look(self.filled('carousel-nb-chart', chart(label)), boxes), key=lambda row: row[1])
            with self.subTest(label=label, found=found):
                self.assertEqual((found[0][0], found[-1][0]), ('0', f'60 {label}'.strip()))
                for (_, _, right), (_, left, _) in zip(found, found[1:]):
                    self.assertGreaterEqual(left - right, 24)
        # Should two ever touch all the same, the slide is refused and not drawn.
        real = bc._ticks
        self.addCleanup(setattr, bc, '_ticks', real)
        bc._ticks = lambda *a: '<span style="position:absolute;left:0">40</span><span style="position:absolute;left:30px">60 songs</span>'
        with self.assertRaisesRegex(bc.BillError, 'the labels of the scale run into each other'):
            self.one('carousel-nb-chart', chart('songs'))

    def test_a_number_that_is_the_whole_draws_no_blocks(self):
        slide = self.filled('carousel-nb-chart', {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days on one board', 'data': {'rows': [{'n': 60}], 'source': 's1'}})
        self.assertEqual(self.look(slide, "() => document.querySelectorAll('[data-scale], svg rect').length"), 0)

    def test_a_word_that_limits_a_number_is_the_small_line_over_it(self):
        # "Over 50% AI" once set OVER as the largest word on the slide.
        slide = self.filled('carousel-nb-chart', {'headline_1': 'Over 60 AI', 'body_1': 'boards in 30 days on one floor', 'data': {'rows': [{'n': 60}], 'source': 's1'}})
        size = "() => ['Over', '60 AI'].map(words => { const e = [...document.querySelectorAll('.slab, .hl .ln')].find(one => one.textContent.replace(/\\s/g, ' ').trim() === words); return e && parseFloat(getComputedStyle(e).fontSize); })"
        over, figure = self.look(slide, size)
        self.assertGreater(figure, 3 * over)

    def test_the_number_of_a_why_ends_on_the_foot_of_its_blocks_and_on_the_margin(self):
        # Under short words the band over them is tall, and a wide digit such as a 2 or a 4 met the side of its box
        # before its foot, while the blocks beside it went on down.
        for n, of in ((2, 2), (4, 4), (1, 2)):
            image = self.one('carousel-nb-why', {'headline_1': 'The Grammys could not file it', 'why': {'n': n, 'of': of},
                                                 'body_1': 'Out for the writing, maybe in for the singing'})
            ground = image.getpixel((20, 20))
            end = next(y for y in range(1350) if image.getpixel((20, y)) != ground)
            foot = [max(y for x in xs for y in range(end) if image.getpixel((x, y)) != ground) for xs in (range(88, 600, 5), range(690, 994, 3))]
            self.assertLessEqual(abs(foot[0] - foot[1]), 6, (n, of, foot))
            # Its ink ends on the right margin, as the words below it do.
            edge = max(x for x in range(690, 1080) for y in range(100, end - 60, 5) if image.getpixel((x, y)) != ground)
            self.assertLessEqual(abs(edge - 993), 4, (n, of, edge))

    def test_a_short_headline_takes_two_larger_lines_where_the_page_has_the_height(self):
        said = {'headline_1': 'Speed is the product', 'body_1': 'A finished advert in minutes'}
        lines = self.look(self.filled('carousel-nb-why', said), self.LINES, 143)
        self.assertEqual(len(lines), 2, lines)
        self.assertEqual(' '.join(text for text, _, _ in lines), 'Speed is the product')
        # Company marks under the words give way to them: the headline leads.
        rows = self.companies('Acme', 'Wide')
        lines = self.look(self.filled('carousel-nb-why', {**said, 'logos': ['Acme', 'Wide']}, rows), self.LINES, 143)
        self.assertEqual(len(lines), 2, lines)

    LED = """() => { const m = document.querySelector('.page > .onink > .abs > svg').getBoundingClientRect().height,
        l = [...document.querySelectorAll('.hl .ln')].map(e => e.offsetHeight), s = document.querySelector('.say');
        return {blocks: m, capitals: l, support: s ? parseFloat(getComputedStyle(s).fontSize) * .69 : 0}; }"""

    def test_the_headline_leads_its_counter_on_every_numbered_slide(self):
        # The judges' own: a short headline over one mark, and one that stood on a single line. The approved picture sets
        # capitals of 170 px over blocks of 298 px.
        rows = self.companies('Acme')
        whys = [{'headline_1': 'The dull work was the training', 'body_1': 'AI writes the first draft now', 'logos': ['Acme']},
                {'headline_1': 'It watches, then offers', 'body_1': 'You still press the button', 'logos': ['Acme']},
                {'headline_1': 'Nobody hired means nobody trained', 'body_1': 'The 2030 seniors are juniors today'}]
        self.facts['cover'].update(rows)
        self.facts['library'] = {'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
                                 'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'units of AI use in 30 days', 'data': {'rows': [{'n': 60}], 'source': 's1'}},
                                 'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                                 'carousel-nb-close': CLOSE}
        (self.base / 'out').mkdir()
        for pair in (whys[:2], whys[1:], whys[::2]):
            self.facts['library']['carousel-nb-why'] = pair
            (self.base / 'cover-facts.json').write_text(json.dumps(on_record(self.facts)), encoding='utf-8')
            _, records = bc.build(self.base / 'cover-facts.json', 'piece-nb', self.base / 'out')
            numbered = [r for r in records if r.get('why')]
            self.assertEqual(len({r['meter_band_px'] for r in numbered}), 1)
            drawn = [s for s in bc.slides(on_record(self.facts), self.base, 'piece-nb') if s.get('why')]
            for slide in drawn:
                led = self.look(slide, self.LED, 143)
                with self.subTest(headline=slide['text']['headline_1']):
                    self.assertGreaterEqual(sum(led['capitals']) / len(led['capitals']), bc.LEADS * led['blocks'] - 1, led)
                    self.assertGreater(max(led['capitals']), led['support'], 'the support line never speaks over the headline')
        # And the page itself is refused when they are the wrong way round.
        with unittest.mock.patch.object(bc, 'LEVELS', (560,)), self.assertRaisesRegex(bc.BillError, 'the counter outweighs the headline'):
            bc.build(self.base / 'cover-facts.json', 'piece-nb', self.base / 'out')

    def test_the_photograph_under_a_why_takes_the_room_its_words_leave(self):
        said = {'headline_1': 'Neither one runs your life', 'body_1': 'You still say yes to the payment'}
        picture = {'photo_1': {'src': 'story.png', 'subject': [.3, .2, .4, .6], 'artist': 'A. Person', 'license': 'CC BY 4.0', 'file_page': 'https://thejournalpaper.net/photograph'}}
        filled = self.filled('carousel-nb-why', said)
        self.facts['library']['images'] = {'carousel-nb-why': [picture, {'photo_1': {**picture['photo_1'], 'src': 'story-2.png'}}]}
        slide = next(s for s in bc.slides(on_record(self.facts), self.base, 'piece-nb') if s['template'] == filled['template'])
        words, photo = self.look(slide, """() => [document.querySelector('.page > .band'), document.querySelector('.page img').parentElement]
            .map(at => Math.round(at.getBoundingClientRect().height))""", 143)
        # The picture is as tall as the page allows under the blocks and the words, never the strip it may shrink to.
        self.assertGreaterEqual(photo, 380)
        self.assertLessEqual(290 + words + photo, 1351)

    def test_a_row_of_marks_the_centring_check_moves_stands_together_and_never_with_one_off_its_margin(self):
        # Amazon's mark is a letter over a wider smile. The deck check reads the letter, so a row pinned to both margins
        # was pushed off one of them until the letters were central.
        logos = ROOT / 'docs/plans/2026-10-14-wednesday/logos'   # the piece it was seen on
        for name in ('amazon-cream.svg', 'meta-cream.svg'):
            (self.base / name).write_bytes((logos / name).read_bytes())
        rows = {'rows': [{'name': 'Amazon', 'logo': 'amazon-cream.svg'}, {'name': 'Meta', 'logo': 'meta-cream.svg'}]}
        image = self.one('carousel-nb-why', {'headline_1': 'The shop loses the customer it used to know', 'logos': ['Amazon', 'Meta'],
                                             'body_1': 'Your agent buys, so the shop never meets you.'}, extra=rows)
        ground = image.getpixel((20, 1345))
        top = next(y for y in range(1345, 0, -1) if image.getpixel((20, y)) != ground) + 2
        ink = [x for x in range(1080) if any(image.getpixel((x, y)) != ground for y in range(top, 1340, 3))]
        flush = (ink[0] <= 90, ink[-1] >= 989)
        self.assertEqual(flush[0], flush[1], (ink[0], ink[-1]))

    def test_no_line_meets_the_edges_by_gaps_a_reader_can_see(self):
        # "of intensive care," over "billed at $195,000" met both edges with its spaces a third wider than the line below.
        slide = self.filled('carousel-nb-chart', {'headline_1': '4 hours', 'body_1': 'of intensive care, billed at $195,000',
                                                  'data': {'rows': [{'n': 4}], 'source': 's1'}, 'source': 'The Journal, 9 April 2026'})
        gaps = self.look(slide, """() => [...document.querySelectorAll('[data-set] > *')].map(line => {
            const set = getComputedStyle(line); return (parseFloat(set.wordSpacing) || 0) / parseFloat(set.fontSize); })""")
        self.assertGreaterEqual(len(gaps), 2)
        self.assertLessEqual(max(gaps), .055, gaps)

    def test_two_short_sentences_and_one_line_headlines_both_fill_the_evidence_slide(self):
        self.facts['image_led'].update(proof_mark='just used')
        for quote, mark, said in (('The AI was just used to do the layer of the vocal.', 'the layer of the vocal', 'It is both.'),
                                  ('Gemini 4 Argon launches at an introductory price of $2 per million input tokens', 'an introductory price', 'Introductory means it ends.'),
                                  ('Higgsfield raises $400M Series B, quadrupling its valuation in 8 months to $5.4B', 'quadrupling its valuation', 'Higgsfield, taken apart'),
                                  ('Grok Bot is your team of always-on agents', 'always-on agents', 'So I tested both.')):
            with self.subTest(quote=quote):
                self.one('carousel-nb-document', {'headline_1': said, 'source': 'The Journal, 9 April 2026',
                                                  'quote': {'words': quote, 'sentence': quote, 'source': 's1', 'mark': mark}})

    def test_a_long_publisher_and_its_date_never_meet(self):
        f = self.facts
        f['sources']['s2'] = ['Amazon memo, via CNBC, 27 October 2026', 'https://thejournalpaper.net/memo']
        f['library'] = {'order': ['carousel-nb-howto-step'], 'carousel-nb-close': CLOSE,
                        'carousel-nb-howto-step': {'step_1': 'Ask what the work was for', 'prompt': 'Who needed this?', 'source': 'Amazon memo, via CNBC, 27 October 2026',
                                                   'quote': {'words': 'Please do not use AI just for the sake of using AI', 'sentence': 'Please do not use AI just for the sake of using AI', 'source': 's2', 'mark': 'just for the sake'}}}
        slide = bc.slides(f, self.base, 'how-to-nb')[0]
        row = self.look(slide, "() => [...document.querySelector('[data-row]').children].map(e => { const r = e.getBoundingClientRect(); return [e.textContent, r.left, r.top, r.right, r.bottom]; })")
        self.assertEqual([text for text, *_ in row], ['Amazon memo, via CNBC', '27\u00a0October\u00a02026'])   # a date never breaks
        (_, left, _, right, bottom), (_, second, top, far, _) = row
        self.assertTrue(second - right >= 40 or top >= bottom - 1, row)
        for _, a, _, b, _ in row:
            self.assertTrue(a >= 80 and b <= 1000, row)

    def test_the_cover_stays_the_biggest_thing_in_the_deck(self):
        # A row of tall symbols and headlines that land a little over the cap once put this deck at 1.1 times.
        rows = self.companies('Acme', 'Wide', 'Tall')
        self.facts['cover'].update(rows)
        self.facts['thumbs']['headline'] = ['WHAT WILL AI', 'COST NEXT?']
        slides, _ = self.draw('piece-nb', {
            'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
            'carousel-nb-chart': {'headline_1': '$2 to start', 'body_1': 'per million input tokens, and $10 per million out', 'data': {'rows': [{'n': 2}], 'source': 's1'}},
            'carousel-nb-document': {'headline_1': 'Introductory means it ends.', 'source': 'The Journal, 9 April 2026'},
            'carousel-nb-why': [{'headline_1': 'Three companies keep moving the price', 'body_1': 'Each cut comes with a new model', 'logos': ['Acme', 'Wide', 'Tall']},
                                {'headline_1': 'Your budget is the prize', 'body_1': 'Sign for a year and they stop'}],
            'carousel-nb-close': {'body_1': 'Never budget on a launch price.', 'label_1': 'makeyourmindup.ai'}})
        self.assertEqual(carousel_layout.problems([str(path) for path in slides])[0], [])

    def test_a_headline_held_at_its_cap_meets_both_edges_and_opens_by_a_hair(self):
        self.facts['library'] = {'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
                                 'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days on one board, per the Journal',
                                                       'data': {'rows': [{'n': 60}], 'source': 's1'}},
                                 'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                                 'carousel-nb-why': [{'headline_1': 'Then three companies backed down', 'body_1': 'One by one'}] * 2, 'carousel-nb-close': CLOSE}
        slide = bc.slides(on_record(self.facts), self.base, 'piece-nb')[2]
        page_file = self.base / 'held.html'
        page_file.write_text(bc.document(slide, on_record(self.facts), '#FF6A4D', cap=143, hold=True), encoding='utf-8')
        with sync_playwright() as play:
            browser = play.chromium.launch()
            try:
                page = browser.new_page(viewport={'width': 1080, 'height': 1350})
                page.goto(page_file.as_uri())
                regions = page.evaluate('window.coverReady')
                lines = page.evaluate("""() => [...document.querySelectorAll('.hl .ln')].map(e => { const s = getComputedStyle(e);
                    return [e.textContent, parseFloat(s.letterSpacing) / parseFloat(s.fontSize) || 0]; })""")
            finally:
                browser.close()
        self.assertEqual([text for text, _ in lines], ['Then three companies', 'backed down'])
        self.assertTrue(0 < lines[1][1] <= .06 and lines[0][1] == 0, lines)
        heads = [r for r in regions if r['role'] == 'text' and r['bottom'] - r['top'] > 90 and r['right'] - r['left'] > 800]
        self.assertGreaterEqual(len(heads), 2)
        for r in heads:
            self.assertLessEqual(r['bottom'] - r['top'], 146)
            self.assertLessEqual(max(abs(r['left'] - 86), abs(r['right'] - 994)), 2)

    def test_a_line_that_only_names_the_companies_under_it_is_refused(self):
        for line in ('Acme, Wide and Tall', 'Acme and then Wide'):
            with self.subTest(line=line), self.assertRaisesRegex(bc.BillError, 'only names the companies whose logos stand under it'):
                self.one('carousel-nb-why', {'headline_1': 'Three backed down', 'body_1': line, 'logos': ['Acme', 'Wide', 'Tall']},
                         extra=self.companies('Acme', 'Wide', 'Tall'))

    def test_the_change_a_refusal_offers_was_drawn_and_stood(self):
        # A long number on one line leaves its page half empty, and the old advice ("shorten the headline") made it no better.
        self.facts['sources']['s1'][0] = 'The Journal, 9 April 2026: the hospital billed $195,000 for four hours'
        item = {'headline_1': '$195,000', 'body_1': 'billed for four hours', 'data': {'rows': [{'n': 195000}], 'source': 's1'}}
        with self.assertRaises(bc.BillError) as refused:
            self.one('carousel-nb-chart', item)
        self.assertRegex(str(refused.exception), 'What to change: .* Tried on this slide, and it stands|Nothing this slide takes was found that puts it right')

    def test_a_cure_that_does_not_work_is_never_offered(self):
        slide = {'template': 'carousel-nb-why', 'text': {'headline_1': 'Three backed down in one week', 'body_1': 'One by one'}, 'images': {},
                 'item': {'id': 'carousel-nb-why', 'slots': {'headline_1': {'max_chars': 44}, 'body_1': {'max_chars': 60, 'optional': True}}}}
        offered = [cure for cure, _ in bc._cures(slide)]
        self.assertGreater(len(offered), 1)
        last = next(changed for cure, changed in bc._cures(slide) if cure == offered[-1])
        self.assertIn(f'What to change: {offered[-1]}. Tried', bc._cured(slide, 'It is empty', lambda changed: changed == last))
        self.assertIn('give these words another slide', bc._cured(slide, 'It is empty', lambda changed: False))

    def test_two_plain_why_slides_in_a_row_are_not_one_page_twice(self):
        tops = []
        self.facts['library'] = {'order': ['carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why', 'carousel-nb-why'], 'carousel-nb-close': CLOSE,
                                 'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                                 'carousel-nb-why': [{'headline_1': 'Nobody needed the tasks', 'body_1': 'Only the board did'},
                                                     {'headline_1': 'Then the board went dark', 'body_1': 'One by one, and in public'},
                                                     {'headline_1': 'Now nobody keeps score', 'body_1': 'And the work goes on'}]}
        whys = [slide for slide in bc.slides(on_record(self.facts), self.base, 'piece-words-nb') if slide['template'] == 'carousel-nb-why']
        out = self.base / 'whys'
        out.mkdir()
        for record in bc.draw(whys, self.facts, out, 'piece-words-nb'):
            with Image.open(out / record['file']) as drawn:
                tops.append(drawn.convert('RGB').getpixel((10, 450)))
        self.assertEqual(len(tops), 3)
        self.assertNotEqual(tops[0], tops[1])
        self.assertNotEqual(tops[1], tops[2])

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
            'carousel-nb-howto-step': {'step_1': 'Counterinstitutionalisationallymindednes', 'prompt': 'Did sales move?', 'source': 'The Journal, 9 April 2026'}}
        facts_file = self.base / 'cover-facts.json'
        facts_file.write_text(json.dumps(on_record(self.facts)), encoding='utf-8')
        out = self.base / 'out-long'
        out.mkdir()
        with self.assertRaisesRegex(bc.BillError, r'slide 2 \(carousel-nb-howto-step\): The headline is too long'):
            bc.build(facts_file, 'how-to-nb', out)
        self.assertEqual(list((out / 'carousel').glob('slide-02.png')), [])


if __name__ == '__main__':
    unittest.main()
