"""Automatic matching (roadmap Steps 2 to 4, 1 Dec 2026): the video-type key, the take probe and the recipe pick
(config/ve/video-types.json, scripts/velib/matcher.py, each recipe's `fits`)."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from velib import matcher  # noqa: E402

APPROVED = {'approved': True, 'by': 'Krish', 'on': '2026-11-20', 'words': 'approved'}


def spec(series='mind.the.gap', aspects=('9:16',), content=None, objects=(), take='take-1', fmt='face-with-proof'):
    style = {'content': content} if content else {}
    cuts = {('short' if a == '9:16' else 'long'): {'aspect': a, 'take': take, 'beats': [{'id': 'b0', 'uses': [o['obj'] for o in objects]}]}
            for a in aspects}
    return {'format': fmt, 'brand': {'series': series}, 'style': style, 'objects': list(objects), 'assets': [], 'cuts': cuts}


def recipe(rid, framing=('wide',), cuts=('short',), theme='outfit-quiet', motion=None, rated=APPROVED, sources=('take',)):
    return {'style': rid, 'rated': rated, 'captions': {'theme': theme}, 'motion': motion,
            'fits': {'content': ['*'], 'sources': list(sources), 'cuts': list(cuts), 'framing': list(framing), 'ground': ['pale', 'dark']}}


WIDE = {'take-1': {'framing': 'wide', 'ground': 'pale'}}


class ClassifyTest(unittest.TestCase):
    def test_the_key_joins_story_type_series_cut_and_source(self):
        key, problems = matcher.classify(spec(aspects=('9:16', '16:9')))
        self.assertEqual(problems, [])
        self.assertEqual(key, {'content': 'hero_fri', 'series': 'mind.the.gap', 'cuts': {'short': 'short', 'long': 'long'},
                               'source': 'take'})
        self.assertEqual(matcher.classify(spec(fmt='voice-led-pictures'))[0]['source'], 'voiceover')
        self.assertEqual(matcher.classify(spec(take=None))[0]['source'], 'no_face')

    def test_a_piece_with_no_series_names_its_story_type_or_is_refused(self):
        key, problems = matcher.classify(spec(series=None))
        self.assertIsNone(key['content'])
        self.assertIn('style.content', problems[0])
        self.assertEqual(matcher.classify(spec(series=None, content='explainer'))[1], [])
        self.assertIn('not a story type', matcher.classify(spec(series=None, content='vlog'))[1][0])


class FitsTest(unittest.TestCase):
    def test_every_recipe_says_what_it_fits_in_the_key_s_own_words(self):
        types = matcher.types()
        for rid, r in matcher.recipes().items():
            with self.subTest(recipe=rid):
                fits = r['fits']
                self.assertTrue(set(fits['cuts']) <= set(types['cuts']))
                self.assertTrue(set(fits['sources']) <= set(types['sources']))
                self.assertTrue(set(fits['framing']) <= set(types['framing']['values']))
                self.assertTrue(set(fits['ground']) <= set(types['ground']['values']))
                self.assertTrue(fits['content'] == ['*'] or set(fits['content']) <= set(matcher.story_types()))

    def test_the_fallback_fits_every_take_and_carries_his_approval(self):
        fallback = matcher.recipes()[matcher.FALLBACK]
        self.assertTrue(fallback['fallback'])
        self.assertEqual(set(fallback['fits']['framing']), {'wide', 'close', 'walk'})
        self.assertEqual((fallback['rated']['approved'], fallback['rated']['by']), (True, 'Krish'))   # 1 Dec 2026
        self.assertIsNone(fallback['motion'])


class BankTest(unittest.TestCase):
    def test_the_board_s_recipe_bank_is_current(self):
        on_disk = json.loads(matcher.BANK.read_text(encoding='utf-8'))
        self.assertEqual(on_disk, matcher.bank_index(), 'run: python scripts/ve.py match --bank')
        self.assertIn(matcher.FALLBACK, {r['id'] for r in on_disk['recipes'] if r['rated']})


class MatchTest(unittest.TestCase):
    def test_it_is_deterministic_and_ranks_rating_then_least_recently_used(self):
        bank = {'a': recipe('a'), 'b': recipe('b'), 'c': recipe('c', rated={'score': 9, 'by': 'Krish', 'on': '2026-11-20', 'words': 'x'})}
        used = {'a': '2026-11-28', 'b': '2026-11-10'}
        first = matcher.match(spec(), WIDE, used=used, bank=bank)
        self.assertEqual(first, matcher.match(spec(), WIDE, used=used, bank=bank))
        self.assertEqual([c['recipe'] for c in first['ranked']], ['b', 'a', 'c'])   # rated 10 first, the older one first
        self.assertEqual(first['pick'], 'b')

    def test_a_close_take_never_gets_a_wide_only_recipe_and_a_walk_gets_the_fallback(self):
        bank = {'band': recipe('band', framing=('wide',)), 'stage': recipe('stage', framing=('wide', 'close')),
                matcher.FALLBACK: matcher.recipes()[matcher.FALLBACK]}
        close = matcher.match(spec(), {'take-1': {'framing': 'close', 'ground': None}}, used={}, bank=bank)
        self.assertEqual(close['pick'], 'stage')
        self.assertIn('does not frame a close take', close['refused'][0]['why'][0])
        walk = matcher.match(spec(), {'take-1': {'framing': 'walk', 'ground': None}}, used={}, bank=bank)
        self.assertEqual((walk['pick'], walk['fallback']), (matcher.FALLBACK, True))

    def test_it_never_picks_a_recipe_he_has_not_rated_or_one_that_breaks_the_harmony_rules(self):
        heavy = ({'obj': 'scene', 'device': 'scene_plate'},)
        bank = {'loud': recipe('loud', theme='beast'), 'quiet': recipe('quiet'), 'unrated': recipe('unrated', rated=None)}
        result = matcher.match(spec(objects=heavy), WIDE, used={}, bank=bank)
        self.assertEqual(result['pick'], 'quiet')
        why = {r['recipe']: ' '.join(r['why']) for r in result['refused']}
        self.assertIn('sheperds pie', why['loud'])
        self.assertIn('not rated', why['unrated'])

    def test_a_video_without_his_face_is_never_given_the_fallback_that_needs_his_take(self):
        bank = {matcher.FALLBACK: matcher.recipes()[matcher.FALLBACK]}
        result = matcher.match(spec(take=None), {}, used={}, bank=bank)
        self.assertIsNone(result['pick'])
        self.assertIn('needs his take', result['reason'])

    def test_a_missing_story_type_is_named_and_nothing_is_picked(self):
        result = matcher.match(spec(series=None), WIDE, used={}, bank={'a': recipe('a')})
        self.assertIsNone(result['pick'])
        self.assertIn('style.content', result['reason'])


class BoardPickTest(unittest.TestCase):
    def test_his_board_pick_is_read_through_the_making_route_and_never_guessed(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(matcher.board_pick(Path(tmp))[0])
            self.assertIn('NOT CHECKED', matcher.board_pick(Path(tmp))[1])
            (Path(tmp) / 'post.json').write_text(json.dumps({'piece_id': '8287846b-6618-4a19-9fb8-23ad4eca2718'}), encoding='utf-8')
            asked = []
            def call(method, path, body):
                asked.append(path)
                return 200, json.dumps({'ok': True, 'style': {'recipe': 'just-him-clean'}})
            self.assertEqual(matcher.board_pick(Path(tmp), call), ('just-him-clean', 'the board'))
            self.assertEqual(asked, ['/api/content-ideas/8287846b-6618-4a19-9fb8-23ad4eca2718/making'])
            self.assertEqual(matcher.board_pick(Path(tmp), lambda *a: (200, json.dumps({'ok': True})))[0], None)
            self.assertIn('NOT CHECKED', matcher.board_pick(Path(tmp), lambda *a: (503, ''))[1])


class ProbeTest(unittest.TestCase):
    def test_a_walk_and_talk_take_is_told_from_a_seated_close_up_by_how_his_face_moves(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            seated = [{'t': i / 5, 'box': [0.3, 0.25 + 0.01 * (i % 2), 0.4, 0.28]} for i in range(50)]
            walking = [{'t': i / 5, 'box': [0.3, 0.15 + 0.12 * (i % 2), 0.4, 0.28]} for i in range(50)]
            wide = [{'t': i / 5, 'box': [0.4, 0.4, 0.15, 0.11]} for i in range(50)]
            shaky = [{'t': i / 5, 'box': [0.4 + 0.05 * (i % 2), 0.4, 0.15, 0.11]} for i in range(50)]
            for name, boxes in (('seated', seated), ('walking', walking), ('wide', wide), ('shaky', shaky)):
                (Path(tmp) / f'faces.{name}.json').write_text(json.dumps({'boxes': boxes}), encoding='utf-8')
            self.assertEqual(matcher.takeprobe(Path(tmp), 'seated')['framing'], 'close')
            self.assertEqual(matcher.takeprobe(Path(tmp), 'walking')['framing'], 'walk')
            self.assertEqual(matcher.takeprobe(Path(tmp), 'wide')['framing'], 'wide')
            self.assertEqual(matcher.takeprobe(Path(tmp), 'none')['framing'], 'wide')
            shaky = matcher.takeprobe(Path(tmp), 'shaky')   # a wide take that jumps 0.05 a sample shakes like a walk
            self.assertEqual((shaky['framing'], shaky['face_jump']), ('walk', 0.05))


if __name__ == '__main__':
    unittest.main()
