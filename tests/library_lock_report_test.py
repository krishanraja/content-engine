"""The optional report must describe the real lock verdict and leave approvals alone."""
from contextlib import contextmanager, nullcontext, redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

LIBRARY = Path(__file__).resolve().parents[1] / 'docs/ve/cards/library'
sys.path.insert(0, str(LIBRARY))
import lock_report
import render
import render_cache
import render_lock


class EncoderEnvironment(unittest.TestCase):
    def test_only_the_number_detected_by_ffmpeg_is_kept(self):
        reply = SimpleNamespace(stderr='private diagnostic\r\ndetected 5 logical cores\r\nmore text')
        with patch.object(subprocess, 'run', return_value=reply) as probe:
            self.assertEqual(lock_report.ffmpeg_cores(), 5)
        args, = probe.call_args.args
        self.assertEqual(args[args.index('-i') + 1], 'pipe:0')
        self.assertEqual(args[args.index('-frames:v') + 1], '0')
        self.assertEqual(probe.call_args.kwargs['stdin'], subprocess.DEVNULL)
        self.assertGreater(probe.call_args.kwargs['timeout'], 0)

    def test_missing_or_ambiguous_diagnostic_never_guesses(self):
        for output in ('', 'detected 0 logical cores', 'path detected 7 logical cores',
                       'detected 4 logical cores\ndetected 5 logical cores'):
            with self.subTest(output=output), patch.object(subprocess, 'run', return_value=SimpleNamespace(stderr=output)):
                self.assertIsNone(lock_report.ffmpeg_cores())
        for failure in (FileNotFoundError(), subprocess.TimeoutExpired('ffmpeg', 3), subprocess.CalledProcessError(1, 'ffmpeg')):
            with self.subTest(failure=failure), patch.object(subprocess, 'run', side_effect=failure):
                self.assertIsNone(lock_report.ffmpeg_cores())


class LibraryCase(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.here = self.base / 'checkout/docs/ve/cards/library'
        self.here.mkdir(parents=True)
        self.output = self.base / 'check.json'
        self.lock = self.here / 'lock.json'
        self.fp = dict(width=1080, height=1920, frames=90, fps=25, first_rgb24_sha256='1' * 64,
                       settled_rgb24_sha256='2' * 64, source_rgb24_sha256='3' * 64, decoded_yuv420p_sha256='4' * 64)
        self.rows = [dict(id=name, approved_by='private name', date='2026-12-09', words='private words',
                          renderer='browser', fingerprint=self.fp) for name in ('one', 'two')]
        registry = json.dumps(dict(items=[dict(id=row['id']) for row in self.rows]))
        (self.here / 'library.json').write_text(registry)
        (self.here / 'library.html').write_text('const registry=' + registry + ';\n')
        self.book(self.rows)
        self.enterContext(patch.object(render, 'HERE', self.here))
        self.enterContext(patch.object(lock_report, 'command', return_value=''))
        self.probe = self.enterContext(patch.object(lock_report, 'ffmpeg_cores', return_value=5))
        page = SimpleNamespace(context=SimpleNamespace(browser=SimpleNamespace(version='141.0')))
        self.enterContext(patch.object(render, 'capture_page', return_value=nullcontext(page)))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(redirect_stderr(io.StringIO()))

    def book(self, rows):
        self.lock.write_text(json.dumps(dict(version=1, locked=rows, pending_approval=[], history=[])))

    def run_check(self, *args):
        with patch.object(sys, 'argv', ['render.py', *(args or ['--check-locks', '--report', str(self.output)])]):
            render.main()


class CheckReport(LibraryCase):
    def result(self, verdict):
        raw = self.output.read_text(encoding='utf-8')
        self.assertNotIn('private', raw)
        self.assertNotIn(self.base.name, raw)
        data = json.loads(raw)
        self.assertEqual(data['result'], verdict)
        return data

    def test_pass_and_no_second_capture(self):
        prior = self.lock.read_bytes()
        with patch.object(render_lock, 'fingerprint', return_value=self.fp) as capture, \
                patch.object(lock_report, 'command', return_value='ffmpeg version 7.1.5'):
            self.run_check()
            self.assertEqual(capture.call_count, 2)
        data = self.result('match')
        self.assertEqual(data['runtime']['chromium'], '141.0')
        self.assertEqual(data['runtime']['ffmpeg'], '7.1.5')
        self.assertEqual(data['runtime']['ffmpeg_logical_cores'], 5)
        self.probe.assert_called_once_with()
        self.assertEqual(data['locked'], 2)
        self.assertEqual(data['changed_inputs'], [])
        self.assertEqual(data['templates'][0]['observed'], self.fp)
        self.assertEqual(self.lock.read_bytes(), prior)

    def test_source_and_decoder_disagreements_keep_the_normal_failure(self):
        bad = [dict(self.fp, source_rgb24_sha256='a' * 64), dict(self.fp, decoded_yuv420p_sha256='b' * 64)]
        with patch.object(render_lock, 'fingerprint', side_effect=bad), self.assertRaisesRegex(ValueError, 'one, two'):
            self.run_check()
        report = self.result('mismatch')
        self.assertIsNone(report['runtime']['ffmpeg_logical_cores'])
        self.probe.assert_not_called()
        rows = report['templates']
        self.assertEqual([r['stage'] for r in rows], ['before-encoding', 'decoded-video'])
        self.assertEqual([r['observed'] for r in rows], bad)
        self.assertEqual(rows[0]['different'], ['source_rgb24_sha256'])
        self.assertEqual(lock_report.stage(['fps']), 'geometry-or-timing')

    def test_dependency_failure_records_no_invented_frames(self):
        with patch.object(render_lock, 'fingerprint', side_effect=[OSError('private path'), self.fp]), \
                self.assertRaisesRegex(ValueError, 'for one'):
            self.run_check()
        rows = self.result('incomplete')['templates']
        self.assertIsNone(rows[0]['observed'])
        self.assertEqual(rows[1]['stage'], 'match')

    def test_input_changed_during_capture(self):
        def edit(*_):
            self.assertEqual(json.loads(self.output.read_text())['result'], 'incomplete')
            (self.here / 'paint.js').write_text('private')
            return self.fp
        with patch.object(render_lock, 'fingerprint', side_effect=edit), self.assertRaisesRegex(ValueError, 'inputs changed'):
            self.run_check()
        self.assertEqual(self.result('inputs-changed')['changed_inputs'], ['docs/ve/cards/library/paint.js'])

    def test_unreadable_ledger_and_no_locks_are_never_a_match(self):
        self.lock.write_text('{')
        with self.assertRaises(ValueError):
            self.run_check()
        self.assertIsNone(self.result('incomplete')['locked'])
        self.output.unlink()
        self.book([])
        self.run_check()
        self.assertEqual(self.result('no-locks')['locked'], 0)

    def test_no_approvals_or_overwrites(self):
        prior = self.lock.read_bytes()
        for args in ([], ['--changed'], ['--unlock', 'one', '--reason', 'private'],
                     ['--lock', 'three', '--approved-by', 'private', '--words', 'private']):
            with self.assertRaises(SystemExit):
                self.run_check(*args, '--report', str(self.output))
            self.assertFalse(self.output.exists())
        for path in (self.here.parents[3] / 'report.json', self.base / 'invalid.txt', self.lock):
            with self.assertRaises(ValueError):
                self.run_check('--check-locks', '--report', str(path))
        self.assertEqual(self.lock.read_bytes(), prior)
        self.output.write_text('keep')
        with self.assertRaises(FileExistsError):
            self.run_check()
        self.assertEqual(self.output.read_text(), 'keep')


class OneBrowserSession(LibraryCase):
    """Playwright refuses a second session while one is open, so the lock check closes its own before slides are drawn."""

    def setUp(self):
        super().setUp()
        self.open = 0
        page = SimpleNamespace(context=SimpleNamespace(browser=SimpleNamespace(version='141.0')))

        @contextmanager
        def session():
            self.open += 1
            try:
                yield page
            finally:
                self.open -= 1
        self.enterContext(patch.object(render, 'capture_page', session))
        self.enterContext(patch.object(render, 'OUT', self.base / 'out'))

    def draw(self, *args):
        seen = []
        with patch.object(render, 'render_full', side_effect=lambda *_: seen.append(self.open)):
            self.run_check(*args)
        self.assertEqual(seen, [0])
        self.assertEqual(self.open, 0)

    def test_closed_before_a_carousel_pack(self):
        pack = self.base / 'pack.json'
        pack.write_text('{}')
        checked = []

        def fingerprint(*_):
            checked.append(self.open)
            return self.fp
        with patch.object(render_lock, 'fingerprint', side_effect=fingerprint):
            self.draw('--carousel-pack', str(pack), '--items', 'one')
        self.assertEqual(checked, [1, 1])  # one session serves the whole lock check

    def test_closed_before_a_full_export(self):
        def export(here, out, backend, book, capture, *, full, **_):
            capture(backend)
            self.assertEqual(self.open, 1)
            full(out)
        with patch.object(render_cache, 'export', side_effect=export):
            self.draw('--rasterizer', 'browser')

    def test_a_failed_lock_draws_nothing(self):
        pack = self.base / 'pack.json'
        pack.write_text('{}')
        bad = dict(self.fp, source_rgb24_sha256='a' * 64)
        with patch.object(render_lock, 'fingerprint', return_value=bad), \
                patch.object(render, 'render_full') as drawn, self.assertRaisesRegex(ValueError, 'one, two'):
            self.run_check('--carousel-pack', str(pack), '--items', 'one')
        drawn.assert_not_called()
        self.assertEqual(self.open, 0)


class StillInputs(unittest.TestCase):
    def test_pinned_artwork_matches_and_a_change_to_a_signed_input_stops_stills(self):
        import still_lock
        still_lock.verify_still_sources(LIBRARY)
        inputs = still_lock.inputs(LIBRARY)
        for name in ('lock.json', 'motion.js', 'library.html', 'Anton-Regular.ttf'):
            key = next(k for k in inputs if k.endswith('/' + name))
            with self.subTest(key=key), patch.object(still_lock, 'inputs', return_value={**inputs, key: 'changed'}):
                with self.assertRaisesRegex(ValueError, 'STILL SOURCES FAILED'):
                    still_lock.verify_still_sources(LIBRARY)

    def test_no_motion_or_mixed_job_takes_the_still_path(self):
        from still_lock import still_only
        items = {'slide': {'family': 'carousel'}, 'card': {'family': 'social'},
                 'clip': {'family': 'social', 'motion': {'tracks': ['one']}},
                 'outro': {'family': 'video-wide'}}
        args = dict(carousel_pack='pack', items=['slide', 'card'], motion=False, phone=False, alignment_only=False, check_only=False)
        self.assertTrue(still_only(SimpleNamespace(**args), items))
        for override in ({'motion': True}, {'items': []}, {'items': ['slide', 'unknown']},
                         {'items': ['outro']}, {'items': ['clip']}, {'carousel_pack': None}):
            with self.subTest(override=override):
                self.assertFalse(still_only(SimpleNamespace(**{**args, **override}), items))

    def test_standalone_source_check_cannot_be_combined_with_a_render(self):
        with redirect_stderr(io.StringIO()), patch.object(sys, 'argv', ['render.py', '--check-still-sources', '--motion']):
            with self.assertRaises(SystemExit):
                render.main()


if __name__ == '__main__':
    unittest.main()
