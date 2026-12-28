"""The device catalogue check (scripts/ve/device_catalogue.py): every registered device has a full entry, and each kind
of gap is caught when it is planted in a copy of the repository's own files."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 've'))
import device_catalogue as dc  # noqa: E402


class DeviceCatalogue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in (dc.CATALOGUE, dc.DEVICES, dc.REGISTRY, dc.DOC):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, self.root / path)

    def edit(self, change, path=dc.CATALOGUE):
        data = json.loads((self.root / path).read_text(encoding='utf-8'))
        change(data['devices'])
        (self.root / path).write_text(json.dumps(data), encoding='utf-8')
        return dc.problems(self.root)

    def test_the_repository_passes(self):
        self.assertEqual(dc.problems(ROOT), [])
        self.assertEqual(dc.problems(self.root), [])

    def test_a_registered_device_with_no_entry_is_caught(self):
        self.assertIn(f'leaderboard: no entry in {dc.CATALOGUE}', self.edit(lambda d: d.pop('leaderboard')))

    def test_a_new_device_in_only_one_registry_is_caught(self):
        found = self.edit(lambda d: d.update(tide_chart={'verbs': ['enter']}), dc.DEVICES)
        self.assertTrue(any(p.startswith('tide_chart: registered in only one') for p in found))
        self.assertTrue(any(p.startswith('tide_chart: no entry') for p in found))

    def test_a_device_drawn_but_not_listed_is_caught(self):
        path = self.root / dc.REGISTRY
        text = path.read_text(encoding='utf-8')
        path.write_text(re.sub(r'^  leaderboard:', '  tide_chart: Leaderboard,\n  leaderboard:', text, flags=re.M), encoding='utf-8')
        self.assertTrue(any(p.startswith('tide_chart: registered in only one') for p in dc.problems(self.root)))

    def test_an_entry_for_no_device_is_caught(self):
        found = self.edit(lambda d: d.update(ghost=d['headline']))
        self.assertIn('ghost: has an entry but is not a registered device', found)

    def test_a_verb_with_no_landing_and_an_unknown_verb_are_caught(self):
        def change(d):
            lands = d['leaderboard']['lands_at']
            lands['connect'] = lands.pop('move')
        found = self.edit(change)
        self.assertIn('leaderboard: lands_at does not say when move lands', found)
        self.assertIn('leaderboard: lands_at names connect, which the device does not take', found)

    def test_a_pair_that_is_not_another_device_is_caught(self):
        for wrong in ('no_such_device', 'leaderboard'):
            found = self.edit(lambda d: d['leaderboard'].update(pairs_with=[wrong]))
            self.assertTrue(any(f'pairs_with names {wrong}' in p for p in found))

    def test_a_label_or_an_em_dash_is_not_a_sentence(self):
        for wrong in ('Rankings.', '', 'It ranks names \u2014 three to seven of them.'):
            found = self.edit(lambda d: d['leaderboard'].update(use_when=wrong))
            self.assertTrue(any(p.startswith('leaderboard: use_when must be') for p in found))

    def test_a_stale_page_is_caught_and_rendering_repairs_it(self):
        found = self.edit(lambda d: d['leaderboard'].update(use_when='Three to seven names have an order today.'))
        self.assertEqual(found, [f'{dc.DOC} is stale: run python3 scripts/ve/device_catalogue.py --render'])
        (self.root / dc.DOC).write_text(dc.render(self.root), encoding='utf-8')
        self.assertEqual(dc.problems(self.root), [])


if __name__ == '__main__':
    unittest.main()
