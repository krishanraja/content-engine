"""scripts/library/gate_probe.py: the Library's own fit, ink and spacing gates, run on a filled pack without drawing
anything that is kept. The first class needs no browser. The second fills each single card from synthetic facts with
make_piece.py and measures it in the Library's own page, so it is skipped where Playwright or its Chromium is absent.
It is the only place these cards meet the Library's gates on a machine where the lock check is held
(docs/ve/cards/library/LOCK-MISMATCH-LINUX.md). Synthetic words and pictures only; nothing is signed or exported."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'library'))
import gate_probe  # noqa: E402
import make_piece  # noqa: E402


def have_browser():
    if not importlib.util.find_spec('playwright'):
        return False
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as engine:
            engine.chromium.launch(channel='chromium', headless=True).close()
        return True
    except Exception:  # no browser on this machine
        return False


class ReportTest(unittest.TestCase):
    def test_a_template_passes_only_when_all_three_gates_measured_it_and_passed(self):
        ink = {'items': {'a': {'passed': True, 'elements': [{'passed': True}]},
                         'b': {'passed': False, 'elements': [{'passed': False, 'name': 'headline_1'}]},
                         'c': {'passed': True, 'elements': []}}}
        spacing = {'items': {'a': {'passed': True, 'pairs': [{'passed': True}]}, 'b': {'passed': True, 'pairs': []},
                             'c': {'passed': False, 'pairs': [{'passed': False, 'pair': ['x', 'y']}]}}}
        rows = {row['template']: row for row in gate_probe.summarise(['a', 'b', 'c', 'd', 'e'], [['items', 'e', ['label_1']]], ink, spacing)}
        self.assertTrue(rows['a']['passed'])
        self.assertEqual(rows['b']['ink']['elements_off_their_column'], ['headline_1'])
        self.assertFalse(rows['b']['passed'])
        self.assertEqual(rows['c']['spacing']['gaps_too_small'], [{'passed': False, 'pair': ['x', 'y']}])
        self.assertFalse(rows['c']['passed'])
        # A template the page never measured is not a pass, and neither is one whose words left their box.
        self.assertFalse(rows['d']['measured'])
        self.assertFalse(rows['d']['passed'])
        self.assertEqual(rows['e']['fit']['slots_outside_their_box'], ['label_1'])
        self.assertFalse(rows['e']['passed'])

    def test_it_refuses_an_empty_pack_and_a_report_inside_the_checkout(self):
        with self.assertRaisesRegex(gate_probe.ProbeError, 'fills no template'):
            gate_probe.pack_templates({'content': {}})
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp) / 'library-pack.json'
            pack.write_text(json.dumps({'content': {}}), encoding='utf-8')
            self.assertEqual(gate_probe.main([str(pack), '--report', str(ROOT / 'gate-probe-report.json')]), 1)
            self.assertFalse((ROOT / 'gate-probe-report.json').exists())
            earlier = Path(tmp) / 'earlier.json'
            earlier.write_text('an earlier report', encoding='utf-8')
            self.assertEqual(gate_probe.main([str(pack), '--report', str(earlier)]), 1)
            self.assertEqual(earlier.read_text(encoding='utf-8'), 'an earlier report')
            self.assertEqual(gate_probe.main([str(pack)]), 1)


@unittest.skipUnless(have_browser(), 'Playwright and its Chromium are not on this machine')
class CardsMeetTheGatesTest(unittest.TestCase):
    """Each single card, filled by make_piece.py from synthetic facts, measured by the Library's own gates."""

    @classmethod
    def setUpClass(cls):
        from PIL import Image, ImageDraw
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        Image.new('RGB', (1600, 1600), (40, 120, 200)).save(cls.dir / 'thing.png')
        Image.new('RGB', (2048, 2560), (200, 120, 40)).save(cls.dir / 'made.png')
        proof = Image.new('RGB', (1000, 600), 'white')
        draw = ImageDraw.Draw(proof)
        for row in range(2):  # two key lines, each painted 240 px tall, which is the "proof_ink_px" the facts give
            draw.rectangle((40, 40 + row * 280, 900, 40 + row * 280 + 240), fill=(20, 20, 20))
        proof.save(cls.dir / 'proof.png')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    WORDS = {
        'social-receipt': {'headline_1': 'A lab opens its model to schools', 'label_1': 'SOURCE: EXAMPLE LAB, 17 DEC 2026'},
        'social-quote': {'headline_1': 'A lab opens its model to schools', 'label_1': 'SOURCE: EXAMPLE LAB, 17 DEC 2026'},
        'social-meme': {'headline_1': 'When you realise the meeting was an email:'},
        'social-meme-tall': {'headline_1': 'When you realise the meeting was an email:'},
        'social-note-image': {'headline_1': 'Who gets paid?', 'logos': []},
        'social-versus': {'headline_1': 'Rent or buy?', 'label_1': 'Rent', 'headline_2': 'Move fast', 'body_1': 'No deposit.',
                          'label_2': 'Buy', 'headline_3': 'Stay put', 'body_2': 'Builds equity.'},
        'social-number': {'label_1': 'Share of teams', 'headline_1': '60 %', 'label_4': 'Example Lab survey'},
        'video-wide-chapter': {'label_1': 'Chapter 2', 'headline_1': 'Who checks the checker?'},
        'video-vertical-chapter': {'label_1': 'Chapter 2', 'headline_1': 'Who checks the checker?'},
    }

    def pack(self, template, words=None, ticks=('0 %', '20 %', '40 %', '60 %')):
        items = {i['id']: i for i in make_piece.registry()['items']}
        library = {'proof_ink_px': 240, template: dict(words or self.WORDS[template]),
                   'data': {'social-number': {'threshold-axis': {'ticks': list(ticks), 'source': 'maker'}}}}
        rule = (items[template].get('slots') or {}).get('photo_1')
        if rule and rule.get('source_only'):
            library['images'] = {template: {'photo_1': {'src': 'thing.png', 'source': 'https://example.com/report', 'credit': 'Example Lab'}}}
        elif rule:
            library['images'] = {template: {'photo_1': {
                'src': 'made.png', 'imagery_style': rule['imagery_style'], 'prompt': 'A synthetic picture of a thing',
                'model': 'Synthetic', 'date': '2026-12-26', 'credits': 0}}}
        facts = self.dir / 'cover-facts.json'
        facts.write_text(json.dumps({
            'date': '2026-12-26', 'sources': {'maker': {'url': 'https://example.com/report'}},
            'cover': {'proof': {'image': 'proof.png', 'source': 'maker', 'tag': 'Example Lab, 17 Dec 2026'}},
            'library': library}), encoding='utf-8')
        out = self.dir / f'out-{template}'
        out.mkdir(exist_ok=True)
        # His approved headshot is a private file that no test machine holds. The page draws its camera guide where the
        # headshot would stand, so the gates here measure the Notes image's words and marks, not the headshot.
        with patch.object(make_piece, '_headshot', return_value=[]), \
                patch.object(make_piece, 'proof_image', return_value=self.dir / 'proof.png'):
            pack, _, _ = make_piece.build_pack(facts, None, out, card=template)
        (out / 'library-pack.json').write_text(json.dumps(pack), encoding='utf-8')
        return out / 'library-pack.json'

    def test_every_card_make_piece_fills_passes_the_fit_ink_and_spacing_gates(self):
        self.assertEqual(set(self.WORDS), set(make_piece.CARD_TEMPLATES))
        for template in make_piece.CARD_TEMPLATES:
            with self.subTest(template=template):
                report = gate_probe.measure(self.pack(template))
                row = report['templates'][0]
                self.assertTrue(row['measured'])
                self.assertTrue(row['passed'], json.dumps({key: row[key] for key in ('fit', 'ink', 'spacing')})[:900])
                self.assertGreater(row['ink']['elements_measured'], 0)
                self.assertEqual(report['films'], [])

    def test_the_number_post_is_held_to_its_own_number_not_the_samples(self):
        # The Library's standard asks the headline of a chart to state the number its axis ends on. That is the
        # sample's 30 when no pack gives an axis, and the piece's own number when one does (standard.py).
        row = gate_probe.measure(self.pack('social-number'))['templates'][0]
        self.assertTrue(row['passed'], json.dumps(row['ink'])[:600])
        words = dict(self.WORDS['social-number'], headline_1='30 %')
        with patch.object(make_piece, '_ticks', side_effect=lambda one, *rest: (one['ticks'], None)):
            pack = self.pack('social-number', words=words)
        row = gate_probe.measure(pack)['templates'][0]
        self.assertFalse(row['ink']['passed'])
        self.assertIn('missing Anton threshold headline', json.dumps(row['ink']['elements_off_their_column']))

    def test_the_page_refusal_is_reported_in_its_own_words_and_measuring_keeps_no_picture(self):
        pack_file = self.pack('social-meme')
        pack = json.loads(pack_file.read_text(encoding='utf-8'))
        del pack['images']['social-meme']['photo_1']['credit']
        pack_file.write_text(json.dumps(pack), encoding='utf-8')
        with self.assertRaisesRegex(gate_probe.ProbeError, 'refused the pack.*needs the original photograph and credit'):
            gate_probe.measure(pack_file)
        before = sorted(p.name for p in self.dir.rglob('*.png'))
        gate_probe.measure(self.pack('social-versus'))
        self.assertEqual(sorted(p.name for p in self.dir.rglob('*.png')), before)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg is not on this machine')
    def test_a_chapter_card_films_to_the_end_of_its_own_timeline(self):
        report = gate_probe.measure(self.pack('video-wide-chapter'), film=True)
        self.assertEqual(report['films'], [{'template': 'video-wide-chapter', 'made': True, 'frames': 37, 'frames_in_the_template': 37}])
        self.assertTrue(report['passed'])


if __name__ == '__main__':
    unittest.main()
