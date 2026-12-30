"""The supplied packs form a reference index, separate from the renderable styles."""
from __future__ import annotations

import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / 'config/ve/reference-catalog.json').read_text(encoding='utf-8'))


class ReferenceCatalogTest(unittest.TestCase):
    def test_index_has_provenance_and_no_assets_or_execution_instructions(self):
        self.assertEqual(CATALOG['status'], 'reference-only')
        self.assertEqual(set(CATALOG['sources']), {'captions.zip', 'looks.zip', 'prompts.pdf', 'prompts.txt'})
        for digest in CATALOG['sources'].values():
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
        self.assertNotRegex(json.dumps(CATALOG), r'https?://|data:|file:|<script')
        for layer, extra in [('captions', {'seconds'}), ('prompts', {'seconds', 'page'}), ('looks', set())]:
            entries = CATALOG[layer]
            self.assertEqual(len({row['name'] for row in entries}), len(entries))
            for row in entries:
                with self.subTest(layer=layer, entry=row['id']):
                    capture = {'capture'} if layer == 'captions' and 'capture' in row else set()
                    self.assertEqual(set(row), {'id', 'name', 'group', 'use'} | extra | capture)
                    for key in ('name', 'group', 'use'):
                        self.assertTrue(row[key].strip())
                    if 'seconds' in extra:
                        self.assertGreater(row['seconds'], 0)

    def test_every_source_has_an_editorial_route_to_a_real_pairing(self):
        pairs = json.loads((ROOT / 'config/ve/pairings.json').read_text(encoding='utf-8'))['pairings']
        self.assertEqual(set(CATALOG['suggestions']), {p['id'] for p in pairs})
        for i, kind in enumerate(('captions', 'prompts', 'looks')):
            ids = [r['id'] for r in CATALOG[kind]]
            self.assertCountEqual([k for s in CATALOG['suggestions'].values() for k in s[kind]], ids)
            for pair in pairs:
                self.assertIn(pair['refs'][i], ids)

    def test_plain_is_the_untimed_baseline_outside_the_fifty(self):
        baseline = CATALOG['baseline']
        self.assertEqual((baseline['id'], baseline['name'], baseline['seconds']), (0, 'Plain', None))
        rows = CATALOG['captions']
        self.assertEqual([row['id'] for row in rows], list(range(1, 51)))
        self.assertEqual(Counter(r.get('capture') for r in rows), {None: 34, 'whole': 12, 'clean': 4})
        for number, name, seconds in [(7, 'Giant number', 2.3), (20, 'Tight type', 1.8), (50, 'Full stop', 2.7)]:
            self.assertEqual((rows[number - 1]['name'], rows[number - 1]['seconds']), (name, seconds))

    def test_one_prompt_per_text_number_with_corresponding_pdf_page(self):
        prompts = CATALOG['prompts']
        self.assertEqual([row['id'] for row in prompts], list(range(1, 51)))
        self.assertEqual(list(Counter(row['group'] for row in prompts).values()), [5] * 10)
        # Three introductory pages, then a section opener before every five prompts.
        for row in prompts:
            number = row['id']
            self.assertEqual(row['page'], number + 4 + (number - 1) // 5)
        self.assertEqual(prompts[14]['name'], 'Where the money goes')

    def test_looks_keep_the_original_pack_identifiers(self):
        self.assertCountEqual([row['id'] for row in CATALOG['looks']], [
            'blueprint', 'paper_cut', 'black_stage', 'sticker_room', 'glass_panel',
            'mission', 'pastel_desk', 'two_tone', 'orange_ink', 'dotted_paper',
        ])


if __name__ == '__main__':
    unittest.main()
