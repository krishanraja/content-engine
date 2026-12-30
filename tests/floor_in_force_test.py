"""A maker reading the floor is also given Krish's in-force instructions that match the format, and the repeat gate
prints them after its verdicts (Ruling, Krish, 2026-12-30: an instruction he types is in force for that venture the
same day, in his exact words). They come from the engine's GET /api/repeat-gate (the view taste_in_force), never stop
a read or a gate, and are worded as said by him. Every instruction here is invented; nothing reaches the network."""
import contextlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / 'scripts', ROOT / 'scripts' / 'post-pack'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import floor  # noqa: E402
import repeat_gate  # noqa: E402


def said(instruction, at='2026-12-30T09:00:00Z', **more):
    return dict({'instruction': instruction, 'about_kind': 'asset', 'about_label': 'An invented carousel', 'about_part': 'the cover',
                 'reader': None, 'scope': {}, 'his_reason': None, 'lane': 'production', 'said_at': at,
                 'said_where': 'an invented session', 'applies_to': 'this venture', 'about_origin': 'session',
                 'about_is_guess': False}, **more)


ROWS = [said('Invented: never crop the face.'),
        said('Invented: one idea a slide.', scope={'formats': ['carousel']}, his_reason='Invented reason of his.'),
        said('Invented: covers use one photograph.', scope={'format': 'cover'}, applies_to='every venture', reader='a busy owner'),
        said('   ')]


def answer(rows=ROWS, **more):
    return dict({'ok': True, 'rows': [], 'week_start': '2026-12-21', 'in_force': rows, 'in_force_more': 0}, **more)


class WhatTheMakerReads(unittest.TestCase):
    def test_an_instruction_with_no_format_reaches_every_maker_and_a_named_one_only_its_own(self):
        pick = lambda fmt: [r['instruction'] for r in floor.in_force_for(ROWS, fmt)]  # noqa: E731
        self.assertEqual(pick('carousel'), ['Invented: never crop the face.', 'Invented: one idea a slide.'])
        self.assertEqual(pick('cover'), ['Invented: never crop the face.', 'Invented: covers use one photograph.'])
        self.assertEqual(pick('script'), ['Invented: never crop the face.'])
        self.assertEqual(len(pick('all')), 3)
        self.assertEqual(floor.in_force_for(None, 'cover'), [])

    def test_each_line_is_his_exact_words_dated_and_marked_as_said_by_him_and_in_force(self):
        text = ' '.join('\n'.join(floor.in_force_lines(ROWS, 'cover')).split())
        self.assertIn('In force, said by Krish (2 for cover)', text)
        self.assertIn('"Invented: covers use one photograph."', text)
        self.assertIn('[Krish, in force; said 2026-12-30, an invented session; about An invented carousel, the cover; for a busy', text)
        self.assertIn('for every venture', text)
        self.assertNotIn('one idea a slide', text)
        self.assertIn('His reason: "Invented reason of his."', '\n'.join(floor.in_force_lines(ROWS, 'carousel')))
        self.assertEqual(floor.in_force_lines([], 'cover'), [])
        self.assertIn('3 older ones not shown', floor.in_force_lines(ROWS, 'cover', more=3)[0])

    def test_a_subject_the_engine_guessed_is_printed_as_a_guess_and_never_as_his(self):
        firm = ' '.join('\n'.join(floor.in_force_lines([said('Invented: firm subject.')], 'cover')).split())
        self.assertIn('; about An invented carousel, the cover', firm)
        self.assertNotIn('guess', firm)
        guessed = ' '.join('\n'.join(floor.in_force_lines(
            [said('Invented: guessed subject.', about_origin='model_guess', about_is_guess=True)], 'cover')).split())
        self.assertIn("probably about An invented carousel, the cover (the engine's guess, not his words)", guessed)
        self.assertNotIn('; about An invented', guessed)
        # An answer from before the engine said where a subject came from carries no such field: nothing says the
        # subject is firm, so it is printed as a guess too.
        old = said('Invented: subject of unknown origin.')
        del old['about_is_guess'], old['about_origin']
        self.assertIn('probably about An invented carousel', ' '.join('\n'.join(floor.in_force_lines([old], 'cover')).split()))
        # No subject at all prints neither form.
        bare = ' '.join('\n'.join(floor.in_force_lines(
            [said('Invented: no subject.', about_label=None, about_part=None, about_is_guess=False)], 'cover')).split())
        self.assertNotIn('about', bare.split('[Krish, in force;')[1])

    def test_a_public_log_gets_the_count_and_none_of_his_words(self):
        lines = floor.in_force_lines(ROWS, 'cover', words=False)
        self.assertEqual(len(lines), 1)
        self.assertIn('2 for cover', lines[0])
        self.assertNotIn('Invented', lines[0])


class TheRead(unittest.TestCase):
    def test_the_engines_answer_is_read_for_the_venture(self):
        asked = []
        rows, more, note = floor.read_in_force('publication', fetch=lambda path: asked.append(path) or answer(in_force_more=4))
        self.assertEqual((len(rows), more, note), (4, 4, ''))
        self.assertEqual(asked, ['/api/repeat-gate?venture=publication'])

    def test_a_view_that_is_not_there_yet_is_an_empty_list_with_the_reason(self):
        rows, more, note = floor.read_in_force(fetch=lambda path: answer([], in_force_note='taste_in_force is not there yet'))
        self.assertEqual((rows, more, note), ([], 0, 'taste_in_force is not there yet'))

    def test_an_older_engine_a_fault_or_no_key_never_raises(self):
        self.assertEqual(floor.read_in_force(fetch=lambda path: {'ok': True, 'rows': []}), ([], 0, 'the engine did not answer with them'))

        def down(path):
            raise OSError('synthetic: no network')
        self.assertEqual(floor.read_in_force(fetch=down), ([], 0, 'the engine could not be reached (OSError)'))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(floor.read_in_force(), ([], 0, 'this session has no engine key'))

    def show(self, fetch, env):
        err = io.StringIO()
        with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()) as out:
            floor.show_in_force('cover', fetch=fetch)
        self.assertEqual(out.getvalue(), '', 'the floor\'s own text on stdout is never changed')
        return err.getvalue()

    def test_they_are_printed_beside_the_floor_and_only_counted_in_a_public_log(self):
        here = self.show(lambda path: answer(), {})
        self.assertIn('"Invented: never crop the face."', here)
        self.assertNotIn('were not all read', here)
        public = self.show(lambda path: answer(), {'GITHUB_ACTIONS': 'true'})
        self.assertIn('2 for cover', public)
        self.assertNotIn('Invented', public)
        missing = self.show(lambda path: answer([], in_force_note='taste_in_force is not there yet'), {})
        self.assertIn('were not all read here: taste_in_force is not there yet', missing)
        self.assertNotIn('In force, said by Krish', missing)

    def test_a_test_or_a_synthetic_floor_never_calls_the_engine(self):
        with mock.patch.object(floor, 'show_in_force', side_effect=AssertionError('called the engine')), \
                mock.patch.object(floor, 'record_read'), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(floor.self_test(), 0)
            self.assertEqual(floor.main(['--format', 'cover']), 0)

    def test_a_command_line_read_of_the_real_floor_asks_for_them_once(self):
        with mock.patch.object(floor, 'show_in_force') as show, mock.patch.object(floor, 'record_read'), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(floor.main(['--format', 'cover'], in_force=True), 0)
        show.assert_called_once_with('cover')


class TheRepeatGate(unittest.TestCase):
    def test_the_gate_keeps_what_the_live_read_answered_and_words_it_for_the_format(self):
        rows, source, _, _ = repeat_gate.load_rows('publication', fetch=lambda method, path, body=None: answer())
        self.assertEqual((rows, source), ([], 'live'))
        text = '\n'.join(repeat_gate.in_force_notice('carousel', public_log=False))
        self.assertIn('In force, said by Krish (2 for carousel)', text)
        self.assertIn('"Invented: one idea a slide."', text)
        public = repeat_gate.in_force_notice('carousel', public_log=True)
        self.assertEqual(len(public), 1)
        self.assertNotIn('Invented', public[0])

    def test_an_older_engine_or_a_failed_live_read_prints_nothing_and_never_carries_an_earlier_answer_over(self):
        repeat_gate.load_rows('publication', fetch=lambda method, path, body=None: answer())
        repeat_gate.load_rows('publication', fetch=lambda method, path, body=None: {'ok': True, 'rows': [], 'week_start': None})
        self.assertEqual(repeat_gate.in_force_notice('carousel', public_log=False), [])

        def down(method, path, body=None):
            raise OSError('synthetic: no network')
        repeat_gate.load_rows('publication', fetch=lambda method, path, body=None: answer())
        with self.assertRaises(repeat_gate.RowsUnreadable):
            repeat_gate.load_rows('publication', fetch=down, floor_path=ROOT / 'no-such-floor.json')
        self.assertEqual(repeat_gate.in_force_notice('carousel', public_log=False), [])


if __name__ == '__main__':
    unittest.main()
