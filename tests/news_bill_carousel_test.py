"""The News Bill carousels (scripts/library/bill_carousel.py, docs/ve/cards/library/news-bill): the look
beside the locked v5 Library.

Ruling (Krish, 2026-12-25): "The rest you can upgrade". What these hold: the look's templates and sets sit beside
v5's in their own folder and share no name with them; the registry, config/carousel-format.json and
config/asset-routes.json agree; a set is drawn in this look only when asked or when the piece's own records say so;
every word is the piece's own and escaped; evidence names a source of the piece; bars draw only a sourced number the
slide states; the templates carry none of the things the look bans; and the one route checks the signed sources
before it draws in any look. The drawn pixels are checked in tests/news_bill_carousel_browser_test.py."""
import hashlib
import copy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts/library'), str(ROOT / 'scripts/post-pack'),
                str(ROOT / 'scripts/covers')]
import asset_routes
import bill_carousel as bc
import carousel_format as cf
import carousel_make
import make_piece
from news_bill_fixtures import on_record

HOME = ROOT / 'docs/ve/cards/library/news-bill'
QUOTE = 'A worker built a board so the team can compete <to be> the top user'


def facts():
    return {'subchannel': 'mind.the.gap', 'date': '2026-11-13', 'piece_id': 'story', 'our_numbers': ['Three firms', 'One, two and three'],
            'sources': {'s1': ['The Journal, 9 April 2026', 'https://thejournalpaper.net/april']},
            'cover': {'proof': {'source': 's1', 'tag': 'Journal', 'alt': 'The Journal, 9 April 2026: ' + QUOTE}},
            'image_led': {'proof_caption': 'The Journal, 9 April 2026', 'proof_mark': 'compete <to be> the top user'},
            'library': {
                'order': ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why'],
                'carousel-nb-chart': {'headline_1': '60 trillion', 'body_1': 'tokens in 30 days on one <board>',
                                      'data': {'rows': [{'n': 60}], 'source': 's1', 'sentence': '60 trillion tokens went by in 30 days on one <board>'}},
                'carousel-nb-document': {'headline_1': 'They gamed it.', 'source': 'The Journal, 9 April 2026'},
                'carousel-nb-why': [{'headline_1': 'Nobody needed the tasks', 'body_1': 'Only the tokens & the chart'},
                                    {'headline_1': 'Three firms backed down', 'body_1': 'One, two and three.'}],
                'carousel-nb-close': {'body_1': 'Whatever you count, people learn to make.', 'label_1': 'makeyourmindup.ai'}}}


def deck(piece='docs/plans/x'):
    f = facts()['library']
    return {'schema': 'carousel-deck/3', 'piece': piece, 'set': 'piece-nb', 'slides': [
        {'template': 'carousel-nb-cover', 'made_by': 'make_covers.py', 'title_shape': 'who_did_what',
         'text': {'headline': {'words': 'They faked the use'}}, 'visual': {'kind': 'photo', 'share': .6}, 'wordmark': 'one-line'},
        {'template': 'carousel-nb-chart', 'text': {'glance': {'words': '60 trillion'},
                                                   'support': {'words': f['carousel-nb-chart']['body_1'], 'slot': 'body_1'}},
         'visual': {'kind': 'number', 'share': .6}},
        {'template': 'carousel-nb-document', 'text': {'glance': {'words': 'They gamed it.'},
                                                      'source': {'words': 'The Journal, 9 April 2026', 'slot': 'source'}},
         'visual': {'kind': 'document', 'share': .5}},
        *[{'template': 'carousel-nb-why', 'text': {'glance': {'words': row['headline_1']},
                                                   'support': {'words': row['body_1'], 'slot': 'body_1'}},
           'visual': {'kind': 'meter', 'share': .5}} for row in f['carousel-nb-why']],
        {'template': 'carousel-nb-close', 'text': {'takeaway': {'words': f['carousel-nb-close']['body_1'], 'lines': 2},
                                                   'site': {'words': 'makeyourmindup.ai', 'slot': 'label_1'}},
         'payoff': 'people learn to make', 'wordmark': 'S3h'}]}


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.reg = bc.registry()
        self.v5 = json.loads((ROOT / 'docs/ve/cards/library/library.json').read_text(encoding='utf-8'))
        self.fmt = cf.rules()

    def test_the_look_sits_beside_v5_and_shares_no_name_with_it(self):
        ids = {item['id'] for item in self.v5['items']}
        self.assertFalse(ids & {item['id'] for item in self.reg['items']})
        self.assertFalse(set(self.v5['carousel_sets']) & set(self.reg['carousel_sets']))
        merged = bc.merged(self.v5)
        self.assertEqual(len(merged['items']), len(self.v5['items']) + len(self.reg['items']))
        self.assertEqual(self.v5['carousel_sets'], {k: v for k, v in merged['carousel_sets'].items() if k in self.v5['carousel_sets']})
        clash = copy.deepcopy(self.v5)
        clash['items'].append({'id': 'carousel-nb-why'})
        with self.assertRaisesRegex(bc.BillError, 'repeats a v5 name'):
            bc.merged(clash)

    def test_every_template_is_proposed_and_has_its_file(self):
        for item in self.reg['items']:
            self.assertEqual(item['status'], 'proposed', item['id'])
            self.assertEqual(item['look'], 'news-bill')
            if item['id'] != 'carousel-nb-cover':
                self.assertTrue((HOME / item['template']).is_file(), item['id'])
        used = {t for s in self.reg['carousel_sets'].values() for t in [s['cover'], s['close'], *s['inside']]}
        self.assertEqual(used, {item['id'] for item in self.reg['items']})

    def test_the_registry_the_format_rows_and_the_routes_agree(self):
        self.assertEqual(cf.library_disagreements(self.fmt, bc.merged(self.v5)),
                         self.fmt['library_shrink_known']['lines'])
        twins = self.fmt['looks']['news-bill']['sets']
        self.assertEqual(twins, self.reg['twins'])
        orders = self.fmt['looks']['news-bill']['orders']
        self.assertEqual({k: self.fmt['sets'][k] for k in [*twins.values(), *orders]}, self.reg['carousel_sets'])
        routes = asset_routes.load()
        look = routes['commands']['carousel']['looks']['news-bill']
        self.assertEqual(look['sets'], twins)
        self.assertEqual((orders, look['orders']), (self.reg['orders'], self.reg['orders']))
        self.assertEqual(set(look['templates']), {item['id'] for item in self.reg['items']})
        self.assertEqual(asset_routes.problems(routes, asset_routes.checkout_registry(self.v5)), [])

    def test_a_twin_is_held_to_its_v5_sets_counts(self):
        self.assertEqual(cf.look_of(self.fmt, 'piece-nb'), ('piece', 'news-bill'))
        self.assertEqual(cf.look_of(self.fmt, 'piece'), ('piece', None))
        self.assertEqual(cf.look_of(self.fmt, 'piece-words-nb'), ('piece', 'news-bill'))
        self.assertEqual(cf.deck_problems(deck(), self.fmt, cf.library()), [])
        five = deck()
        del five['slides'][4]
        self.assertTrue(any('piece-nb carousel is 6' in p for p in cf.deck_problems(five, self.fmt, cf.library())))
        v5_mark = deck()
        v5_mark['slides'][0]['wordmark'] = 'V4'
        self.assertTrue(any('one-line wordmark' in p for p in cf.deck_problems(v5_mark, self.fmt, cf.library())))
        asks = deck()
        asks['slides'][3]['text']['glance']['words'] = 'Who needed the tasks?'
        self.assertTrue(any('asks a question' in p for p in cf.deck_problems(asks, self.fmt, cf.library())))

    def test_a_piece_with_no_number_has_a_carousel(self):
        f, d = facts(), deck()
        number = f['library'].pop('carousel-nb-chart')
        with self.assertRaisesRegex(bc.BillError, r'this piece gives none. A story with no number runs as --set piece-words-nb'):
            bc.slides(f, Path('.'), 'piece-nb')
        why = {'headline_1': 'Nobody asked who it was for', 'body_1': 'The chart ranked use & nothing else'}
        f['library']['carousel-nb-why'].append(why)
        f['library']['carousel-nb-document']['headline_1'] = d['slides'][2]['text']['glance']['words'] = 'Staff gamed the board.'   # slide 2 stands alone
        f['library']['order'] = ['carousel-nb-document', 'carousel-nb-why', 'carousel-nb-why', 'carousel-nb-why']
        made = bc.slides(f, Path('.'), 'piece-words-nb')
        self.assertEqual([s['template'] for s in made], [*f['library']['order'], 'carousel-nb-close'])
        self.assertEqual(bc.twin('piece-words-nb', 'news-bill'), 'piece-words-nb')
        # Its deck is held to the piece's own six slides, and a set with a number keeps opening on it.
        row = copy.deepcopy(d['slides'][4])
        row['text'] = {'glance': {'words': why['headline_1']}, 'support': {'words': why['body_1'], 'slot': 'body_1'}}
        d.update(set='piece-words-nb', slides=[d['slides'][0], *d['slides'][2:5], row, d['slides'][5]])
        self.assertEqual(cf.deck_problems(d, self.fmt, cf.library()), [])
        self.assertTrue(any('piece-words-nb carousel is 6' in p for p in cf.deck_problems({**d, 'slides': [*d['slides'][:4], d['slides'][5]]}, self.fmt, cf.library())))
        self.assertTrue(cf.deck_problems({**d, 'set': 'piece-nb'}, self.fmt, cf.library()))
        self.assertTrue(number)

    def test_no_text_slot_may_go_below_the_floors(self):
        for item in self.reg['items']:
            for name, slot in item['slots'].items():
                if 'min_size_px' in slot:
                    # 52 px of Epunda Slab stands 36 px of ink from the line to a capital's top, over the 35 px floor of
                    # config/carousel-layout.json; draw() also measures every drawn slide and refuses a smaller line.
                    self.assertGreaterEqual(slot['min_size_px'], 52, f'{item["id"]}.{name}')
                    self.assertGreaterEqual(slot['min_size_px'], self.fmt['type_floor_px'])
                if slot.get('deck') == 'glance':
                    self.assertGreaterEqual(slot['min_size_px'], self.fmt['inside']['glance_px_min'])


class SwitchTest(unittest.TestCase):
    def test_a_set_is_drawn_in_this_look_only_when_asked(self):
        self.assertEqual(bc.twin('piece', 'v5'), 'piece')
        self.assertEqual(bc.twin('piece', 'news-bill'), 'piece-nb')
        self.assertEqual(bc.twin('good-news-nb', 'news-bill'), 'good-news-nb')
        with self.assertRaisesRegex(bc.BillError, 'no quiz carousel yet'):
            bc.twin('quiz', 'news-bill')
        with self.assertRaisesRegex(bc.BillError, 'name the v5 set'):
            bc.twin('piece-nb', 'v5')

    def test_the_one_route_checks_the_signed_sources_before_it_draws_in_this_look(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck_file = tmp / 'deck.json'
            deck_file.write_text(json.dumps(deck()), encoding='utf-8')
            calls = []

            def run(argv, **_):
                calls.append([str(part) for part in argv])
                held = any('--check-still-sources' in part for part in calls[-1])
                return type('Done', (), {'returncode': 1 if held else 0, 'stdout': '', 'stderr': 'STILL SOURCES FAILED: motion.js'})()

            with self.assertRaises(carousel_make.Refused) as refused:
                carousel_make.make('docs/plans/x', 'piece', deck_file, tmp / 'out', run=run, look='news-bill')
            self.assertEqual(len(calls), 1)
            self.assertIn('docs/ve/cards/library/render.py', calls[0])
            self.assertIn('Stopped at signed sources', str(refused.exception))
            receipt = json.loads((tmp / 'out/carousel-receipt.json').read_text(encoding='utf-8'))
            self.assertFalse(receipt['passed'])
            self.assertEqual((receipt['look'], receipt['set']), ('news-bill', 'piece-nb'))

    def test_what_is_made_in_the_look_is_reviewed_in_it(self):
        import carousel_review
        from pack_review import look_of
        v5, bill = carousel_review.stylesheet(), carousel_review.stylesheet('news-bill', '.own{}')
        self.assertNotIn('Epunda', v5)
        self.assertIn('Fraunces', v5)
        self.assertIn('font-family:"Epunda Slab"', bill)
        self.assertIn('.own{}', bill)
        self.assertNotIn('font-family:Fraunces;', bill)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(look_of(tmp), 'v5')
            (Path(tmp) / 'covers.json').write_text('{"look": "news-bill"}', encoding='utf-8')
            self.assertEqual(look_of(tmp), 'news-bill')

    def test_news_bill_draws_the_cover_first_and_passes_the_look_to_both_makers(self):
        fmt = cf.rules()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deck_file = tmp / 'deck.json'
            deck_file.write_text(json.dumps(deck()), encoding='utf-8')
            calls = []

            def run(argv, **_):
                calls.append([str(part) for part in argv])
                return type('Done', (), {'returncode': 1 if len(calls) == 3 else 0, 'stdout': '', 'stderr': 'stop'})()

            with self.assertRaises(carousel_make.Refused):
                carousel_make.make('docs/plans/x', 'piece', deck_file, tmp / 'out', run=run, look='news-bill')
            self.assertEqual(len(calls), 3)
            self.assertEqual(calls[1][1], fmt['route']['covers'][1])
            self.assertEqual(calls[2][1], fmt['route']['carousel'][1])
            self.assertIn('piece-nb', calls[2])
            for call in calls[1:]:
                self.assertEqual(call[-2:], ['--look', 'news-bill'])

    def test_the_routes_file_names_the_look_for_covers_and_its_three_sets_and_nothing_else(self):
        routes = asset_routes.load()
        drawn, refused = set(), set()
        for row in routes['kinds']:
            if row['status'] != 'route':
                continue
            try:
                argv = asset_routes.command_for(routes, row['kind'], 'p', 'o', look='news-bill')
                self.assertEqual(argv[-2:], ['--look', 'news-bill'], row['kind'])
                drawn.add(row.get('set') or row['command'])
            except asset_routes.Refused as error:
                self.assertEqual(error.code, 3, row['kind'])
                refused.add(row.get('set') or row['command'])
        self.assertEqual(drawn, {'covers', 'piece', 'good-news', 'how-to'})
        self.assertEqual(refused, {'simple-advice', 'explainer', 'quiz', 'meme', 'card', 'cover-in-cut'})

    def test_make_piece_refuses_a_look_for_a_single_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'cover-facts.json').write_text(json.dumps(facts()), encoding='utf-8')
            self.assertEqual(make_piece.main([tmp, '--card', 'social-quote', '--look', 'news-bill', '--out', tmp + '/o']), 1)


class FillTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def refused(self, change, pattern, set_name='piece-nb'):
        f = facts()
        change(f)
        with self.assertRaisesRegex(bc.BillError, pattern):
            bc.slides(f, self.base, set_name)

    def test_the_whole_set_fills_from_the_pieces_own_words(self):
        drawn = bc.slides(facts(), self.base, 'piece-nb')
        self.assertEqual([s['template'] for s in drawn], ['carousel-nb-chart', 'carousel-nb-document', 'carousel-nb-why',
                                                          'carousel-nb-why', 'carousel-nb-close'])
        self.assertEqual(drawn[1]['quote'], {'words': QUOTE, 'mark': 'compete <to be> the top user', 'source': 's1', 'outlet': 'The Journal, 9 April 2026', 'by': '',
                                             'source_entry': 'The Journal, 9 April 2026', 'address': 'https://thejournalpaper.net/april',
                                             'sentence': QUOTE, 'cut': [False, False], 'left_out': ['', '']})
        # With no ladder in the facts, the meter says which why of this carousel's whys.
        self.assertEqual([s['why'] for s in drawn[2:4]], [{'n': 1, 'of': 2}, {'n': 2, 'of': 2}])
        self.assertEqual(bc.binding_problems(deck(), drawn), [])

    def test_a_missing_word_a_long_word_or_an_unknown_slot_is_refused_by_name(self):
        self.refused(lambda f: f['library']['carousel-nb-close'].pop('body_1'), 'carousel-nb-close needs its body_1')
        self.refused(lambda f: f['library']['carousel-nb-chart'].update(headline_1='x' * 17), 'the slot holds 16')
        self.refused(lambda f: f['library']['carousel-nb-document'].update(source='The Long Name of a Publisher in Seoul, 9 April 2026'), 'print the month in place of the day')
        self.refused(lambda f: f['library']['carousel-nb-chart'].update(kicker='News'), 'unknown slots kicker')
        self.refused(lambda f: f['library'].update({'carousel-nb-why': f['library']['carousel-nb-why'][0]}), 'a list of 2 objects')
        self.refused(lambda f: f['library'].update(order=['carousel-nb-why']), 'in that order, repeated whole')
        self.refused(lambda f: f['library']['carousel-nb-why'][0].pop('body_1'), 'a support line .body_1., the piece')

    def test_a_quotes_outlet_and_date_are_the_named_sources_own(self):
        self.refused(lambda f: f['library']['carousel-nb-document'].update(source='The Post, 9 April 2026'), 'carousel-nb-document.source')
        self.refused(lambda f: f['library']['carousel-nb-document'].update(source='The Journal, 8 April 2026'), 'the date in')
        self.refused(lambda f: f['sources'].update(s1=['The Post, 9 April 2026', 'https://thejournalpaper.net/april']), 'carousel-nb-document.source')
        slide = bc.slides(facts(), self.base, 'piece-nb')[1]
        note = bc.compare_with([{'slide': 3, **slide}])
        self.assertEqual(bc.look_at([{'slide': 3, **slide}]), [])   # a whole quote is compared, and nothing is in doubt
        self.assertEqual(len(note), 1)
        for part in ('slide 3: compare these words with the source', QUOTE, 'The Journal, 9 April 2026', 'https://thejournalpaper.net/april'):
            self.assertIn(part, note[0])

    def test_a_how_to_step_says_whose_words_it_quotes(self):
        f = facts()
        step = {'step_1': 'Ask what the work was for', 'prompt': 'Who needed this?', 'source': 'The Journal, 9 April 2026',
                'quote': {'words': 'Staff were ranked by use', 'sentence': 'Staff were ranked by use.', 'source': 's1', 'mark': 'ranked by use'}}
        f['library'] = {'order': ['carousel-nb-howto-step'], 'carousel-nb-howto-step': step, 'carousel-nb-close': f['library']['carousel-nb-close']}
        drawn = bc.slides(f, self.base, 'how-to-nb')[0]
        self.assertEqual(drawn['quote']['outlet'], 'The Journal, 9 April 2026')
        body = bc.document(drawn, f, '#FF6A4D').split('</style>', 1)[1]
        self.assertIn('The Journal', body)
        self.assertIn('9 April 2026', body)
        del step['source']
        with self.assertRaisesRegex(bc.BillError, 'needs its source'):
            bc.slides(f, self.base, 'how-to-nb')

    def test_the_maker_prints_and_records_each_quote_to_compare(self):
        import contextlib
        import io
        out = self.base / 'made'
        out.mkdir()
        slide = bc.slides(facts(), self.base, 'piece-nb')[1]
        quote = {**slide['quote'], 'words': 'It\u2019s the top user'}
        real = bc.build
        self.addCleanup(setattr, bc, 'build', real)
        (out / 'carousel').mkdir()
        (out / 'carousel/slide-03.png').write_bytes(b'x')
        bc.build = lambda *a, **k: (None, [{'slide': 3, 'template': 'carousel-nb-document', 'file': 'carousel/slide-03.png', 'sha256': hashlib.sha256(b'x').hexdigest(), 'quote': quote, 'claims': slide['claims'],
                                                  'compare': slide['compare'], 'doubts': ['this one is in doubt']}])
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            make_piece.news_bill(self.base / 'cover-facts.json', 'piece-nb', out, None, False)
        # What is compared on every carousel reads apart from what is in doubt about this one.
        self.assertIn(f'compare: slide 3: compare these words with the source: "{QUOTE}" printed as The Journal, 9 April 2026, from https://thejournalpaper.net/april', said.getvalue())
        self.assertIn('look at this: slide 3: this one is in doubt', said.getvalue())
        kept = (out / 'bill-carousel.json').read_text(encoding='utf-8')
        self.assertIn('It\u2019s the top user', kept)
        self.assertEqual(json.loads(kept)['slides'][0]['quote']['address'], 'https://thejournalpaper.net/april')
        # The receipt holds the card a named reader answers, with the whole sentence and the picture it is on.
        card = next(one for one in json.loads(kept)['cards'] if one['kind'] == 'quote')
        self.assertEqual((card['recorded'], card['link'], card['date'], card['files']), (QUOTE, 'https://thejournalpaper.net/april', '2026-04-09',
                         [{'file': 'carousel/slide-03.png', 'sha256': hashlib.sha256(b'x').hexdigest()}]))
        # Each picture's own claims are kept beside its sha256, and the cards are worked out from them (bill_cards.cards_of).
        self.assertEqual([one['recorded'] for one in json.loads(kept)['slides'][0]['claims'] if one['kind'] == 'quote'], [QUOTE])

    def test_bars_draw_only_a_sourced_number_the_slide_states(self):
        chart = lambda f: f['library']['carousel-nb-chart']
        self.refused(lambda f: chart(f).pop('data'), 'needs its number from the piece')
        self.refused(lambda f: chart(f)['data'].pop('source'), 'a number with no source')
        self.refused(lambda f: chart(f)['data'].update(source='s9'), 'a number with no source')
        for n in (59, 61, 0):
            self.refused(lambda f: chart(f)['data'].update(rows=[{'n': n}]), 'the headline says 60 trillion')
        self.refused(lambda f: chart(f)['data'].update(rows=[{'n': 60}, {'n': 60}]), 'draws one number')
        self.refused(lambda f: chart(f)['data'].update(of=59), 'a bar needs its whole named in full')
        self.refused(lambda f: chart(f)['data'].update(note='estimated'), 'which nothing reads')
        # More blocks than a phone can count are refused, and so is a part in another multiplier than its whole.
        def counted(f, said, n, whole, body): chart(f).update(headline_1=said, body_1=body, data={'rows': [{'n': n}], 'source': 's1', 'whole': {'words': 'staff asked', 'number': whole, 'unit': 'staff'}})
        self.refused(lambda f: counted(f, '61 staff', 61, '62', 'of the 62 staff asked quit'), 'whole numbers from 1 to 60')
        self.refused(lambda f: counted(f, '2.5 million', 2.5, '4 million', 'of the 4 million staff asked quit'), 'whole numbers from 1 to 60')
        self.refused(lambda f: counted(f, '40 thousand', 40, '1 million', 'of the 1 million staff asked quit'), 'in one multiplier')
        # A number with no whole draws no blocks, so any number the slide states may stand there, "$2.7 billion" too.
        f = facts()
        chart(f).update(headline_1='$2.7 billion', data={'rows': [{'n': 2.7}], 'source': 's1', 'sentence': 'It came to $2.7 billion in 30 days on one <board>'})
        self.assertEqual({k: bc.slides(f, self.base, 'piece-nb')[0]['data'][k] for k in ('said', 'of')}, {'said': '$2.7 billion', 'of': None})
        self.refused(lambda f: chart(f).update(headline_1='$2.7 billion', data={'rows': [{'n': 2.8}], 'source': 's1'}), 'the headline says')
        # What cannot be read in full is refused, never guessed at.
        for said in ('60 trillion+', '3 to 5 million', '60 m', '60 zillion'):
            self.refused(lambda f: chart(f).update(headline_1=said, data={'rows': [{'n': 60}], 'source': 's1'}), 'cannot be read in full')
        # A numbered slide draws a bar only with its whole named.
        why = lambda f, **more: f['library']['carousel-nb-why'][0].update(headline_1='40 of 60 staff quit it', data={'rows': [{'n': 40}], 'source': 's1', **more})
        self.refused(lambda f: why(f), 'a bar needs its whole')
        f = facts()
        why(f, whole={'words': 'staff', 'number': '60', 'unit': 'staff'})
        self.assertEqual(bc.slides(on_record(f), self.base, 'piece-nb')[2]['data']['of'], 60)

    def test_evidence_is_the_sources_own_words_and_names_a_source_of_the_piece(self):
        self.refused(lambda f: f['cover']['proof'].update(alt='A screenshot of a dashboard'), 'this piece records none')
        self.refused(lambda f: f['library']['carousel-nb-document'].update(quote={'words': 'A line', 'source': 's9'}),
                     'names no source of the piece')
        self.refused(lambda f: f['image_led'].update(proof_mark='words not in it'), 'must be words from the quote')
        self.refused(lambda f: f['library']['carousel-nb-document'].update(quote={'words': 'w' * 121, 'source': 's1'}),
                     'the slide holds 120')

    def test_a_quote_names_the_clause_that_carries_it_and_never_most_of_itself(self):
        self.refused(lambda f: f['image_led'].pop('proof_mark'), 'name the clause to highlight')
        self.refused(lambda f: f['library']['carousel-nb-document'].update(quote={'words': 'A line', 'source': 's1'}),
                     r'name the clause to highlight .library.carousel-nb-document.quote.mark')
        self.refused(lambda f: f['image_led'].update(proof_mark=QUOTE), 'the marked clause covers 100% of the quote')

    def test_a_percentage_is_out_of_a_hundred_and_says_what_a_block_is_worth(self):
        staff = {'words': 'staff asked', 'number': '100%', 'unit': '%'}
        def share(n, whole=staff, body='of staff asked had used it', **more):
            f = facts()
            f['library']['carousel-nb-chart'].update(headline_1=f'{n}%', body_1=body, data={'rows': [{'n': n}], 'source': 's1', **({'whole': whole} if whole else {}), **more})
            return on_record(f)
        chart = bc.slides(share(50), self.base, 'piece-nb')[0]
        self.assertEqual((chart['data']['of'], chart['data']['block'], chart['data']['whole']), (100, 2, staff))
        body = bc.document(chart, share(50), '#FF6A4D').split('</style>', 1)[1]
        self.assertEqual((body.count('<rect '), body.count('fill="none"')), (50, 25))
        self.assertIn('1 block = 2%', body)
        self.assertIn('>100%<', body)
        self.assertIn('<span class="ln">50%</span>', body)
        # The same words with no whole in a field are a number, large, and nothing is drawn.
        bare = bc.document(bc.slides(share(50, None), self.base, 'piece-nb')[0], share(50, None), '#FF6A4D').split('</style>', 1)[1]
        self.assertEqual((bare.count('<rect '), 'data-scale' in bare.split('<script>')[0]), (0, False))
        for n, worth, blocks, lit in ((45, 5, 20, 9), (82, 2, 50, 41)):
            one = bc.slides(share(n), self.base, 'piece-nb')[0]
            drawn = bc.document(one, share(n), '#FF6A4D').split('</style>', 1)[1]
            self.assertEqual((one['data']['block'], drawn.count('<rect '), drawn.count('<rect ') - drawn.count('fill="none"')), (worth, blocks, lit))
        # A percentage that blocks of 2% or 5% cannot show is one bar over the same scale, filled to exactly that share. Two
        # rows of blocks over one scale showed 37% ending at 74 (26 December).
        for n in (7, 31, 37):
            f = share(n)
            drawn = bc.document(bc.slides(f, self.base, 'piece-nb')[0], f, '#FF6A4D').split('</style>', 1)[1]
            self.assertEqual(re.findall(r'<rect width="([\d.]+)%" height="100%"/>', drawn), [f'{n:.4f}'])
            self.assertIn('>50%<', drawn)
            self.assertNotIn('1 block', drawn)
        for number, unit in (('60', 'staff'), ('50%', '%'), ('120%', '%')):
            with self.assertRaisesRegex(bc.BillError, 'a percentage is out of 100'):
                bc.slides(share(50, {'words': 'staff asked', 'number': number, 'unit': unit}), self.base, 'piece-nb')
        # The words say of what, and a rise, a fall or a change is no share, whatever the field says.
        for text, why in (('of the staff said yes', 'do not say "50% of staff asked"'), ('more of staff asked said yes this year', 'do not say "50% of staff asked"'),
                          ('off for staff asked to pay', 'do not say "50% of staff asked"'), ('is the fall in use among staff asked', 'do not say "50% of staff asked"')):
            with self.subTest(text), self.assertRaisesRegex(bc.BillError, why):
                bc.slides(share(50, body=text), self.base, 'piece-nb')

    def test_the_scale_prints_only_the_unit_the_whole_states(self):
        def scale(said, n, whole=None, body=None, **more):
            f = facts()
            if body:
                f['library']['carousel-nb-chart']['body_1'] = body
            f['library']['carousel-nb-chart'].update(headline_1=said, data={'rows': [{'n': n}], 'source': 's1', **({'whole': whole} if whole else {}), **more})
            f = on_record(f)
            page = bc.document(bc.slides(f, self.base, 'piece-nb')[0], f, '#FF6A4D').split('</style>', 1)[1].split('<script>', 1)[0]
            return re.findall(r'white-space:nowrap">([^<]*)<', page), page.count('<rect ')
        self.assertEqual(scale('60 trillion', 60), ([], 0))
        # The words may say "of the 60": with no whole in its own field there is no bar and no scale.
        self.assertEqual(scale('40 staff', 40, body='of the 60 who used the board quit it'), ([], 0))
        self.assertEqual(scale('40 staff', 40, {'words': 'staff who used the board', 'number': '60', 'unit': 'staff'}, 'of the 60 who used the board quit it'),
                         (['0', '20', '40', '60 staff'], 60))
        self.assertEqual(scale('2 apps', 2, {'words': 'apps it was asked about', 'number': '6', 'unit': 'apps'}, 'of the 6 it was asked about')[0], ['0', '2', '4', '6 apps'])
        self.assertEqual(scale('40 million', 40, {'words': 'people who used the board', 'number': '60 million', 'unit': 'people'},
                               'of the 60 million people who used the board')[0][-1], '60 million people')
        for body, whole, why in (('of the 60 who used the board quit it', {'words': 'staff who used it', 'number': '50', 'unit': 'staff'}, 'do not say "40 of 50 staff"'),
                                 ('left in 30 days, or 60 weeks, of the team', {'words': 'the team', 'number': '60', 'unit': 'staff'}, 'do not say "40 of 60 staff"'),
                                 ('of the 60 who used the board quit it', {'words': 'staff who used the board', 'number': '60'}, 'in words, with its number and its unit'),
                                 ('of the 60 who used the board quit it', {'words': 'contractors who used it', 'number': '60', 'unit': 'staff'}, 'says "contractors", which the page does not')):
            with self.subTest(whole=whole), self.assertRaisesRegex(bc.BillError, why):
                scale('40 staff', 40, whole, body)
        with self.assertRaisesRegex(bc.BillError, 'label is gone'):
            scale('60 trillion', 60, rows=[{'n': 60, 'label': 'trillion tokens'}])
        with self.assertRaisesRegex(bc.BillError, 'data.of is 60, and a bar needs its whole named in full'):
            scale('40 of 60', 40, of=60)

    def test_a_photograph_names_whose_it_is(self):
        f = facts()
        Image.new('RGB', (1600, 900), '#DDE6EC').save(self.base / 'p.png')
        photo = {'src': 'p.png', 'subject': [.3, .2, .4, .6]}
        f['library']['images'] = {'carousel-nb-why': [{'photo_1': photo}, {}]}
        with self.assertRaisesRegex(bc.BillError, 'photo_1: .*licen'):
            bc.slides(f, self.base, 'piece-nb')
        photo.update(artist='A. Person', license='CC BY-SA 4.0', file_page='https://thejournalpaper.net/photograph')
        with self.assertRaisesRegex(bc.BillError, 'whatever is made from it must be shared'):
            bc.slides(f, self.base, 'piece-nb')
        photo['license'] = 'CC BY 4.0'
        credit = bc.slides(f, self.base, 'piece-nb')[2]['images']['photo_1']['credit']
        self.assertEqual((credit['line'], credit['file_page']), ('Photo: A. Person, CC BY 4.0', 'https://thejournalpaper.net/photograph'))

    def test_the_meter_takes_the_pieces_ladder_when_it_gives_one(self):
        f = facts()
        f['library']['carousel-nb-why'][0]['why'] = {'n': 3, 'of': 5}
        # Two slides never carry one number, and never count out of two wholes.
        with self.assertRaisesRegex(bc.BillError, 'numbered 3 of 5 and 2 of 2'):
            bc.slides(f, self.base, 'piece-nb')
        f['library']['carousel-nb-why'][1]['why'] = {'n': 3, 'of': 5}
        with self.assertRaisesRegex(bc.BillError, 'numbered 3 of 5 and 3 of 5'):
            bc.slides(f, self.base, 'piece-nb')
        f['library']['carousel-nb-why'][1]['why'] = {'n': 4, 'of': 5}
        self.assertEqual(bc.slides(f, self.base, 'piece-nb')[2]['why'], {'n': 3, 'of': 5})
        self.refused(lambda g: g['library']['carousel-nb-why'][0].update(why={'n': 6, 'of': 5}), 'which why this is')
        self.refused(lambda g: g['library']['carousel-nb-why'][0].update(why={'n': 1, 'of': 8}), 'which why this is')

    def test_a_good_news_item_takes_the_storys_own_picture_never_a_sample(self):
        f = facts()
        f['library'] = {'order': ['carousel-nb-news-item'], 'carousel-nb-close': f['library']['carousel-nb-close'],
                        'carousel-nb-news-item': {'headline_1': 'Half the target', 'body_1': 'Sales went up by 7%', 'mark': 'up by 7%'}}
        with self.assertRaisesRegex(bc.BillError, 'says Half, and no sentence the piece records says so'):
            bc.slides(f, self.base, 'good-news-nb')
        f['sources']['s2'] = ['The Journal, 1 May 2026: Half the target was met, and sales went up by 7%', 'https://thejournalpaper.net/may']
        with self.assertRaisesRegex(bc.BillError, "the story's own picture"):
            bc.slides(f, self.base, 'good-news-nb')
        f['library']['images'] = {'carousel-nb-news-item': {'photo_1': {'src': 'photo.png', 'subject': [.3, .2, .4, .6], 'made_for': 'this piece'}}}
        with self.assertRaisesRegex(bc.BillError, 'the picture is missing'):
            bc.slides(f, self.base, 'good-news-nb')
        Image.new('RGB', (1600, 900), '#DDE6EC').save(self.base / 'photo.png')
        self.assertEqual(bc.slides(f, self.base, 'good-news-nb')[0]['mark'], 'up by 7%')
        f['library']['carousel-nb-news-item']['mark'] = 'words not in it'
        with self.assertRaisesRegex(bc.BillError, 'take the heavier weight'):
            bc.slides(f, self.base, 'good-news-nb')

    def test_a_deck_is_a_receipt_for_these_words_only(self):
        drawn = bc.slides(facts(), self.base, 'piece-nb')
        other = deck()
        other['slides'][3]['text']['support']['words'] = 'Different words'
        self.assertEqual(bc.binding_problems(other, drawn), ["slide 4: support in the deck differs from the piece's facts for carousel-nb-why"])
        extra = deck()
        extra['slides'][1]['text']['source'] = {'words': 'A source the facts do not set'}
        self.assertTrue(bc.binding_problems(extra, drawn))


class FloorTest(unittest.TestCase):
    def test_the_registry_the_templates_and_the_page_state_the_same_floor(self):
        reg = bc.registry()
        slots = min(slot['min_size_px'] for item in reg['items'] for slot in item['slots'].values() if 'min_size_px' in slot)
        drawn = min(int(floor) for path in HOME.glob('*.html')
                    for floor in re.findall(r'data-fit="\d+" data-min="(\d+)"', path.read_text(encoding='utf-8')))
        self.assertEqual((slots, drawn), (52, 52))
        self.assertIn(f'under {slots} px', reg['type_floor_why'])
        self.assertIn(f'nothing under {slots} px', (HOME.parent / 'NEWS-BILL.md').read_text(encoding='utf-8'))


class PagesTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.drawn = bc.slides(facts(), self.base, 'piece-nb')

    def page(self, index):
        return bc.document(self.drawn[index], facts(), '#FF6A4D')

    def body(self, index):
        return self.page(index).split('</style>', 1)[1].split('<script>', 1)[0]

    def test_every_word_is_escaped_and_set_as_html_text(self):
        chart, quote, why = self.body(0), self.body(1), self.body(2)
        self.assertIn('tokens in 30 days on one &lt;board&gt;', chart)
        self.assertIn('<span class="mk">compete &lt;to be&gt; the top user</span>', quote)
        self.assertIn('Only the tokens &amp; the chart', why)
        for body in (chart, quote, why):
            self.assertNotIn('<board>', body)
            self.assertNotIn('<text', body)  # a headline in SVG text would be invisible to the checks
        self.assertIn('<span class="ln">60</span>', chart)
        self.assertIn('<span class="ln">trillion</span>', chart)

    def test_quotes_are_the_printers_and_a_full_stop_stays_with_its_word(self):
        import news_bill
        self.assertEqual(news_bill.typeset("Make \"AI didn't help\" a good answer"), 'Make \u201cAI didn\u2019t help\u201d a good answer')
        self.assertEqual(news_bill.typeset("the company's 'No. 1' of '26"), 'the company\u2019s \u2018No.\u00a01\u2019 of \u201926')

    def test_logos_and_objects_are_the_pieces_own_files(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / 'a.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 100"><path d="M0 0h400v100z"/></svg>', encoding='utf-8')
        rat = Image.new('RGBA', (900, 600), (0, 0, 0, 0))
        ImageDraw.Draw(rat).ellipse((60, 90, 840, 520), fill=(12, 21, 18, 255))
        rat.save(base / 'rat.png')
        f = facts()
        f['cover']['rows'] = [{'name': 'Acme', 'logo': 'a.svg'}]
        f['library']['carousel-nb-why'][0]['logos'] = ['Acme']
        f['library']['images'] = {'carousel-nb-why': [{}, {'photo_1': {'src': 'rat.png', 'made_for': 'this piece'}}]}
        drawn = bc.slides(f, base, 'piece-nb')
        with_logo, with_object = bc.document(drawn[2], f, '#FF6A4D'), bc.document(drawn[3], f, '#FF6A4D')
        self.assertIn('aria-label="Acme"', with_logo)
        self.assertIn('class="ph cut"', with_object)
        # The marks stand in a band the page sizes to them (bill-fit.js); the browser test proves how large they come out.
        self.assertRegex(with_logo, r'data-logos[^>]*><div class="mask" role="img" aria-label="Acme" data-shape="4.0000"')
        # A logo kept once and pointed at from logos/SAME-AS.txt is the file it points at.
        f['cover']['rows'] = [{'name': 'Grok', 'logo': 'logos/grok.svg'}]
        f['library']['carousel-nb-why'][0]['logos'] = ['Grok']
        (base / 'logos').mkdir()
        kept = next(path for path in sorted((ROOT / 'assets').rglob('*.svg')))
        (base / 'logos/SAME-AS.txt').write_text(f'grok.svg: {kept.relative_to(ROOT).as_posix()}\n', encoding='utf-8')
        self.assertEqual(bc.slides(f, base, 'piece-nb')[2]['logos'], [('Grok', kept.resolve())])
        f['library']['carousel-nb-why'][0]['logos'] = ['Someone else']
        with self.assertRaisesRegex(bc.BillError, 'Someone else has no logo file in the piece'):
            bc.slides(f, base, 'piece-nb')

    def test_the_inside_capitals_follow_the_drawn_cover(self):
        self.assertEqual(bc.inside_cap(Path('/nowhere')), bc.CAP)

    def test_one_block_is_one_real_unit(self):
        chart = self.body(0)
        self.assertEqual(chart.count('<rect '), 0)   # sixty solid blocks said nothing the figure had not
        whole = bc.bars(60, 60)
        self.assertEqual((whole.count('<rect '), whole.count('fill="none"')), (60, 0))
        part = bc.bars(3, 5)
        self.assertEqual((part.count('<rect '), part.count('fill="none"')), (5, 2))
        meter = bc.meter(3, 5)
        self.assertEqual((meter.count('<polygon '), meter.count('opacity=".22"')), (5, 2))
        self.assertEqual(meter.count('fill="none" stroke="currentColor"'), 1)   # the whole track, so two lit of two is no pause sign
        self.assertIn('aria-label="1 of 2"', self.body(2))

    def test_the_close_is_the_locked_mark_untouched_over_one_mint_takeaway(self):
        close = self.body(4)
        source = (ROOT / 'assets/brand/makeyourmindup/v5/s3h.svg').read_text(encoding='utf-8')
        mark = close[close.index('<svg class="s3h"'):close.index('</svg>') + 6]
        for kept in re.findall(r'<symbol.*?</symbol>', source, re.S):
            self.assertIn(kept, mark)
        self.assertNotIn('url(#grain)" opacity', mark)
        self.assertIn('color:#7EF0C0', close[close.index('<body'):close.index('<svg')])
        self.assertIn('Whatever you count, people learn to make.', close)
        self.assertNotIn('<b>', close)  # the takeaway is one colour and one weight: never half a line

    def test_the_templates_carry_none_of_the_things_the_look_bans(self):
        sheet = (HOME / 'carousel.css').read_text(encoding='utf-8')
        templates = {path.name: path.read_text(encoding='utf-8') for path in HOME.glob('*.html')}
        self.assertEqual(len(templates), 6)
        for name, text in {**templates, 'carousel.css': sheet}.items():
            for banned in ('italic', 'oblique', 'text-transform', 'border-left', 'border-radius', 'box-shadow', 'blur(',
                           'backdrop-filter', 'rotate(', 'skew', 'mono', 'grain', 'gradient'):
                self.assertNotIn(banned, text, f'{name}: {banned}')
            for spacing in re.findall(r'letter-spacing:([^;"}]+)', text):
                self.assertTrue(spacing.strip().startswith('-'), f'{name}: letter-spacing {spacing}')
            for colour in re.findall(r'#[0-9A-Fa-f]{6}', text):
                self.assertIn(colour.upper(), ('#0C1512', '#F4EFE4', '#7EF0C0'), f'{name}: {colour} is not a v5 token')
            self.assertNotIn('\u2014', text)
        # No template carries words of its own: every letter in one comes from a $slot.
        for name, text in templates.items():
            bare = re.sub(r'<[^>]+>|\$\w+', '', text)
            self.assertEqual(bare.strip(), '', f'{name} carries its own words')

    def test_words_that_do_not_fit_are_refused_at_a_floor_no_template_lowers(self):
        fit = (ROOT / 'scripts/covers/templates/news-bill/bill-fit.js').read_text(encoding='utf-8')
        self.assertIn('throw new Error', fit)
        for name in ('chart.html', 'document.html', 'why.html', 'news-item.html', 'howto-step.html', 'close.html'):
            text = (HOME / name).read_text(encoding='utf-8')
            for floor in re.findall(r'data-bill[^>]*data-min="(\d+)"', text):
                # The close's takeaway may be 62 px (72 px of Anton); a glance line keeps the format's 96 px.
                self.assertGreaterEqual(int(floor), 62 if name == 'close.html' else 83, name)
            for floor in re.findall(r'data-fit="\d+" data-min="(\d+)"', text):
                self.assertGreaterEqual(int(floor), 52, name)  # 36 px of ink to a capital's top; draw() measures the file


if __name__ == '__main__':
    unittest.main()
