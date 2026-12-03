"""The book's rejection floor (scripts/floor.py --format book, config/floor-makers.json).

Ruling (Krish, 2026-12-03): the book is the one ruled exception to Make Your Mind Up's no-name rule, under his byline in
its own section of makeyourmindup.ai; krishanraja/ghostwriter writes it. The Rejections engine writes no book maker yet,
so this repository selects one from standards he already set for articles and scripts. It must invent nothing: every
standard is on the floor, every record is one a standard cites, and the engine's own maker of the same name would win."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import floor  # noqa: E402

SPEC = json.loads((ROOT / 'config/floor-makers.json').read_text(encoding='utf-8'))
BOOK = SPEC['makers']['book']


class BookFloor(unittest.TestCase):
    def test_only_standards_he_set_for_prose_formats(self):
        raw = floor.load_raw()
        self.assertNotIn('book', raw['formats'], 'the engine writes a book maker now: retire config/floor-makers.json book')
        doc = floor.derive_makers(floor.load())
        entry = doc['formats']['book']
        on = entry['approved'] + entry['draft']
        self.assertGreaterEqual(len(on), 10)
        for ref in on:
            self.assertIn(ref, BOOK['standards'])
            self.assertTrue(set(doc['standards'][ref]['formats']) & set(BOOK['from']), ref)
        for rec in entry['rejected']:
            self.assertTrue(any(rec in (doc['standards'][ref].get('records') or []) for ref in on), rec)
        self.assertEqual(floor.check(doc), [])

    def test_nothing_about_video_cards_or_a_call_to_action(self):
        doc = floor.derive_makers(floor.load())
        entry = doc['formats']['book']
        for ref in entry['approved'] + entry['draft']:
            words = doc['standards'][ref]['never_beneath'].lower()
            for off in ('caption', 'card copy', 'call to action', 'thumbnail', 'first few seconds', 'teleprompter', "i'm krish"):
                self.assertNotIn(off, words, ref)

    def test_a_retired_or_rehashed_standard_is_named_never_fatal(self):
        doc = floor.load()
        with tempfile.TemporaryDirectory() as d:
            spec = {'makers': {'book': {**BOOK, 'standards': BOOK['standards'] + ['s0000000000']}}}
            path = Path(d) / 'floor-makers.json'
            path.write_text(json.dumps(spec), encoding='utf-8')
            entry = floor.derive_makers(doc, path)['formats']['book']
        self.assertEqual(entry['derived']['missing'], ['s0000000000'])

    def test_the_engines_own_maker_wins(self):
        doc = floor.load()
        doc['formats']['book'] = {'maker': 'the engine', 'approved': [], 'draft': [], 'rejected': []}
        self.assertEqual(floor.derive_makers(doc)['formats']['book']['maker'], 'the engine')

    def test_the_read_prints_the_ruling_and_exits_zero(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            code = floor.main(['--format', 'book'])
        self.assertEqual(code, 0)
        out = buf.getvalue()
        self.assertIn('The rejection floor for book', out)
        self.assertIn('Ruling (Krish, 2026-12-03)', out)
        self.assertNotIn('No floor for "book"', out)

    def test_check_reads_the_engines_file_alone(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(floor.main(['--check']), 0)


if __name__ == '__main__':
    unittest.main()
