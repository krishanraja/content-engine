"""The edge-case register and matrix (roadmap Step 5, 1 Dec 2026): config/ve/edge-cases.json, scripts/velib/edgecases.py."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from velib import edgecases, matcher  # noqa: E402


class RegisterTest(unittest.TestCase):
    def test_every_case_is_whole_and_every_guarded_case_names_a_test_that_exists(self):
        cases = edgecases.register()['cases']
        ids = [c['id'] for c in cases]
        self.assertEqual(len(ids), len(set(ids)))
        categories = {'take', 'words', 'layout', 'motion', 'assets', 'output', 'match'}
        for case in cases:
            with self.subTest(case=case['id']):
                self.assertIn(case['category'], categories)
                self.assertTrue(case['case'] and case['behaviour'] and case['detector'])
                self.assertIn(case['status'], ('guarded', 'open'))
                if case['status'] == 'open':
                    self.assertTrue(case.get('plan'), 'an open case names the plan for its detector')
        self.assertEqual(edgecases.missing_tests(), [])
        self.assertEqual(categories, {c['category'] for c in cases})

    def test_a_guarded_case_whose_test_is_gone_is_named(self):
        fake = [{'id': 'x', 'status': 'guarded', 'test': 'tests/ve_match_test.py::test_nothing_like_this'}]
        self.assertEqual(len(edgecases.missing_tests(fake)), 1)


class MatrixTest(unittest.TestCase):
    def test_no_cell_is_left_without_an_outcome(self):
        rows = edgecases.matrix(used={})
        types = matcher.types()
        expected = len(matcher.story_types()) * len(edgecases.CUT_SETS) * (
            len(types['framing']['values']) * len(types['ground']['values']) + len(types['sources']) - 1)
        self.assertEqual(len(rows), expected)
        for row in rows:
            self.assertTrue(row['pick'] or row['refusal'], row)
        # Every video of his take gets a look; a video without his face is refused by name until he rates a recipe for it
        # (1 Dec 2026: the only one that draws it, why-ladder-v5, is unrated).
        self.assertTrue(all(r['pick'] for r in rows if r['source'] == 'take'))
        faceless = [r for r in rows if r['source'] != 'take']
        self.assertTrue(faceless and all(r['pick'] or 'needs his take' in r['refusal'] for r in faceless))

    def test_a_walk_always_gets_the_fallback_and_a_take_never_goes_without_a_look(self):
        rows = edgecases.matrix(used={})
        walks = [r for r in rows if r['framing'] == 'walk']
        self.assertTrue(walks and all(r['pick'] == matcher.FALLBACK for r in walks))
        self.assertTrue(any(r['pick'] != matcher.FALLBACK for r in rows if r['framing'] == 'wide'))

    def test_the_report_names_the_open_cases_and_the_outcomes(self):
        text = edgecases.report(edgecases.matrix(used={}))
        self.assertIn('## Open cases', text)
        self.assertIn('glasses glare', text)
        self.assertIn(matcher.FALLBACK, text)


if __name__ == '__main__':
    unittest.main()
