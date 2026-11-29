"""Depth captions and the canvas staging (29 Nov 2026): the behind line may cross his head only above his eye line, over a
solid head that hides little of it, on a matted cut; every other role keeps the face rule exactly; non-depth themes are
unchanged (F28, card-drawn-over-his-face).
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from velib import compile as ve_compile, depth, depth_captions, grammar, keepout, plainframes, qc_faces  # noqa: E402
from velib import matte as matte_mod  # noqa: E402
from velib.lint import schema  # noqa: E402

TAKE = {'width': 1080, 'height': 1920}
# The face track's box on the take: lifted 1.1 from the bottom centre and grown 10%, it is (342, 621, 370, 380) in the
# frame, so his eye line is y 773 and his chin edge y 1001.
TRACK = {'take-1': [{'t': 0.5, 'box': [0.36, 0.40, 0.26, 0.15]}]}
EYE = 621 + 0.40 * 380


def record(solid: float | None = 0.99, frames: int = 60) -> dict:
    """A matte record: his head 280 px wide from take row 640 to 888, his body below it, head_solid on every frame."""
    step = 8
    rows = []
    for i in range(1920 // step):
        y = i * step
        rows.append([400, 680] if 640 <= y < 888 else [200, 880] if y >= 888 else None)
    out = {'width': 1080, 'height': 1920, 'profile_step': step, 'profile': [rows] * frames}
    if solid is not None:
        out['head_solid'] = [solid] * frames
    return out


def spec() -> dict:
    return {'cuts': {'short': {'aspect': '9:16', 'take': 'take-1', 'beats': [
        {'id': 'b1', 'shot': 'anchor', 'uses': [], 'plate': {'source': 'take'}, 'layout': 'P1'}]}}, 'objects': []}


def box(left, top, width, height) -> dict:
    return {'left': left, 'top': top, 'width': width, 'height': height}


def props(roles: dict | None, theme: str = 'depth-split', matte: bool = True) -> dict:
    page = {'fromFrame': 0, 'toFrame': 60, 'words': [{'text': w, 'atFrame': i * 10} for i, w in enumerate(['FIX', 'YOUR', 'VERTICAL'])],
            'swipeIndex': None}
    if roles is not None:
        page['depth'] = roles
    return {'aspect': '9:16', 'layout': {'mode': 'anchor', 'grammar': True}, 'captionTheme': theme,
            **({'matte': {'src': 'x', 'sha256': 'a', 'takeSha256': 'b'}} if matte else {}),
            'segments': [{'src': 'take.mov', 'fromFrame': 0, 'durationFrames': 60}],
            'beats': [{'id': 'b1', 'fromFrame': 0, 'toFrame': 60, 'layout': 'P1', 'plate': {'source': 'take'}, 'shot': 'anchor'}],
            'captions': [page]}


def check(p: dict, rec: dict | None = None) -> list[str]:
    found, _report = keepout.apply(p, spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE, record=rec)
    return found


class KeepOutTest(unittest.TestCase):
    def test_the_face_box_is_where_the_test_says(self):
        keeps = keepout.beat_keeps(props(None), spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE)
        self.assertEqual(keeps['b1'], (342, 621, 370, 380))

    def test_a_front_word_on_his_face_fails(self):
        p = props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}, 'front': {'words': [2], 'box': box(300, 700, 480, 150)}})
        found = check(p, record())
        self.assertEqual(len(found), 1)
        self.assertIn('the front words', found[0])

    def test_a_behind_line_at_mouth_height_fails(self):
        found = check(props({'behind': {'words': [0, 1], 'box': box(90, 820, 900, 200)}}), record())
        self.assertEqual(len(found), 1)
        self.assertIn('below his eye line', found[0])

    def test_a_behind_line_at_cap_height_over_a_solid_head_passes(self):
        p = props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}, 'front': {'words': [2], 'box': box(200, 1040, 680, 150)}})
        self.assertLessEqual(560 + 200, EYE)
        self.assertEqual(check(p, record()), [])
        self.assertEqual(p['beats'][0]['faceKeepOut'], {'left': 342, 'top': 621, 'width': 370, 'height': 380})

    def test_a_behind_line_over_a_head_with_holes_fails(self):
        found = check(props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}}), record(solid=0.9))
        self.assertEqual(len(found), 1)
        self.assertIn('0.90 solid', found[0])

    def test_an_old_matte_record_with_no_head_solid_is_refused(self):
        found = check(props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}}), record(solid=None))
        self.assertIn('no head_solid', found[0])

    def test_a_behind_line_needs_the_matte(self):
        found = check(props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}}, matte=False), record())
        self.assertIn('subject matte', found[0])
        found = check(props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}}), None)
        self.assertIn('subject matte', found[0])

    def test_a_short_behind_word_his_head_mostly_hides_fails(self):
        found = check(props({'behind': {'words': [0], 'box': box(380, 560, 320, 200)}}), record())
        self.assertIn('hides', found[0])

    def test_non_depth_themes_are_unchanged(self):
        for theme, placement in (('mint-word', None), ('mint-word', 'upper'), ('house-v5', None), ('house-v5', 'chin')):
            p = props(None, theme=theme)
            if placement:
                p['captionPlacement'] = placement
            band = tuple(keepout.caption_box(p, p['captions'][0], p['beats'][0]))
            self.assertEqual(keepout.caption_boxes(p, p['captions'][0], p['beats'][0]), [('caption', band)])
            want = ([f'face.keep_out beat b1: the caption "FIX YOUR VERTICAL" at {band} meets his face (342, 621, 370, 380)']
                    if keepout.overlap(band, (342, 621, 370, 380)) else [])
            self.assertEqual(check(p, record()), want)
        # a depth page with no roles falls back to the theme's band under the front rule
        p = props(None)
        self.assertEqual(keepout.caption_boxes(p, p['captions'][0], p['beats'][0])[0][0], 'caption')


class AfterRenderTest(unittest.TestCase):
    FACE = (374, 653, 309, 317)   # the detected face, ungrown

    def run_check(self, roles, matte=True):
        p = props(roles, matte=matte)
        return qc_faces.off_face('x.mp4', p['captions'], aspect='9:16', detector=lambda rgb: [self.FACE],
                                 grab=lambda frame: None, props=p)

    def test_off_face_lets_only_the_behind_line_cross_above_his_eyes(self):
        self.assertTrue(self.run_check({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}})['pass'])
        self.assertFalse(self.run_check({'behind': {'words': [0, 1], 'box': box(90, 820, 900, 200)}})['pass'])
        self.assertFalse(self.run_check({'front': {'words': [0, 1], 'box': box(90, 560, 900, 200)}})['pass'])
        self.assertFalse(self.run_check({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}}, matte=False)['pass'])


class PlainFramesTest(unittest.TestCase):
    def test_the_ink_line_on_his_wall_is_not_read_as_a_caption_over_bright_content(self):
        roles = {'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}, 'front': {'words': [2], 'box': box(200, 1040, 680, 150)}}
        p = props(roles)
        self.assertEqual(plainframes.depth_role_boxes(p, p['captions'][0]), [(200, 1040, 680, 150)])
        p['layout']['mode'] = 'canvas'
        self.assertEqual(plainframes.depth_role_boxes(p, p['captions'][0]), [(90, 560, 900, 200), (200, 1040, 680, 150)])
        self.assertIsNone(plainframes.depth_role_boxes(props(None, theme='mint-word'), props(None)['captions'][0]))


class RolesTest(unittest.TestCase):
    def test_each_theme_splits_the_page(self):
        words = ['THE', 'OUTCOME', 'THAT', 'THEY', 'fear', 'MOST']
        self.assertEqual(depth_captions.split('depth-split', ['FIX', 'YOUR', 'VERTICAL']), {'behind': [0, 1], 'front': [2]})
        self.assertEqual(depth_captions.split('depth-dek', ['VERTICAL', 'framing']), {'behind': [0], 'hero': [1]})
        self.assertEqual(depth_captions.split('depth-chip', words, 4), {'kicker': [0, 1, 2, 3], 'hero': [4], 'tag': [5]})
        self.assertEqual(depth_captions.split('depth-chip', words)['hero'], [1], 'the longest word when none is emphasised')
        self.assertEqual(depth_captions.split('depth-split', ['ONE']), {'behind': [0]})

    def test_widths_come_from_the_house_metrics(self):
        anton = depth_captions.metrics()['anton']
        self.assertEqual(anton['F'], 399)
        self.assertAlmostEqual(depth_captions.text_width('anton', 'fix', 100), (399 + 227 + 484) / 10)
        self.assertEqual(grammar.anton_advance()['F'], anton['F'])

    def test_compile_places_roles_the_keep_out_passes(self):
        rec = record()
        for theme in ('depth-split', 'depth-dek', 'depth-chip'):
            with self.subTest(theme=theme):
                p = props(None, theme=theme)
                keeps = keepout.beat_keeps(p, spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE)
                self.assertEqual(depth_captions.apply(p, rec, keeps, TAKE), [])
                roles = p['captions'][0]['depth']
                self.assertEqual(sorted(i for r in roles.values() for i in r['words']), [0, 1, 2])
                for role in roles.values():
                    b = role['box']
                    self.assertTrue(0 <= b['left'] and b['left'] + b['width'] <= 1080, role)
                self.assertEqual(check(p, rec), [])
        p = props(None)
        keeps = keepout.beat_keeps(p, spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE)
        depth_captions.apply(p, rec, keeps, TAKE)
        behind, front = p['captions'][0]['depth']['behind']['box'], p['captions'][0]['depth']['front']['box']
        self.assertLessEqual(behind['top'] + behind['height'], EYE)
        self.assertGreaterEqual(front['top'], 621 + 380)

    def test_a_page_with_no_head_is_named(self):
        rec = record()
        rec['profile'] = [[None] * len(rec['profile'][0])] * 60
        found = depth_captions.apply(props(None), rec, {}, TAKE)
        self.assertIn('finds no head', found[0])


class CanvasTest(unittest.TestCase):
    def test_canvas_geometry_is_the_shared_numbers(self):
        self.assertEqual(keepout.STAGED[('canvas', '9:16')][:2], ((76, 269, 929, 1651), (60, 290, 960, 260)))
        self.assertEqual(keepout.STAGED[('canvas', '16:9')][:2], ((656, 0, 608, 1080), (96, 140, 520, 800)))
        self.assertEqual(keepout.CANVAS_PROPS, [(1304, 140, 520, 800)])
        self.assertEqual(keepout.geometry('canvas', '16:9', {}), keepout.CANVAS_WIDE)
        self.assertEqual(keepout.geometry('canvas', '16:9', {'tallTake': True})[0], (656, 0, 608, 1080))
        self.assertEqual(depth.take_box('canvas', '16:9', {}), (0, 0, 1920, 1080))
        self.assertEqual(keepout.region('canvas', '9:16', {}, True), (60, 290, 960, 260))

    def test_canvas_layout_writes_the_ground_and_tall_take(self):
        s = {'style': {'layout': {'mode': 'canvas', 'ground': {'kind': 'type-wall', 'word': 'vertical'}, 'reason': 'x'}},
             'cuts': {'long': {'aspect': '16:9'}, 'short': {'aspect': '9:16'}}}
        self.assertEqual(ve_compile.canvas_layout(s, 'long', 'canvas', {'width': 1080, 'height': 1920}),
                         {'ground': {'kind': 'type-wall', 'word': 'VERTICAL'}, 'tallTake': True})
        self.assertEqual(ve_compile.canvas_layout(s, 'short', 'canvas', TAKE), {'ground': {'kind': 'type-wall', 'word': 'VERTICAL'}})
        s['style']['layout']['ground']['word'] = 'far too long a word'
        with self.assertRaises(ValueError):
            ve_compile.canvas_layout(s, 'short', 'canvas', TAKE)
        s['style']['layout'] = {'mode': 'band', 'ground': {'kind': 'echo-grid'}, 'reason': 'x'}
        with self.assertRaises(ValueError):
            ve_compile.canvas_layout(s, 'short', 'band', TAKE)
        self.assertEqual(ve_compile.canvas_layout({'style': {}, 'cuts': s['cuts']}, 'short', 'canvas', TAKE),
                         {'ground': {'kind': 'type-wall'}})

    def test_no_impact_push_on_canvas_or_depth_captions(self):
        self.assertTrue(ve_compile.impact_banned({'layout': {'mode': 'canvas'}}))
        self.assertTrue(ve_compile.impact_banned({'layout': {'mode': 'anchor'}, 'captionTheme': 'depth-chip'}))
        self.assertFalse(ve_compile.impact_banned({'layout': {'mode': 'anchor'}, 'captionTheme': 'mint-word'}))


class CompileRefusalTest(unittest.TestCase):
    FIXTURE = ROOT / 'fixtures/ve/why-ladder-v5'

    def setUp(self):
        self.spec, errors = schema(self.FIXTURE / 'spec.json')
        if errors:
            raise AssertionError(errors)
        self.spec = copy.deepcopy(self.spec)
        self.spec['brand'].pop('caption_theme', None)
        self.cut = next(iter(self.spec['cuts']))
        script = ' '.join(b['point'] for b in self.spec['cuts'][self.cut]['beats']).split()
        self.words = [dict(w=i, text=w, onset_s=i * .36, end_s=(i + 1) * .36) for i, w in enumerate(script)]

    def compile(self):
        return ve_compile.compile_cut(self.spec, self.cut, self.words, self.FIXTURE, matte=None)

    def test_canvas_without_a_matte_is_refused(self):
        self.spec.setdefault('style', {})['layout'] = {'mode': 'canvas', 'reason': 'x'}
        with self.assertRaisesRegex(ValueError, 'canvas cuts him out .* subject matte'):
            self.compile()

    def matted(self, props, *args):
        props['matte'] = {'src': 'subject.mov', 'sha256': 'a' * 64, 'takeSha256': 'b' * 64}
        return []

    def test_canvas_without_a_face_track_is_refused(self):
        self.spec.setdefault('style', {})['layout'] = {'mode': 'canvas', 'reason': 'x'}
        with patch.object(depth, 'apply', side_effect=self.matted), \
                self.assertRaisesRegex(ValueError, 'canvas needs the face track'):
            self.compile()

    def test_an_echo_grid_without_tiles_is_refused(self):
        self.spec.setdefault('style', {})['layout'] = {'mode': 'canvas', 'ground': {'kind': 'echo-grid'}, 'reason': 'x'}
        with patch.object(depth, 'apply', side_effect=self.matted), \
                self.assertRaisesRegex(ValueError, 'echo-grid needs the echo tiles'):
            ve_compile.compile_cut(self.spec, self.cut, self.words, self.FIXTURE, matte=None,
                                   faces={self.spec['cuts'][self.cut].get('take', 'take-1'): {'frames': []}})

    def test_auto_reads_the_engine_the_matte_note_names(self):
        seen = []
        with patch.object(matte_mod, 'cached', side_effect=lambda src, **kw: seen.append((src, kw.get('engine')))):
            ve_compile.auto_matte({'segments': [{'src': 'take.mp4'}]}, 'rvm')
            ve_compile.auto_matte({'segments': [{'src': 'take.mp4'}]}, None)
            self.assertIsNone(ve_compile.auto_matte({'segments': [{'src': 'a'}, {'src': 'b'}]}, 'rvm'))
        self.assertEqual(seen, [('take.mp4', 'rvm'), ('take.mp4', None)])

    def test_a_depth_theme_off_anchor_and_canvas_is_refused(self):
        self.spec.setdefault('style', {})['captions'] = {'theme': 'depth-split'}
        with self.assertRaisesRegex(ValueError, 'depth-split sets type behind his head'):
            self.compile()

    def test_a_depth_theme_on_anchor_without_a_matte_is_refused(self):
        self.spec.setdefault('style', {})['captions'] = {'theme': 'depth-dek'}
        self.spec['style']['layout'] = {'mode': 'anchor', 'reason': 'x'}
        if self.spec['cuts'][self.cut]['aspect'] != '9:16':
            self.skipTest('anchor is 9:16 only')
        with self.assertRaisesRegex(ValueError, 'depth-dek sets a line behind his head through the subject matte'):
            self.compile()


class LintTest(unittest.TestCase):
    def base(self, mode, theme=None):
        s = {'style': {'layout': {'mode': mode, 'reason': 'x'}}, 'brand': {'series': 'mind.the.gap', 'captions': 'house'},
             'objects': [], 'assets': [],
             'cuts': {'short': {'aspect': '9:16', 'take': 'take-1', 'beats': [
                 {'id': 'a', 'role': 'anchor', 'span': {'from_w': 0, 'to_w': 30}, 'layout': 'P1', 'uses': [], 'events': [],
                  'plate': {'source': 'take'}, 'point': 'the point', 'shot': grammar.body_shot(mode) or mode}]}}}
        if theme:
            s['style']['captions'] = {'theme': theme}
        return s

    def test_canvas_is_a_body_staging_that_needs_the_matte(self):
        self.assertEqual(grammar.body_shot('canvas'), 'canvas')
        self.assertIn('canvas', grammar.STAGED_SHOTS)
        self.assertEqual(grammar.staging_lints(self.base('canvas'), 'short', 'canvas'), [])
        found = grammar.depth_lints(self.base('canvas'), 'short', 'canvas', [10.0], None)
        self.assertTrue(any('canvas cuts him out' in f for f in found))

    def test_a_depth_theme_is_anchor_and_canvas_only_and_needs_the_matte(self):
        self.assertTrue(any('only anchor and canvas' in f for f in grammar.depth_caption_lints(self.base('band', 'depth-split'), 'short', 'band', True)))
        self.assertTrue(any('no subject matte' in f for f in grammar.depth_caption_lints(self.base('anchor', 'depth-chip'), 'short', 'anchor', False)))
        self.assertEqual(grammar.depth_caption_lints(self.base('anchor', 'depth-chip'), 'short', 'anchor', True), [])
        self.assertEqual(grammar.depth_caption_lints(self.base('band', 'mint-word'), 'short', 'band', False), [])


if __name__ == '__main__':
    unittest.main()
