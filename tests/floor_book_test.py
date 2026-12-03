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


IDS = [item['id'] for item in BOOK['standards']]


def synthetic_floor() -> dict:
    """A floor of four standards: two the book keeps, one about video, and one the book keeps that a rebuild re-hashed."""
    s = lambda words, formats, standing='approved', records=(): {'never_beneath': words, 'formats': list(formats),
                                                                  'standing': standing, 'records': list(records)}
    return {'version': 'v-synthetic', 'as_of': '2026-12-03', 'formats': {}, 'records': {'r1': {'on': '2026-11-01'}},
            'standards': {'sA': s('Never write prose that reads as AI-written.', ['article'], records=['r1']),
                          'sB': s('Never leave a joke that falls flat.', ['all'], 'draft'),
                          'sV': s('Never let a caption cover his face.', ['short_video']),
                          'sNEW': s('Never use a vague term when a precise one exists.', ['article'], 'draft')}}


SYNTHETIC_SPEC = {'makers': {'book': {'maker': 'The book', 'from': ['article', 'script', 'all'], 'standards': [
    {'id': 'sA', 'words': 'Never write prose that reads as AI-written.'},
    {'id': 'sB', 'words': 'Never leave a joke that falls flat.'},
    {'id': 'sOLD', 'words': 'Never use a vague term when a precise one exists.'},
    {'id': 'sGONE', 'words': 'Never say a thing nobody can follow.'},
    {'id': 'sV', 'words': 'Never let a caption cover the face.'},
]}}}


def derive(doc, spec):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'floor-makers.json'
        path.write_text(json.dumps(spec), encoding='utf-8')
        return floor.derive_makers(doc, path)['formats']['book']


class BookFloor(unittest.TestCase):
    def test_finds_a_standard_by_id_or_by_its_exact_words_and_names_the_rest(self):
        entry = derive(synthetic_floor(), SYNTHETIC_SPEC)
        self.assertEqual(entry['approved'], ['sA'])
        self.assertEqual(entry['draft'], ['sB', 'sNEW'])  # sOLD was re-hashed with its words unchanged: found by them
        self.assertEqual(entry['rejected'], ['r1'])
        # Gone from the floor, or words changed (sV now says "his face"): named, never fatal, never guessed.
        self.assertEqual(entry['derived']['missing'], ['sGONE', 'sV'])

    def test_never_borrows_words_from_a_format_the_maker_does_not_draw_from(self):
        doc = synthetic_floor()
        doc['standards']['sX'] = {'never_beneath': 'Never say a thing nobody can follow.', 'formats': ['card'],
                                  'standing': 'approved', 'records': []}
        self.assertIn('sGONE', derive(doc, SYNTHETIC_SPEC)['derived']['missing'])

    def test_the_engines_own_maker_wins(self):
        doc = synthetic_floor()
        doc['formats']['book'] = {'maker': 'the engine', 'approved': [], 'draft': [], 'rejected': []}
        self.assertEqual(derive(doc, SYNTHETIC_SPEC)['maker'], 'the engine')

    def test_on_the_floor_it_was_curated_against_every_entry_is_exactly_a_standard_he_set(self):
        raw = floor.load_raw()
        self.assertNotIn('book', raw['formats'], 'the engine writes a book maker now: retire config/floor-makers.json book')
        doc = floor.derive_makers(floor.load())
        entry = doc['formats']['book']
        on = entry['approved'] + entry['draft']
        if doc['version'] != BOOK['curated_against']:
            # A later rebuild: whatever still resolves is exactly his, and the rest is named by the read for re-curation.
            self.assertEqual(len(on) + len(entry['derived']['missing']), len(BOOK['standards']))
        else:
            self.assertEqual(entry['derived']['missing'], [])
            self.assertEqual(sorted(on), sorted(IDS))
            for item in BOOK['standards']:
                self.assertEqual(doc['standards'][item['id']]['never_beneath'], item['words'], item['id'])
        for ref in on:
            self.assertTrue(set(doc['standards'][ref]['formats']) & set(BOOK['from']), ref)
            words = doc['standards'][ref]['never_beneath'].lower()
            for off in ('caption', 'card copy', 'call to action', 'thumbnail', 'first few seconds', 'teleprompter', "i'm krish"):
                self.assertNotIn(off, words, ref)
        for rec in entry['rejected']:
            self.assertTrue(any(rec in (doc['standards'][ref].get('records') or []) for ref in on), rec)
        self.assertEqual(floor.check(doc), [])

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
