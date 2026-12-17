"""The one classifier and the fill, held to the same answers as apps/control-plane/api/_curation.ts by a shared fixture.

Ruling (Krish, 2026-12-04): sliders replace the bans; one curation mix of bucket shares steers every stage.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import curation as c  # noqa: E402

FIXTURE = json.loads((ROOT / 'tests' / 'fixtures' / 'curation' / 'classify.json').read_text(encoding='utf-8'))


class CurationTest(unittest.TestCase):
    def test_classify_matches_the_fixture(self):
        self.assertEqual(FIXTURE['rev'], c.REV)
        for case in FIXTURE['classify']:
            got = c.classify(case['title'], case['body'])
            self.assertEqual((case['title'], got['bucket'], got['sectors']), (case['title'], case['bucket'], case['sectors']))

    def test_move_tag_matches_the_fixture(self):
        # A big tech move is tagged from its words, and only with no cue at all by its radar kind (Ruling, Krish,
        # 2026-12-17): the same answers as _curationMix.ts moveTag.
        for case in FIXTURE['move_tag']:
            self.assertEqual(c.move_tag(case['kind'], case['title'], case['body'])['bucket'], case['bucket'], case['title'])
        self.assertEqual(c.move_tag('pricing', 'A note from our team', '')['bucket'], 'investors')
        self.assertIsNone(c.move_tag('_about', 'A note from our team', '')['bucket'])

    def test_fill_and_allocate_match_the_fixture(self):
        for f in FIXTURE['fill']:
            got = c.fill(FIXTURE['candidates'], f['shares'], f['n'], f['sectors'])
            self.assertEqual([got['ids'], got['want'], got['got'], got['short']], [f['ids'], f['want'], f['got'], f['short']])
        for a in FIXTURE['allocate']:
            self.assertEqual(c.allocate(a['shares'], a['n']), a['want'])

    def test_a_bucket_at_zero_never_fills_a_slot(self):
        shares = c.default_mix()['shares']
        self.assertEqual(shares['policy'], 0)
        got = c.fill([{'id': 'p', 'bucket': 'policy', 'score': 99}, {'id': 'e', 'bucket': 'economics', 'score': 1}], shares, 2)
        self.assertEqual(got['ids'], ['e'])

    def test_no_engine_is_the_defaults_and_says_so(self):
        mix = c.read_mix(base='')
        self.assertEqual((mix['version'], mix['source']), (0, 'default'))
        self.assertEqual(c.read_mix(base='http://127.0.0.1:9', key='x', timeout=1)['source'], 'unread')

    def test_defaults_name_every_bucket_and_total_100(self):
        shares = c.default_mix()['shares']
        self.assertEqual(list(shares), c.BUCKET_IDS)
        self.assertEqual(sum(shares.values()), 100)


if __name__ == '__main__':
    unittest.main()
