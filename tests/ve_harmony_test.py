"""Class, minimalism and visual impact (config/ve/harmony.json, scripts/velib/harmony.py)."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from velib import harmony as composition  # noqa: E402


def spec(theme=None, devices=(), motion=None, look=None, day=None, together=False):
    objects = [{'obj': f'o{i}', 'device': d} for i, d in enumerate(devices)]
    uses = [[o['obj'] for o in objects]] if together else [[o['obj']] for o in objects] or [[]]
    style = {}
    if theme:
        style['captions'] = {'theme': theme, 'reason': 'r'}
    if motion:
        style['motion'] = {'module': motion, 'reason': 'r'}
    if look:
        style['plates'] = {'look': look, 'reason': 'r'}
    return {'publish_day': day, 'style': style, 'objects': objects,
            'cuts': {'tall': {'beats': [{'id': f'b{i}', 'uses': u} for i, u in enumerate(uses)]}}}


class Composition(unittest.TestCase):
    def test_every_caption_style_has_exactly_one_weight(self):
        source = (ROOT / 'packages/contracts/src/production-spec.ts').read_text(encoding='utf-8')
        block = re.search(r"captions: z\.object\(\{ theme: z\.enum\(\[(.*?)\]\)", source, re.S).group(1)
        themes = set(re.findall(r"'([a-z0-9-]+)'", block))
        caps = composition.table()['captions']
        self.assertEqual(set(caps['quiet']) & set(caps['loud']), set())
        self.assertEqual(set(caps['quiet']) | set(caps['loud']), themes)

    def test_every_heavy_device_and_motion_style_exists(self):
        devices = set(json.loads((ROOT / 'config/ve/devices.json').read_text(encoding='utf-8'))['devices'])
        bank = json.loads((ROOT / 'config/style-references.json').read_text(encoding='utf-8'))['bank']
        motion = {m['id'] for m in bank if m.get('layer') == 'motion'}
        visuals = composition.table()['visuals']
        self.assertEqual(set(visuals['heavy_devices']) - devices, set())
        self.assertEqual(set(visuals['heavy_motion']) - motion, set())

    def test_huge_captions_never_sit_on_3d_pictures(self):
        bad = composition.check(spec('beast', ['scene_plate']))
        self.assertEqual(len(bad), 1)
        self.assertIn('harmony.one_loud_thing', bad[0])
        self.assertIn('scene_plate', bad[0])
        self.assertEqual(composition.check(spec('outfit-quiet', ['scene_plate'])), [])
        self.assertEqual(composition.check(spec('slam', ['quote_card'])), [])          # his AI music cut: big type on flat
        self.assertTrue(composition.check(spec('slam', motion='toy-3d')))
        self.assertTrue(composition.check(spec('mint-word', look='tactile-metaphor')))
        self.assertEqual(composition.check(spec('mint-word', look='hand-and-phone')), [])
        self.assertEqual(composition.check(spec(None, ['scene_plate'])), [])            # the house build

    def test_a_news_bill_cut_has_a_quiet_caption_picked_or_not(self):
        # Two or three small words on one still block with one heavier word: quiet, by the table's own meaning of it.
        self.assertEqual(composition.caption_weight('news-bill-quiet'), 'quiet')
        for theme in ('news-bill-quiet', None):   # with no style picked a cut in this look has the same caption
            cut = spec(theme, ['scene_plate'])
            cut['style']['look'] = 'news-bill'
            self.assertEqual(composition.check(cut), [])
        loud = spec('beast', ['scene_plate'])
        loud['style']['look'] = 'news-bill'
        self.assertIn('harmony.one_loud_thing', composition.check(loud)[0])
        self.assertIn('harmony.one_heavy_a_beat', composition.check(spec('news-bill-quiet', ['scene_plate', 'toy_object'], together=True))[0])

    def test_board_and_storyboard_themes_are_weighed_in_compile_order(self):
        cut = spec(None, ['scene_plate'])
        cut['style']['look'] = 'news-bill'
        cut['brand'] = {'caption_theme': 'news-bill-turn'}
        self.assertIn('harmony.one_loud_thing', composition.lints(cut)[0])
        cut['style']['captions'] = {'theme': 'news-bill-column'}
        self.assertEqual(composition.lints(cut), [])

    def test_one_heavy_picture_a_beat(self):
        two = composition.check(spec('outfit-quiet', ['scene_plate', 'toy_object'], together=True))
        self.assertEqual(len(two), 1)
        self.assertIn('harmony.one_heavy_a_beat', two[0])
        self.assertEqual(composition.check(spec('outfit-quiet', ['scene_plate', 'toy_object'])), [])

    def test_binds_new_and_lab_pieces_only(self):
        self.assertTrue(composition.binds({'publish_day': None}))
        self.assertTrue(composition.binds({'publish_day': '2026-12-02'}))
        self.assertFalse(composition.binds({'publish_day': '2026-12-01'}))
        self.assertEqual(composition.lints(spec('beast', ['scene_plate'], day='2026-11-27')), [])
        with self.assertRaises(ValueError):
            composition.caption_weight('neon-wobble')


if __name__ == '__main__':
    unittest.main()
