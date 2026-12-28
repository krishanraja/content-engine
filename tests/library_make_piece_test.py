"""scripts/library/make_piece.py: a piece's facts become a Library carousel pack, covers and thumbnails are refused
in favour of scripts/covers/make_covers.py, and the retired cover drawer refuses without --legacy. No browser: the renderer itself is exercised by the Library's gates."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts' / 'library'), str(ROOT / 'scripts' / 'post-pack')]
import make_piece  # noqa: E402

FRIDAY = ROOT / 'docs' / 'plans' / '2026-11-13-friday'


class PackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_covers_and_thumbnails_come_from_the_cover_systems(self):
        for retired in ('covers', 'video'):
            with self.subTest(set=retired), self.assertRaisesRegex(make_piece.PieceError, 'make_covers.py'):
                make_piece.build_pack(FRIDAY / 'cover-facts.json', retired, self.out)
        self.assertEqual(make_piece.main([str(FRIDAY), '--set', 'covers', '--out', str(self.out)]), 1)

    def test_refusals_in_plain_words(self):
        with self.assertRaisesRegex(make_piece.PieceError, 'no carousel set'):
            make_piece.build_pack(FRIDAY / 'cover-facts.json', 'nonsense', self.out)
        # A carousel set never borrows the template's words or another story's data.
        with self.assertRaisesRegex(make_piece.PieceError, 'needs its headline_1 from the piece'):
            make_piece.build_pack(FRIDAY / 'cover-facts.json', 'good-news', self.out)
        with self.assertRaisesRegex(make_piece.PieceError, "sample data"):
            make_piece.build_pack(FRIDAY / 'cover-facts.json', 'piece', self.out)
        with self.assertRaisesRegex(make_piece.PieceError, 'no cover facts'):
            make_piece.facts_path(self.out / 'missing')


class DeckPackTest(unittest.TestCase):
    """Use a real set and real slot names. The small test fixture only prepares inputs, never a render or approval."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / 'tests'))
        from carousel_format_test import el, inside, piece_deck
        from PIL import Image

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.out = self.base / 'out'
        self.file = self.base / 'cover-facts.json'
        Image.new('RGB', (8, 10), 'white').save(self.base / 'table.png')
        self.deck = piece_deck()
        self.deck.update(piece=str(self.base), set='explainer')
        self.deck['slides'][0]['text'] = {'headline': el('42 or 24?', 120)}
        self.deck['slides'][1:-1] = [
            inside('carousel-body', '42 rows represent 24 distinct entries.', 'screenshot'),
            inside('carousel-explainer-step', '18 entries appear twice.', 'screenshot',
                   label=el('ID check', 34), support=el('R-01 repeats on row 25.', 44)),
            inside('carousel-versus', 'One list, two counts.', 'comparison',
                   label=el('Total Distinct', 34, slots=['label_1', 'label_2']),
                   support=el('42 rows Includes repeats. 24 entries Once per entry.', 44,
                              slots=['headline_2', 'body_1', 'headline_3', 'body_2']))]
        self.deck['slides'][-1].update(payoff='only once.', text={
            'takeaway': el('Count each ID only once.', 90, lines=2), 'site': el('makeyourmindup.ai', 34)})
        self.facts = {
            'carousel-body': {'headline_1': '42 rows represent 24 distinct entries.'},
            'carousel-explainer-step': {'headline_1': '18 entries appear twice.', 'label_1': 'ID check',
                                        'body_1': 'R-01 repeats on row 25.'},
            'carousel-versus': {'headline_1': 'One list, two counts.', 'label_1': 'Total', 'label_2': 'Distinct',
                                'headline_2': '42 rows', 'body_1': 'Includes repeats.',
                                'headline_3': '24 entries', 'body_2': 'Once per entry.'},
            'carousel-close': {'body_1': 'Count each ID\nonly once.', 'label_1': 'makeyourmindup.ai'},
            'images': {key: {'photo_1': {'src': 'table.png'}} for key in ('carousel-body', 'carousel-explainer-step')}}

    def pack(self):
        self.file.write_text(json.dumps({'library': self.facts}), encoding='utf-8')
        return make_piece.build_pack(self.file, 'explainer', self.out, deck=self.deck)

    def test_explainer_reserves_the_cover_and_checks_all_other_words(self):
        pack, outputs, _ = self.pack()
        self.assertEqual(list(pack['content']), [slide['template'] for slide in self.deck['slides'][1:]])
        self.assertEqual([name for _, name in outputs], [f'carousel/slide-{n:02d}.png' for n in range(2, 6)])
        self.assertEqual(pack['images']['carousel-body']['photo_1']['src'], '../table.png')
        path = self.base / 'deck.json'
        path.write_text(json.dumps(self.deck), encoding='utf-8')
        args = [str(self.base), '--set', 'explainer', '--deck', str(path), '--out', str(self.out), '--pack-only']
        # The News Bill, a new piece's look, has no explainer: refused with the command that draws the whole piece in v5.
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            self.assertEqual(make_piece.main(args), 1)
        self.assertIn('scripts/look.py --piece', said.getvalue())
        self.assertNotIn('look', json.loads((self.base / 'cover-facts.json').read_text(encoding='utf-8')))
        args += ['--look', 'v5']
        self.assertEqual(make_piece.main(args), 0)
        self.assertEqual(json.loads((self.base / 'cover-facts.json').read_text(encoding='utf-8'))['look'], 'v5')
        self.assertEqual(json.loads((self.out / 'library-pack.json').read_text()), pack)
        self.assertFalse((self.out / 'carousel').exists())

    def test_mismatched_copy_or_missing_picture_refuses(self):
        self.facts['carousel-versus']['headline_3'] = '42 entries'
        del self.facts['images']['carousel-body']
        with self.assertRaises(make_piece.PieceError) as refusal:
            self.pack()
        self.assertIn('slide 4: support differs', str(refusal.exception))
        self.assertIn('carousel-body.photo_1 in library.images', str(refusal.exception))

    def test_an_image_cannot_replace_copy_or_omit_its_source(self):
        self.facts['images']['carousel-body'] = {'photo_1': {}, 'headline_1': {'src': 'table.png'}}
        with self.assertRaises(make_piece.PieceError) as refusal:
            self.pack()
        self.assertIn('photo_1 needs a picture path', str(refusal.exception))
        self.assertIn('headline_1 is not a photo slot', str(refusal.exception))

    def test_missing_roles_reassigned_copy_and_sample_overrides_refuse(self):
        text = self.deck['slides'][2]['text']
        text['credit'] = dict(text.pop('support'), slot='body_1')
        self.facts['carousel-body']['photo_1'] = 'sample'
        with self.assertRaises(make_piece.PieceError) as refusal:
            self.pack()
        self.assertIn('credit must name', str(refusal.exception))
        self.assertIn('deck omits carousel-explainer-step text slots body_1', str(refusal.exception))
        self.assertIn('never a sample image', str(refusal.exception))

    def test_fixed_devices_stay_refused_even_with_a_checked_deck(self):
        from carousel_format_test import piece_deck
        self.pack()
        with self.assertRaisesRegex(make_piece.PieceError, 'sample data'):
            make_piece.build_pack(self.file, 'piece', self.out, deck=piece_deck())


class CardTest(unittest.TestCase):
    """One card from one Library template (Ruling, Krish, 2026-12-17: build the single-image command), by the carousel's
    own rules: every word from the piece, the checked proof in the evidence slot, never another template."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        from PIL import Image
        Image.new('RGB', (1200, 800), 'white').save(self.dir / 'proof.png')
        self.facts = self.dir / 'cover-facts.json'
        self.facts.write_text(json.dumps({
            'date': '2026-12-18', 'subchannel': 'good-news',
            'sources': {'maker': {'url': 'https://example.com/announcement'}},
            'cover': {'proof': {'page': 'https://example.com/announcement', 'source': 'maker', 'tag': 'Example Lab, 17 Dec 2026'}},
            'library': {'proof_ink_px': 40, 'social-quote': {'headline_1': 'A lab opens its model to schools', 'label_1': 'SOURCE: EXAMPLE LAB, 17 DEC 2026'}},
        }), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_card_is_one_template_filled_from_the_piece(self):
        with patch.object(make_piece, 'proof_image', return_value=self.dir / 'proof.png'):
            pack, outputs, extra = make_piece.build_pack(self.facts, None, self.dir / 'out', card='social-quote')
        self.assertEqual(outputs, [('social-quote', 'card/social-quote.png')])
        self.assertEqual(pack['piece']['set'], 'card:social-quote')
        self.assertEqual(list(pack['content']), ['social-quote'])
        self.assertEqual(pack['content']['social-quote']['label_1'], 'SOURCE: EXAMPLE LAB, 17 DEC 2026')
        self.assertEqual(pack['content']['social-quote']['document_1'], 'piece-proof')
        self.assertEqual(extra['proof']['source'], 'maker')
        entries = make_piece.post_pack_entries('card:social-quote', [self.dir / 'out' / 'card' / 'social-quote.png'], self.dir / 'out', [])
        self.assertEqual(entries[0]['purpose'], 'Single card (social-quote), from the Library.')

    def test_a_card_refuses_another_template_and_missing_words(self):
        with self.assertRaisesRegex(make_piece.PieceError, 'not a card template'):
            make_piece.build_pack(self.facts, None, self.dir / 'out', card='social-square')
        facts = json.loads(self.facts.read_text(encoding='utf-8'))
        del facts['library']['social-quote']['label_1']
        self.facts.write_text(json.dumps(facts), encoding='utf-8')
        with patch.object(make_piece, 'proof_image', return_value=self.dir / 'proof.png'), \
                self.assertRaisesRegex(make_piece.PieceError, 'needs its label_1 from the piece'):
            make_piece.build_pack(self.facts, None, self.dir / 'out', card='social-quote')

    def test_the_two_sourced_news_cards_are_live_and_carry_no_fixed_device(self):
        # The two sourced news cards, exactly as before the other cards joined CARD_TEMPLATES (NewCardsTest holds those).
        self.assertEqual(make_piece.CARD_TEMPLATES[:2], make_piece.HOUSE_PICTURE_CARDS)
        items = {i['id']: i for i in make_piece.registry()['items']}
        for template in make_piece.HOUSE_PICTURE_CARDS:
            with self.subTest(template=template):
                self.assertIn(template, items)
                self.assertNotEqual(items[template].get('status'), 'retired')
                kinds = {op['kind'] for op in items[template].get('scene') or []}
                self.assertFalse(kinds & make_piece.FIXED_DEVICES)
                roles = {r.get('role') for r in (items[template].get('slots') or {}).values()}
                self.assertTrue({'document', 'label', 'headline'} <= roles, roles)

    def test_set_and_card_are_one_or_the_other(self):
        with self.assertRaises(SystemExit):
            make_piece.main([str(self.facts), '--set', 'good-news', '--card', 'social-quote'])


class NewCardsTest(unittest.TestCase):
    """The single images that had no command until 26 Dec 2026: the memes, the Notes image, the versus and number
    posts and the chapter cards. Synthetic facts only; nothing is rendered."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        from PIL import Image
        Image.new('RGB', (64, 80), 'white').save(self.dir / 'thing.png')
        Image.new('RGB', (40, 20), 'white').save(self.dir / 'mark.png')
        self.library = {}
        self.sources = {'maker': {'url': 'https://example.com/report'}}

    def pack(self, card):
        path = self.dir / 'cover-facts.json'
        path.write_text(json.dumps({'date': '2026-12-26', 'sources': self.sources, 'library': self.library}), encoding='utf-8')
        return make_piece.build_pack(path, None, self.dir / 'out', card=card)

    def picture(self, template):
        """The story's original picture with its source and credit, as a meme takes it."""
        self.library.setdefault('images', {})[template] = {
            'photo_1': {'src': 'thing.png', 'source': 'https://example.com/report', 'credit': 'Example Lab'}}

    def made_picture(self, template, size=(2048, 2560), **changes):
        """A picture made for the piece with the record of how it was made, as a chapter card takes it."""
        from PIL import Image
        Image.new('RGB', size, 'white').save(self.dir / 'made.png')
        style = {i['id']: i for i in make_piece.registry()['items']}[template]['slots']['photo_1']['imagery_style']
        record = {'src': 'made.png', 'imagery_style': style, 'prompt': 'A synthetic picture of a thing', 'model': 'Synthetic',
                  'date': '2026-12-26', 'credits': 0}
        record.update(changes)
        self.library.setdefault('images', {})[template] = {'photo_1': {k: v for k, v in record.items() if v is not None}}

    def test_every_card_is_live_and_a_data_device_always_needs_the_pieces_numbers(self):
        items = {i['id']: i for i in make_piece.registry()['items']}
        for template in make_piece.CARD_TEMPLATES:
            with self.subTest(template=template):
                self.assertNotEqual(items[template].get('status'), 'retired')
                if {op['kind'] for op in items[template].get('scene') or []} & make_piece.FIXED_DEVICES:
                    _, problems = make_piece.device_data({'library': {}}, self.dir, items[template], {}, self.dir, {})
                    self.assertIn('sample data', problems[0])

    def test_the_librarys_own_sample_labels_fit_on_every_axis_by_the_rule_a_piece_is_held_to(self):
        for item in make_piece.registry()['items']:
            for op in item.get('scene') or []:
                if op['kind'] in make_piece.TICK_SIZE and item.get('status') != 'retired':
                    with self.subTest(template=item['id']):
                        self.assertIsNone(make_piece._tick_room(['0 s', '10 s', '20 s', '30 s'], op['kind'], op, item))
                        self.assertIn('too long', make_piece._tick_room(['0 s', '10 s', '2000000000 s', '3000000000 s'], op['kind'], op, item))
                        self.assertIn('too long', make_piece._tick_room(['0 s', '100000000000000000 s', '2 s', '3 s'], op['kind'], op, item))

    def test_a_meme_is_its_caption_and_the_storys_own_picture(self):
        for template in ('social-meme', 'social-meme-tall'):
            with self.subTest(template=template):
                self.library = {template: {'headline_1': 'When you realise the meeting was an email:'}}
                with self.assertRaisesRegex(make_piece.PieceError, "never the template's sample picture"):
                    self.pack(template)
                self.library['images'] = {template: {'photo_1': {'src': 'thing.png'}}}
                with self.assertRaisesRegex(make_piece.PieceError, 'original picture, so it needs "source"'):
                    self.pack(template)
                self.picture(template)
                pack, outputs, _ = self.pack(template)
                self.assertEqual(outputs, [(template, f'card/{template}.png')])
                self.assertEqual(pack['images'][template]['photo_1']['credit'], 'Example Lab')
                self.assertEqual(pack['images'][template]['photo_1']['src'], '../thing.png')
                self.assertNotIn('data', pack)

    def test_a_versus_post_is_words_only_and_names_each_missing_one(self):
        words = {'headline_1': 'Rent or buy?', 'label_1': 'Rent', 'headline_2': 'Move fast', 'body_1': 'No deposit.',
                 'label_2': 'Buy', 'headline_3': 'Stay put', 'body_2': 'Builds equity.'}
        self.library = {'social-versus': dict(words)}
        pack, outputs, _ = self.pack('social-versus')
        self.assertEqual(pack['content']['social-versus'], words)
        self.assertEqual(outputs, [('social-versus', 'card/social-versus.png')])
        del self.library['social-versus']['body_2']
        with self.assertRaisesRegex(make_piece.PieceError, 'needs its body_2 from the piece'):
            self.pack('social-versus')

    def test_the_number_post_takes_the_pieces_own_sourced_axis(self):
        self.library = {'social-number': {'label_1': 'Share of teams', 'headline_1': '60 %', 'label_4': 'Example Lab survey'}}
        with self.assertRaisesRegex(make_piece.PieceError, 'sample data'):
            self.pack('social-number')
        axis = {'ticks': ['0 %', '20 %', '40 %', '60 %'], 'source': 'maker'}
        self.library['data'] = {'social-number': {'threshold-axis': axis}}
        pack, _, _ = self.pack('social-number')
        self.assertEqual(pack['data'], {'social-number': {'threshold-axis': axis}})
        for wrong, said in (({'ticks': ['0 %', '20 %', '40 %', '70 %']}, 'equal steps'),
                            ({'ticks': ['0 %', '10 %', '20 %', '30 %']}, 'the number its headline_1 states'),
                            ({'ticks': ['0 %', '20 %', '40 s', '60 %']}, 'share one unit'),
                            ({'ticks': ['none', '20 %', '40 %', '60 %']}, 'one number with a short unit'),
                            ({'ticks': ['0 %', '20 %', '60 %']}, 'the four labels'),
                            ({'source': 'a blog'}, 'one of the sources of the piece')):
            with self.subTest(wrong=wrong):
                self.library['data'] = {'social-number': {'threshold-axis': dict(axis, **wrong)}}
                with self.assertRaisesRegex(make_piece.PieceError, said):
                    self.pack('social-number')
        # Labels that would be drawn on top of each other are refused: the axis is 918 px wide, its labels are 48 px
        # DM Mono (28.8 px a character) and no Library gate measures whether two of them meet.
        self.library['social-number']['headline_1'] = '900000 kbps'
        self.library['data'] = {'social-number': {'threshold-axis': dict(axis, ticks=['0 kbps', '300000 kbps', '600000 kbps', '900000 kbps'])}}
        with self.assertRaisesRegex(make_piece.PieceError, 'too long to sit side by side: this axis has room for 10 characters'):
            self.pack('social-number')
        self.library['social-number']['headline_1'] = '400 %'
        self.library['data'] = {'social-number': {'threshold-axis': dict(axis, ticks=['100 %', '200 %', '300 %', '400 %'])}}
        self.assertEqual(self.pack('social-number')[0]['data']['social-number']['threshold-axis']['ticks'][-1], '400 %')
        self.library['social-number']['headline_1'] = '4000 %'
        self.library['data'] = {'social-number': {'threshold-axis': dict(axis, ticks=['1000 %', '2000 %', '3000 %', '4000 %'])}}
        with self.assertRaisesRegex(make_piece.PieceError, 'they are 6 and 6 characters'):
            self.pack('social-number')
        self.library['social-number']['headline_1'] = '60 %'
        self.library['data'] = {'social-number': {'threshold-axis': axis}}
        self.library['data'] = {'social-number': {'threshold-axis': axis, 'meter': {'count': 3, 'played': 1, 'source': 'maker'}}}
        with self.assertRaisesRegex(make_piece.PieceError, 'draws no such device'):
            self.pack('social-number')
        self.library['data'] = {'social-number': {'threshold-axis': axis}}
        self.sources = {}
        with self.assertRaisesRegex(make_piece.PieceError, 'so its numbers can be traced'):
            self.pack('social-number')

    def test_the_notes_image_needs_the_private_headshot_and_the_storys_own_marks(self):
        self.library = {'social-note-image': {'headline_1': 'Who gets paid?'}}
        with self.assertRaises(make_piece.PieceError) as refusal:
            self.pack('social-note-image')
        self.assertIn('give library.social-note-image.logos', str(refusal.exception))
        if not (make_piece.ROOT / '.scratch/private/headshot-cutout.png').is_file():
            self.assertIn('private file (.scratch/private/headshot-cutout.png) is not on this machine', str(refusal.exception))
        (self.dir / '.scratch/private').mkdir(parents=True)
        (self.dir / '.scratch/private/headshot-cutout.png').write_bytes(b'synthetic')
        with patch.object(make_piece, 'ROOT', self.dir):
            self.library['social-note-image']['logos'] = []
            pack, outputs, _ = self.pack('social-note-image')
            self.assertEqual(pack['content']['social-note-image'], {'headline_1': 'Who gets paid?', 'logos': []})
            self.assertEqual(outputs, [('social-note-image', 'card/social-note-image.png')])
            self.library['social-note-image']['logos'] = ['example']
            with self.assertRaisesRegex(make_piece.PieceError, "needs library.logos.example"):
                self.pack('social-note-image')
            self.library['logos'] = {'example': {'src': 'mark.png', 'name': 'Example Lab'}}
            pack, _, _ = self.pack('social-note-image')
            self.assertEqual(pack['evidence']['tool_logos'], {'example': {'name': 'Example Lab', 'src': '../mark.png'}})
            self.library['social-note-image']['logos'] = ['example', 'example']
            with self.assertRaisesRegex(make_piece.PieceError, '1 at most'):
                self.pack('social-note-image')

    def test_a_chapter_card_is_a_still_and_its_film_and_files_with_the_video(self):
        for template in ('video-wide-chapter', 'video-vertical-chapter'):
            with self.subTest(template=template):
                self.library = {template: {'label_1': 'Chapter 2', 'headline_1': 'Who checks the checker?'}}
                with self.assertRaisesRegex(make_piece.PieceError, "never the template's sample picture"):
                    self.pack(template)
                # The Library's page takes only a picture made for the piece in this slot, 4:5 at 2K, with its record.
                self.picture(template)
                with self.assertRaisesRegex(make_piece.PieceError, 'needs the record of how it was made'):
                    self.pack(template)
                self.made_picture(template, prompt=None)
                with self.assertRaisesRegex(make_piece.PieceError, 'needs the record of how it was made'):
                    self.pack(template)
                self.made_picture(template, imagery_style=99)
                with self.assertRaisesRegex(make_piece.PieceError, 'the style this slot takes'):
                    self.pack(template)
                self.made_picture(template, size=(1600, 900))
                with self.assertRaisesRegex(make_piece.PieceError, '1600 x 900: this slot takes a 4:5 picture'):
                    self.pack(template)
                self.made_picture(template, size=(800, 1000))
                with self.assertRaisesRegex(make_piece.PieceError, 'at least 2048 pixels'):
                    self.pack(template)
                self.made_picture(template)
                pack, outputs, _ = self.pack(template)
                self.assertEqual(pack['images'][template]['photo_1']['src'], '../made.png')
                self.assertEqual(outputs, [(template, f'card/{template}.png'), (template, f'card/{template}.mp4')])
                out = self.dir / 'out'
                entries = make_piece.post_pack_entries(pack['piece']['set'], [out / name for _, name in outputs], out, [])
                self.assertEqual([e['category'] for e in entries], ['video', 'video'])
                self.assertEqual(entries[1]['purpose'], f'Film of the card ({template}), from the Library.')

    def test_the_renderer_is_asked_for_the_stills_then_the_film_and_each_is_copied_from_its_own_folder(self):
        pack_file = self.dir / 'library-pack.json'
        pack_file.write_text('{}', encoding='utf-8')
        folder = self.dir / 'packs' / make_piece.hashlib.sha256(b'{}').hexdigest()[:16]
        (folder / 'items').mkdir(parents=True)
        (folder / 'motion').mkdir()
        (folder / 'items' / 'video-wide-chapter.png').write_bytes(b'still')
        (folder / 'motion' / 'video-wide-chapter.mp4').write_bytes(b'film')
        calls = []

        def ran(command, **_):
            calls.append(command[2:])
            return subprocess.CompletedProcess(command, 0, '', '')

        with patch.object(make_piece, 'PACKS', self.dir / 'packs'), patch.object(make_piece.subprocess, 'run', ran):
            got = make_piece.render(pack_file, ['video-wide-chapter'], ['video-wide-chapter'])
        self.assertEqual(calls, [['render.py', '--carousel-pack', str(pack_file), '--items', 'video-wide-chapter'],
                                 ['render.py', '--carousel-pack', str(pack_file), '--motion', '--items', 'video-wide-chapter']])
        outputs = [('video-wide-chapter', 'card/video-wide-chapter.png'), ('video-wide-chapter', 'card/video-wide-chapter.mp4')]
        written = make_piece.copy_outputs(got, outputs, self.dir / 'out', 'card:video-wide-chapter', {}, 'x')
        self.assertEqual([path.read_bytes() for path in written], [b'still', b'film'])
        # The receipt binds each file's bytes to the pack's bytes, so a later step can tell this run's card from any
        # other picture of the same name (the Saturday Note reads it).
        pack = {'piece': {'set': 'card:video-wide-chapter', 'date': '2026-12-26'}}
        receipt = make_piece.write_receipt(self.dir / 'out', pack, pack_file, outputs, written, {'proof': None})
        self.assertEqual(json.loads((self.dir / 'out' / 'library-receipt.json').read_text(encoding='utf-8')), receipt)
        self.assertEqual(receipt['set'], 'card:video-wide-chapter')
        self.assertEqual(receipt['pack'], {'file': 'library-pack.json', 'sha256': make_piece.hashlib.sha256(b'{}').hexdigest()})
        self.assertEqual(receipt['files'], [
            {'file': 'card/video-wide-chapter.png', 'template': 'video-wide-chapter', 'sha256': make_piece.hashlib.sha256(b'still').hexdigest()},
            {'file': 'card/video-wide-chapter.mp4', 'template': 'video-wide-chapter', 'sha256': make_piece.hashlib.sha256(b'film').hexdigest()}])

    def test_a_whole_run_leaves_the_card_its_pack_and_a_receipt_the_saturday_note_takes(self):
        """make_piece.py's own main, with only the renderer stood in for: what it leaves is what the Saturday Note asks for."""
        import datetime as dt
        from PIL import Image
        sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
        import saturday_note
        self.library = {'social-versus': {'headline_1': 'Rent or buy?', 'label_1': 'Rent', 'headline_2': 'Move fast', 'body_1': 'No deposit.',
                                          'label_2': 'Buy', 'headline_3': 'Stay put', 'body_2': 'Builds equity.'}}
        facts = self.dir / 'cover-facts.json'
        facts.write_text(json.dumps({'date': '2026-12-26', 'sources': self.sources, 'library': self.library}), encoding='utf-8')
        out = self.dir / 'made'

        def drawn(pack_file, templates, filmed=()):
            folder = self.dir / 'packs'
            (folder / 'items').mkdir(parents=True, exist_ok=True)
            Image.new('RGB', (1080, 1350), 'white').save(folder / 'items' / 'social-versus.png')
            return folder

        with patch.object(make_piece, 'render', drawn):
            self.assertEqual(make_piece.main([str(facts), '--card', 'social-versus', '--out', str(out)]), 0)
        receipt = json.loads((out / 'library-receipt.json').read_text(encoding='utf-8'))
        self.assertEqual(receipt['pack']['sha256'], make_piece.sha256_of(out / 'library-pack.json'))
        self.assertEqual(receipt['files'][0]['sha256'], make_piece.sha256_of(out / 'card' / 'social-versus.png'))
        cfg = {'image': {'library_template': 'social-versus', 'rule': 'Only the Library card.'}}
        self.assertIsNone(saturday_note.not_the_library_card(out / 'card' / 'social-versus.png', cfg, dt.date(2026, 12, 26)))
        (out / 'card' / 'social-versus.png').write_bytes(b'another picture')
        self.assertIn('not the ones library-receipt.json recorded',
                      saturday_note.not_the_library_card(out / 'card' / 'social-versus.png', cfg, dt.date(2026, 12, 26)))


class DataDeviceTest(unittest.TestCase):
    """A data device draws the piece's own sourced numbers or the template is refused (never the sample's)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        from PIL import Image
        Image.new('RGB', (1000, 600), 'white').save(self.dir / 'proof.png')
        self.items = {i['id']: i for i in make_piece.registry()['items']}
        self.facts = {'sources': {'maker': {'url': 'https://example.com/report'}},
                      'cover': {'proof': {'image': 'proof.png', 'source': 'maker', 'tag': 'Example Lab'}}, 'library': {'data': {}}}
        self.evidence = {'tool_logos': {}, 'screenshots': {}}

    def data(self, template, given, words=None):
        self.facts['library']['data'] = {template: given}
        with patch.object(make_piece, 'proof_image', return_value=self.dir / 'proof.png'):
            return make_piece.device_data(self.facts, self.dir, self.items[template], words or {}, self.dir / 'out', self.evidence)

    def test_two_meters_take_two_entries_in_the_templates_order(self):
        both = [{'count': 20, 'played': 20, 'source': 'maker'}, {'count': 5, 'played': 5, 'source': 'maker'}]
        self.assertEqual(self.data('carousel-why-1', {'meter': both}), ({'meter': both}, []))
        _, problems = self.data('carousel-why-1', {'meter': both[:1]})
        self.assertIn('draws 2 of these', problems[0])
        for wrong in ({'count': 41}, {'count': 0}, {'played': 21}, {'count': True}, {'played': 1.5}):
            with self.subTest(wrong=wrong):
                _, problems = self.data('carousel-why-1', {'meter': [dict(both[0], **wrong), both[1]]})
                self.assertIn('1 to 40 bars', problems[0])

    def test_the_evidence_crop_is_cut_from_the_pieces_own_proof(self):
        meter = {'count': 30, 'played': 0, 'source': 'maker'}
        cut = {'crop': [100, 200, 800, 100], 'highlights': [[300, 220, 200, 50]]}
        data, problems = self.data('carousel-why-3', {'evidence': cut, 'meter': meter})
        self.assertEqual(problems, [])
        self.assertEqual(data['evidence'], {'value': 'piece-proof', **cut})
        self.assertEqual(data['meter'], [meter])
        self.assertEqual(self.evidence['screenshots']['piece-proof']['size'], [1000, 600])
        _, problems = self.data('carousel-why-3', {'evidence': dict(cut, crop=[100, 200, 950, 100]), 'meter': meter})
        self.assertIn('inside the proof (1000 x 600)', problems[0])
        _, problems = self.data('carousel-why-3', {'evidence': dict(cut, highlights=[[0, 0, 50, 50]]), 'meter': meter})
        self.assertIn('boxes inside the crop', problems[0])
        _, problems = self.data('carousel-why-3', {'meter': meter})
        self.assertIn('library.data.carousel-why-3.evidence is missing', problems[0])

    def test_a_timeline_and_a_scale_take_their_own_labels(self):
        ends = {'start': '2019', 'end': '2026', 'source': 'maker'}
        self.assertEqual(self.data('newsletter-figure-timeline', {'timeline': ends}), ({'timeline': ends}, []))
        _, problems = self.data('newsletter-figure-timeline', {'timeline': dict(ends, end='December 2026')})
        self.assertIn('five characters at most', problems[0])
        scale = {'ticks': ['$0', '$5', '$10', '$15'], 'source': 'maker'}
        self.assertEqual(self.data('newsletter-figure-scale', {'scale': scale}, {'headline_1': '$15 a month'}), ({'scale': scale}, []))

    def test_a_moving_template_is_refused_because_its_motion_counts_the_samples_numbers(self):
        _, problems = self.data('video-wide-chart', {'threshold-axis': {'ticks': ['0 s', '10 s', '20 s', '30 s'], 'source': 'maker'}},
                                {'headline_1': '30 seconds'})
        self.assertIn('moving template', problems[0])

    def test_the_piece_set_fills_once_every_device_has_the_pieces_numbers(self):
        self.facts['library'] = {
            'proof_ink_px': 40,
            'carousel-chart': {'label_1': 'Share of teams', 'headline_1': '60 %', 'label_4': 'Example Lab survey'},
            'carousel-why-1': {'label_1': 'Why 1', 'headline_2': '4x', 'headline_1': 'Why so few?', 'label_t1': '20 teams asked', 'label_t2': '5 said yes'},
            'data': {'carousel-chart': {'threshold-axis': {'ticks': ['0 %', '20 %', '40 %', '60 %'], 'source': 'maker'}},
                     'carousel-why-1': {'meter': [{'count': 20, 'played': 20, 'source': 'maker'}, {'count': 5, 'played': 5, 'source': 'maker'}]}}}
        library = make_piece.registry()
        content, _, data = make_piece.fill(self.facts, self.dir, ['carousel-chart', 'carousel-why-1'], library, self.dir / 'out',
                                           self.evidence, 'the carousel set')
        self.assertEqual(list(content), ['carousel-chart', 'carousel-why-1'])
        self.assertEqual(sorted(data), ['carousel-chart', 'carousel-why-1'])
        del self.facts['library']['data']['carousel-why-1']
        with self.assertRaisesRegex(make_piece.PieceError, 'carousel-why-1 draws the template\'s own sample data'):
            make_piece.fill(self.facts, self.dir, ['carousel-chart', 'carousel-why-1'], library, self.dir / 'out', self.evidence, 'the carousel set')


class LibraryRecordTest(unittest.TestCase):
    def test_the_gate_refuses_an_incomplete_library_record(self):
        import visual_gate
        good = {'template': 'library', 'library_item': 'social-square', 'pack': 'abc', 'portrait': False,
                'proof': {'page': 'https://example.com/a'}, 'skin': None}
        self.assertIsNone(visual_gate.not_receipt(good))
        self.assertIn('proof', visual_gate.not_receipt(good | {'proof': {}}))
        self.assertIn('face', visual_gate.not_receipt(good | {'portrait': True}))
        self.assertIn('retired', visual_gate.not_receipt(good | {'skin': 'v5_feed'}))
        self.assertIn('Library template', visual_gate.not_receipt(good | {'library_item': None}))


class WordmarkGroundTest(unittest.TestCase):
    """STANDARD 6 as the ink gate reads it: cream or mint on ink, ink tone on a rung or answer field, never cream on colour."""

    def check(self, ground, mark):
        sys.path.insert(0, str(make_piece.LIBRARY))
        from PIL import Image
        from pixel_alignment import wordmark_ground_ok
        back = Image.new('RGB', (40, 20), ground)
        drawn = back.copy()
        drawn.paste(mark, (5, 5, 35, 15))
        return wordmark_ground_ok(back, drawn)

    def test_the_rule(self):
        ink, cream, mint, coral, lilac = (12, 21, 18), (244, 239, 228), (126, 240, 192), (255, 106, 77), (183, 166, 255)
        self.assertTrue(self.check(ink, cream))
        self.assertTrue(self.check(ink, mint))
        self.assertTrue(self.check(coral, ink))
        self.assertTrue(self.check(lilac, ink))
        self.assertTrue(self.check(mint, ink))
        self.assertFalse(self.check(coral, cream))
        self.assertFalse(self.check((90, 90, 90), cream))


class RetirementRefusalTest(unittest.TestCase):
    def test_the_old_drawer_refuses_without_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pages' / 'build.py'), str(FRIDAY / 'cover-facts.json'),
                                   '--cover', '--out', tmp], capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('make_piece.py', done.stderr)
        self.assertIn('--legacy', done.stderr)

    def test_legacy_is_only_for_the_drawer(self):
        done = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'pages' / 'build.py'), str(FRIDAY / 'cover-facts.json'),
                               '--legacy'], capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('--legacy only applies', done.stderr)

    def test_the_skins_refuse_in_code(self):
        sys.path.insert(0, str(ROOT / 'scripts' / 'pages'))
        import skins
        with patch.object(skins, 'LEGACY', False), self.assertRaisesRegex(SystemExit, 'retired'):
            skins.pick({}, {})
        retired = {(row['kind'], row['id']) for row in json.loads((ROOT / 'config' / 'retired-styles.json').read_text(encoding='utf-8'))}
        self.assertIn(('skin', 'v5_feed'), retired)
        self.assertIn(('cover_path', 'receipt'), retired)


if __name__ == '__main__':
    unittest.main()
