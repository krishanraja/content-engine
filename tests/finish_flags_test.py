"""The finish of a drawn card, read from its pixels (scripts/carousel_layout.py finish_flags) and run by the repeat gate
on every carousel (scripts/repeat_gate.py; config/repeat-checks.json `finish`): type cut off at the edge of the
picture, one word alone on the last line of a block of type, and type outside the safe box, each named with where it
is. They are flags: they never change a verdict and never stop an asset (Ruling, Krish, 2026-12-07: the repeat gate
stops an asset only when a deterministic check fails for a correction traced to his own words; everything else is
flagged, never stopped). Cards are drawn here with Pillow's own face; nothing reaches the network."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / 'scripts', ROOT / 'scripts' / 'post-pack'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import carousel_layout  # noqa: E402
import repeat_checks  # noqa: E402
import repeat_gate  # noqa: E402

CARDS = {
    'clean': (['THE QUICK BROWN FOX', 'OVER THE LAZY DOG'], None),
    'paragraph': (['TWELVE TIMES MORE CODE IS', 'WRITTEN EACH MONTH NOW', 'BY MACHINES NOT PEOPLE'], None),
    'two_on_the_last_line': (['THE QUICK BROWN FOX', 'OVER THE LAZY DOG', 'RESTS WELL'], None),
    'one_word_alone': (['THE QUICK BROWN FOX', 'OVER THE LAZY DOG', 'RESTS'], None),
    'stacked_words': (['AI', 'IS', 'HERE'], None),
    'cut_off': (['THE QUICK BROWN FOX JUMPS', 'THE LAZY DOG'], 520),
    'outside_the_safe_box': (['THE QUICK BROWN', 'JUMPS OVER THE'], 20),
}


def draw(folder: Path) -> dict:
    from PIL import Image, ImageDraw, ImageFont
    ground = min(repeat_checks._palette_colours(), key=sum)
    font = ImageFont.load_default(size=56)
    out = {}
    for name, (rows, left) in CARDS.items():
        im = Image.new('RGB', (1080, 1350), ground)
        d = ImageDraw.Draw(im)
        for i, text in enumerate(rows):
            x = (1080 - d.textlength(text, font=font)) / 2 if left is None else left
            d.text((x, 300 + 70 * i), text, fill=(250, 250, 250), font=font)
        out[name] = folder / f'{name}.png'
        im.save(out[name])
    return out


class Finish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.cards = draw(Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def flags(self, name, label=1):
        return carousel_layout.finish_flags(label, carousel_layout.measure(self.cards[name]))

    def test_a_clean_card_and_a_full_last_line_raise_nothing(self):
        for name in ('clean', 'paragraph', 'two_on_the_last_line', 'stacked_words'):
            self.assertEqual(self.flags(name), [], name)

    def test_one_word_alone_on_the_last_line_is_named(self):
        found = self.flags('one_word_alone', 3)
        self.assertEqual(len(found), 1, found)
        self.assertIn('card 3: one word stands alone on the last line of a block of type', found[0])

    def test_type_that_runs_to_the_edge_is_named_as_cut_off(self):
        found = self.flags('cut_off')
        self.assertEqual(len(found), 1, found)
        self.assertIn('runs to the edge of the picture: the words are cut off', found[0])

    def test_type_outside_the_safe_box_is_named_once_and_not_as_cut_off(self):
        found = self.flags('outside_the_safe_box')
        self.assertEqual(len(found), 2, found)
        self.assertTrue(all('is outside the safe box' in f and 'cut off' not in f for f in found))

    def test_a_line_knows_how_many_words_it_holds(self):
        lines = carousel_layout.measure(self.cards['one_word_alone'])['lines']
        self.assertEqual([ln['words'] for ln in lines][-1], 1)
        self.assertTrue(all(ln['words'] >= 2 for ln in lines[:-1]))

    def test_the_drawn_slide_check_still_refuses_type_outside_the_safe_box(self):
        found = carousel_layout.card_problems(2, carousel_layout.measure(self.cards['outside_the_safe_box']))
        self.assertTrue(any('outside the safe box' in f for f in found))

    def gate(self, name, fmt='carousel'):
        receipt = Path(self.tmp.name) / f'r-{name}-{fmt}' / 'repeat-gate.json'
        out = io.StringIO()
        with redirect_stdout(out):
            code = repeat_gate.main(['--format', fmt, '--piece', 'p1', '--files', str(self.cards[name]), '--receipt', str(receipt), '--no-log'],
                                    fetch=lambda method, path, body=None: {'ok': True, 'rows': [], 'week_start': '2026-12-21'})
        return code, json.loads(receipt.read_text(encoding='utf-8')), out.getvalue(), receipt

    def test_the_repeat_gate_runs_it_on_a_carousel_and_names_the_file(self):
        code, receipt, said, _ = self.gate('one_word_alone')
        self.assertEqual(code, 0)
        self.assertEqual(len(receipt['preflight']), 1)
        self.assertTrue(receipt['preflight'][0].startswith('one_word_alone.png: one word stands alone'))
        self.assertIn('finish (flagged, never stopped): one_word_alone.png', said)
        for name, words in (('cut_off', 'cut off'), ('outside_the_safe_box', 'outside the safe box')):
            self.assertIn(words, ' '.join(self.gate(name)[1]['preflight']), name)
        self.assertEqual(self.gate('clean')[1]['preflight'], [])

    def test_a_finish_flag_never_stops_an_asset_or_changes_a_verdict(self):
        code, receipt, _, path = self.gate('cut_off')
        self.assertEqual((code, receipt['passed'], receipt['blocked'], receipt['flags']), (0, True, [], []))
        problems, flags = repeat_gate.handoff_problems(path, [receipt['assets'][0]['sha256']])
        self.assertEqual(problems, [])
        self.assertEqual(len(flags), 1)
        self.assertTrue(flags[0].startswith('finish: cut_off.png: '))
        problems, flags = repeat_gate.file_handoff(receipt, {'cut_off.png': receipt['assets'][0]['sha256']}, fmt='carousel', piece='p1')
        self.assertEqual(problems, [])
        self.assertTrue(any(f.startswith('finish: cut_off.png: ') for f in flags))

    def test_it_is_read_only_on_the_formats_the_map_names(self):
        self.assertEqual(repeat_checks.config()['finish']['formats'], ['carousel'])
        self.assertEqual(self.gate('cut_off', fmt='cover')[1]['preflight'], [])


if __name__ == '__main__':
    unittest.main()
