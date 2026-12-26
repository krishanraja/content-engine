"""scripts/library/lock_probe.py: what its captures mean, in plain sentences. Synthetic hashes only; no browser."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'library'))
import lock_probe  # noqa: E402

SIGNED = {'a-outro': {'first_rgb24_sha256': 'f-signed', 'settled_rgb24_sha256': 's-signed'}}


def run(kind, first, settled, browser='159', label='x', text=0):
    return {'kind': kind, 'label': label, 'browser': browser,
            'templates': {'a-outro': {'first': first, 'settled': settled, 'first_frame_text_elements': text}}}


class ReadTest(unittest.TestCase):
    def test_a_matching_machine_explains_nothing(self):
        found = lock_probe.read(SIGNED, [run('as-rendered', 'f-signed', 's-signed'), run('repeat', 'f-signed', 's-signed')])
        self.assertEqual(found, ['Every signed opening and settled frame matches on this machine. Nothing here explains a mismatch.'])

    def test_the_case_measured_on_linux_on_26_dec(self):
        found = ' '.join(lock_probe.read(SIGNED, [
            run('as-rendered', 'f-here', 's-159'), run('repeat', 'f-here', 's-159'),
            run('browser', 'f-here', 's-older', browser='152'), run('revision', 'f-here', 's-159', label='2bb5e5fb')]))
        self.assertIn('does not draw the signed frames: a-outro (first and settled frame)', found)
        self.assertIn('This machine repeats itself', found)
        self.assertIn('The Library inputs are ruled out: the Library and fonts at 2bb5e5fb', found)
        self.assertIn('The browser build does not change the opening frames here: 159 and 152', found)
        self.assertIn('The browser build changes the settled frames here', found)
        self.assertIn('draw no type and still differ from the signed ones, so the fonts cannot be the whole cause', found)

    def test_it_names_a_build_or_a_revision_that_does_match_and_a_machine_that_does_not_repeat(self):
        found = ' '.join(lock_probe.read(SIGNED, [
            run('as-rendered', 'f-here', 's-here', text=2), run('repeat', 'f-other', 's-here'),
            run('browser', 'f-signed', 's-signed', browser='151'), run('revision', 'f-signed', 's-signed', label='abc1234')]))
        self.assertIn('does not repeat itself', found)
        self.assertIn('A browser build draws the signed frames on this machine: 151.', found)
        self.assertIn('The Library inputs changed the pixels', found)
        self.assertIn('The Library at abc1234 matches the signed frames', found)
        self.assertNotIn('fonts cannot be the whole cause', found)

    def test_the_report_is_a_new_file_outside_the_checkout(self):
        self.assertEqual(lock_probe.main(['--report', str(ROOT / 'probe.json')]), 1)
        with tempfile.TemporaryDirectory() as tmp:
            existing = Path(tmp) / 'probe.json'
            existing.write_text('{}', encoding='utf-8')
            self.assertEqual(lock_probe.main(['--report', str(existing)]), 1)
            self.assertEqual(json.loads(existing.read_text(encoding='utf-8')), {})
            self.assertEqual(lock_probe.main(['--report', str(Path(tmp) / 'probe.txt')]), 1)


if __name__ == '__main__':
    unittest.main()
