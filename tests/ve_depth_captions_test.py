"""Depth captions and the canvas staging (29 Nov 2026): the behind line may cross his head only above his eye line, over a
solid head that hides little of it, on a matted cut; every other role keeps the face rule exactly; non-depth themes are
unchanged (F28, card-drawn-over-his-face).
"""
from __future__ import annotations

import copy
import json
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


_SETTINGS = depth_captions.settings


def line_rule_only():
    """The line-level rules alone (29 Nov 2026), with the per-word rule of 1 Dec off: these tests' head hides the middle
    word of "FIX YOUR VERTICAL", which the per-word rule refuses (PerWordTest below)."""
    cfg = _SETTINGS()
    cfg['max_word_occluded'] = None
    return patch.object(depth_captions, 'settings', lambda: cfg)


def check(p: dict, rec: dict | None = None) -> list[str]:
    found, _report = keepout.apply(p, spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE, record=rec)
    return found


class KeepOutTest(unittest.TestCase):
    def test_the_face_box_is_where_the_test_says(self):
        keeps = keepout.beat_keeps(props(None), spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE)
        self.assertEqual(keeps['b1'], (342, 621, 370, 380))

    @line_rule_only()
    def test_a_front_word_on_his_face_fails(self):
        p = props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}, 'front': {'words': [2], 'box': box(300, 700, 480, 150)}})
        found = check(p, record())
        self.assertEqual(len(found), 1)
        self.assertIn('the front words', found[0])

    def test_a_behind_line_at_mouth_height_fails(self):
        found = check(props({'behind': {'words': [0, 1], 'box': box(90, 820, 900, 200)}}), record())
        self.assertEqual(len(found), 1)
        self.assertIn('below his eye line', found[0])

    @line_rule_only()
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

    @line_rule_only()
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
        # One sentence, one lock-up (Krish, 1 Dec 2026: "I dont like it when different parts of a sentence are physically
        # so far apart from one another"): the two halves stacked max_line_gap_px apart, both above his face, never one at
        # his hair and the other on his chest as before.
        gap = depth_captions.settings()['max_line_gap_px']['9:16']
        self.assertAlmostEqual(front['top'] - (behind['top'] + behind['height']), gap, delta=1)
        self.assertLessEqual(front['top'] + front['height'], EYE)

    def test_a_page_with_no_head_is_named(self):
        rec = record()
        rec['profile'] = [[None] * len(rec['profile'][0])] * 60
        found = depth_captions.apply(props(None), rec, {}, TAKE)
        self.assertIn('finds no head', found[0])


# His 28 Nov take, a tight close-up: a few of the face track's own boxes (faces.canon-1128.json; shares of the take).
CLOSE_TRACK = {'canon-1128': [{'t': 14.6, 'box': [0.2456, 0.2221, 0.3622, 0.231]}, {'t': 15.0, 'box': [0.2908, 0.2441, 0.3972, 0.2786]},
                              {'t': 15.4, 'box': [0.2794, 0.2531, 0.4011, 0.2799]}, {'t': 16.2, 'box': [0.3012, 0.2502, 0.3954, 0.3083]}]}


def close_spec() -> dict:
    return {'cuts': {'short': {'aspect': '9:16', 'take': 'canon-1128', 'beats': [
        {'id': 'b1', 'shot': 'canvas', 'uses': [], 'plate': {'source': 'take'}, 'layout': 'P1'}]}}, 'objects': []}


def close_props(roles: dict | None, mode: str = 'canvas') -> dict:
    p = props(roles)
    p['layout'] = {'mode': mode, 'grammar': True, 'framing': 'close'}
    p['beats'] = [{'id': 'b1', 'fromFrame': 0, 'toFrame': 600, 'layout': 'P1', 'plate': {'source': 'take'}, 'shot': mode}]
    p['captions'][0]['toFrame'] = 60
    return p


class FramingTest(unittest.TestCase):
    def test_the_28_nov_close_up_is_framed_close_and_a_wider_take_wide(self):
        self.assertEqual(keepout.framing(CLOSE_TRACK), 'close')
        self.assertEqual(keepout.framing(CLOSE_TRACK['canon-1128']), 'close')
        wider = [{'t': 0.0, 'box': [0.4, 0.3, 0.2, 0.13]}, {'t': 0.2, 'box': [0.41, 0.3, 0.2, 0.14]}]
        self.assertEqual(keepout.framing(wider), 'wide')
        self.assertEqual(keepout.framing({}), 'wide')
        self.assertEqual(keepout.framing([{'t': 0, 'box': [100, 400, 300, 540]}], {'width': 1080, 'height': 1920}), 'close')
        self.assertEqual(depth_captions.settings()['framing']['close_face_share'], 0.2)

    def test_compile_measures_the_framing_and_the_spec_can_force_it(self):
        s = {'style': {'layout': {'mode': 'canvas', 'reason': 'x'}}, 'cuts': {'short': {'aspect': '9:16'}, 'long': {'aspect': '16:9'}}}
        self.assertEqual(ve_compile.cut_framing(s, 'short', 'canvas', CLOSE_TRACK), 'close')
        self.assertIsNone(ve_compile.cut_framing(s, 'short', 'band', CLOSE_TRACK), 'band and tray have no close framing')
        self.assertIsNone(ve_compile.cut_framing(s, 'long', 'canvas', CLOSE_TRACK), '16:9 keeps its boxes')
        self.assertIsNone(ve_compile.cut_framing(s, 'short', 'canvas', None))
        s['style']['layout']['framing'] = 'wide'
        self.assertEqual(ve_compile.cut_framing(s, 'short', 'canvas', CLOSE_TRACK), 'wide')
        s['style']['layout']['framing'] = 'tight'
        with self.assertRaisesRegex(ValueError, 'style.layout.framing tight'):
            ve_compile.cut_framing(s, 'short', 'canvas', CLOSE_TRACK)

    def test_close_geometry_is_kit_stagings_own_numbers(self):
        source = (ROOT / 'apps' / 'renderer' / 'src' / 'engine' / 'kit' / 'staging.ts').read_text(encoding='utf-8')
        for literal in ('take: { left: 230, top: 818, width: 620, height: 1102', '{ left: 60, top: 290, width: 960, height: 480 }',
                        '{ left: 480, top: 853, width: 600, height: 1067', 'const bottom = cutout ? 900 : take.top - GAP',
                        'top: 1290', 'export const CLOSE_ANCHOR_TOP = 0',
                        'const r = { left: 60, top: 280, width: 960, height: 0 }', 'top: CLOSE_ANCHOR_TOP'):
            self.assertIn(literal, source)
        self.assertEqual(keepout.CLOSE[('canvas', '9:16')][:2], ((230, 818, 620, 1102), (60, 290, 960, 480)))
        self.assertEqual(keepout.CLOSE[('stage', '9:16')][:2], ((480, 853, 600, 1067), (60, 280, 800, 853 - 24 - 280)))
        self.assertEqual(keepout.CLOSE_CUTOUT[('stage', '9:16')], (60, 280, 800, 900 - 280))
        # No band (Ruling, Krish, 2026-12-01: "remove the band"): his take from the top of the frame, no fade, no region.
        self.assertEqual(keepout.CLOSE[('anchor', '9:16')][:2], ((0, 0, 1080, 1920), (60, 280, 960, 0)))
        self.assertEqual(keepout.CLOSE_ANCHOR_TOP, 0)
        self.assertEqual(keepout.CLOSE_ANCHOR_FEATHER_TOP, 0)
        self.assertEqual(keepout.close_caption_placement('anchor'), 'chin')
        self.assertEqual(keepout.close_caption_placement('canvas'), 'upper')
        # Under the upper band the region is cut to nothing (clearOfCaptions), as the renderer cuts it.
        self.assertEqual(keepout.CLOSE_ANCHOR_UP[:2], ((0, 0, 1080, 1920), (60, 280, 960, 0)))
        close = {'framing': 'close'}
        self.assertEqual(keepout.geometry('anchor', '9:16', close, 'upper'), keepout.CLOSE_ANCHOR_UP)
        self.assertEqual(keepout.geometry('anchor', '9:16', close, 'lower'), keepout.CLOSE[('anchor', '9:16')])
        self.assertEqual(keepout.geometry('canvas', '16:9', {**close, 'tallTake': True})[0], (656, 0, 608, 1080))
        self.assertEqual(depth.take_box('canvas', '9:16', close), (230, 818, 620, 1102))

    def test_on_a_close_canvas_the_face_box_is_where_the_close_boxes_put_it(self):
        keeps = keepout.beat_keeps(close_props(None), close_spec(), 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)
        x, y, w, h = keeps['b1']
        region = keepout.region('canvas', '9:16', {'framing': 'close'}, True)
        self.assertFalse(keepout.overlap(region, keeps['b1']), 'the devices sit above his head')
        self.assertFalse(keepout.overlap(keepout.theme_bands()['9:16']['upper'], keeps['b1']))
        self.assertTrue(keepout.overlap(keepout.theme_bands()['9:16']['lower'], keeps['b1']), 'the lower band crosses his face')
        self.assertTrue(230 <= x and x + w <= 850 and 818 < y)

    @line_rule_only()
    def test_on_a_close_take_a_behind_line_at_cap_height_passes_and_a_front_word_on_his_face_fails(self):
        p = close_props(None)
        keep = keepout.beat_keeps(p, close_spec(), 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)['b1']
        eye = keep[1] + 0.40 * keep[3]
        rec = close_record()
        behind = box(90, int(eye) - 18 - 240, 900, 240)
        found, _ = keepout.apply(close_props({'behind': {'words': [0, 1], 'box': behind},
                                              'front': {'words': [2], 'box': box(260, keep[1] + keep[3] + 40, 560, 150)}}),
                                 close_spec(), 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE, record=rec)
        self.assertEqual(found, [])
        found, _ = keepout.apply(close_props({'behind': {'words': [0, 1], 'box': behind},
                                              'front': {'words': [2], 'box': box(300, keep[1] + 100, 480, 150)}}),
                                 close_spec(), 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE, record=rec)
        self.assertEqual(len(found), 1)
        self.assertIn('the front words', found[0])


# His 28 Nov take inside the lab window (take 173.4 s to 178.4 s, faces.canon-1128.json): the lowest face box and the
# highest one.
WINDOW_TRACK = {'canon-1128': [{'t': 175.4, 'box': [0.2518, 0.2231, 0.4076, 0.2869]},
                               {'t': 178.2, 'box': [0.2968, 0.1945, 0.3972, 0.2757]}]}


class CloseAnchorSafeZoneTest(unittest.TestCase):
    """29 Nov 2026, the close-up lab: the close anchor lowered his take 500 px (760 px under the upper band), so his mouth
    and chin sat at y 1450 to 1600, under Instagram's handle and caption (config/channel-safe-zones.json, from y 1320)."""

    def test_his_chin_clears_the_platforms_bottom_band(self):
        zones = json.loads((ROOT / 'config' / 'channel-safe-zones.json').read_text())['channels']['instagram_reels']['zones']
        band_top = next(z['box'][1] for z in zones if 'caption' in z['name'])
        self.assertEqual(band_top, keepout.BOTTOM_BAND_TOP)
        for placement in ('lower', 'upper'):
            take = keepout.geometry('anchor', '9:16', {'framing': 'close'}, placement)[0]
            for sample in WINDOW_TRACK['canon-1128']:
                x, y, w, h = keepout.to_frame(sample['box'], take, TAKE, keepout.FACE_LIFT, margin=0)
                self.assertLessEqual(y + h, band_top, (placement, sample['t'], y + h))

    def test_the_behind_line_keeps_room_above_his_eye_line(self):
        cfg = depth_captions.settings()
        take = keepout.geometry('anchor', '9:16', {'framing': 'close'}, 'lower')[0]
        tops = [keepout.to_frame(s['box'], take, TAKE, keepout.FACE_LIFT) for s in WINDOW_TRACK['canon-1128']]
        eye = min(t[1] + cfg['eye_line'] * t[3] for t in tops)
        role = cfg['roles']['behind']
        room = eye - role['eye_gap_px'] - cfg['safe_top']['9:16']
        self.assertGreaterEqual(room, role['min_size']['9:16'] * role['line_height'])

    def test_no_band_and_no_device_region_over_him(self):
        # Ruling (Krish, 2026-12-01): "remove the band". The close anchor's take fills the frame; no device sits over him.
        take = keepout.CLOSE[('anchor', '9:16')][0]
        self.assertEqual(take[1], 0)
        x, y, w, h = keepout.region('anchor', '9:16', {'framing': 'close'}, True, 'lower')
        self.assertEqual(h, 0)


def close_record(frames: int = 600) -> dict:
    """A matte of the close take: his head from take row 200 (0.104 of it, as RVM found on 28 Nov) to 1000, body below."""
    step = 8
    rows = [([330, 750] if 200 <= i * step < 1000 else [120, 960] if i * step >= 1000 else None) for i in range(1920 // step)]
    return {'width': 1080, 'height': 1920, 'profile_step': step, 'profile': [rows] * frames, 'head_solid': [0.99] * frames}


class SplitWindowFaceTest(unittest.TestCase):
    """F28 card-drawn-over-his-face: the keep-out skipped SPLIT and WINDOW beats (floor.shows_take), so on his 28 Nov
    close-up the legacy SPLIT drew the caption across his eyes and nothing refused it."""

    @staticmethod
    def legacy(layout: str, theme_placement: str = 'lower') -> tuple[dict, dict]:
        s = close_spec()
        s['cuts']['short']['beats'] = [{'id': 'b1', 'uses': [], 'plate': {'source': 'take'}, 'layout': layout}]
        p = props(None, theme='house-v5')
        p['captionPlacement'] = theme_placement
        p['layout'] = {'mode': 'house'}
        p['beats'] = [{'id': 'b1', 'fromFrame': 0, 'toFrame': 600, 'layout': layout, 'plate': {'source': 'take'}}]
        return s, p

    def test_split_and_window_beats_show_his_take_but_never_count_as_the_staging_panel(self):
        from velib import floor
        for layout in ('SPLIT', 'WINDOW'):
            beat = {'layout': layout, 'plate': {'source': 'take'}}
            self.assertTrue(floor.shows_take(beat))
            self.assertFalse(floor.staged_take(beat))
        self.assertFalse(floor.shows_take({'layout': 'WINDOW', 'face': 'off'}))

    def test_the_28_nov_split_puts_his_face_in_the_camera_band_and_the_lower_caption_on_it_is_refused(self):
        s, p = self.legacy('SPLIT')
        keep = keepout.beat_keeps(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)['b1']
        self.assertGreaterEqual(keep[1], keepout.SPLIT_SEAM_Y, 'his face is under the seam, in the camera band')
        found, _ = keepout.apply(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)
        self.assertEqual(len(found), 1)
        self.assertIn('the caption "FIX YOUR VERTICAL" at (70, 990, 800, 330) meets his face', found[0])
        s, p = self.legacy('SPLIT', 'upper')
        self.assertEqual(keepout.apply(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)[0], [],
                         'a caption off his face passes')

    def test_a_split_crop_moves_his_face_with_the_object_position(self):
        s, p = self.legacy('SPLIT')
        low = keepout.beat_keeps(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)['b1']
        s['cuts']['short']['beats'][0]['plate']['crop'] = '50% 80%'
        high = keepout.beat_keeps(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)['b1']
        self.assertLess(high[1], low[1])

    def test_the_window_maps_his_face_into_its_box(self):
        s, p = self.legacy('WINDOW')
        keep = keepout.beat_keeps(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)['b1']
        wx, wy, ww, wh = keepout.WINDOW_BOX['9:16']
        self.assertTrue(wx <= keep[0] and keep[0] + keep[2] <= wx + ww + 40 and wy <= keep[1] < wy + wh, keep)
        found, _ = keepout.apply(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE)
        self.assertIn('meets his face', found[0])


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


def device_case(mode: str, roles: dict | None, placement: str = 'lower', uses=('o1', 'o2')) -> tuple[dict, dict]:
    """A close beat with two devices and one depth caption page (CLOSE_TRACK's face)."""
    s = close_spec()
    s['cuts']['short']['beats'][0].update({'shot': mode, 'uses': list(uses)})
    s['objects'] = [{'obj': u, 'device': 'chip'} for u in uses]
    p = close_props(roles, mode)
    p['captionPlacement'] = placement
    p['beats'][0]['uses'] = list(uses)
    return s, p


class DeviceKeepOutTest(unittest.TestCase):
    """29 Nov 2026, the close-up lab: on depth-split frame 149 the hazard tape sat over the behind line "SO IT'S", and on
    depth-chip over the hero word. A depth caption's lines are a second keep-out for the devices' region."""

    def apply(self, s, p):
        return keepout.apply(p, s, 'short', edl=None, tracks=CLOSE_TRACK, take_frame=TAKE, record=close_record())[0]

    def test_a_device_moves_within_its_region_clear_of_the_lines(self):
        # canvas close region (60, 290, 960, 480): a kicker at y 640 leaves y 290 to 616 free above it
        s, p = device_case('canvas', {'kicker': {'words': [0, 1], 'box': box(300, 640, 480, 60)}})
        self.assertEqual(self.apply(s, p), [])
        moved = p['beats'][0]['deviceRegion']
        self.assertEqual(moved, {'left': 60, 'top': 290, 'width': 960, 'height': 640 - 24 - 290})
        line = (300, 640, 480, 60)
        self.assertFalse(keepout.overlap(tuple(moved.values()), line))

    def test_a_line_clear_of_the_region_leaves_it_alone(self):
        s, p = device_case('canvas', {'tag': {'words': [2], 'box': box(300, 1500, 480, 88)}})
        self.assertEqual(self.apply(s, p), [])
        self.assertNotIn('deviceRegion', p['beats'][0])

    def test_no_band_clear_of_the_lines_refuses_the_beat_naming_the_line(self):
        s, p = device_case('canvas', {'kicker': {'words': [0], 'box': box(300, 400, 480, 60)},
                                      'behind': {'words': [1], 'box': box(100, 520, 880, 300)}})
        found = self.apply(s, p)
        self.assertEqual(len(found), 1)
        self.assertIn('meets the behind line "YOUR" of the depth caption at (100, 520, 880, 300)', found[0])
        self.assertIn('never drawn over a depth line', found[0])
        self.assertNotIn('deviceRegion', p['beats'][0])

    def test_lines_on_every_page_under_the_beat_count(self):
        s, p = device_case('canvas', {'tag': {'words': [2], 'box': box(300, 1500, 480, 88)}})
        later = copy.deepcopy(p['captions'][0])
        later.update({'fromFrame': 60, 'toFrame': 120, 'depth': {'behind': {'words': [0, 1], 'box': box(100, 290, 880, 120)}}})
        p['captions'].append(later)
        self.assertEqual(self.apply(s, p), [])
        self.assertEqual(p['beats'][0]['deviceRegion']['top'], 290 + 120 + 24)

    def test_non_depth_themes_and_stamps_are_unchanged(self):
        s, p = device_case('canvas', None)
        p['captionTheme'] = 'house-v5'
        p['captionPlacement'] = 'upper'
        self.assertEqual(self.apply(s, p), [])
        self.assertNotIn('deviceRegion', p['beats'][0])

    def test_a_close_anchor_under_the_upper_band_has_no_room_for_devices(self):
        s, p = device_case('anchor', None, placement='upper')
        p['captionTheme'] = 'house-v5'
        found = self.apply(s, p)
        self.assertEqual(len(found), 1)
        self.assertIn('leaves the devices no room here', found[0])
        s, p = device_case('anchor', None, placement='chin', uses=())
        p['captionTheme'] = 'house-v5'
        self.assertEqual(self.apply(s, p), [], 'a beat with no device passes, its captions under his chin')


class BehindGroundTest(unittest.TestCase):
    """29 Nov 2026: depth-split on a close anchor drew ink letters on the ink band above his head."""

    def test_the_ground_under_the_behind_line(self):
        anchor = close_props(None, 'anchor')
        # No band since 1 Dec 2026: a close anchor is his wall to the top of the frame, like a wide one.
        self.assertEqual(depth_captions.ground_tone(anchor, box(60, 300, 960, 200)), 'pale', 'his wall to the top')
        self.assertEqual(depth_captions.ground_tone(anchor, box(60, 620, 960, 240)), 'pale', 'his wall')
        self.assertEqual(depth_captions.ground_tone(close_props(None, 'canvas'), box(60, 900, 960, 200)), 'dark')
        wide = props(None)
        self.assertEqual(depth_captions.ground_tone(wide, box(60, 100, 960, 200)), 'pale', 'a wide anchor is his wall to the top')

    def test_compile_writes_it_on_the_behind_role(self):
        rec = record()
        p = props(None)
        keeps = keepout.beat_keeps(p, spec(), 'short', edl=None, tracks=TRACK, take_frame=TAKE)
        self.assertEqual(depth_captions.apply(p, rec, keeps, TAKE), [])
        self.assertEqual(p['captions'][0]['depth']['behind']['ground'], 'pale')
        self.assertNotIn('ground', p['captions'][0]['depth']['front'])

    def test_the_line_reads_on_either_ground(self):
        from velib import palettes
        tokens = {'ink': '#0C1512', 'cream': '#F4EFE4', 'mint': '#7EF0C0'}
        wall, band = '#DDD9D2', '#0C1512'   # his pale wall as drawn, and the ink above it
        self.assertGreaterEqual(palettes.contrast(tokens['ink'], wall), 4.5)
        self.assertGreaterEqual(palettes.contrast(tokens['cream'], band), 4.5)
        self.assertLess(palettes.contrast(tokens['ink'], band), 1.5, 'the fault: ink on the ink band')


class ChannelTokenTest(unittest.TestCase):
    """depth-chip's chip is tokens.channel. Traced 29 Nov 2026: compile sets it from the theme's channel_colors on a series
    day and to mint on an off day; the v5 theme's channel colours are all cream (v5 retired the day colours), which is why
    the lab piece's series-day chip is cream."""

    def test_series_day_and_off_day(self):
        studio = json.loads((ROOT / 'config' / 'studio.json').read_text())
        themes = {t['theme_id']: t.get('publication') for t in studio['brand_themes']}
        v5 = themes[studio['default_brand_theme']]
        tokens = v5['house_style']['tokens']
        self.assertEqual(ve_compile.channel_token(tokens, v5, 'mind_the_gap', off=True), tokens['mint'])
        self.assertEqual(ve_compile.channel_token(tokens, v5, 'mind_the_gap', off=False), v5['channel_colors']['mind_the_gap'])
        self.assertEqual(v5['channel_colors']['mind_the_gap'], tokens['cream'], 'v5: the series colour is cream')
        older = themes['makeyourmindup-video-v1']
        self.assertEqual(ve_compile.channel_token(tokens, older, 'mind_the_gap', off=False), '#FF6A4D')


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


class PerWordTest(unittest.TestCase):
    """1 Dec 2026 (plan items C and C3b; Krish, 30 Nov: "Important words should not go behind my head to the point where
    you cannot read them" and "considering how much space there is to work with")."""

    def test_a_word_his_head_hides_past_the_per_word_share_is_refused_by_name(self):
        p = props({'behind': {'words': [0, 1], 'box': box(90, 560, 900, 200)}, 'front': {'words': [2], 'box': box(200, 1040, 680, 150)}})
        found = check(p, record())
        self.assertEqual(len(found), 1)
        self.assertIn('of "YOUR"', found[0])
        self.assertIn('at most 20% of any one word', found[0])

    def test_the_key_word_and_a_number_never_go_behind(self):
        parts = depth_captions.split('depth-split', ['so', 'divergence', 'engine', 'thinks'], swipe_index=1)
        self.assertNotIn(1, parts.get('behind', []))
        self.assertEqual(parts['behind'], [0])
        parts = depth_captions.split('depth-split', ['habit', 'number', '2', 'is'], None)
        self.assertNotIn(2, parts.get('behind', []))
        # a key word first leaves nothing behind him: the whole page is in front
        self.assertEqual(depth_captions.split('depth-split', ['forwarding', 'it', 'on'], swipe_index=0), {'front': [0, 1, 2]})

    def test_the_line_goes_in_the_clear_space_above_his_head_first(self):
        cfg = depth_captions.settings()
        head = {'top': 900.0, 'left': 380.0, 'right': 700.0, 'centreY': 1100.0}
        keep = (360, 950, 360, 400)
        roles, problems = depth_captions.place('depth-split', ['forwarding', 'work', 'unread', 'now'], None, '9:16', head, keep,
                                               cfg, behind_ok=lambda box, spans=None: 'never behind', eye_y=1110.0)
        self.assertEqual(problems, [])
        behind = roles['behind']['box']
        self.assertLessEqual(behind['top'] + behind['height'], head['top'] - cfg['clear_gap_px'] + 1)
        self.assertGreaterEqual(behind['top'], cfg['safe_top']['9:16'])

    def test_with_no_room_anywhere_behind_the_page_goes_in_front(self):
        cfg = depth_captions.settings()
        head = {'top': 320.0, 'left': 380.0, 'right': 700.0, 'centreY': 520.0}
        roles, _problems = depth_captions.place('depth-split', ['so', 'divergence', 'is', 'fancy'], None, '9:16', head,
                                                (360, 330, 360, 400), cfg, behind_ok=lambda box, spans=None: 'hidden', eye_y=490.0)
        self.assertNotIn('behind', roles)
        self.assertEqual(roles['front']['words'], [0, 1, 2, 3])

    def test_a_split_page_is_one_lock_up_or_all_in_front_never_his_head_between_its_halves(self):
        cfg = depth_captions.settings()
        gap = cfg['max_line_gap_px']['9:16']
        wide = {'top': 900.0, 'left': 380.0, 'right': 700.0, 'centreY': 1100.0}      # room above his hair (the wide take)
        roles, problems = depth_captions.place('depth-split', ['just', 'fancy', 'for', 'different'],
                                               3, '9:16', wide, (360, 950, 360, 400), cfg, eye_y=1110.0)
        self.assertEqual(problems, [])
        b, f = roles['behind']['box'], roles['front']['box']
        self.assertAlmostEqual(f['top'] - (b['top'] + b['height']), gap, delta=1)
        self.assertLessEqual(f['top'] + f['height'], wide['top'] - cfg['clear_gap_px'] + 1)
        self.assertIn(3, roles['front']['words'])                                     # the key word is in front
        close = {'top': 420.0, 'left': 300.0, 'right': 780.0, 'centreY': 700.0}      # his hair near the top: no room
        roles, _ = depth_captions.place('depth-split', ['just', 'fancy', 'for', 'different'],
                                        3, '9:16', close, (280, 450, 520, 560), cfg, behind_ok=lambda box, spans=None: None,
                                        eye_y=650.0)
        self.assertEqual(list(roles), ['front'])
        self.assertEqual(roles['front']['words'], list(range(4)))

    def test_depth_split_is_set_in_the_caption_face_lower_case_as_said(self):
        self.assertEqual(depth_captions.role_face('depth-split', 'behind'), 'outfit_black')
        self.assertEqual(depth_captions.role_face('depth-split', 'front'), 'outfit')
        self.assertEqual(depth_captions.role_face('depth-dek', 'behind'), 'anton')
        self.assertEqual(depth_captions.face_text('outfit', 'Forwarding AI Work'), 'forwarding AI work')
        self.assertEqual(depth_captions.face_text('anton', 'forwarding'), 'FORWARDING')
        self.assertLess(depth_captions.text_width('outfit', 'abc', 100), depth_captions.text_width('outfit_black', 'abc', 100))

    def test_the_word_spans_cross_the_behind_box_in_order(self):
        role = {'words': [0, 1], 'box': box(100, 400, 800, 200)}
        spans = depth_captions.behind_spans('depth-split', ['so', 'divergence'], role)
        self.assertEqual([s[0] for s in spans], ['so', 'divergence'])
        self.assertAlmostEqual(spans[0][1], 100)
        self.assertAlmostEqual(spans[-1][2], 900, delta=1)
        self.assertLess(spans[0][2], spans[1][1])
