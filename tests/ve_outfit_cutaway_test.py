"""Captions in Outfit, coloured by the ground, one family a frame, and the cutaway shot (Ruling, Krish, 2026-12-01: captions
in Outfit; the Skool x Jack Roberts reference he liked on 1 Dec 2026).

The colour a caption is read in is chosen from the pixels behind it; one_typeface refuses a theme designed on more than one
family; the cutaway is 1 to 3 s on its phrase's own words, never the first beat, its words left out of the captions and no
page running across it; the shot grammar lets it in and out of the staging and leaves it out of the face runs; a lab look
puts back exactly one device, on verbs its device draws.
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

from velib import caption_tone, compile as ve_compile, grammar, lab  # noqa: E402
from ve_shot_grammar_test import beat, enter, spec, words  # noqa: E402

FPS = ve_compile.FPS


class ToneTest(unittest.TestCase):
    def test_ink_on_his_pale_wall_and_cream_on_a_dark_or_mid_ground(self):
        pale = caption_tone.luminance(np.full((10, 10, 3), 205))
        dark = caption_tone.luminance(np.full((10, 10, 3), 40))
        grey = caption_tone.luminance(np.full((10, 10, 3), 100))   # his grey sweater, measured about L 0.13
        self.assertEqual(caption_tone.choose(pale)[0], 'ink')
        self.assertEqual(caption_tone.choose(dark)[0], 'cream')
        self.assertEqual(caption_tone.choose(grey)[0], 'cream')

    def test_the_wcag_ratio_of_the_two_brand_colours(self):
        self.assertAlmostEqual(caption_tone.contrast(caption_tone.L_CREAM, caption_tone.L_INK), 16.18, delta=0.05)

    def test_apply_writes_a_tone_on_each_page_from_the_pixels_behind_it(self):
        props = {'aspect': '9:16', 'captionTheme': 'outfit-quiet', 'captionPlacement': 'chin',
                 'segments': [{'src': 'take.mp4', 'fromFrame': 0, 'trimBeforeFrames': 0, 'durationFrames': 60}],
                 'beats': [{'id': 'b', 'fromFrame': 0, 'toFrame': 60, 'layout': 'P1'}],
                 'captions': [{'fromFrame': 0, 'toFrame': 30, 'words': [{'text': 'pale', 'atFrame': 0}], 'swipeIndex': None},
                              {'fromFrame': 30, 'toFrame': 60, 'words': [{'text': 'dark', 'atFrame': 30}], 'swipeIndex': None}]}

        def reader(_src, frames, w, h, cfg):
            k = cfg['read_scale']
            return {f: np.full((int(h * k), int(w * k), 3), 215 if f < 30 else 30, dtype=np.uint8) for f in frames}
        original = caption_tone.probe_size
        caption_tone.probe_size = lambda _src: (1080, 1920)
        try:
            report = caption_tone.apply(props, reader=reader)
        finally:
            caption_tone.probe_size = original
        self.assertEqual([p['tone'] for p in props['captions']], ['ink', 'cream'])
        self.assertEqual(len(report), 2)

    def test_themes_that_do_not_set_colour_by_ground_are_untouched(self):
        props = {'aspect': '9:16', 'captionTheme': 'mint-word', 'segments': [{'src': 'x'}], 'captions': [{'fromFrame': 0}]}
        self.assertEqual(caption_tone.apply(props, reader=lambda *a: {}), [])
        self.assertNotIn('tone', props['captions'][0])


class OneTypefaceTest(unittest.TestCase):
    def test_one_family_themes_pass_and_a_mixed_one_is_refused(self):
        self.assertTrue(ve_compile.one_typeface('outfit-quiet'))
        self.assertTrue(ve_compile.one_typeface('depth-split'))
        with self.assertRaisesRegex(ValueError, 'depth-chip is designed on anton, fraunces, archivo'):
            ve_compile.one_typeface('depth-chip')

    def test_every_caption_theme_declares_its_families(self):
        for theme in lab.caption_themes():
            self.assertTrue(ve_compile.caption_families(theme), theme)


def rows(n: int, step: int = 6) -> list[dict]:
    return [{'w': i, 'text': f'w{i}', 'atFrame': i * step, 'end_s': (i * step + step) / FPS} for i in range(n)]


class CutawayCompileTest(unittest.TestCase):
    def cut_beat(self, frm=4, to=6, keys=(5, 6)):
        return {'id': 'away', 'span': {'from_w': frm, 'to_w': to}, 'shot': 'cutaway', 'cutaway': {'key_w': list(keys)}}

    def test_the_lock_up_is_its_own_words_on_their_frames(self):
        out = ve_compile.cutaway_props(self.cut_beat(), 1, rows(12), 24, 24 + 2 * FPS)
        self.assertEqual([w['text'] for w in out['words']], ['w4', 'w5', 'w6'])
        self.assertEqual([w['key'] for w in out['words']], [False, True, True])
        self.assertEqual(out['words'][0]['atFrame'], 24)

    def test_it_holds_two_to_three_and_a_half_seconds_eases_in_and_out_and_never_opens_the_cut(self):
        # Krish, 1 Dec 2026: "only issue is these frames not lasting long enough, and not transitioning nicely at all".
        with self.assertRaisesRegex(ValueError, 'never opens the cut'):
            ve_compile.cutaway_props(self.cut_beat(), 0, rows(12), 0, 60)
        with self.assertRaisesRegex(ValueError, 'holds 2 to 3.5 s'):
            ve_compile.cutaway_props(self.cut_beat(), 1, rows(12), 24, 24 + FPS + FPS // 2)
        with self.assertRaisesRegex(ValueError, 'holds 2 to 3.5 s'):
            ve_compile.cutaway_props(self.cut_beat(), 1, rows(12), 24, 24 + 4 * FPS)
        out = ve_compile.cutaway_props(self.cut_beat(), 1, rows(12), 24, 24 + 3 * FPS)
        self.assertEqual((out['inFrames'], out['outFrames']), (8, 10))

    def test_its_key_words_are_its_own(self):
        with self.assertRaisesRegex(ValueError, 'key_w names words of the beat'):
            ve_compile.cutaway_props(self.cut_beat(keys=(9,)), 1, rows(12), 24, 24 + 2 * FPS)

    def test_no_caption_page_runs_across_a_cutaway(self):
        spoken = [r for r in rows(12) if not 24 <= r['atFrame'] < 60]
        parts = ve_compile._split_at(spoken, [(24, 60)])
        self.assertEqual([[r['w'] for r in p] for p in parts], [[0, 1, 2, 3], [10, 11]])

    def test_quiet_pages_are_short_and_end_on_their_emphasis(self):
        said = [{'w': i, 'text': t, 'atFrame': i * 8} for i, t in enumerate(['that', 'you', "haven't", 'read', 'because', 'your', "name's"])]
        groups = ve_compile._caption_groups(said, '9:16', {3}, False, *(
            ve_compile.CAPTION_MAX_WORDS['outfit-quiet'], ve_compile.CAPTION_LONG_PAGE['outfit-quiet']))
        self.assertEqual([[r['text'] for r in g] for g in groups][0], ['that', 'you', "haven't", 'read'])
        self.assertTrue(all(2 <= len(g) <= 4 for g in groups))


class CutawayGrammarTest(unittest.TestCase):
    def cut(self, uses=('stat',), keys=(None,), seconds=1.6):
        n, a = words(6), words(seconds)
        key = [n] if keys == (None,) else list(keys)
        return spec([beat('hook', 0, n - 1, 'band', role='hook'),
                     beat('away', n, n + a - 1, 'cutaway', list(uses), [enter(uses[0], n)] if uses else [], cutaway={'key_w': key},
                          plate={'source': 'none'}),
                     beat('back', n + a, 2 * n + a - 1, 'band', role='payoff')])

    def test_a_staging_may_hand_to_a_cutaway_and_back(self):
        s = self.cut()
        self.assertEqual(grammar.staging_lints(s, 'short', 'band'), [])

    def test_one_device_and_its_own_key_words(self):
        s = self.cut(uses=('stat', 'bars'))
        self.assertTrue(any('ONE device' in line for line in grammar.staging_lints(s, 'short', 'band')))
        s = self.cut(keys=(0,))
        self.assertTrue(any('outside the beat' in line for line in grammar.staging_lints(s, 'short', 'band')))

    def test_it_is_left_out_of_the_face_runs_and_switches_but_not_out_of_his_face_share(self):
        s = self.cut()
        seconds = grammar.beat_seconds(s['cuts']['short'])
        found = grammar.face_run_lints(s, 'short', 'band', seconds)
        self.assertFalse(any('run with or without his face' in line or 'face switches' in line for line in found), found)
        long_cut = self.cut(seconds=4.0)
        found = grammar.face_run_lints(long_cut, 'short', 'band', grammar.beat_seconds(long_cut['cuts']['short']))
        self.assertTrue(any('a cutaway holds' in line for line in found), found)


class LabMotionTest(unittest.TestCase):
    def item(self, **block):
        base = {'id': 'm', 'cut': 'short', 'kind': 'spec', 'override': {},
                'motion': {'beat': 'proof', 'objects': [{'obj': 'c', 'device': 'checklist', 'meaning': 'his three habits',
                                                         'params': {}}],
                           'events': [{'at_w': 22, 'obj': 'c', 'verb': 'fill', 'to_state': 'h2'}]}}
        base['motion'].update(block)
        return base

    def test_one_device_on_verbs_it_draws(self):
        self.assertEqual(lab.motion_problems(self.item()), [])
        two = self.item(objects=[{'obj': 'c', 'device': 'checklist'}, {'obj': 'd', 'device': 'kinetic_stat'}])
        self.assertTrue(any('exactly one device' in p for p in lab.motion_problems(two)))
        bad = self.item(events=[{'at_w': 22, 'obj': 'c', 'verb': 'type', 'to_state': '0'}])
        self.assertTrue(any("does not draw verb 'type'" in p for p in lab.motion_problems(bad)))

    def test_a_cutaway_look_splits_its_beat_into_face_cutaway_face(self):
        trial = {'objects': [], 'cuts': {'short': {'beats': [
            {'id': 'proof', 'role': 'payoff', 'span': {'from_w': 22, 'to_w': 36}, 'layout': 'P1', 'plate': {'source': 'take'},
             'point': 'habit two', 'viewer_task': 'understand_mechanism'}]}}}
        beats = trial['cuts']['short']['beats']
        lab.apply_cutaway(trial, beats, {'beat': 'proof', 'from_w': 24, 'to_w': 26, 'key_w': [25, 26],
                                         'objects': [{'obj': 'fwd', 'device': 'typing_bubble', 'meaning': 'the forward', 'params': {}}],
                                         'events': [{'at_w': 24, 'obj': 'fwd', 'verb': 'enter', 'to_state': 'visible'}]}, 'look')
        self.assertEqual([(b['id'], b['span']['from_w'], b['span']['to_w'], b.get('shot')) for b in beats],
                         [('proof', 22, 23, None), ('proof-away', 24, 26, 'cutaway'), ('proof-back', 27, 36, None)])
        self.assertEqual(trial['objects'][0]['persist'], {'from_beat': 'proof-away', 'to_beat': 'proof-away'})

    def test_the_lab_config_holds(self):
        self.assertEqual(lab.check_looks(), [])


if __name__ == '__main__':
    unittest.main()
