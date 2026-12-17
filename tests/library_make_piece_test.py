"""scripts/library/make_piece.py: a piece's facts become a Library carousel pack, covers and thumbnails are refused
in favour of scripts/covers/make_covers.py, and the retired cover drawer refuses without --legacy. No browser: the renderer itself is exercised by the Library's gates."""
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

    def test_every_card_template_is_live_and_carries_no_fixed_device(self):
        items = {i['id']: i for i in make_piece.registry()['items']}
        for template in make_piece.CARD_TEMPLATES:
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
