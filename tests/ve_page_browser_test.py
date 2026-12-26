"""The page checks of ve qc in a real browser, on two made-up pages (26 Dec 2026).

fixtures/ve/page-audit/planted-faults.html has one planted fault for each page check and one clean headline as the
control; clean.html has no fault. The test opens each in the browser Remotion renders with, through
apps/renderer/scripts/ve-page-audit.mjs, and so proves the whole route: the vendored HyperFrames scripts load into the
page, the page is stopped at each moment, the contrast screenshot is taken and read, and each fault is found while the
control is not.

It needs the repository's Node packages and a Chromium on this machine (REMOTION_BROWSER, or a headless shell under
/opt/pw-browsers, the same lookup ve-render.mjs uses). It never downloads a browser: without one it skips and says so.

Run from the repository root: python tests/ve_page_browser_test.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import qc_page  # noqa: E402

PAGES = ROOT / 'fixtures' / 've' / 'page-audit'


def browser() -> str | None:
    """The Chromium ve-render.mjs would use here, or None; found without starting or fetching one."""
    if not (ROOT / 'node_modules' / '@remotion' / 'renderer').is_dir():
        return None
    found = subprocess.run(['node', '--input-type=module', '-e',
                            "import { browserExecutable } from './apps/renderer/scripts/ve-render.mjs';"
                            "process.stdout.write((await browserExecutable()) ?? '')"],
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
    return found.stdout.strip() or None if found.returncode == 0 else None


BROWSER = browser()


@unittest.skipUnless(BROWSER, 'no Chromium on this machine (REMOTION_BROWSER or /opt/pw-browsers) or no node_modules: '
                              'the page checks in a browser were not run')
class ThePageInABrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.cfg = qc_page.config()
        cls.read = {}
        for name in ('planted-faults', 'clean'):
            out = Path(cls.tmp.name) / name
            plan = qc_page.plan(120, 30, cls.cfg, size=(1080, 1920))
            audit = qc_page.read(PAGES / f'{name}.html', plan, out, html=True, cfg=cls.cfg, last_frame=119)
            cls.read[name] = (audit, qc_page.rows(audit, out, cls.cfg), out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_page_was_stopped_at_each_moment_and_both_audits_ran(self):
        audit, _, out = self.read['planted-faults']
        self.assertEqual(audit['mode'], 'html')
        self.assertEqual(audit['seek'], 'animations')
        self.assertEqual((audit['width'], audit['height']), (1080, 1920))
        audited = [s for s in audit['samples'] if 'layout' in s]
        self.assertGreaterEqual(len(audited), self.cfg['sampling']['audit_samples'])
        for sample in audited:
            self.assertTrue((out / sample['contrast_shot']).is_file())
        # The flashing line is on the page only while its animation shows it: the page really was stopped in time.
        seen = [s['frame'] for s in audit['samples'] if any(t['text'].startswith('Seven words') for t in s['texts'])]
        self.assertTrue(seen and min(seen) >= 30 and max(seen) <= 43, seen)

    def test_each_planted_fault_is_found_by_its_own_check(self):
        _, rows, _ = self.read['planted-faults']
        layout = [f for f in rows['page.layout']['findings'] if f['grade'] == 'fails']
        self.assertEqual([(f['code'], f['text']) for f in layout], [('text_box_overflow', 'This sentence is cut off by its box')])
        contrast = [f for f in rows['page.contrast']['findings'] if f['grade'] == 'fails']
        self.assertEqual([f['text'] for f in contrast], ['Dim words on a dark ground'])
        self.assertLess(contrast[0]['worst_ratio'], 2)
        self.assertEqual([f['text'] for f in rows['page.reading_hold']['findings']], ['Seven words that vanish far too soon'])
        self.assertEqual([f['text'] for f in rows['page.text_size']['findings']], ['Words far too small to read on a phone'])
        for name in qc_page.ROWS:
            self.assertIs(rows[name]['pass'], False, name)
            self.assertEqual(rows[name]['status'], 'advisory', name)

    def test_the_clean_headline_on_the_faulty_page_is_flagged_by_nothing(self):
        _, rows, _ = self.read['planted-faults']
        for name in qc_page.ROWS:
            for finding in rows[name]['findings']:
                self.assertNotIn('Clear headline', finding.get('text', ''), name)

    def test_the_clean_page_passes_every_check(self):
        audit, rows, _ = self.read['clean']
        for name in qc_page.ROWS:
            self.assertIs(rows[name]['pass'], True, (name, rows[name]['findings']))
            self.assertEqual(rows[name]['findings'], [], name)
        self.assertEqual(rows['page.contrast']['value']['not_measurable'], 0)
        self.assertGreater(rows['page.contrast']['value']['texts_measured'], 0)

    def test_the_text_is_painted_again_after_the_contrast_screenshot(self):
        # The contrast audit hides each text's paint for its screenshot. Every later moment still reads the words
        # at full opacity with their own size, so the restore ran.
        audit, _, _ = self.read['clean']
        last = audit['samples'][-1]
        self.assertEqual(sorted(t['text'] for t in last['texts']),
                         ['A second line that fits', 'Clear headline', 'White words on a dark ground'])

    def test_ve_page_prints_the_rows_and_writes_the_findings(self):
        out = Path(self.tmp.name) / 'cli'
        done = subprocess.run([sys.executable, str(ROOT / 'scripts' / 've.py'), 'page', str(PAGES / 'planted-faults.html'), '--out', str(out)],
                              cwd=ROOT, capture_output=True, text=True, timeout=300, env={**os.environ})
        self.assertEqual(done.returncode, 0, done.stderr)      # warnings never fail the command
        self.assertIn('FAIL     page.layout', done.stdout)
        self.assertIn('text_box_overflow', done.stdout)
        self.assertTrue((out / 'page-findings.json').is_file())
        self.assertEqual(list(out.glob('contrast-*.png')), [], 'the working screenshots are removed')


if __name__ == '__main__':
    unittest.main()
