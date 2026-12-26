"""The daily Note (scripts/post-pack/daily_note.py, config/daily-note.json): one written Substack Note on a weekday, drawn
only from something Krish approved. Every piece, email and Note here is invented for the test."""
import copy
import datetime as dt
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
sys.path.insert(0, str(ROOT / 'scripts'))
import channel_captions  # noqa: E402
import daily_note as dn  # noqa: E402
import piece_manifest as pm  # noqa: E402

TUE = dt.date(2026, 12, 29)
WORDS = ('Synthetic test words. A made up bakery planned its orders with a made up assistant for a month. It threw away '
         'less bread, and the baker still chose what to bake each morning. This text exists only to test a script.')
OFF = dn.config()
ON = {**OFF, 'enabled': True}
PIECE = '11111111-2222-4333-8444-555555555555'


def day(date, **kw):
    return {'date': date, 'pieces': [], 'options': [], 'manifest': None, 'edition': None, **kw}


def view(*days):
    return {'days': [day('2026-12-29'), *days]}


def live(pid=PIECE, title='An invented piece'):
    return {'id': pid, 'title': title, 'stage': {'state': 'live', 'links': [{'label': 'Substack', 'href': 'https://example.org/p/invented'}]}}


def option(status='approved', outcome='approved'):
    return {'doc_id': 'off-tue-invented', 'title': 'An invented idea', 'text': 'Invented text.', 'status': status,
            'outcome': {'id': outcome} if outcome else None, 'stories': []}


def edition(**kw):
    return {'edition_date': '2026-12-26', 'subject': 'An invented email', 'preview_text': 'Invented.', 'contents': ['One line.'],
            'state': 'approved', 'sha256': 'a' * 64, 'approved_sha256': 'a' * 64, **kw}


def voice(hard=(), status=200):
    def call(method, path, body, token, timeout=30):
        call.asked.append((path, body))
        return status, json.dumps({'ok': True, 'checked': True, 'hard': [{'message': h} for h in hard]})
    call.asked = []
    return call


def receipt(words=WORDS):
    """A repeat gate receipt for exactly these words, with no repeated correction to test: synthetic."""
    import repeat_gate
    return {'schema': repeat_gate.SCHEMA, 'passed': True, 'blocked': [], 'flags': [], 'slugs': [], 'assets': [{'name': 'words.txt', 'sha256': dn.sha256(words)}]}


VIEWS = [view(day('2026-12-28', pieces=[live()]))]


def made(cfg=ON, words=WORDS, views=VIEWS, record=None, second='passed', rec=None):
    picked = dn.pick(TUE, VIEWS, cfg=cfg)
    record = record or dn.voice_record(words, cfg, voice(), 'k')
    return dn.make(picked, words, record, rec or receipt(words), second, views, cfg=cfg)


class TheSource(unittest.TestCase):
    def ref(self, *days, **kw):
        return dn.pick(TUE, [view(*days)], cfg=OFF, **kw)['source']

    def test_a_published_piece_comes_first_then_an_approved_email_then_an_approved_idea(self):
        mon = day('2026-12-28', pieces=[live()], options=[option()])
        sat = day('2026-12-26', edition=edition())
        self.assertEqual(self.ref(mon, sat)['kind'], 'published_piece')
        self.assertEqual(self.ref(mon, sat, used=['piece:' + PIECE])['ref'], 'edition:2026-12-26')
        self.assertEqual(self.ref(mon, sat, used=['piece:' + PIECE, 'edition:2026-12-26'])['ref'], 'option:off-tue-invented')

    def test_a_day_with_no_approved_source_has_no_note_and_says_so(self):
        waiting = [option(status='open', outcome=None), option(outcome=None), option(status='approved', outcome='rejected')]
        cases = [(), (day('2026-12-28', options=waiting, pieces=[{'id': PIECE, 'title': 'x', 'stage': {'state': 'idea'}, 'approval': None}]),),
                 (day('2026-12-26', edition=edition(state='waiting')),), (day('2026-12-26', edition=edition(approved_sha256='b' * 64)),),
                 (day('2026-12-26', edition=edition(state='changed')),)]
        for days in cases:
            with self.assertRaisesRegex(dn.NoNote, 'Nothing is invented to fill the day'):
                self.ref(*days)

    def test_a_piece_still_to_come_or_too_old_is_no_source(self):
        for date in ('2026-12-30', '2026-12-21'):
            with self.assertRaises(dn.NoNote):
                self.ref(day(date, pieces=[live()]))

    def test_a_source_is_used_once(self):
        with self.assertRaisesRegex(dn.NoNote, 'already has its Note'):
            self.ref(day('2026-12-28', pieces=[live()]), used=['piece:' + PIECE])

    def test_a_day_whose_piece_already_carries_a_note_gets_no_second_one(self):
        views = [{'days': [day('2026-12-28', pieces=[live()], manifest={'channels': ['x', 'substack-notes']})]}]
        with self.assertRaisesRegex(dn.NoNote, 'already has its Note'):
            dn.pick(dt.date(2026, 12, 28), views, cfg=OFF)

    def test_sunday_rests_and_saturday_stays_with_the_saturday_note(self):
        for date, why in (('2026-12-27', 'Sunday has no Note'), ('2026-12-26', 'saturday_note.py makes it')):
            with self.assertRaisesRegex(dn.NoNote, why):
                dn.note_date(date, OFF)

    def test_a_board_that_cannot_be_read_holds_and_is_never_no_source(self):
        def down(path):
            raise OSError('down')
        with self.assertRaises(dn.Refused) as r:
            dn.read_views(None, TUE, down)
        self.assertEqual(r.exception.code, 2)
        with self.assertRaises(dn.Refused) as r:
            dn.pick(TUE, [{'days': []}], cfg=OFF)
        self.assertEqual(r.exception.code, 2)

    def test_it_reads_this_weeks_board_and_last_weeks(self):
        asked = []
        dn.read_views(None, TUE, lambda p: asked.append(p) or {})
        self.assertEqual(asked, ['/api/board/2026-12-28/view', '/api/board/2026-12-21/view'])


class TheWords(unittest.TestCase):
    def test_the_brief_sends_the_writer_to_the_live_voice_skill_and_the_source(self):
        b = dn.brief(dn.pick(TUE, VIEWS, cfg=OFF), OFF)
        for text in ('krish-voice skill live', 'never write his voice from memory', 'An invented piece', 'https://example.org/p/invented', 'Between 30 and 140 words'):
            self.assertIn(text, b)

    def test_the_voice_record_is_for_exactly_these_words_on_the_notes_channel(self):
        ask = voice()
        r = dn.voice_record(WORDS + '\n', OFF, ask, 'k')
        self.assertEqual(ask.asked, [('/api/voice/check', {'text': WORDS, 'channel': 'substack_note'})])
        self.assertEqual((r['words_sha256'], r['channel'], r['passed']), (dn.sha256(WORDS), 'substack_note', True))

    def test_no_record_when_the_check_fails_or_cannot_be_asked(self):
        for ask, code in ((voice(['banned word: delve']), 1), (voice(status=503), 2)):
            with self.assertRaises(dn.Refused) as r:
                dn.voice_record(WORDS, OFF, ask, 'k')
            self.assertEqual(r.exception.code, code)

    def test_a_note_without_a_voice_record_for_its_own_words_is_refused(self):
        good = dn.voice_record(WORDS, ON, voice(), 'k')
        for bad, why in (({}, 'no recorded voice check'), ({**good, 'passed': False}, 'does not say these words passed'),
                         ({**good, 'channel': 'x'}, 'does not say these words passed'), ({**good, 'words_sha256': 'c' * 64}, 'for other words')):
            with self.assertRaisesRegex(dn.Refused, why):
                made(record=bad or {'schema': 'none'})
        with self.assertRaisesRegex(dn.Refused, 'for other words'):
            made(words=WORDS + ' One more sentence.', record=good)

    def test_the_words_carry_no_web_address(self):
        for address in ('https://example.org/x', 'www.example.org', 'makeyourmindup.ai/subscribe', 'example.com'):
            self.assertTrue(any('web address' in f for f in dn.words_findings(WORDS + ' ' + address, OFF)), address)
        self.assertEqual(dn.words_findings(WORDS, OFF), [])


class TheNote(unittest.TestCase):
    def test_the_link_is_its_own_field_and_is_never_in_the_words(self):
        record, data = made()
        self.assertEqual(record['link']['field'], 'linkAttachment')
        self.assertIn('utm_source=substack-notes', record['link']['url'])
        self.assertIn('utm_content=daily-note-2026-12-29', record['link']['url'])
        self.assertNotIn('http', record['words'])
        self.assertNotIn(b'http', data)

    def test_the_manifest_is_growths_shape(self):
        record, data = made()
        d = json.loads(data)
        self.assertEqual(pm.problems(d, draft=True), [])
        self.assertEqual((d['piece_id'], d['assets'], d['channels']),
                         ('note:2026-12-29', [], {'substack-notes': {'words': WORDS, 'alt_text': None, 'assets': []}}))
        self.assertEqual((record['manifest_sha256'], record['rehearsal']), (pm.sha256(data), False))

    def test_off_makes_a_rehearsal_and_no_manifest(self):
        self.assertIs(OFF['enabled'], False)
        record, data = made(cfg=OFF)
        self.assertEqual((record['rehearsal'], record['manifest_sha256'], data), (True, None, None))

    def test_the_approval_is_read_again_from_the_board(self):
        with self.assertRaisesRegex(dn.Refused, 'does not show piece:'):
            made(views=[view()])

    def test_the_repeat_gate_has_to_have_read_these_words(self):
        with self.assertRaisesRegex(dn.Refused, 'repeat gate'):
            made(rec=receipt('Other words.'))
        with self.assertRaisesRegex(dn.Refused, 'repeat gate'):
            made(rec={'schema': 'none'})

    def approval(self, record, data, **kw):
        body = {'kind': 'approve_note', 'day': 'tue', 'note_date': '2026-12-29', 'piece_id': 'note:2026-12-29', 'approved': True,
                'manifest_sha256': pm.sha256(data), 'note_sha256': pm.sha256(dn.encode(record)),
                'at': dn.stamp(dt.datetime.now(dt.timezone.utc)), **kw}
        return {'id': 'tue-note', 'updated_by': 'Krish', 'body': body}

    def test_only_his_own_press_on_this_note_seals_it(self):
        record, data = made()
        ok = self.approval(record, data)
        sealed = pm.seal(data, ok)
        self.assertEqual(sealed['approval_sha256'], pm.sha256(pm.canonical(ok['body'])))
        self.assertEqual(pm.problems(sealed), [])
        bad = [{**ok, 'updated_by': 'engine_operator'}, {**ok, 'id': 'tue-publish'}, {**ok, 'id': 'mon-note'},
               *[self.approval(record, data, **kw) for kw in ({'approved': False}, {'kind': 'approve_publish'}, {'day': 'mon'},
                 {'note_date': '2026-12-30'}, {'manifest_sha256': 'd' * 64}, {'note_sha256': None}, {'piece_id': PIECE})]]
        for a in bad:
            with self.assertRaises(pm.ManifestError):
                pm.seal(data, a)

    def test_a_note_press_never_seals_a_piece(self):
        record, data = made()
        other = pm.encode({**json.loads(data), 'piece_id': PIECE})
        with self.assertRaisesRegex(pm.ManifestError, 'Approve for publish'):
            pm.seal(other, self.approval(record, other, piece_id=PIECE))

    def test_a_held_second_read_is_never_sealed(self):
        record, data = made(second='held')
        with self.assertRaisesRegex(pm.ManifestError, 'QA is held'):
            pm.seal(data, self.approval(record, data))


class TheCommand(unittest.TestCase):
    def test_the_whole_route_from_pick_to_the_filed_note(self):
        with tempfile.TemporaryDirectory() as t, redirect_stdout(io.StringIO()) as out:
            d = Path(t)
            (d / 'view.json').write_text(json.dumps(VIEWS[0]), encoding='utf-8')
            (d / 'words.txt').write_text(WORDS, encoding='utf-8')
            (d / 'repeat.json').write_text(json.dumps(receipt()), encoding='utf-8')
            run = lambda *a, cfg=ON: dn.main([*a, '--out', str(d / 'out')], voice(), 'k', cfg=cfg)
            src = str(d / 'out' / 'note-source.json')
            self.assertEqual(run('pick', '--date', '2026-12-29', '--used', 'none', '--view', str(d / 'view.json')), 0)
            self.assertEqual(run('brief', '--source', src), 0)
            make = ('make', '--source', src, '--words', str(d / 'words.txt'), '--voice', str(d / 'out' / 'note-voice.json'),
                    '--repeat-receipt', str(d / 'repeat.json'), '--second-read', 'passed', '--view', str(d / 'view.json'))
            self.assertEqual(run(*make), 1)  # no voice record yet
            self.assertEqual(run('voice', '--words', str(d / 'words.txt')), 0)
            self.assertEqual(run(*make, cfg=OFF), 0)
            self.assertFalse((d / 'out' / 'manifest.draft.json').exists())
            self.assertFalse((d / 'out' / 'daily-note.json').exists())
            self.assertEqual(run(*make), 0)
            note = json.loads((d / 'out' / 'daily-note.json').read_text(encoding='utf-8'))
            self.assertEqual(note['manifest_sha256'], dn.sha256((d / 'out' / 'manifest.draft.json').read_bytes()))
            # The filed Note's source is taken, so the next pick finds none.
            self.assertEqual(run('pick', '--date', '2026-12-29', '--used', str(d / 'out'), '--view', str(d / 'view.json')), 3)
        self.assertIn('NO NOTE', out.getvalue())
        self.assertIn('This is a rehearsal', out.getvalue())

    def test_the_library_takes_the_files_where_the_note_says_they_go(self):
        import library
        for path in dn.paths(TUE, OFF).values():
            self.assertIsNone(library.refusal(path), path)

    def test_the_settings_and_the_script_call_no_model(self):
        text = (ROOT / 'scripts' / 'post-pack' / 'daily_note.py').read_text(encoding='utf-8')
        self.assertIsNone(re.search(r'anthropic|openai|claude -p|/v1/messages', text, re.I))


if __name__ == '__main__':
    unittest.main()
