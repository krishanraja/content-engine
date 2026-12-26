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

    def test_default_is_v5_and_no_date_flips_it(self):
        data = json.loads((ROOT / 'config/look.json').read_text(encoding='utf-8'))
        # Krish sees the recomposed renders before any default changes, so nothing here may switch by itself.
        self.assertEqual(data['default'], 'v5')
        self.assertEqual(look.look_for(), 'v5')
        self.assertEqual(set(data['looks']), {'v5', 'news-bill'})
        self.assertEqual(data['looks']['news-bill']['status'], 'opt-in')
        text = json.dumps(data)
        for word in ('"from"', '"next"', '"starts"', '"switch_on"'):
            self.assertNotIn(word, text)
        self.assertNotRegex(json.dumps({k: v for k, v in data.items() if k != 'looks'}), r'20\d\d-\d\d-\d\d')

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
