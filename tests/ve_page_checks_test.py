"""The page and craft checks of ve qc, the review strips and the worst-region regression score (26 Dec 2026).

Every page record, picture and clip here is made up for the test: no real post, take or cut is read. The checks that
need a browser are in tests/ve_page_browser_test.py.

Run from the repository root: python tests/ve_page_checks_test.py
"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'scripts' / 've'))
from velib import lab, qc, qc_craft, qc_page, regress, review_strips  # noqa: E402
from velib.common import ffmpeg  # noqa: E402
import page_trial  # noqa: E402

CFG = qc_page.config()
CHECKS = CFG['checks']


def text(key, words, frame_box=(100, 100, 400, 60), **more):
    return {'key': key, 'text': words, 'words': len(words.split()), 'role': 'text', 'device': None, 'font_px': 60,
            'drawn_px': 60, 'opacity': 1, 'box': list(frame_box), **more}


def audit_of(samples, width=1080, step_s=0.2):
    return {'schema': 've-page-audit/1', 'width': width, 'height': 1920, 'step_s': step_s,
            'samples': [{'frame': f, 'time_s': f / 30, **s} for f, s in samples]}


def clip(path: Path, source: str, filters: str | None = None, seconds: float = 2.0, crf: int = 12) -> Path:
    command = [ffmpeg(), '-v', 'error', '-y', '-f', 'lavfi', '-i', f'{source}:d={seconds}']
    if filters:
        command += ['-vf', filters]
    subprocess.run(command + ['-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', str(crf), str(path)], check=True)
    return path


class TheConfig(unittest.TestCase):
    def test_every_check_starts_as_a_warning_kept_out_of_his_packet(self):
        self.assertEqual(set(CHECKS), {'page.layout', 'page.contrast', 'page.reading_hold', 'page.text_size',
                                       'motion.dead_stretch', 'opening.first_frame'})
        for name, check in CHECKS.items():
            self.assertIs(check['enforce'], False, name)
            self.assertIs(check['shadow'], True, name)

    def test_the_signed_motion_standard_wins_over_an_outside_number(self):
        # Every threshold that has a house number uses it, and the numbers are the floor's own.
        blocks = [block for check in CHECKS.values() for block in check.values() if isinstance(block, dict) and 'use' in block]
        self.assertGreaterEqual(len(blocks), 6)
        for block in blocks:
            if 'house' in block:
                self.assertEqual(block['use'], 'house')
                self.assertIs(qc_page.threshold(block), block['house'])
        self.assertEqual(qc_page.threshold(CHECKS['page.contrast']['min_ratio'])['value'], 4.5)                 # F12
        self.assertEqual(qc_page.threshold(CHECKS['page.text_size']['min_px_per_1080_width'])['value'], 33)      # F9
        self.assertEqual(qc_page.threshold(CHECKS['motion.dead_stretch']['max_s'])['value'], 3.5)                # F7
        hold = qc_page.threshold(CHECKS['page.reading_hold']['hold'])
        self.assertAlmostEqual(hold['base_s'] + 3 * hold['per_word_s'], 1.5, places=2)                           # F8: 1 s per 3 words
        self.assertEqual(hold['min_s'], 1.0)
        floor = (ROOT / 'docs/ve/cards/library/MOTION-FLOOR.md').read_text(encoding='utf-8')
        for phrase in ('0.5 s plus 1 s per 3 words, never under 1.0 s', 'under 33 px per 1080 px of width',
                       'Text at least 4.5:1', 'no graphic still over 3.5 s'):
            self.assertIn(phrase, floor)

    def test_a_config_that_picks_the_outside_number_over_a_house_number_is_refused(self):
        block = copy.deepcopy(CHECKS['page.contrast']['min_ratio'])
        block['use'] = 'hyperframes'
        with self.assertRaisesRegex(ValueError, 'signed motion standard wins'):
            qc_page.threshold(block)
        self.assertEqual(qc_page.threshold({'use': 'hyperframes', 'hyperframes': {'value': 3}})['value'], 3)
        with self.assertRaises(ValueError):
            qc_page.threshold({'use': 'house'})

    def test_the_first_frame_numbers_are_read_from_their_own_home_never_copied(self):
        house = CHECKS['opening.first_frame']['thresholds']['house']
        self.assertEqual(house['read_from'], 'config/opening-gate.json')
        self.assertNotIn('value', house)
        gate = json.loads((ROOT / house['read_from']).read_text(encoding='utf-8'))
        for key in house['keys']:
            self.assertIn(key, gate)

    def test_the_vendored_scripts_are_the_bytes_their_hashes_name(self):
        vendor = CFG['vendor']
        self.assertEqual(vendor['commit'], '199c12c743425dcdbef7feecef6284c3b3998b9e')
        self.assertEqual(qc_page.vendor_problems(), [])
        source = (ROOT / vendor['dir'] / 'SOURCE.md').read_text(encoding='utf-8')
        for name, entry in vendor['files'].items():
            self.assertEqual(hashlib.sha256((ROOT / vendor['dir'] / name).read_bytes()).hexdigest(), entry['sha256'])
            self.assertIn(entry['sha256'], source)
            self.assertIn(entry['from'], source)
        self.assertIn(vendor['commit'], source)
        self.assertIn('Apache License', (ROOT / vendor['dir'] / 'LICENSE').read_text(encoding='utf-8'))
        self.assertIn('vendor/hyperframes-audit/** -text', (ROOT / '.gitattributes').read_text(encoding='utf-8'))

    def test_a_changed_vendored_file_is_named_and_the_page_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / CFG['vendor']['dir']
            folder.mkdir(parents=True)
            for name in CFG['vendor']['files']:
                (folder / name).write_bytes((ROOT / CFG['vendor']['dir'] / name).read_bytes())
            (folder / 'layout-audit.browser.js').write_text('// edited', encoding='utf-8')
            problems = qc_page.vendor_problems(CFG, Path(tmp))
            self.assertEqual(len(problems), 1)
            self.assertIn('layout-audit.browser.js', problems[0])
        with patch.object(qc_page, 'vendor_problems', return_value=['vendor file changed']):
            with self.assertRaisesRegex(ValueError, 'vendor file changed'):
                qc_page.run('page.html', {'fps': 30, 'samples': []}, Path(tmp) / 'out', html=True,
                            runner=lambda *a, **k: self.fail('the browser was started'))

    def test_the_ported_contrast_code_keeps_its_apache_notice(self):
        source = (ROOT / 'scripts/velib/qc_page.py').read_text(encoding='utf-8')
        for phrase in ('Apache License', 'Copyright 2026 HeyGen, Inc.', '199c12c', 'contrast-measure.ts', 'Changed here'):
            self.assertIn(phrase, source)
        self.assertIn('199c12c', (ROOT / 'scripts/velib/regress.py').read_text(encoding='utf-8'))


class TheSwitch(unittest.TestCase):
    def test_a_warning_is_advisory_and_shadow_and_an_enforced_check_is_counted(self):
        row = qc_page.finish({'value': 1, 'pass': False}, {'enforce': False, 'shadow': True})
        self.assertEqual((row['status'], row['shadow']), ('advisory', True))
        row = qc_page.finish({'value': 1, 'pass': False}, {'enforce': True, 'shadow': True})
        self.assertNotIn('status', row)
        self.assertNotIn('shadow', row)

    def test_rows_that_were_not_run_stay_warnings_until_enforced(self):
        rows = qc_page.not_run(CFG)
        self.assertEqual(set(rows), set(qc_page.ROWS))
        self.assertTrue(all(r['status'] == 'advisory' and r['pass'] is None for r in rows.values()))
        enforced = copy.deepcopy(CFG)
        enforced['checks']['page.layout']['enforce'] = True
        rows = qc_page.not_run(enforced)
        self.assertEqual(rows['page.layout']['status'], 'not_run')
        self.assertEqual(rows['page.contrast']['status'], 'advisory')


class ThePlan(unittest.TestCase):
    def test_words_are_read_across_the_whole_cut_and_the_audits_at_spread_moments_and_each_built_beat(self):
        beats = [{'id': 'a', 'fromFrame': 0, 'toFrame': 150}, {'id': 'b', 'fromFrame': 150, 'toFrame': 300}]
        events = [{'atFrame': 30}, {'atFrame': 200}]
        plan = qc_page.plan(300, 30, CFG, beats, events)
        frames = [s['frame'] for s in plan['samples']]
        self.assertEqual(plan['inventory_step_frames'], 6)
        self.assertTrue(set(range(0, 300, 6)) <= set(frames))
        audited = [s['frame'] for s in plan['samples'] if s['audit']]
        self.assertIn(40, audited, 'beat a, ten frames after its last move')
        self.assertIn(210, audited, 'beat b, ten frames after its last move')
        self.assertGreaterEqual(len(audited), CFG['sampling']['audit_samples'])
        self.assertLess(max(frames), 300)

    def test_a_long_cut_widens_the_step_rather_than_reading_past_the_limit(self):
        plan = qc_page.plan(9750, 30, CFG)
        self.assertLessEqual(9750 / plan['inventory_step_frames'], CFG['sampling']['max_inventory_samples'])
        self.assertLessEqual(sum(s['audit'] for s in plan['samples']), CFG['sampling']['max_audit_samples'])
        with self.assertRaises(ValueError):
            qc_page.plan(0, 30, CFG)


class TheLayoutRow(unittest.TestCase):
    def issue(self, code, severity, selector='div.a', words='Some words'):
        return {'code': code, 'severity': severity, 'selector': selector, 'text': words, 'rect': {}, 'fixHint': 'move it'}

    def test_an_error_that_lasts_fails_and_one_frame_of_a_handover_is_listed(self):
        audit = audit_of([(0, {'layout': [self.issue('clipped_text', 'error')]}),
                          (30, {'layout': [self.issue('clipped_text', 'error'), self.issue('text_occluded', 'error', 'div.b')]}),
                          (60, {'layout': []})])
        row = qc_page.layout_row(audit, CHECKS['page.layout'])
        grades = {f['code']: f['grade'] for f in row['findings']}
        self.assertEqual(grades, {'clipped_text': 'fails', 'text_occluded': 'listed'})
        self.assertIs(row['pass'], False)
        self.assertEqual(row['value']['failing'], 1)
        self.assertEqual(row['status'], 'advisory')

    def test_overlap_fails_only_when_held_and_a_bleeding_panel_never_does(self):
        once = audit_of([(0, {'layout': [self.issue('content_overlap', 'warning')]}), (30, {'layout': []})])
        self.assertIs(qc_page.layout_row(once, CHECKS['page.layout'])['pass'], True)
        held = audit_of([(0, {'layout': [self.issue('content_overlap', 'warning')]}),
                         (30, {'layout': [self.issue('content_overlap', 'warning')]})])
        self.assertIs(qc_page.layout_row(held, CHECKS['page.layout'])['pass'], False)
        bleed = audit_of([(f, {'layout': [self.issue('panel_out_of_canvas', 'warning')]}) for f in (0, 30, 60)])
        row = qc_page.layout_row(bleed, CHECKS['page.layout'])
        self.assertIs(row['pass'], True)
        self.assertEqual(row['findings'][0]['grade'], 'listed')

    def test_a_single_audited_moment_counts_as_held(self):
        audit = audit_of([(0, {'layout': [self.issue('text_box_overflow', 'error')]})])
        self.assertIs(qc_page.layout_row(audit, CHECKS['page.layout'])['pass'], False)

    def test_no_audited_moment_is_not_a_pass(self):
        row = qc_page.layout_row(audit_of([(0, {'texts': []})]), CHECKS['page.layout'])
        self.assertIsNone(row['pass'])


class TheContrastRow(unittest.TestCase):
    def candidate(self, fg, solid=None, own=None, words='Words', box=(10, 10, 80, 40)):
        return {'selector': 'div.t', 'text': words, 'fg': fg, 'fgStops': None, 'stroke': None, 'fontSize': 40,
                'large': True, 'ownBg': own, 'solidBg': solid, 'bbox': dict(zip('xywh', box))}

    def test_the_ratio_is_wcags(self):
        self.assertAlmostEqual(qc_page.ratio([0, 0, 0], [255, 255, 255]), 21.0, places=1)
        self.assertAlmostEqual(qc_page.ratio([255, 255, 255], [255, 255, 255]), 1.0, places=2)
        self.assertAlmostEqual(qc_page.ratio([119, 119, 119], [255, 255, 255]), 4.48, places=2)

    def test_a_proved_ground_needs_no_pixels_and_an_unknown_one_reads_the_screenshot(self):
        white_on_black = qc_page.measure_contrast(self.candidate([255, 255, 255, 1], solid=[0, 0, 0]))
        self.assertEqual(white_on_black['ratio'], 21.0)
        self.assertIsNone(qc_page.measure_contrast(self.candidate([255, 255, 255, 1])))
        picture = Image.new('RGB', (200, 100), (240, 240, 240))
        read = qc_page.measure_contrast(self.candidate([255, 255, 255, 1]), picture)
        self.assertEqual(read['ground_rgb'], [240, 240, 240])
        self.assertLess(read['ratio'], 1.2)

    def test_half_transparent_text_is_mixed_with_its_ground_and_an_outline_can_save_it(self):
        faint = qc_page.measure_contrast(self.candidate([255, 255, 255, 0.2], solid=[0, 0, 0]))
        self.assertLess(faint['ratio'], 4.5)
        outlined = dict(self.candidate([40, 40, 40, 1], solid=[0, 0, 0]), stroke=[255, 255, 255, 1])
        self.assertEqual(qc_page.measure_contrast(outlined)['ratio'], 21.0)

    def test_large_text_is_held_to_the_house_ratio_not_wcags_lower_one(self):
        # 3.5:1 passes WCAG AA for large text; the floor (F12) asks 4.5:1 of all text.
        grey = self.candidate([130, 130, 130, 1], solid=[40, 40, 40])
        self.assertTrue(3.0 < qc_page.measure_contrast(grey)['ratio'] < 4.5)
        audit = audit_of([(0, {'contrast': [grey]}), (30, {'contrast': [grey]})])
        row = qc_page.contrast_row(audit, None, CHECKS['page.contrast'])
        self.assertIs(row['pass'], False)
        self.assertIn('4.5', row['target'])

    def test_failing_at_one_moment_is_listed_and_at_two_fails(self):
        dim, fine = self.candidate([30, 30, 30, 1], solid=[0, 0, 0]), self.candidate([255, 255, 255, 1], solid=[0, 0, 0])
        fade = audit_of([(0, {'contrast': [dim]}), (30, {'contrast': [fine]}), (60, {'contrast': [fine]})])
        row = qc_page.contrast_row(fade, None, CHECKS['page.contrast'])
        self.assertIs(row['pass'], True)
        self.assertEqual((row['value']['failing'], row['value']['listed']), (0, 1))
        held = audit_of([(0, {'contrast': [dim]}), (30, {'contrast': [dim]})])
        self.assertIs(qc_page.contrast_row(held, None, CHECKS['page.contrast'])['pass'], False)

    def test_two_texts_with_the_same_words_at_one_moment_are_two_findings_not_one_held_fault(self):
        # The audit's selector is often a bare tag, so two different labels share it. Seen once each, neither is held.
        left = self.candidate([30, 30, 30, 1], solid=[0, 0, 0], words='Label', box=(10, 10, 80, 40))
        right = self.candidate([30, 30, 30, 1], solid=[0, 0, 0], words='Label', box=(600, 10, 80, 40))
        fine = self.candidate([255, 255, 255, 1], solid=[0, 0, 0], words='Label')
        audit = audit_of([(0, {'contrast': [left, right]}), (30, {'contrast': [fine]})])
        row = qc_page.contrast_row(audit, None, CHECKS['page.contrast'])
        self.assertEqual([f['frames'] for f in row['findings']], [[0], [0]])
        self.assertEqual((row['value']['failing'], row['value']['listed']), (0, 2))
        self.assertIs(row['pass'], True)
        self.assertEqual(qc_page.single_moments(audit, None, CFG), [0])      # and each is still looked at again

    def test_the_same_word_shown_again_later_is_not_one_held_fault(self):
        # A caption word such as "in" comes round again at the same anchor. The two sightings are different words on
        # the page: other moments were audited in between, or the word left the page in between.
        word = self.candidate([30, 30, 30, 1], solid=[0, 0, 0], words='in')
        other = self.candidate([255, 255, 255, 1], solid=[0, 0, 0], words='costs')
        apart = audit_of([(371, {'contrast': [word]}), (900, {'contrast': [other]}), (2400, {'contrast': [word]})])
        row = qc_page.contrast_row(apart, None, CHECKS['page.contrast'])
        self.assertEqual(sorted(f['frames'] for f in row['findings']), [[371], [2400]])
        self.assertIs(row['pass'], True)
        gone = audit_of([(371, {'contrast': [word], 'texts': [text('c', 'in')]}), (377, {'texts': [text('c', 'costs')]}),
                         (2400, {'contrast': [word], 'texts': [text('c', 'in')]})])
        row = qc_page.contrast_row(gone, None, CHECKS['page.contrast'])
        self.assertEqual((row['value']['failing'], row['value']['listed']), (0, 2))
        stayed = audit_of([(371, {'contrast': [word], 'texts': [text('c', 'in')]}), (377, {'texts': [text('c', 'in')]}),
                           (2400, {'contrast': [word], 'texts': [text('c', 'in')]})])
        self.assertIs(qc_page.contrast_row(stayed, None, CHECKS['page.contrast'])['pass'], False)

    def test_a_held_fault_is_followed_through_a_slow_drift_and_not_across_the_page(self):
        def at(x):
            return self.candidate([30, 30, 30, 1], solid=[0, 0, 0], box=(x, 10, 80, 40))
        drifting = audit_of([(0, {'contrast': [at(10)]}), (30, {'contrast': [at(40)]})])       # 30 px in one second
        row = qc_page.contrast_row(drifting, None, CHECKS['page.contrast'])
        self.assertEqual([f['frames'] for f in row['findings']], [[0, 30]])
        self.assertIs(row['pass'], False)
        elsewhere = audit_of([(0, {'contrast': [at(10)]}), (30, {'contrast': [at(500)]})])
        self.assertIs(qc_page.contrast_row(elsewhere, None, CHECKS['page.contrast'])['pass'], True)

    def test_the_screenshot_is_read_from_the_shots_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            Image.new('RGB', (200, 100), (250, 250, 250)).save(Path(tmp) / 'contrast-000000.png')
            sample = {'contrast': [self.candidate([255, 255, 255, 1])], 'contrast_shot': 'contrast-000000.png'}
            row = qc_page.contrast_row(audit_of([(0, sample)]), tmp, CHECKS['page.contrast'])
            self.assertEqual(row['value']['texts_measured'], 1)
            self.assertIs(row['pass'], False)
            qc_page.clear_shots(tmp)
            self.assertEqual(list(Path(tmp).glob('*.png')), [])


class TheReadingRow(unittest.TestCase):
    check = CHECKS['page.reading_hold']

    def frames(self, spans):
        """spans: {frame: [text rows]} every 6 frames."""
        return audit_of([(f, {'texts': rows}) for f, rows in sorted(spans.items())])

    def test_a_line_gone_before_it_can_be_read_is_found_and_a_held_line_is_not(self):
        long_line = text('a', 'Seven words that vanish far too soon')
        held = text('b', 'Held headline', (100, 400, 300, 60))
        spans = {f: [held] + ([long_line] if 30 <= f <= 42 else []) for f in range(0, 120, 6)}
        row = qc_page.reading_row(self.frames(spans), self.check)
        self.assertEqual([f['text'] for f in row['findings']], ['Seven words that vanish far too soon'])
        finding = row['findings'][0]
        self.assertAlmostEqual(finding['held_s'], 0.6, places=2)      # seen over 0.4 s, credited one step more
        self.assertAlmostEqual(finding['needs_s'], 2.83, places=2)    # 0.5 s + 7 words at a third of a second
        self.assertIs(row['pass'], False)

    def test_captions_are_exempt_by_the_pages_label_and_by_the_cuts_own_caption_pages(self):
        labelled = text('c', 'now', role='caption')
        unlabelled = text('d', 'Right')
        audit = self.frames({0: [labelled, unlabelled], 6: []})
        self.assertEqual(len(qc_page.reading_row(copy.deepcopy(audit), self.check)['findings']), 1)
        pages = [{'fromFrame': 0, 'toFrame': 6, 'words': [{'text': 'right', 'atFrame': 0}, {'text': 'now.', 'atFrame': 3}]}]
        self.assertEqual(qc_page.mark_captions(audit, pages), 1)
        self.assertEqual(qc_page.reading_row(audit, self.check)['findings'], [])

    def test_a_device_word_that_matches_a_caption_stays_a_line_to_read(self):
        audit = self.frames({0: [text('e', 'Right', device='kinetic_stat')]})
        pages = [{'fromFrame': 0, 'toFrame': 6, 'words': [{'text': 'right', 'atFrame': 0}]}]
        self.assertEqual(qc_page.mark_captions(audit, pages), 0)

    def test_words_being_typed_and_a_number_counting_are_judged_once_they_stop(self):
        typed = ['So', 'Sorry', 'Sorry that', 'Sorry that is']
        spans = {i * 6: [text('t', words), text('n', f'{1900 + i * 30} credits', (100, 600, 300, 60))] for i, words in enumerate(typed)}
        for f in range(24, 120, 6):          # both finished, then held 3.2 s
            spans[f] = [text('t', 'Sorry that is'), text('n', '1990 credits', (100, 600, 300, 60))]
        row = qc_page.reading_row(self.frames(spans), self.check)
        self.assertEqual(row['findings'], [])
        self.assertEqual(row['value']['lines'], 2)

    def test_a_headline_drawn_one_element_a_word_is_read_as_one_line(self):
        words = [text(f'p>span:{i + 1}', w, (100 + 90 * i, 300, 80, 60)) for i, w in enumerate('Where does AI get built'.split())]
        spans = {f: words[:min(5, f // 6 + 1)] for f in range(0, 48, 6)}     # all five on by frame 24, gone after 42
        row = qc_page.reading_row(self.frames(spans), self.check)
        self.assertEqual([f['text'] for f in row['findings']], ['Where does AI get built'])
        self.assertEqual(row['findings'][0]['words'], 5)
        self.assertTrue(row['findings'][0]['cut_off_by_the_end'])

    def test_a_line_still_arriving_is_not_yet_settled(self):
        moving = {f: [text('m', 'Three word line', (100, 100 + f * 10, 300, 60))] for f in range(0, 30, 6)}   # 300 px a second
        moving.update({f: [text('m', 'Three word line', (100, 340, 300, 60))] for f in range(30, 60, 6)})     # then 1.0 s at rest
        row = qc_page.reading_row(self.frames(moving), self.check)
        self.assertEqual(len(row['findings']), 1)
        self.assertLess(row['findings'][0]['held_s'], 1.5)

    def test_more_than_sixteen_words_on_one_card_is_named(self):
        crowd = [text(f'k{i}', 'two words', (100, 60 * i, 200, 50), device='test_grid') for i in range(9)]
        row = qc_page.reading_row(self.frames({f: crowd for f in range(0, 240, 6)}), self.check)
        self.assertEqual(row['crowded'][0], {'frame': 0, 'card': 'test_grid', 'words': 18})
        self.assertIs(row['pass'], False)


    def test_words_outside_any_device_are_never_pooled_into_one_card(self):
        # A headline, a lower third and a source line on screen together are three things. F8's limit is per card.
        headline = [text(f'h>span:{i + 1}', 'two words', (100 + 200 * i, 100, 180, 60)) for i in range(4)]          # 8 words
        lower = [text(f'l>span:{i + 1}', 'three more words', (100 + 300 * i, 900, 280, 40)) for i in range(2)]      # 6 words
        source = [text('s>p:1', 'Source: a five word line', (100, 1700, 400, 30))]                                  # 5 words
        row = qc_page.reading_row(self.frames({f: headline + lower + source for f in range(0, 240, 6)}), self.check)
        self.assertEqual(row['crowded'], [])
        self.assertEqual(row['value']['moments_over_word_limit'], 0)
        self.assertEqual(row['value']['most_words_outside_any_device_at_once'], 19)       # reported, and it fails nothing
        self.assertIs(row['pass'], True)
        # One block of its own with more than sixteen words is still named.
        wall = [text(f'w>span:{i + 1}', 'two words', (100, 60 * i, 200, 50)) for i in range(9)]
        row = qc_page.reading_row(self.frames({f: wall for f in range(0, 240, 6)}), self.check)
        self.assertEqual(row['crowded'][0], {'frame': 0, 'card': 'w', 'words': 18, 'outside_any_device': True})
        self.assertIs(row['pass'], False)

    def test_a_line_held_exactly_as_long_as_it_needs_passes(self):
        hold = qc_page.threshold(self.check['hold'])
        self.assertEqual(hold['per_word_s'], 1 / 3)                                    # F8: 1 s per 3 words, not 0.3334
        def held(words, frames, step):
            """A line seen from frame 0 at every `step` frames, so that it is credited `frames` frames in all."""
            spans = {f: [text('x', words)] for f in range(0, frames, step)}
            spans[frames] = []
            audit = audit_of([(f, {'texts': rows}) for f, rows in sorted(spans.items())], step_s=step / 30)
            return qc_page.reading_row(audit, self.check)['findings']
        self.assertEqual(held('three word line', 45, 5), [])         # needs 1.5 s, held 1.5 s
        self.assertEqual(held('two words', 35, 7), [])               # needs 1.1667 s, held 35 frames, on a widened step
        self.assertEqual(held('four words to read', 55, 5), [])      # needs 1.8333 s, held 55 frames (1.833 when rounded)
        self.assertEqual(len(held('four words to read', 50, 5)), 1)  # and one step short is still found


class TheTextSizeRow(unittest.TestCase):
    check = CHECKS['page.text_size']

    def test_small_text_is_found_at_the_largest_size_it_reaches(self):
        grows = [(0, {'texts': [text('g', 'Grows in', drawn_px=12)]}), (6, {'texts': [text('g', 'Grows in', drawn_px=48)]})]
        small = [(0, {'texts': [text('s', 'Source label', drawn_px=26)]}), (6, {'texts': [text('s', 'Source label', drawn_px=26)]})]
        row = qc_page.text_size_row(audit_of(grows + small), self.check)
        self.assertEqual([f['text'] for f in row['findings']], ['Source label'])
        self.assertEqual(row['value']['smallest_px_per_1080'], 26)

    def test_the_floor_scales_with_the_width_of_the_page(self):
        wide = audit_of([(0, {'texts': [text('w', 'Lower third', drawn_px=50)]})], width=1920)   # 28.1 px per 1080
        self.assertEqual(len(qc_page.text_size_row(wide, self.check)['findings']), 1)
        wide = audit_of([(0, {'texts': [text('w', 'Lower third', drawn_px=58.7)]})], width=1920)  # the floor's own 58.7 px
        self.assertEqual(qc_page.text_size_row(wide, self.check)['findings'], [])

    def test_on_a_wide_cut_both_readings_of_the_floor_are_reported_and_only_text_small_on_both_fails(self):
        # 1920 by 1080: the floor is 33 px scaled by the shorter side and 58.7 px scaled by the width. F9 itself allows
        # evidence words at 40 px, so 40 px is not failed; the question is Krish's and is carried on the row.
        samples = [(0, {'texts': [text('e', 'Evidence words', drawn_px=40), text('t', 'Tiny label', drawn_px=24),
                                  text('h', 'Big headline', drawn_px=96)]})]
        wide = {**audit_of(samples, width=1920), 'height': 1080}
        row = qc_page.text_size_row(wide, self.check)
        self.assertEqual([f['text'] for f in row['findings']], ['Tiny label'])
        self.assertEqual(row['value']['too_small'], 1)
        self.assertEqual(row['value']['too_small_only_if_scaled_by_width'], 1)
        self.assertEqual((row['value']['floor_px_on_this_page'], row['value']['floor_px_if_scaled_by_width']), (33.0, 58.7))
        self.assertIn('Krish', row['open_question'])
        tall = qc_page.text_size_row(audit_of(samples), self.check)                  # 1080 by 1920: one reading only
        self.assertNotIn('open_question', tall)
        self.assertNotIn('too_small_only_if_scaled_by_width', tall['value'])
        self.assertEqual([f['text'] for f in tall['findings']], ['Tiny label'])

    def test_the_text_size_check_cannot_be_enforced_while_its_question_is_open(self):
        self.assertIn('Krish', self.check['open_question'])
        on = {**self.check, 'enforce': True}
        with self.assertRaisesRegex(ValueError, 'open question'):
            qc_page.text_size_row(audit_of([(0, {'texts': [text('a', 'Words')]})]), on)
        with self.assertRaisesRegex(ValueError, 'open question'):
            qc_page.not_run({**CFG, 'checks': {**CHECKS, 'page.text_size': on}})
        answered = {k: v for k, v in on.items() if k != 'open_question'}
        self.assertNotIn('status', qc_page.text_size_row(audit_of([(0, {'texts': [text('a', 'Words')]})]), answered))

    def test_ignored_and_invisible_text_is_not_judged(self):
        audit = audit_of([(0, {'texts': [text('i', 'Texture words', drawn_px=10, role='ignored'),
                                         text('f', 'Faded words', drawn_px=10, opacity=0.2)]})])
        self.assertEqual(qc_page.text_size_row(audit, self.check)['findings'], [])


class LookingAgain(unittest.TestCase):
    def test_a_finding_seen_once_is_audited_again_either_side(self):
        issue = {'code': 'text_occluded', 'severity': 'error', 'selector': 'div.a', 'text': 'Hidden', 'rect': {}}
        calls = []

        def runner(command, **_):
            out = Path(command[command.index('--out') + 1])
            plan = json.loads(Path(command[command.index('--plan') + 1]).read_text())
            calls.append([s['frame'] for s in plan['samples'] if s['audit']])
            samples = [{'frame': s['frame'], 'time_s': s['frame'] / 30, 'texts': [],
                        **({'layout': [issue] if 80 <= s['frame'] <= 100 else [], 'contrast': []} if s['audit'] else {})}
                       for s in plan['samples']]
            out.mkdir(parents=True, exist_ok=True)
            (out / 'page-audit.json').write_text(json.dumps({'schema': 've-page-audit/1', 'width': 1080, 'height': 1920, 'samples': samples}))
            return subprocess.CompletedProcess(command, 0, '', '')

        plan = {'fps': 30, 'inventory_step_frames': 6, 'samples': [{'frame': f, 'audit': f in (30, 90, 150)} for f in range(0, 180, 6)]}
        with tempfile.TemporaryDirectory() as tmp:
            audit = qc_page.read('cut.props.json', plan, Path(tmp), cfg=CFG, runner=runner)
            self.assertEqual(calls, [[30, 90, 150], [84, 96]])
            self.assertEqual(audit['confirmed_at'], [84, 96])
            row = qc_page.layout_row(audit, CHECKS['page.layout'])
            self.assertEqual(row['findings'][0]['frames'], [84, 90, 96])
            self.assertEqual(row['findings'][0]['grade'], 'fails')
            self.assertAlmostEqual(audit['step_s'], 0.2)

    def test_a_page_that_cannot_be_read_says_why(self):
        def runner(command, **_):
            return subprocess.CompletedProcess(command, 1, '', 'noise\nve page audit: the plan names no moment to read\n')
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'the plan names no moment to read'):
                qc_page.run('cut.props.json', {'fps': 30, 'samples': []}, Path(tmp), runner=runner)


class TheCraftRows(unittest.TestCase):
    def test_still_stretches_are_measured_to_a_fifth_of_a_second(self):
        diffs = np.array([5.0] * 5 + [0.1] * 19 + [5.0] * 5 + [0.1] * 4 + [5.0], np.float32)
        runs = qc_craft.still_stretches(diffs, 5, 1.0)
        self.assertEqual(runs[0], {'from_s': 1.0, 'to_s': 4.8, 'seconds': 3.8})
        self.assertEqual(runs[1]['seconds'], 0.8)

    def test_a_stretch_over_the_floor_fails_and_the_end_card_is_left_out(self):
        diffs = np.array([5.0] * 10 + [0.1] * 25, np.float32)        # 2 s of motion, then a 5 s still end card
        whole = qc_craft.dead_stretch_row(diffs, 5, 1.0, CFG)
        self.assertEqual((whole['value'], whole['pass'], whole['status']), (5.0, False, 'advisory'))
        self.assertIn('no props given', whole['reading'])
        without_card = qc_craft.dead_stretch_row(diffs, 5, 1.0, CFG, ending_from_s=2.0)
        self.assertEqual((without_card['value'], without_card['pass']), (0.0, True))
        exactly = qc_craft.dead_stretch_row(np.array([0.1] * 17 + [5.0], np.float32), 5, 1.0, CFG)   # 3.4 s
        self.assertIs(exactly['pass'], True)

    def test_an_empty_first_frame_fails_by_the_opening_gates_own_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = clip(Path(tmp) / 'empty.mp4', 'color=c=black:s=320x568:r=30', seconds=1)
            busy = clip(Path(tmp) / 'busy.mp4', 'testsrc2=s=540x960:r=30', 'drawgrid=w=20:h=20:t=2:c=white', seconds=1)
            row = qc_craft.first_frame_row(str(empty), CFG)
            self.assertIs(row['pass'], False)
            self.assertEqual(row['status'], 'advisory')
            gate = json.loads((ROOT / 'config/opening-gate.json').read_text(encoding='utf-8'))
            self.assertIn(str(gate['first_frame_min_edge']), row['target'])
            self.assertIs(qc_craft.first_frame_row(str(busy), CFG)['pass'], True)

    def test_a_first_frame_that_cannot_be_read_is_not_a_pass(self):
        row = qc_craft.first_frame_row('/nonexistent.mp4', CFG, measure=lambda *_: (_ for _ in ()).throw(OSError('no file')))
        self.assertIsNone(row['pass'])
        self.assertIn('no file', row['reason'])


class InsideVeQc(unittest.TestCase):
    """run_qc on a made-up clip: the new rows are there, measured, and counted only when enforced."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.video = Path(cls.tmp.name) / 'cut.mp4'
        subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=270x480:r=30:d=6',
                        '-f', 'lavfi', '-i', 'anoisesrc=color=pink:sample_rate=48000:duration=6:amplitude=0.2:seed=3',
                        '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-c:a', 'aac', '-shortest', str(cls.video)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_new_rows_are_warnings_and_change_no_verdict(self):
        report = qc.run_qc(str(self.video), 'why-ladder-v5')
        checks = report['checks']
        for name in ('page.layout', 'page.contrast', 'page.reading_hold', 'page.text_size', 'motion.dead_stretch', 'opening.first_frame'):
            self.assertEqual(checks[name]['status'], 'advisory', name)
            self.assertTrue(checks[name]['shadow'], name)
        self.assertIs(checks['motion.dead_stretch']['pass'], False)          # six seconds of plain black
        self.assertGreater(checks['motion.dead_stretch']['value'], 3.5)
        self.assertIs(checks['opening.first_frame']['pass'], False)
        self.assertIsNone(checks['page.layout']['pass'])
        counted = {k: v for k, v in checks.items() if k in qc_page.ROWS or k in ('motion.dead_stretch', 'opening.first_frame')}
        without = [c['pass'] for k, c in checks.items() if k not in counted and c.get('status') not in ('not applicable', 'advisory')
                   and c['pass'] is not None]
        self.assertEqual(report['measured_pass'], all(without), 'a warning never changes measured_pass')

    def test_an_enforced_check_is_counted_and_an_unread_page_makes_the_cut_incomplete(self):
        enforced = copy.deepcopy(CFG)
        enforced['checks']['motion.dead_stretch']['enforce'] = True
        enforced['checks']['page.layout']['enforce'] = True
        with patch.object(qc_page, 'config', return_value=enforced), patch.object(qc_craft, 'config', return_value=enforced):
            report = qc.run_qc(str(self.video), 'why-ladder-v5')
        self.assertNotIn('status', report['checks']['motion.dead_stretch'])
        self.assertIs(report['measured_pass'], False)
        self.assertEqual(report['checks']['page.layout']['status'], 'not_run')
        self.assertIs(report['complete'], False)

    def test_page_rows_handed_in_are_the_rows_reported(self):
        given = {name: {'value': {'failing': 0}, 'target': 't', 'pass': True, 'status': 'advisory', 'shadow': True} for name in qc_page.ROWS}
        report = qc.run_qc(str(self.video), 'why-ladder-v5', page_rows=given)
        self.assertIs(report['checks']['page.contrast']['pass'], True)


class TheRegressionScore(unittest.TestCase):
    def frame(self, seed=1):
        rng = np.random.default_rng(seed)
        return np.clip(rng.normal(128, 40, (240, 136)), 0, 255)

    def test_one_wrong_element_is_caught_in_its_region_while_the_mean_hides_it(self):
        base = self.frame()
        wrong = base.copy()
        wrong[130:170, 5:30] = 255                                    # a small block in row 3, column 1 of a 4x4 grid
        pairs = [(n, wrong if n == 12 else base, base) for n in range(24)]
        scores = regress.verdict(regress.score(pairs, 4), regress.DEFAULTS)
        self.assertGreater(scores['mean'], 0.99)
        self.assertEqual((scores['worst']['frame'], scores['worst']['row'], scores['worst']['column']), (12, 2, 0))
        self.assertLess(scores['worst']['ssim'], 0.75)
        self.assertEqual(scores['worst']['box_fraction'], [0.0, 0.5, 0.25, 0.25])
        every = regress.verdict(regress.score([(n, wrong, base) for n in range(24)], 4), regress.DEFAULTS)
        self.assertEqual(every['missed'], ['cell_p05'])
        self.assertIs(every['pass'], False)

    def test_the_same_picture_passes(self):
        base = self.frame()
        scores = regress.verdict(regress.score([(n, base, base) for n in range(6)], 4), regress.DEFAULTS)
        self.assertEqual((scores['mean'], scores['cell_p05'], scores['pass'], scores['missed']), (1.0, 1.0, True, []))

    def test_two_renders_are_compared_frame_for_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            approved = clip(Path(tmp) / 'approved.mp4', 'color=c=0x202830:s=270x480:r=30', 'drawbox=x=30:y=60:w=200:h=60:color=white:t=fill')
            encoded_again = clip(Path(tmp) / 'again.mp4', 'color=c=0x202830:s=270x480:r=30', 'drawbox=x=30:y=60:w=200:h=60:color=white:t=fill', crf=20)
            moved = clip(Path(tmp) / 'moved.mp4', 'color=c=0x202830:s=270x480:r=30',
                         'drawbox=x=30:y=60:w=200:h=60:color=white:t=fill,drawbox=x=20:y=300:w=120:h=40:color=white:t=fill')
            shorter = clip(Path(tmp) / 'short.mp4', 'color=c=0x202830:s=270x480:r=30', 'drawbox=x=30:y=60:w=200:h=60:color=white:t=fill', seconds=1)
            rules = {**regress.DEFAULTS, 'frames': 6, 'width': 270}
            self.assertEqual(regress.frame_count(approved), 60)
            self.assertIs(regress.compare(encoded_again, approved, rules)['pass'], True)
            report = regress.compare(moved, approved, rules)
            self.assertIs(report['pass'], False)
            self.assertIn('cell_p05', report['missed'])
            self.assertEqual(report['worst']['row'], 2)
            self.assertIn('length', regress.compare(shorter, approved, rules)['missed'])
            bound = regress.report(moved, approved, rules)
            self.assertEqual(bound['schema'], 've-regress/1')
            self.assertEqual(len(bound['new']['sha256']), 64)

    def test_the_thresholds_come_from_the_lab_config_and_start_unenforced(self):
        rules = regress.settings()
        self.assertEqual((rules['grid'], rules['min_mean'], rules['min_p05'], rules['min_cell']), (4, 0.92, 0.85, 0.75))
        self.assertIs(rules['enforce'], False)

    def test_the_lab_diff_carries_the_region_score_of_a_changed_look(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, sha in (('before', 'a' * 64), ('after', 'b' * 64)):
                folder = Path(tmp) / name
                folder.mkdir()
                (folder / 'house.mp4').write_bytes(name.encode())
                (folder / 'manifest.json').write_text(json.dumps({'engine': name, 'seconds': 1, 'looks': [
                    {'id': 'house', 'file': 'house.mp4', 'sha256': sha}]}))
            sample = lambda clip_: [b'x']                                                        # noqa: E731
            pinned = {'house_moves_at': 1.0, 'take': {'name': 'made-up.mp4', 'sha256': 'c' * 64}, 'retired_takes': []}
            self.enterContext(patch.object(lab, 'config', return_value=pinned))
            moved = lab.diff(Path(tmp) / 'after', Path(tmp) / 'before', sample=sample,
                             regions=lambda a, b: {'pass': False, 'missed': ['cell_p05'], 'cell_p05': 0.4})
            self.assertIs(moved['house_moved'], False, 'the mean did not move')
            self.assertIs(moved['house_region_moved'], True)
            self.assertIs(moved['regression_enforced'], False)
            self.assertEqual(moved['looks'][0]['regions']['missed'], ['cell_p05'])
            unreadable = lab.diff(Path(tmp) / 'after', Path(tmp) / 'before', sample=sample)
            self.assertEqual(unreadable['looks'][0]['regions']['status'], 'not_run')
            self.assertIs(unreadable['house_region_moved'], False)


class TheReviewStrips(unittest.TestCase):
    PROPS = {'fps': 30, 'durationFrames': 60, 'events': [{'atFrame': 5, 'obj': 'a'}],
             'beats': [{'id': 'one', 'fromFrame': 0, 'toFrame': 30, 'keyFrame': 20}, {'id': 'two', 'fromFrame': 30, 'toFrame': 60}]}

    def test_five_frames_across_the_cut(self):
        self.assertEqual(review_strips.across_frames(99), [10, 30, 50, 70, 90])
        self.assertEqual(review_strips.across_frames(-1), [])
        self.assertEqual(len(review_strips.across_frames(2)), 5)

    def test_key_frames_use_the_beats_own_key_frame_else_the_built_frame_on_the_files_clock(self):
        self.assertEqual(review_strips.key_frames(self.PROPS), [('one', 20), ('two', 40)])
        stung = dict(self.PROPS, sting={'frames': 10, 'atFrame': 30})
        self.assertEqual(review_strips.key_frames(stung)[0], ('one', 20))
        self.assertGreaterEqual(review_strips.key_frames(stung)[1][1], 50, 'after the sting, the file is ten frames later')

    def test_the_two_strips_are_written_at_their_widths(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = clip(Path(tmp) / 'cut.mp4', 'testsrc2=s=270x480:r=30')
            paths = review_strips.write('short', Path(tmp), video, self.PROPS)
            self.assertEqual([p.name for p in paths], ['across.short.jpg', 'phone.short.jpg'])
            with Image.open(paths[0]) as across, Image.open(paths[1]) as phone:
                self.assertEqual(across.width, 5 * review_strips.ACROSS_W)
                self.assertEqual(phone.width, 2 * 360, 'two beats, each key frame 360 px wide')
            self.assertEqual(review_strips.PHONE_W, 360)


class ThePageTrial(unittest.TestCase):
    PROPS = {'aspect': '9:16', 'fps': 30, 'durationFrames': 60, 'brand': {'mark': {'src': 'C:\\work\\assets\\src\\assets\\logos\\none.png'}},
             'audio': {'stem': {'src': '/gone/voice.wav'}, 'sfx': []}, 'segments': [{'src': '/gone/take.mp4'}],
             'objects': [{'params': {'src': 'https://example.com/picture.png'}}], 'sting': {'src': '/gone/sting.mp4', 'frames': 56}}

    def test_every_media_field_is_found(self):
        paths = sorted(p for _, _, p in page_trial.media_fields(self.PROPS))
        self.assertEqual(len(paths), 5)
        self.assertIn('/gone/take.mp4', paths)

    def test_missing_media_stops_the_trial_unless_stand_ins_are_asked_for(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'missing media'):
                page_trial.localise(self.PROPS, Path(tmp) / 'props.json', Path(tmp), allow_stand_in=False)
            trial, note = page_trial.localise(self.PROPS, Path(tmp) / 'props.json', Path(tmp), allow_stand_in=True)
            self.assertEqual((note['stand_in'], note['present'], note['dropped']), (3, 0, ['sting']))
            self.assertNotIn('sting', trial)
            self.assertIn('sting', self.PROPS, 'the piece\'s own props are never changed')
            for _, _, path in page_trial.media_fields(trial):
                self.assertTrue(path.startswith('https://') or Path(path).is_file(), path)

    def test_a_file_the_repository_holds_is_used_in_place_of_a_stand_in(self):
        held = next((ROOT / 'assets' / 'brand').rglob('*.svg'))
        staged = f'C:\\work\\assets\\src\\{held.relative_to(ROOT).as_posix()}'
        self.assertEqual(page_trial.in_repository(staged), held)
        self.assertIsNone(page_trial.in_repository('/gone/assets/src/assets/none.png'))

    def test_the_table_says_when_contrast_was_read_over_stand_in_footage(self):
        row = {'cut': 'piece.short', 'status': 'read', 'media': {'present': 0, 'from_repository': 1, 'stand_in': 2, 'dropped': []},
               'rows': {'page.layout': {'value': {'failing': 1, 'listed': 2}}, 'page.contrast': {'value': {'failing': 0, 'listed': 3}},
                        'page.reading_hold': {'value': {'too_short': 4, 'lines': 9, 'moments_over_word_limit': 0, 'most_words_at_once': None}},
                        'page.text_size': {'value': {'too_small': 1, 'texts': 30}}}}
        text_ = page_trial.table([row, {'cut': 'old.long', 'status': 'not read', 'reason': 'its props no longer parse'}])
        self.assertIn('not valid over stand-in footage', text_)
        self.assertIn('not read: its props no longer parse', text_)

    def test_the_table_shows_both_ways_the_reading_row_fails_and_both_readings_of_the_size_floor_on_a_wide_cut(self):
        row = {'cut': 'piece.long', 'status': 'read', 'media': {'present': 3, 'from_repository': 0, 'stand_in': 0, 'dropped': []},
               'rows': {'page.layout': {'value': {'failing': 0, 'listed': 0}}, 'page.contrast': {'value': {'failing': 0, 'listed': 0}},
                        'page.reading_hold': {'value': {'too_short': 2, 'lines': 9, 'moments_over_word_limit': 5, 'most_words_at_once': 21}},
                        'page.text_size': {'value': {'too_small': 3, 'texts': 40, 'floor_px_on_this_page': 33.0,
                                                     'floor_px_if_scaled_by_width': 58.7, 'too_small_only_if_scaled_by_width': 12}}}}
        text_ = page_trial.table([row])
        self.assertIn('| 2 of 9 lines | 5 moments, up to 21 words |', text_)
        self.assertIn('3 of 40 texts at 33 px; 12 more if the floor is 58.7 px (open question for Krish)', text_)
        self.assertEqual({line.count('|') for line in text_.splitlines()}, {8})


if __name__ == '__main__':
    unittest.main()
