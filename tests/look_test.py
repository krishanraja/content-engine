import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import look


class LookTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def write(self, name, value):
        path = self.dir / name
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding='utf-8')
        return path

    def test_the_news_bill_is_the_default_and_carries_his_ruling(self):
        data = json.loads((ROOT / 'config/look.json').read_text(encoding='utf-8'))
        self.assertEqual(data['default'], 'news-bill')
        self.assertIn('Ruling (Krish, 2026-12-28): "put everything live"', data['ruling'])
        self.assertEqual(look.look_for(), 'news-bill')
        self.assertEqual(set(data['looks']), {'v5', 'news-bill'})
        self.assertEqual((data['before']['day'], data['before']['look']), ('2026-12-28', 'v5'))

    def piece(self, name='piece', **facts):
        folder = self.dir / name
        folder.mkdir()
        (folder / look.FACTS).write_text(json.dumps(facts), encoding='utf-8')
        return folder

    def test_a_new_piece_takes_the_default_and_an_older_one_stays_v5(self):
        self.assertEqual(look.look_for(piece=self.piece('new', date='2026-12-28')), 'news-bill')
        self.assertEqual(look.look_for(piece=self.piece('old', date='2026-12-27')), 'v5')
        self.assertEqual(look.look_for(piece=self.piece('by-name', date='2027-01-04', look='v5')), 'v5')
        # A spec signed before looks existed names none, and is v5 whatever its day.
        signed = self.piece('signed', date='2027-01-04')
        (signed / look.SPEC).write_text(json.dumps({'schema_version': 2, 'signed': {'by': 'Krish'}, 'style': {}}), encoding='utf-8')
        self.assertEqual(look.look_for(piece=signed), 'v5')

    def test_every_piece_on_file_keeps_the_look_it_has(self):
        """Every cover-facts.json and spec committed before the switch: v5, but for the look's own worked example."""
        found = [p for base in ('docs', 'fixtures') for name in (look.FACTS, look.SPEC) for p in (ROOT / base).rglob(name)
                 if 'news-bill' not in p.parts and 'archive' not in p.parts]
        self.assertGreater(len(found), 30)
        for path in found:
            data = json.loads(path.read_text(encoding='utf-8'))
            if path.name == look.FACTS and str(data.get('date') or '') >= '2026-12-28' or data.get('look') or (data.get('style') or {}).get('look'):
                continue   # made since, or it says so itself
            with self.subTest(piece=str(path.relative_to(ROOT))):
                self.assertEqual(look.look_for(piece=path.parent), 'v5')
        self.assertEqual(look.look_for(piece=ROOT / 'docs/ve/cards/library/news-bill/example'), 'news-bill')

    def test_the_first_asset_settles_the_look_for_the_whole_piece(self):
        folder = self.piece(date='2027-01-04')
        said = lambda: json.loads((folder / look.FACTS).read_text(encoding='utf-8')).get('look')
        chosen, undo = look.settle(folder / look.FACTS, None, [])
        self.assertEqual((chosen, said()), ('news-bill', 'news-bill'))
        undo()   # a run that drew nothing leaves the piece as it was
        self.assertIsNone(said())
        self.assertEqual(look.settle(folder / look.FACTS, 'v5', [])[0], 'v5')
        self.assertEqual(said(), 'v5')
        self.assertEqual(look.settle(folder / look.FACTS, None, [])[0], 'v5', 'the next asset follows, with nothing said')
        with self.assertRaisesRegex(look.LookError, 'look.py --piece .* --look news-bill'):
            look.settle(folder / look.FACTS, 'news-bill', [])

    def test_the_command_a_refusal_prints_moves_the_whole_piece(self):
        folder = self.piece(date='2027-01-04', look='news-bill')
        said = look.way_out(f'no quiz here. {look.NEEDS_V5}', folder)
        command = f'--piece {folder} --look v5'
        self.assertIn(f'python3 scripts/look.py {command}', said)
        self.assertEqual(look.way_out('another trouble', folder), '')
        self.assertEqual(look.main(command.split()), 0)
        self.assertEqual(look.look_for(piece=folder), 'v5')

    def test_explicit_look_wins_and_legacy_means_v5(self):
        old = self.write('covers.json', {'status': 'passed'})
        self.assertEqual(look.look_for('news-bill', [old]), 'news-bill')
        self.assertEqual(look.look_for('legacy'), 'v5')
        self.assertEqual(look.look_for(' News-Bill '), 'news-bill')
        with self.assertRaisesRegex(look.LookError, 'Unknown look'):
            look.look_for('v6')

    def test_existing_record_without_a_look_is_v5(self):
        old = self.write('covers.json', {'status': 'passed', 'families': {}})
        self.assertEqual(look.look_for(records=[old]), 'v5')
        self.assertEqual(look.look_for(records=[{'schema_version': 2, 'style': {'captions': 'house-v5'}}]), 'v5')

    def test_recorded_look_carries_to_the_next_asset(self):
        covers = self.write('covers.json', {'status': 'passed', 'look': 'news-bill'})
        missing = self.dir / 'carousel-receipt.json'
        self.assertEqual(look.look_for(records=[covers, missing]), 'news-bill')
        self.assertEqual(look.look_for(records=[{'style': {'look': 'news-bill'}}]), 'news-bill')

    def test_two_looks_on_one_piece_and_unreadable_records_are_refused(self):
        new = self.write('covers.json', {'look': 'news-bill'})
        old = self.write('carousel-receipt.json', {'passed': True})
        with self.assertRaisesRegex(look.LookError, 'two looks'):
            look.look_for(records=[new, old])
        broken = self.write('broken.json', '{')
        with self.assertRaisesRegex(look.LookError, 'cannot be read'):
            look.look_for(records=[broken])
        with self.assertRaisesRegex(look.LookError, 'Unknown look'):
            look.look_for(records=[{'look': 'someday'}])

    def test_command_line(self):
        self.assertEqual(look.main([]), 0)
        self.assertEqual(look.main(['--legacy']), 0)
        self.assertEqual(look.main(['--look', 'nope']), 2)


if __name__ == '__main__':
    unittest.main()
